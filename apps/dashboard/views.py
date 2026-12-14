from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.appointments.models import Appointment
from apps.billing.models import Invoice
from apps.common.identity import require_viewer
from apps.dashboard.orchestration import get_environment_profile
from apps.doctors.models import Doctor
from apps.notifications.models import Notification
from apps.patients.models import Patient


@require_viewer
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


@require_viewer
def orchestration(request):
    env = request.GET.get("env")
    profile = get_environment_profile(env)
    return render(
        request,
        "dashboard/orchestration.html",
        {"profile": profile, "page": "orchestration"},
    )


@require_viewer
def patients_list(request):
    q = request.GET.get("q", "").strip()
    qs = Patient.objects.all()
    if q:
        qs = qs.filter(first_name__icontains=q) | qs.filter(last_name__icontains=q) | qs.filter(
            mrn__icontains=q
        )
    return render(
        request,
        "dashboard/patients.html",
        {"patients": qs[:100], "q": q, "page": "patients", "profile": get_environment_profile()},
    )


@require_viewer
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


@require_viewer
def doctors_list(request):
    q = request.GET.get("q", "").strip()
    qs = Doctor.objects.all()
    if q:
        qs = qs.filter(first_name__icontains=q) | qs.filter(last_name__icontains=q) | qs.filter(
            specialty__icontains=q
        )
    return render(
        request,
        "dashboard/doctors.html",
        {"doctors": qs[:100], "q": q, "page": "doctors", "profile": get_environment_profile()},
    )


@require_viewer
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


@require_viewer
@require_http_methods(["GET", "POST"])
def appointment_create(request):
    doctors = Doctor.objects.filter(status="available")
    patients = Patient.objects.exclude(status="discharged")
    error = ""
    if request.method == "POST":
        try:
            patient = Patient.objects.get(mrn=request.POST["patient_mrn"])
            doctor = Doctor.objects.get(employee_id=request.POST["doctor_employee_id"])
            code = f"APT-{timezone.now().strftime('%y%m%d%H%M%S')}"
            Appointment.objects.create(
                confirmation_code=code,
                patient_mrn=patient.mrn,
                patient_name=patient.full_name,
                doctor_employee_id=doctor.employee_id,
                doctor_name=doctor.full_name,
                department=doctor.department,
                scheduled_at=request.POST["scheduled_at"],
                duration_minutes=int(request.POST.get("duration_minutes") or 30),
                priority=request.POST.get("priority") or "routine",
                reason=request.POST.get("reason", ""),
                location=request.POST.get("location", "Clinic A"),
                notes=request.POST.get("notes", ""),
            )
            Notification.objects.create(
                recipient=patient.email or patient.phone or patient.full_name,
                channel="email" if patient.email else "in_app",
                subject=f"Appointment confirmed ({code})",
                body=f"Your appointment with {doctor.full_name} is scheduled.",
                status="sent",
                related_entity=code,
                sent_at=timezone.now(),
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
            "profile": get_environment_profile(),
        },
    )


@require_viewer
def billing_list(request):
    invoices = Invoice.objects.all()[:100]
    return render(
        request,
        "dashboard/billing.html",
        {"invoices": invoices, "page": "billing", "profile": get_environment_profile()},
    )


@require_viewer
def notifications_list(request):
    items = Notification.objects.all()[:100]
    return render(
        request,
        "dashboard/notifications.html",
        {"notifications": items, "page": "notifications", "profile": get_environment_profile()},
    )


@require_viewer
def architecture(request):
    return render(
        request,
        "dashboard/architecture.html",
        {"page": "architecture", "profile": get_environment_profile()},
    )
