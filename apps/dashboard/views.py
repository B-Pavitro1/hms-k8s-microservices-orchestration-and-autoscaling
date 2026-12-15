from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.db import transaction
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST

from apps.appointments.models import Appointment
from apps.billing.models import Invoice
from apps.common.identity import (
    get_role_home_url_name,
    get_user_role,
    require_operator,
    require_role,
)
from apps.common.validators import normalize_indian_phone
from apps.doctors.models import Doctor
from apps.hr.models import AttendanceRecord, LeaveRequest, StaffMember
from apps.lab.models import LabTestOrder
from apps.notifications.models import Notification
from apps.notifications.tasks import enqueue_notification
from apps.patients.models import Patient
from apps.pharmacy.models import Medicine, MedicineDispense


@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect(get_role_home_url_name(get_user_role(request.user)))

    requested_next = request.GET.get("next") or request.POST.get("next") or ""
    if requested_next and not url_has_allowed_host_and_scheme(
        requested_next, allowed_hosts={request.get_host()}
    ):
        requested_next = ""

    error = ""
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_active:
            login(request, user)
            if requested_next:
                return redirect(requested_next)
            return redirect(get_role_home_url_name(get_user_role(user)))
        error = "Invalid username or password."

    return render(
        request,
        "registration/login.html",
        {
            "error": error,
            "next": requested_next,
        },
    )


@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")


@require_http_methods(["GET", "POST"])
def patient_register_view(request):
    """Allow new patients to register an OP/IP profile and portal account."""
    if request.user.is_authenticated:
        return redirect(get_role_home_url_name(get_user_role(request.user)))

    error = ""
    if request.method == "POST":
        User = get_user_model()
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        first_name = (request.POST.get("first_name") or "").strip()
        last_name = (request.POST.get("last_name") or "").strip()
        phone = (request.POST.get("phone") or "").strip()
        email = (request.POST.get("email") or "").strip()
        address = (request.POST.get("address") or "").strip()
        dob_raw = (request.POST.get("date_of_birth") or "").strip()
        gender = (request.POST.get("gender") or "").strip()
        blood_type = (request.POST.get("blood_type") or "").strip()
        patient_type = (request.POST.get("patient_type") or "OP").upper()
        if patient_type not in {"IP", "OP"}:
            patient_type = "OP"

        if not all([username, password, first_name, last_name, phone, dob_raw]):
            error = "Username, password, full name, phone, and date of birth are required."
        elif User.objects.filter(username=username).exists():
            error = "That username is already taken."
        else:
            try:
                normalized_phone = normalize_indian_phone(phone, required=True)
                dob = date.fromisoformat(dob_raw)
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=username,
                        password=password,
                        email=email,
                        first_name=first_name,
                        last_name=last_name,
                    )
                    Patient.objects.create(
                        user=user,
                        patient_type=patient_type,
                        first_name=first_name,
                        last_name=last_name,
                        date_of_birth=dob,
                        gender=gender,
                        blood_type=blood_type,
                        phone=normalized_phone,
                        email=email,
                        address=address,
                        status="inpatient" if patient_type == "IP" else "outpatient",
                    )
                login(request, user)
                messages.success(request, f"Welcome {first_name}! Your patient portal account is ready.")
                return redirect("patient-portal")
            except Exception as exc:  # noqa: BLE001
                error = str(exc)

    return render(
        request,
        "registration/register.html",
        {
            "error": error,
            "blood_types": Patient.BloodType.choices,
            "genders": Patient.Gender.choices,
        },
    )


@require_role("admin")
def home(request):
    upcoming = Appointment.objects.exclude(status="cancelled").order_by("scheduled_at")[:6]
    recent_invoices = Invoice.objects.all()[:6]
    today = timezone.localdate()
    context = {
        "stats": {
            "patients": Patient.objects.count(),
            "doctors": Doctor.objects.count(),
            "staff_active": StaffMember.objects.filter(employment_status="active").count(),
            "active_appointments": Appointment.objects.filter(
                status__in=["scheduled", "checked_in", "in_progress"]
            ).count(),
            "invoices_open": Invoice.objects.exclude(status__in=["paid", "void"]).count(),
            "revenue": Invoice.objects.filter(status="paid").aggregate(total=Sum("amount_paid"))[
                "total"
            ]
            or Decimal("0"),
            "medicines_low": Medicine.objects.filter(stock_quantity__lte=10).count(),
            "lab_pending": LabTestOrder.objects.exclude(status="completed").count(),
            "leaves_pending": LeaveRequest.objects.filter(status="pending").count(),
            "present_today": AttendanceRecord.objects.filter(date=today, status="present").count(),
            "notifications_pending": Notification.objects.filter(status="pending").count(),
            "dispenses_total": MedicineDispense.objects.count(),
        },
        "upcoming": upcoming,
        "recent_invoices": recent_invoices,
        "page": "home",
    }
    return render(request, "dashboard/home.html", context)


