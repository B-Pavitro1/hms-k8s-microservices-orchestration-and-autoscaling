"""Shared health, readiness, and metrics endpoints."""
from __future__ import annotations

import hmac
import os

from django.conf import settings
from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_GET
from apps.common.identity import resolve_identity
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
    """Readiness probe — no auth; reports process readiness only."""
    try:
        connection.ensure_connection()
        db_ok = True
    except Exception as exc:  # noqa: BLE001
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
    """Prometheus metrics — requires viewer identity or scrape token.

    Exposes only aggregate request/infra gauges (no patient identifiers).
    """
    scrape_token = os.environ.get("METRICS_SCRAPE_TOKEN", "").strip()
    provided = request.headers.get("X-Metrics-Token", "").strip()
    allowed = False
    if scrape_token and provided and hmac.compare_digest(provided, scrape_token):
        allowed = True
    else:
        identity = resolve_identity(request)
        allowed = bool(identity.get("verified"))

    if not allowed:
        return JsonResponse({"detail": "Authentication required."}, status=401)

    response = HttpResponse(generate_latest(), content_type=CONTENT_TYPE_LATEST)
    response["Cache-Control"] = "private, no-store"
    return response
