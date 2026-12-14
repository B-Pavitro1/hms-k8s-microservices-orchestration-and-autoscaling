"""Prometheus metrics used by all HMS services.

Labels are limited to aggregate operational dimensions — never patient
identifiers, names, or medical record numbers.
"""
from prometheus_client import Counter, Gauge, Histogram, generate_latest, CONTENT_TYPE_LATEST

REQUEST_COUNT = Counter(
    "hms_http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)
REQUEST_LATENCY = Histogram(
    "hms_http_request_duration_seconds",
    "HTTP request latency",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
)
ACTIVE_APPOINTMENTS = Gauge(
    "hms_active_appointments",
    "Count of appointments currently scheduled or in-progress (aggregate only)",
)
POD_REPLICAS_DESIRED = Gauge(
    "hms_pod_replicas_desired",
    "Desired replicas reported by orchestration dashboard",
    ["service", "environment"],
)

__all__ = [
    "REQUEST_COUNT",
    "REQUEST_LATENCY",
    "ACTIVE_APPOINTMENTS",
    "POD_REPLICAS_DESIRED",
    "generate_latest",
    "CONTENT_TYPE_LATEST",
]