@require_role("admin", "receptionist", "doctor")
def patients_list(request):
    q = request.GET.get("q", "").strip()
    qs = Patient.objects.all()
    if q:
        qs = qs.filter(
            Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(mrn__icontains=q)
            | Q(ip_op_id__icontains=q)
            | Q(phone__icontains=q)
        )
    return render(
        request,
        "dashboard/patients.html",
        {"patients": qs[:100], "q": q, "page": "patients"},
    )


@require_role("admin", "receptionist", "doctor", "pharmacist")
def patient_detail(request, mrn: str):
    patient = get_object_or_404(Patient, mrn=mrn)
    appointments = Appointment.objects.filter(patient_mrn=mrn)[:20]
    invoices = Invoice.objects.filter(patient_mrn=mrn)[:20]
    lab_orders = LabTestOrder.objects.filter(patient_mrn=mrn)[:20]
    dispenses = MedicineDispense.objects.select_related("medicine").filter(patient_mrn=mrn)[:20]
    return render(
        request,
        "dashboard/patient_detail.html",
        {
            "patient": patient,
            "appointments": appointments,
            "invoices": invoices,
            "lab_orders": lab_orders,
            "dispenses": dispenses,
            "page": "patients",
        },
    )


@require_operator
def doctors_list(request):
    q = request.GET.get("q", "").strip()
    qs = Doctor.objects.all()
    if q:
        qs = qs.filter(
            Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(specialty__icontains=q)
            | Q(department__icontains=q)
        )
    return render(
        request,
        "dashboard/doctors.html",
        {"doctors": qs[:100], "q": q, "page": "doctors"},
    )


@require_role("admin", "receptionist", "doctor")
def appointments_list(request):
    status = request.GET.get("status", "")
    qs = Appointment.objects.all()
    if get_user_role(request.user) == "doctor":
        doctor = Doctor.objects.filter(user=request.user).first()
        qs = qs.filter(doctor_employee_id=doctor.employee_id) if doctor else qs.none()
    if status:
        qs = qs.filter(status=status)
    return render(
        request,
        "dashboard/appointments.html",
        {
            "appointments": qs[:100],
            "status": status,
            "statuses": Appointment.Status.choices,
            "page": "appointments",
        },
    )


