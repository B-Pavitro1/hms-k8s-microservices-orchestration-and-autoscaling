"""Shared health, readiness, and metrics endpoints."""
from __future__ import annotations

import os

from django.conf import settings
from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_GET

from apps.common.metrics import CONTENT_TYPE_LATEST, generate_latest


@require_GET
def healthz(_request):
    return JsonResponse(
        {
            "status": "ok",
            "service": settings.DJANGO_SERVICE,
            "environment": settings.APP_ENV,
        }
    )


@require_GET
def readyz(_request):
    try:
        connection.ensure_connection()
        db_ok = True
    except Exception as exc:  # noqa: BLE001
        return JsonResponse({"status": "not_ready", "database": str(exc)}, status=503)
    return JsonResponse(
        {
            "status": "ready",
            "database": db_ok,
            "service": settings.DJANGO_SERVICE,
            "environment": settings.APP_ENV,
            "local_data_mode": settings.LOCAL_DATA_MODE,
            "replicas_hint": os.environ.get("REPLICAS_HINT", "1"),
        }
    )


@require_GET
def metrics(_request):
    return HttpResponse(generate_latest(), content_type=CONTENT_TYPE_LATEST)