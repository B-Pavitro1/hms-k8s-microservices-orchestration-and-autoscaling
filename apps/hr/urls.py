from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.hr.views import (
    AttendanceRecordViewSet,
    HRActivityViewSet,
    LeaveRequestViewSet,
    SalaryRecordViewSet,
    StaffMemberViewSet,
)

router = DefaultRouter()
router.register(r"hr/staff", StaffMemberViewSet, basename="hr-staff")
router.register(r"hr/salaries", SalaryRecordViewSet, basename="hr-salary")
router.register(r"hr/leaves", LeaveRequestViewSet, basename="hr-leave")
router.register(r"hr/attendance", AttendanceRecordViewSet, basename="hr-attendance")
router.register(r"hr/activities", HRActivityViewSet, basename="hr-activity")

urlpatterns = [path("", include(router.urls))]
