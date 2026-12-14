from django.urls import include, path

from apps.common.health import healthz, metrics, readyz

urlpatterns = [
    path("healthz", healthz),
    path("readyz", readyz),
    path("metrics", metrics),
    path("api/", include("apps.notifications.urls")),
]
