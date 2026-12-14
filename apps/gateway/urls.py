from django.urls import path

from apps.gateway.views import aggregate_overview, gateway_routes

urlpatterns = [
    path("overview/", aggregate_overview, name="gateway-overview"),
    path("routes/", gateway_routes, name="gateway-routes"),
]