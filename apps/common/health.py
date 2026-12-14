"""Shared health, readiness, and metrics endpoints."""
from __future__ import annotations

import hmac
import os

from django.conf import settings
from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_GET

from apps.common.identity import resolve_request_user
from apps.common.metrics import CONTENT_TYPE_LATEST, generate_latest


@require_GET
def healthz(_request):
    """Liveness probe — no auth, no data."""
    return JsonResponse(
        {
            "status": "ok",
            "service": settings.DJANGO_SERVICE,
            "environment": settings.APP_ENV,
        }
    )


@require_GET
def readyz(_request):
    """Readiness probe — verifies database connectivity."""
    try:
        connection.ensure_connection()
        db_ok = True
    except Exception:  # noqa: BLE001
        return JsonResponse({"status": "not_ready", "database": "unavailable"}, status=503)
    return JsonResponse(
        {
            "status": "ready",
            "database": db_ok,
            "service": settings.DJANGO_SERVICE,
            "environment": settings.APP_ENV,
        }
    )


@require_GET
def metrics(request):
    """Prometheus metrics — requires scrape token or authenticated operator/service.

    Exposes only aggregate request/infra gauges (no patient identifiers).
    """
    scrape_token = os.environ.get("METRICS_SCRAPE_TOKEN", "").strip()
    provided_header = (request.headers.get("X-Metrics-Token") or "").strip()
    auth_header = (request.headers.get("Authorization") or "").strip()
    bearer_token = auth_header[7:].strip() if auth_header.lower().startswith("bearer ") else ""

    allowed = False
    if scrape_token and (
        (provided_header and hmac.compare_digest(provided_header, scrape_token))
        or (bearer_token and hmac.compare_digest(bearer_token, scrape_token))
    ):
        allowed = True
    elif resolve_request_user(request) is not None:
        allowed = True

    if not allowed:
        return JsonResponse({"detail": "Authentication credentials were not provided."}, status=401)

    response = HttpResponse(generate_latest(), content_type=CONTENT_TYPE_LATEST)
    response["Cache-Control"] = "private, no-store"
    return response
