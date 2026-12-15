"""API gateway aggregation and downstream service health endpoints."""
from __future__ import annotations

import os

import requests
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.appointments.models import Appointment
from apps.billing.models import Invoice
from apps.common.identity import require_operator
from apps.doctors.models import Doctor
from apps.hr.models import StaffMember
from apps.lab.models import LabTestOrder
from apps.notifications.models import Notification
from apps.patients.models import Patient
from apps.pharmacy.models import Medicine


def _downstream_headers(request=None) -> dict[str, str]:
    headers: dict[str, str] = {"X-Service-Name": settings.DJANGO_SERVICE}
    internal_token = os.environ.get("INTERNAL_SERVICE_TOKEN", "").strip()
    if internal_token:
        headers["X-Internal-Service-Token"] = internal_token
    if request is not None:
        auth = request.headers.get("Authorization")
        if auth:
            headers["Authorization"] = auth
    return headers


def _proxy_get(service: str, path: str, request=None):
    base = settings.SERVICE_URLS.get(service)
    if not base:
        return None, {"detail": f"Unknown service {service}"}, 502
    try:
        resp = requests.get(
            f"{base.rstrip('/')}{path}",
            headers=_downstream_headers(request),
            timeout=3,
        )
        try:
            payload = resp.json()
        except ValueError:
            payload = {"detail": resp.text[:200]}
        if resp.status_code >= 400:
            return None, payload, resp.status_code
        return payload, None, resp.status_code
    except requests.RequestException as exc:
        return None, {"detail": str(exc), "service": service}, 503


@api_view(["GET"])
def aggregate_overview(request):
    """Aggregate counts across microservices (local DB or downstream HTTP)."""
    if settings.LOCAL_DATA_MODE:
        data = {
            "mode": "local",
            "patients": Patient.objects.count(),
            "doctors": Doctor.objects.count(),
            "appointments": Appointment.objects.count(),
            "invoices": Invoice.objects.count(),
            "notifications": Notification.objects.count(),
            "medicines": Medicine.objects.count(),
            "lab_orders": LabTestOrder.objects.count(),
            "staff": StaffMember.objects.count(),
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
        payload, err, code = _proxy_get(service, path, request=request)
        if err:
            summary["services"][service] = {"ok": False, "error": err, "status": code}
        else:
            count = payload.get("count") if isinstance(payload, dict) else len(payload or [])
            summary["services"][service] = {"ok": True, "count": count, "status": code}
            summary[key] = count
    return Response(summary)


@api_view(["GET"])
def downstream_health(request):
    """Aggregate /readyz across all domain microservices."""
    results = {}
    all_healthy = True
    for service in ("patient", "doctor", "appointment", "billing", "notification"):
        payload, err, code = _proxy_get(service, "/readyz", request=request)
        ok = err is None and code == 200
        if not ok:
            all_healthy = False
        results[service] = {"ok": ok, "status": code, "detail": payload or err}
    return Response({"ok": all_healthy, "services": results}, status=200 if all_healthy else 503)


@require_operator
@require_GET
def gateway_routes(request):
    return JsonResponse(
        {
            "gateway": "hms-api-gateway",
            "routes": [
                "/api/auth/token/",
                "/api/gateway/overview/",
                "/api/gateway/health/",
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
            "operator": request.user.get_username(),
        }
    )
