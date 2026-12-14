"""API gateway aggregation endpoints."""
from __future__ import annotations

import requests
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.appointments.models import Appointment
from apps.appointments.serializers import AppointmentSerializer
from apps.billing.models import Invoice
from apps.billing.serializers import InvoiceSerializer
from apps.doctors.models import Doctor
from apps.doctors.serializers import DoctorSerializer
from apps.notifications.models import Notification
from apps.notifications.serializers import NotificationSerializer
from apps.patients.models import Patient
from apps.patients.serializers import PatientSerializer


def _proxy_get(service: str, path: str):
    base = settings.SERVICE_URLS.get(service)
    if not base:
        return None, {"detail": f"Unknown service {service}"}, 502
    try:
        resp = requests.get(f"{base.rstrip('/')}{path}", timeout=3)
        return resp.json(), None, resp.status_code
    except requests.RequestException as exc:
        return None, {"detail": str(exc), "service": service}, 503


@api_view(["GET"])
def aggregate_overview(request):
    """Aggregate counts across microservices (local DB or remote)."""
    if settings.LOCAL_DATA_MODE:
        data = {
            "mode": "local",
            "patients": Patient.objects.count(),
            "doctors": Doctor.objects.count(),
            "appointments": Appointment.objects.count(),
            "invoices": Invoice.objects.count(),
            "notifications": Notification.objects.count(),
            "appointments_today": Appointment.objects.filter(
                status__in=["scheduled", "checked_in", "in_progress"]
            ).count(),
            "open_invoices": Invoice.objects.exclude(status__in=["paid", "void"]).count(),
        }
        return Response(data)

    summary = {"mode": "microservices", "services": {}}
    for service, path, key in [
        ("patient", "/api/patients/", "patients"),
        ("doctor", "/api/doctors/", "doctors"),
        ("appointment", "/api/appointments/", "appointments"),
        ("billing", "/api/invoices/", "invoices"),
        ("notification", "/api/notifications/", "notifications"),
    ]:
        payload, err, code = _proxy_get(service, path)
        if err:
            summary["services"][service] = {"ok": False, "error": err, "status": code}
        else:
            count = payload.get("count") if isinstance(payload, dict) else len(payload or [])
            summary["services"][service] = {"ok": True, "count": count, "status": code}
            summary[key] = count
    return Response(summary)


@require_GET
def gateway_routes(_request):
    return JsonResponse(
        {
            "gateway": "hms-api-gateway",
            "routes": [
                "/api/gateway/overview/",
                "/api/patients/",
                "/api/doctors/",
                "/api/appointments/",
                "/api/invoices/",
                "/api/notifications/",
                "/healthz",
                "/readyz",
                "/metrics",
            ],
            "environment": settings.APP_ENV,
        }
    )
