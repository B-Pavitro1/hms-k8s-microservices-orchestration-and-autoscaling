"""Cross-cutting request middleware for CSRF hardening and metrics."""
from __future__ import annotations

import re

from django.http import HttpResponseForbidden, JsonResponse

from apps.common.metrics import REQUEST_COUNT, REQUEST_LATENCY

# Collapse record identifiers so Prometheus labels never carry MRNs or codes.
_SENSITIVE_PATH = re.compile(
    r"(MRN|DOC|APT|INV)-[A-Za-z0-9]+|/patients/[^/]+|/doctors/[^/]+|"
    r"/appointments/[^/]+|/invoices/[^/]+|/notifications/[^/]+",
    re.IGNORECASE,
)


def _safe_path(path: str) -> str:
    cleaned = path.split("?")[0]
    cleaned = _SENSITIVE_PATH.sub("/:id", cleaned)
    # Also scrub pure numeric IDs.
    cleaned = re.sub(r"/\d+(?=/|$)", "/:id", cleaned)
    return cleaned[:120]


class SecFetchSiteMiddleware:
    """Refuse cross-site state-changing requests that send Sec-Fetch-Site.

    Allows same-origin / none. When the header is missing, falls through to
    Django's CSRF checks (browsers that omit it are rare).
    """

    SAFE = {"GET", "HEAD", "OPTIONS", "TRACE"}

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method not in self.SAFE:
            site = request.headers.get("Sec-Fetch-Site")
            if site is not None and site not in {"same-origin", "none"}:
                if request.path.startswith("/api/"):
                    return JsonResponse({"detail": "Cross-site writes are blocked."}, status=403)
                return HttpResponseForbidden("Cross-site writes are blocked.")
        return self.get_response(request)


class RequestMetricsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        import time

        start = time.perf_counter()
        response = self.get_response(request)
        elapsed = time.perf_counter() - start
        path = _safe_path(request.path)
        REQUEST_COUNT.labels(method=request.method, path=path, status=response.status_code).inc()
        REQUEST_LATENCY.labels(method=request.method, path=path).observe(elapsed)
        return response
