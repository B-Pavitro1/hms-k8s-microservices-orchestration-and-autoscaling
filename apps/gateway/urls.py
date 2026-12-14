from django.urls import path

from apps.gateway.views import aggregate_overview, downstream_health, gateway_routes

urlpatterns = [
    path("overview/", aggregate_overview, name="gateway-overview"),
    path("health/", downstream_health, name="gateway-health"),
    path("routes/", gateway_routes, name="gateway-routes"),
]
