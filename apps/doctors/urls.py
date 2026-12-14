from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.doctors.views import DoctorViewSet

router = DefaultRouter()
router.register(r"doctors", DoctorViewSet, basename="doctor")

urlpatterns = [path("", include(router.urls))]
