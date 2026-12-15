"""Receptionist desk: auto-ID IP/OP registration, paid consulting & multi-select lab tests, and invoices."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.appointments.models import Appointment
from apps.billing.models import Invoice
from apps.common.identity import require_role
from apps.common.validators import normalize_indian_phone
from apps.doctors.models import Doctor
from apps.lab.models import LabTestOrder
from apps.notifications.models import Notification
from apps.notifications.tasks import enqueue_notification
from apps.patients.models import Patient

LAB_TEST_CATALOG = [
    {"code": "CBC", "name": "Complete Blood Count (CBC)", "category": "Hematology", "fee": "350.00"},
    {"code": "LIPID", "name": "Lipid Profile", "category": "Biochemistry", "fee": "650.00"},
    {"code": "FBS", "name": "Blood Sugar Fasting (FBS)", "category": "Biochemistry", "fee": "180.00"},
    {"code": "HBA1C", "name": "HbA1c Glycated Hemoglobin", "category": "Biochemistry", "fee": "550.00"},
    {"code": "LFT", "name": "Liver Function Test (LFT)", "category": "Biochemistry", "fee": "700.00"},
    {"code": "KFT", "name": "Kidney Function Test (KFT)", "category": "Biochemistry", "fee": "700.00"},
    {"code": "TSH", "name": "Thyroid Profile (T3/T4/TSH)", "category": "Endocrinology", "fee": "750.00"},
    {"code": "URINE", "name": "Urine Routine & Microscopy", "category": "Pathology", "fee": "200.00"},
    {"code": "ECG", "name": "12-Lead ECG", "category": "Cardiology Lab", "fee": "400.00"},
    {"code": "XRAY", "name": "Chest X-Ray (PA View)", "category": "Radiology", "fee": "600.00"},
]
_CATALOG_BY_CODE = {item["code"]: item for item in LAB_TEST_CATALOG}


@require_role("receptionist")
@require_http_methods(["GET", "POST"])
def receptionist_portal(request):
    error = ""
    if request.method == "POST":
        action = request.POST.get("action", "")
        try:
            if action == "create_patient":
                with transaction.atomic():
                    patient_type = (request.POST.get("patient_type") or "OP").upper()
                    if patient_type not in {"IP", "OP"}:
                        patient_type = "OP"

                    linked_user = None
                    login_username = (request.POST.get("login_username") or "").strip()
                    login_password = request.POST.get("login_password") or ""
                    if login_username and login_password:
                        User = get_user_model()
                        if User.objects.filter(username=login_username).exists():
                            raise ValueError(f"Username '{login_username}' already exists.")
                        linked_user = User.objects.create_user(
                            username=login_username,
                            password=login_password,
                            email=(request.POST.get("email") or "").strip(),
                            first_name=request.POST["first_name"].strip(),
                            last_name=request.POST["last_name"].strip(),
                        )

                    phone = normalize_indian_phone(request.POST.get("phone") or "", required=True)
                    patient = Patient.objects.create(
                        user=linked_user,
                        patient_type=patient_type,
                        first_name=request.POST["first_name"].strip(),
                        last_name=request.POST["last_name"].strip(),
                        date_of_birth=date.fromisoformat(request.POST["date_of_birth"]),
                        gender=(request.POST.get("gender") or "").strip(),
                        blood_type=(request.POST.get("blood_type") or "").strip(),
                        phone=phone,
                        email=(request.POST.get("email") or "").strip(),
                        address=request.POST["address"].strip(),
                        allergies=(request.POST.get("allergies") or "").strip(),
                        status="inpatient" if patient_type == "IP" else "outpatient",
                    )
                messages.success(
                    request,
                    f"Registered {patient.full_name} ({patient.ip_op_id} / {patient.mrn}).",
                )
                return redirect("receptionist-portal")

            if action == "book_consulting":
                payment_method = (request.POST.get("payment_method") or "").strip().lower()
                if payment_method not in {"cash", "upi", "card"}:
                    raise ValueError("Payment (Cash, UPI, or Card) must be collected before booking.")

                patient = Patient.objects.get(mrn=request.POST["patient_mrn"])
                doctor = Doctor.objects.get(employee_id=request.POST["doctor_employee_id"])
                scheduled_dt = datetime.fromisoformat(request.POST["scheduled_at"])
                if timezone.is_naive(scheduled_dt):
                    scheduled_dt = timezone.make_aware(scheduled_dt, timezone.get_current_timezone())

                mode = request.POST.get("consultation_mode") or "offline"
                fee = Decimal(request.POST.get("fee") or doctor.consultation_fee)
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
                        booked_by_role="receptionist",
                        consultation_fee=fee,
                        payment_status=Appointment.PaymentStatus.PAID,
                        payment_method=payment_method,
                        priority=request.POST.get("priority") or "routine",
                        reason=(request.POST.get("reason") or "").strip(),
                        location="Telehealth Video" if mode == "online" else f"{doctor.department} Room",
                    )
                    inv = Invoice.objects.create(
                        patient_mrn=patient.mrn,
                        patient_name=patient.full_name,
                        appointment_code=appt.confirmation_code,
                        reference_summary=appt.confirmation_code,
                        invoice_type=Invoice.InvoiceType.APPOINTMENT,
                        payment_method=payment_method,
                        amount=fee,
                        amount_paid=fee,
                        status=Invoice.Status.PAID,
                        paid_at=timezone.now(),
                        line_items=[
                            {
                                "item": f"Doctor consultation: {doctor.full_name} ({mode})",
                                "ref": appt.confirmation_code,
                                "amount": str(fee),
                            }
                        ],
                    )
                    notif = Notification.objects.create(
                        recipient=patient.email or patient.phone or patient.full_name,
                        channel="email" if patient.email else "in_app",
                        subject=f"Consultation confirmed ({appt.confirmation_code})",
                        body=f"Paid via {payment_method.upper()}. Scheduled with {doctor.full_name}.",
                        status=Notification.Status.PENDING,
                        related_entity=appt.confirmation_code,
                    )
                    enqueue_notification(notif.id)
                messages.success(
                    request,
                    f"Consulting {appt.confirmation_code} booked and paid ({payment_method.upper()}). Invoice {inv.invoice_number} issued.",
                )
                return redirect("receptionist-portal")

            if action == "book_lab_test":
                payment_method = (request.POST.get("payment_method") or "").strip().lower()
                if payment_method not in {"cash", "upi", "card"}:
                    raise ValueError("Payment (Cash, UPI, or Card) must be collected before ordering lab tests.")

                patient = Patient.objects.get(mrn=request.POST["patient_mrn"])
                doctor_id = (request.POST.get("doctor_employee_id") or "").strip()
                doctor = Doctor.objects.filter(employee_id=doctor_id).first() if doctor_id else None

                tests_to_order: list[tuple[str, str, Decimal]] = []
                for code in request.POST.getlist("lab_tests"):
                    spec = _CATALOG_BY_CODE.get(code)
                    if spec:
                        tests_to_order.append((spec["name"], spec["category"], Decimal(spec["fee"])))

                custom_name = (request.POST.get("test_name") or "").strip()
                if custom_name:
                    custom_cat = (request.POST.get("test_category") or "Pathology").strip()
                    custom_fee = Decimal(request.POST.get("fee") or "500.00")
                    tests_to_order.append((custom_name, custom_cat, custom_fee))

                if not tests_to_order:
                    raise ValueError("Select at least one lab test or enter a custom lab test name.")

                with transaction.atomic():
                    invoice = Invoice.objects.create(
                        patient_mrn=patient.mrn,
                        patient_name=patient.full_name,
                        invoice_type=Invoice.InvoiceType.LAB,
                        payment_method=payment_method,
                        amount=Decimal("0.00"),
                        amount_paid=Decimal("0.00"),
                        status=Invoice.Status.PAID,
                        paid_at=timezone.now(),
                    )
                    order_codes = []
                    test_names = []
                    line_items = []
                    total_fee = Decimal("0.00")

                    for t_name, t_cat, t_fee in tests_to_order:
                        order = LabTestOrder.objects.create(
                            patient_mrn=patient.mrn,
                            patient_name=patient.full_name,
                            doctor_employee_id=doctor.employee_id if doctor else "",
                            doctor_name=doctor.full_name if doctor else "",
                            test_name=t_name,
                            test_category=t_cat,
                            fee=t_fee,
                            payment_method=payment_method,
                            payment_status=LabTestOrder.PaymentStatus.PAID,
                            invoice_number=invoice.invoice_number,
                        )
                        total_fee += t_fee
                        order_codes.append(order.order_code)
                        test_names.append(t_name)
                        line_items.append(
                            {
                                "item": f"{t_name} ({t_cat})",
                                "ref": order.order_code,
                                "amount": str(t_fee),
                            }
                        )

                    invoice.appointment_code = order_codes[0]
                    invoice.reference_summary = ", ".join(order_codes)[:255]
                    invoice.amount = total_fee
                    invoice.amount_paid = total_fee
                    invoice.line_items = line_items
                    invoice.save()

                messages.success(
                    request,
                    f"Ordered {', '.join(test_names)} ({invoice.reference_summary}) after {payment_method.upper()} payment. Invoice {invoice.invoice_number}.",
                )
                return redirect("receptionist-portal")

            if action == "collect_invoice":
                invoice = get_object_or_404(Invoice, invoice_number=request.POST["invoice_number"])
                payment_method = (request.POST.get("payment_method") or "").strip().lower()
                if payment_method not in {"cash", "upi", "card"}:
                    raise ValueError("Choose Cash, UPI, or Card.")
                total = invoice.amount + invoice.tax - invoice.discount
                invoice.amount_paid = total
                invoice.payment_method = payment_method
                invoice.status = Invoice.Status.PAID
                invoice.paid_at = timezone.now()
                invoice.save()
                if invoice.appointment_code.startswith("APT-"):
                    Appointment.objects.filter(confirmation_code=invoice.appointment_code).update(
                        payment_status="paid", payment_method=payment_method
                    )
                messages.success(request, f"Invoice {invoice.invoice_number} marked PAID ({payment_method.upper()}).")
                return redirect("receptionist-portal")
        except Exception as exc:  # noqa: BLE001
            error = str(exc)

    inv_type = (request.GET.get("invoice_type") or "").strip()
    invoices = Invoice.objects.all()
    if inv_type:
        invoices = invoices.filter(invoice_type=inv_type)

    default_dt = (timezone.now() + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M")
    return render(
        request,
        "dashboard/receptionist_portal.html",
        {
            "patients": Patient.objects.all()[:50],
            "doctors": Doctor.objects.exclude(status="on_leave"),
            "lab_catalog": LAB_TEST_CATALOG,
            "lab_orders": LabTestOrder.objects.all()[:25],
            "invoices": invoices[:40],
            "inv_type": inv_type,
            "invoice_types": Invoice.InvoiceType.choices,
            "blood_types": Patient.BloodType.choices,
            "genders": Patient.Gender.choices,
            "default_time": default_dt,
            "error": error,
            "page": "receptionist-portal",
        },
    )
