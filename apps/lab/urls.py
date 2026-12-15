from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.lab.views import LabTestOrderViewSet

router = DefaultRouter()
router.register(r"lab-orders", LabTestOrderViewSet, basename="lab-order")

urlpatterns = [path("", include(router.urls))]