@require_role("admin", "receptionist")
@require_http_methods(["GET", "POST"])
def appointment_create(request):
    doctors = Doctor.objects.exclude(status="on_leave")
    patients = Patient.objects.exclude(status="discharged")
    error = ""
    if request.method == "POST":
        try:
            patient = Patient.objects.get(mrn=request.POST["patient_mrn"])
            doctor = Doctor.objects.get(employee_id=request.POST["doctor_employee_id"])
            raw_dt = request.POST["scheduled_at"]
            scheduled_dt = datetime.fromisoformat(raw_dt)
            if timezone.is_naive(scheduled_dt):
                scheduled_dt = timezone.make_aware(scheduled_dt, timezone.get_current_timezone())

            mode = request.POST.get("consultation_mode") or "offline"
            pay_method = request.POST.get("payment_method") or "unpaid"
            pay_status = "paid" if pay_method in {"cash", "upi", "card"} else "pending"
            appt = Appointment.objects.create(
                patient_mrn=patient.mrn,
                patient_name=patient.full_name,
                doctor_employee_id=doctor.employee_id,
                doctor_name=doctor.full_name,
                department=doctor.department,
                scheduled_at=scheduled_dt,
                duration_minutes=int(request.POST.get("duration_minutes") or doctor.slot_duration_minutes),
                consultation_mode=mode,
                booked_by_role=get_user_role(request.user) or "receptionist",
                consultation_fee=doctor.consultation_fee,
                payment_method=pay_method,
                payment_status=pay_status,
                priority=request.POST.get("priority") or "routine",
                reason=request.POST.get("reason", ""),
                location=request.POST.get("location") or ("Telehealth Video" if mode == "online" else "Clinic A"),
                notes=request.POST.get("notes", ""),
            )
            inv = Invoice.objects.create(
                patient_mrn=patient.mrn,
                patient_name=patient.full_name,
                appointment_code=appt.confirmation_code,
                reference_summary=appt.confirmation_code,
                invoice_type=Invoice.InvoiceType.APPOINTMENT,
                payment_method=pay_method,
                amount=doctor.consultation_fee,
                amount_paid=doctor.consultation_fee if pay_status == "paid" else Decimal("0"),
                status=Invoice.Status.PAID if pay_status == "paid" else Invoice.Status.ISSUED,
                paid_at=timezone.now() if pay_status == "paid" else None,
                line_items=[
                    {
                        "item": f"{doctor.full_name} consultation ({mode})",
                        "ref": appt.confirmation_code,
                        "amount": str(doctor.consultation_fee),
                    }
                ],
            )
            notification = Notification.objects.create(
                recipient=patient.email or patient.phone or patient.full_name,
                channel="email" if patient.email else "in_app",
                subject=f"Appointment confirmed ({appt.confirmation_code})",
                body=f"Your {mode} appointment with {doctor.full_name} is scheduled.",
                status=Notification.Status.PENDING,
                related_entity=appt.confirmation_code,
            )
            enqueue_notification(notification.id)
            messages.success(
                request,
                f"Appointment {appt.confirmation_code} scheduled and invoice {inv.invoice_number} created.",
            )
            return redirect("appointments")
        except Exception as exc:  # noqa: BLE001
            error = str(exc)
    default_time = (timezone.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
    return render(
        request,
        "dashboard/appointment_form.html",
        {
            "doctors": doctors,
            "patients": patients,
            "default_time": default_time,
            "error": error,
            "page": "appointments",
        },
    )


@require_role("admin", "receptionist")
def billing_list(request):
    inv_type = request.GET.get("type", "").strip()
    invoices = Invoice.objects.all()
    if inv_type:
        invoices = invoices.filter(invoice_type=inv_type)
    return render(
        request,
        "dashboard/billing.html",
        {
            "invoices": invoices[:100],
            "inv_type": inv_type,
            "invoice_types": Invoice.InvoiceType.choices,
            "page": "billing",
        },
    )


@require_operator
def invoice_detail(request, invoice_number: str):
    """Printable invoice view; patients may only view their own invoices."""
    invoice = get_object_or_404(Invoice, invoice_number=invoice_number)
    role = get_user_role(request.user)
    if role == "patient":
        patient = Patient.objects.filter(user=request.user).first()
        if not patient or invoice.patient_mrn != patient.mrn:
            return render(
                request,
                "dashboard/forbidden.html",
                {"required_roles": ("invoice owner",), "current_role": role},
                status=403,
            )
    return render(
        request,
        "dashboard/invoice_detail.html",
        {"invoice": invoice, "page": "billing"},
    )


@require_role("admin", "receptionist", "doctor", "pharmacist")
def notifications_list(request):
    items = Notification.objects.all()[:100]
    return render(
        request,
        "dashboard/notifications.html",
        {"notifications": items, "page": "notifications"},
    )


@require_role("nurse", "worker", "lab_assistant", "doctor", "receptionist", "pharmacist", "hr")
def staff_portal(request):
    """General staff landing page showing personal profile, attendance, and leaves."""
    staff = StaffMember.objects.filter(user=request.user).first()
    leaves = staff.leaves.all()[:15] if staff else []
    attendance = staff.attendance.all()[:15] if staff else []
    salaries = staff.salaries.all()[:12] if staff else []
    activities = staff.activities.all()[:10] if staff else []
    return render(
        request,
        "dashboard/staff_portal.html",
        {
            "staff": staff,
            "leaves": leaves,
            "attendance": attendance,
            "salaries": salaries,
            "activities": activities,
            "page": "staff-portal",
        },
    )
