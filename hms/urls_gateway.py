from django.urls import include, path

from apps.common.health import healthz, metrics, readyz

urlpatterns = [
    path("healthz", healthz),
    path("readyz", readyz),
    path("metrics", metrics),
    path("api/auth/", include("apps.common.urls")),
    path("api/gateway/", include("apps.gateway.urls")),
    path("api/", include("apps.patients.urls")),
    path("api/", include("apps.doctors.urls")),
    path("api/", include("apps.appointments.urls")),
    path("api/", include("apps.billing.urls")),
    path("api/", include("apps.notifications.urls")),
    path("api/", include("apps.pharmacy.urls")),
    path("api/", include("apps.lab.urls")),
    path("api/", include("apps.hr.urls")),
]
