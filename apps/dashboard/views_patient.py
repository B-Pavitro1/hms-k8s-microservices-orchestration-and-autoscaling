"""Patient portal views: doctor availability, online/offline booking, bills, medicines, lab history."""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.appointments.models import Appointment
from apps.billing.models import Invoice
from apps.common.identity import get_user_role, require_role
from apps.doctors.models import Doctor
from apps.lab.models import LabTestOrder
from apps.notifications.models import Notification
from apps.notifications.tasks import enqueue_notification
from apps.patients.models import Patient
from apps.pharmacy.models import MedicineDispense, Prescription


def _resolve_patient(request) -> tuple[Patient | None, list[Patient]]:
    role = get_user_role(request.user)
    if role == "admin":
        all_patients = list(Patient.objects.all()[:100])
        mrn = (request.GET.get("patient_mrn") or request.POST.get("patient_mrn") or "").strip()
        if mrn:
            return Patient.objects.filter(mrn=mrn).first(), all_patients
        return (all_patients[0] if all_patients else None), all_patients

    patient = Patient.objects.filter(user=request.user).first()
    return patient, ([patient] if patient else [])


@require_role("patient")
@require_http_methods(["GET", "POST"])
def patient_portal(request):
    patient, selectable_patients = _resolve_patient(request)
    specialty = (request.GET.get("specialty") or "").strip()
    doctors = Doctor.objects.all()
    if specialty:
        doctors = doctors.filter(Q(specialty__icontains=specialty) | Q(department__icontains=specialty))

    error = ""
    if request.method == "POST":
        if patient is None:
            error = "No patient profile is linked to this account."
        else:
            try:
                doctor = Doctor.objects.get(employee_id=request.POST["doctor_employee_id"])
                mode = request.POST.get("consultation_mode") or "offline"
                if doctor.status == Doctor.Status.ON_LEAVE:
                    raise ValueError(f"{doctor.full_name} is currently on leave.")
                if doctor.consultation_mode == "online" and mode == "offline":
                    raise ValueError(f"{doctor.full_name} accepts Online consultations only.")
                if doctor.consultation_mode == "offline" and mode == "online":
                    raise ValueError(f"{doctor.full_name} accepts Offline consultations only.")

                raw_dt = request.POST["scheduled_at"]
                scheduled_dt = datetime.fromisoformat(raw_dt)
                if timezone.is_naive(scheduled_dt):
                    scheduled_dt = timezone.make_aware(scheduled_dt, timezone.get_current_timezone())

                appt_time = scheduled_dt.timetz().replace(tzinfo=None)
                if not (doctor.shift_start <= appt_time <= doctor.shift_end):
                    raise ValueError(
                        f"Selected time must be within {doctor.full_name}'s shift "
                        f"({doctor.shift_start.strftime('%H:%M')}–{doctor.shift_end.strftime('%H:%M')})."
                    )

                with transaction.atomic():
                    appt = Appointment.objects.create(
                        patient_mrn=patient.mrn,
                        patient_name=patient.full_name,
                        doctor_employee_id=doctor.employee_id,
                        doctor_name=doctor.full_name,
                        department=doctor.department,
                        scheduled_at=scheduled_dt,
                        duration_minutes=doctor.slot_duration_minutes,
                        consultation_mode=mode,
                        booked_by_role="patient",
                        consultation_fee=doctor.consultation_fee,
                        payment_status=Appointment.PaymentStatus.PENDING,
                        payment_method=Appointment.PaymentMethod.UNPAID,
                        priority=request.POST.get("priority") or "routine",
                        reason=(request.POST.get("reason") or "").strip(),
                        location="Telehealth Video Room" if mode == "online" else f"{doctor.department} Desk",
                        notes=(request.POST.get("notes") or "").strip(),
                    )
                    inv = Invoice.objects.create(
                        patient_mrn=patient.mrn,
                        patient_name=patient.full_name,
                        appointment_code=appt.confirmation_code,
                        reference_summary=appt.confirmation_code,
                        invoice_type=Invoice.InvoiceType.APPOINTMENT,
                        payment_method=Invoice.PaymentMethod.UNPAID,
                        amount=doctor.consultation_fee,
                        amount_paid=Decimal("0"),
                        status=Invoice.Status.ISSUED,
                        line_items=[
                            {
                                "item": f"{doctor.full_name} ({mode} consultation)",
                                "ref": appt.confirmation_code,
                                "amount": str(doctor.consultation_fee),
                            }
                        ],
                    )
                    notif = Notification.objects.create(
                        recipient=patient.email or patient.phone or patient.full_name,
                        channel="email" if patient.email else "in_app",
                        subject=f"Appointment booked ({appt.confirmation_code})",
                        body=f"{mode.title()} consultation booked with {doctor.full_name} on {scheduled_dt.strftime('%Y-%m-%d %H:%M')}.",
                        status=Notification.Status.PENDING,
                        related_entity=appt.confirmation_code,
                    )
                    enqueue_notification(notif.id)

                messages.success(
                    request,
                    f"Booked {mode} appointment {appt.confirmation_code} with {doctor.full_name}. Invoice {inv.invoice_number} issued.",
                )
                return redirect(f"{request.path}?patient_mrn={patient.mrn}")
            except Exception as exc:  # noqa: BLE001
                error = str(exc)

    appointments = Appointment.objects.filter(patient_mrn=patient.mrn) if patient else Appointment.objects.none()
    invoices = Invoice.objects.filter(patient_mrn=patient.mrn) if patient else Invoice.objects.none()
    prescriptions = Prescription.objects.filter(patient_mrn=patient.mrn) if patient else Prescription.objects.none()
    dispenses = (
        MedicineDispense.objects.select_related("medicine").filter(patient_mrn=patient.mrn)
        if patient
        else MedicineDispense.objects.none()
    )
    lab_reports = LabTestOrder.objects.filter(patient_mrn=patient.mrn) if patient else LabTestOrder.objects.none()

    default_dt = (timezone.now() + timedelta(days=1)).replace(hour=10, minute=0, second=0, microsecond=0)
    return render(
        request,
        "dashboard/patient_portal.html",
        {
            "patient": patient,
            "selectable_patients": selectable_patients,
            "doctors": doctors,
            "specialty": specialty,
            "appointments": appointments[:50],
            "invoices": invoices[:50],
            "prescriptions": prescriptions[:50],
            "dispenses": dispenses[:50],
            "lab_reports": lab_reports[:50],
            "default_time": default_dt.strftime("%Y-%m-%dT%H:%M"),
            "error": error,
            "page": "patient-portal",
        },
    )
