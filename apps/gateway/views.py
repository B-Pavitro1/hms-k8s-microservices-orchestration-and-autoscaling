"""API gateway aggregation, downstream health checks, and HTTP reverse proxy."""
from __future__ import annotations

import os

import requests
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET
from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.appointments.models import Appointment
from apps.billing.models import Invoice
from apps.common.identity import require_operator, resolve_request_user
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
        content_type = request.headers.get("Content-Type")
        if content_type:
            headers["Content-Type"] = content_type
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


@csrf_exempt
def proxy_to_service(request, service: str):
    """Reverse-proxy /api/* calls to the owning downstream microservice."""
    if resolve_request_user(request) is None:
        return JsonResponse(
            {"detail": "Authentication credentials were not provided."}, status=401
        )

    base = settings.SERVICE_URLS.get(service)
    if not base:
        return JsonResponse({"detail": f"Unknown service {service}"}, status=502)

    target_url = f"{base.rstrip('/')}{request.path}"
    query = request.META.get("QUERY_STRING", "")
    if query:
        target_url = f"{target_url}?{query}"

    try:
        upstream = requests.request(
            method=request.method,
            url=target_url,
            headers=_downstream_headers(request),
            data=request.body if request.method not in {"GET", "HEAD"} else None,
            timeout=5,
        )
        content_type = upstream.headers.get("Content-Type", "application/json")
        return HttpResponse(
            upstream.content,
            status=upstream.status_code,
            content_type=content_type,
        )
    except requests.RequestException as exc:
        return JsonResponse({"detail": str(exc), "service": service}, status=503)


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
        ("pharmacy", "/api/medicines/", "medicines"),
        ("lab", "/api/lab-orders/", "lab_orders"),
        ("hr", "/api/hr/staff/", "staff"),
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
    for service in (
        "patient",
        "doctor",
        "appointment",
        "billing",
        "notification",
        "pharmacy",
        "lab",
        "hr",
    ):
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
            "gateway": "medeepovi-api-gateway",
            "mode": "local" if settings.LOCAL_DATA_MODE else "proxy",
            "routes": [
                "/api/auth/token/",
                "/api/gateway/overview/",
                "/api/gateway/health/",
                "/api/patients/",
                "/api/doctors/",
                "/api/appointments/",
                "/api/invoices/",
                "/api/notifications/",
                "/api/medicines/",
                "/api/prescriptions/",
                "/api/dispenses/",
                "/api/lab-orders/",
                "/api/hr/staff/",
                "/api/hr/salaries/",
                "/api/hr/leaves/",
                "/api/hr/attendance/",
                "/api/hr/activities/",
                "/healthz",
                "/readyz",
                "/metrics",
            ],
            "environment": settings.APP_ENV,
            "operator": request.user.get_username(),
        }
    )
