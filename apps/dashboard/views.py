from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST

from apps.appointments.models import Appointment
from apps.billing.models import Invoice
from apps.common.identity import require_operator
from apps.dashboard.orchestration import get_environment_profile
from apps.doctors.models import Doctor
from apps.notifications.models import Notification
from apps.notifications.tasks import dispatch_notification
from apps.patients.models import Patient


@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    next_url = request.GET.get("next") or request.POST.get("next") or "/"
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = "/"

    error = ""
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_active:
            login(request, user)
            return redirect(next_url)
        error = "Invalid username or password."

    return render(
        request,
        "registration/login.html",
        {
            "error": error,
            "next": next_url,
            "show_demo_hint": settings.DEBUG and settings.APP_ENV in {"local", "dev"},
        },
    )


@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")


@require_operator
def home(request):
    env = request.GET.get("env")
    profile = get_environment_profile(env)
    upcoming = Appointment.objects.exclude(status="cancelled").order_by("scheduled_at")[:6]
    recent_patients = Patient.objects.all()[:5]
    open_invoices = Invoice.objects.exclude(status__in=["paid", "void"])[:5]
    context = {
        "profile": profile,
        "stats": {
            "patients": Patient.objects.count(),
            "doctors": Doctor.objects.count(),
            "appointments": Appointment.objects.count(),
            "active_appointments": Appointment.objects.filter(
                status__in=["scheduled", "checked_in", "in_progress"]
            ).count(),
            "invoices_open": Invoice.objects.exclude(status__in=["paid", "void"]).count(),
            "revenue": Invoice.objects.filter(status="paid").aggregate(total=Sum("amount_paid"))[
                "total"
            ]
            or Decimal("0"),
            "notifications_pending": Notification.objects.filter(status="pending").count(),
        },
        "upcoming": upcoming,
        "recent_patients": recent_patients,
        "open_invoices": open_invoices,
        "page": "home",
    }
    return render(request, "dashboard/home.html", context)


@require_operator
def orchestration(request):
    env = request.GET.get("env")
    profile = get_environment_profile(env)
    return render(
        request,
        "dashboard/orchestration.html",
        {"profile": profile, "page": "orchestration"},
    )


@require_operator
def patients_list(request):
    q = request.GET.get("q", "").strip()
    qs = Patient.objects.all()
    if q:
        qs = qs.filter(
            Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(mrn__icontains=q)
        )
    return render(
        request,
        "dashboard/patients.html",
        {"patients": qs[:100], "q": q, "page": "patients", "profile": get_environment_profile()},
    )


@require_operator
def patient_detail(request, mrn: str):
    patient = get_object_or_404(Patient, mrn=mrn)
    appointments = Appointment.objects.filter(patient_mrn=mrn)[:20]
    invoices = Invoice.objects.filter(patient_mrn=mrn)[:20]
    return render(
        request,
        "dashboard/patient_detail.html",
        {
            "patient": patient,
            "appointments": appointments,
            "invoices": invoices,
            "page": "patients",
            "profile": get_environment_profile(),
        },
    )


@require_operator
def doctors_list(request):
    q = request.GET.get("q", "").strip()
    qs = Doctor.objects.all()
    if q:
        qs = qs.filter(
            Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(specialty__icontains=q)
        )
    return render(
        request,
        "dashboard/doctors.html",
        {"doctors": qs[:100], "q": q, "page": "doctors", "profile": get_environment_profile()},
    )


@require_operator
def appointments_list(request):
    status = request.GET.get("status", "")
    qs = Appointment.objects.all()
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
            "profile": get_environment_profile(),
        },
    )


@require_operator
@require_http_methods(["GET", "POST"])
def appointment_create(request):
    doctors = Doctor.objects.filter(status="available")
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

            code = f"APT-{timezone.now().strftime('%y%m%d%H%M%S%f')[:16]}"
            Appointment.objects.create(
                confirmation_code=code,
                patient_mrn=patient.mrn,
                patient_name=patient.full_name,
                doctor_employee_id=doctor.employee_id,
                doctor_name=doctor.full_name,
                department=doctor.department,
                scheduled_at=scheduled_dt,
                duration_minutes=int(request.POST.get("duration_minutes") or 30),
                priority=request.POST.get("priority") or "routine",
                reason=request.POST.get("reason", ""),
                location=request.POST.get("location", "Clinic A"),
                notes=request.POST.get("notes", ""),
            )
            notification = Notification.objects.create(
                recipient=patient.email or patient.phone or patient.full_name,
                channel="email" if patient.email else "in_app",
                subject=f"Appointment confirmed ({code})",
                body=f"Your appointment with {doctor.full_name} is scheduled.",
                status=Notification.Status.PENDING,
                related_entity=code,
            )
            dispatch_notification.delay(notification.id)
            messages.success(request, f"Appointment {code} scheduled and confirmation queued.")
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
            "profile": get_environment_profile(),
        },
    )


@require_operator
def billing_list(request):
    invoices = Invoice.objects.all()[:100]
    return render(
        request,
        "dashboard/billing.html",
        {"invoices": invoices, "page": "billing", "profile": get_environment_profile()},
    )


@require_operator
def notifications_list(request):
    items = Notification.objects.all()[:100]
    return render(
        request,
        "dashboard/notifications.html",
        {"notifications": items, "page": "notifications", "profile": get_environment_profile()},
    )


@require_operator
def architecture(request):
    return render(
        request,
        "dashboard/architecture.html",
        {"page": "architecture", "profile": get_environment_profile()},
    )
