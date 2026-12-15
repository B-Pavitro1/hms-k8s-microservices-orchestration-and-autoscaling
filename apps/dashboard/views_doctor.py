"""Doctor portal views: belonging patients (self-booked or receptionist-booked), diagnosis, Rx, lab orders."""
from __future__ import annotations

from decimal import Decimal

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from apps.appointments.models import Appointment
from apps.common.identity import get_user_role, require_role
from apps.doctors.models import Doctor
from apps.lab.models import LabTestOrder
from apps.patients.models import Patient
from apps.pharmacy.models import Prescription


def _resolve_doctor(request) -> tuple[Doctor | None, list[Doctor]]:
    role = get_user_role(request.user)
    all_doctors = list(Doctor.objects.all())
    if role == "admin":
        doc_id = (request.GET.get("doctor_id") or request.POST.get("doctor_id") or "").strip()
        if doc_id:
            return Doctor.objects.filter(employee_id=doc_id).first(), all_doctors
        return None, all_doctors

    doctor = Doctor.objects.filter(user=request.user).first()
    return doctor, ([doctor] if doctor else [])


@require_role("doctor")
@require_http_methods(["GET", "POST"])
def doctor_portal(request):
    doctor, selectable_doctors = _resolve_doctor(request)
    role = get_user_role(request.user)

    if request.method == "POST":
        action = request.POST.get("action", "")
        if action == "update_consultation":
            appt = get_object_or_404(Appointment, confirmation_code=request.POST["confirmation_code"])
            if role != "admin" and (not doctor or appt.doctor_employee_id != doctor.employee_id):
                return render(
                    request,
                    "dashboard/forbidden.html",
                    {"required_roles": ("assigned doctor",), "current_role": role},
                    status=403,
                )
            appt.status = request.POST.get("status") or appt.status
            appt.diagnosis = (request.POST.get("diagnosis") or "").strip()
            appt.prescription_summary = (request.POST.get("prescription_summary") or "").strip()
            appt.save(update_fields=["status", "diagnosis", "prescription_summary", "updated_at"])

            if appt.prescription_summary:
                Prescription.objects.create(
                    patient_mrn=appt.patient_mrn,
                    patient_name=appt.patient_name,
                    doctor_employee_id=appt.doctor_employee_id,
                    doctor_name=appt.doctor_name,
                    appointment_code=appt.confirmation_code,
                    medicines_text=appt.prescription_summary,
                    dosage_instructions=(request.POST.get("dosage_instructions") or "").strip(),
                )

            lab_test = (request.POST.get("order_lab_test") or "").strip()
            if lab_test:
                LabTestOrder.objects.create(
                    patient_mrn=appt.patient_mrn,
                    patient_name=appt.patient_name,
                    doctor_employee_id=appt.doctor_employee_id,
                    doctor_name=appt.doctor_name,
                    appointment_code=appt.confirmation_code,
                    test_name=lab_test,
                    fee=Decimal(request.POST.get("lab_fee") or "500.00"),
                )

            messages.success(request, f"Consultation {appt.confirmation_code} updated.")
            return redirect(request.get_full_path())

    if doctor is not None:
        appointments = Appointment.objects.filter(doctor_employee_id=doctor.employee_id)
    elif role == "admin":
        appointments = Appointment.objects.all()
    else:
        appointments = Appointment.objects.none()

    patient_mrns = list(appointments.values_list("patient_mrn", flat=True).distinct())
    belonging_patients = Patient.objects.filter(mrn__in=patient_mrns)
    prescriptions = (
        Prescription.objects.filter(doctor_employee_id=doctor.employee_id)
        if doctor
        else (Prescription.objects.all() if role == "admin" else Prescription.objects.none())
    )
    lab_orders = (
        LabTestOrder.objects.filter(doctor_employee_id=doctor.employee_id)
        if doctor
        else (LabTestOrder.objects.all() if role == "admin" else LabTestOrder.objects.none())
    )

    return render(
        request,
        "dashboard/doctor_portal.html",
        {
            "doctor": doctor,
            "selectable_doctors": selectable_doctors,
            "appointments": appointments[:50],
            "belonging_patients": belonging_patients,
            "prescriptions": prescriptions[:30],
            "lab_orders": lab_orders[:30],
            "statuses": Appointment.Status.choices,
            "page": "doctor-portal",
        },
    )
