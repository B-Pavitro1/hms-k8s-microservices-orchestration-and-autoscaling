from django.conf import settings
from django.urls import include, path, re_path

from apps.common.health import healthz, metrics, readyz
from apps.gateway.views import proxy_to_service

urlpatterns = [
    path("healthz", healthz),
    path("readyz", readyz),
    path("metrics", metrics),
    path("api/auth/", include("apps.common.urls")),
    path("api/gateway/", include("apps.gateway.urls")),
]

if settings.LOCAL_DATA_MODE:
    urlpatterns += [
        path("api/", include("apps.patients.urls")),
        path("api/", include("apps.doctors.urls")),
        path("api/", include("apps.appointments.urls")),
        path("api/", include("apps.billing.urls")),
        path("api/", include("apps.notifications.urls")),
        path("api/", include("apps.pharmacy.urls")),
        path("api/", include("apps.lab.urls")),
        path("api/", include("apps.hr.urls")),
    ]
else:
    urlpatterns += [
        re_path(r"^api/patients/.*$", proxy_to_service, {"service": "patient"}),
        re_path(r"^api/doctors/.*$", proxy_to_service, {"service": "doctor"}),
        re_path(r"^api/appointments/.*$", proxy_to_service, {"service": "appointment"}),
        re_path(r"^api/invoices/.*$", proxy_to_service, {"service": "billing"}),
        re_path(r"^api/notifications/.*$", proxy_to_service, {"service": "notification"}),
        re_path(r"^api/(?:medicines|prescriptions|dispenses)/.*$", proxy_to_service, {"service": "pharmacy"}),
        re_path(r"^api/lab-orders/.*$", proxy_to_service, {"service": "lab"}),
        re_path(r"^api/hr/.*$", proxy_to_service, {"service": "hr"}),
    ]
