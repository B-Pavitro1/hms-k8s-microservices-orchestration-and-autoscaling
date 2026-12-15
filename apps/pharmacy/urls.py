from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.pharmacy.views import MedicineDispenseViewSet, MedicineViewSet, PrescriptionViewSet

router = DefaultRouter()
router.register(r"medicines", MedicineViewSet, basename="medicine")
router.register(r"prescriptions", PrescriptionViewSet, basename="prescription")
router.register(r"dispenses", MedicineDispenseViewSet, basename="dispense")

urlpatterns = [path("", include(router.urls))]
