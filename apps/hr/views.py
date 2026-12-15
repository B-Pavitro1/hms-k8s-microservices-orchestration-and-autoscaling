from rest_framework import viewsets

from apps.hr.models import (
    AttendanceRecord,
    HRActivity,
    LeaveRequest,
    SalaryRecord,
    StaffMember,
)
from apps.hr.serializers import (
    AttendanceRecordSerializer,
    HRActivitySerializer,
    LeaveRequestSerializer,
    SalaryRecordSerializer,
    StaffMemberSerializer,
)


class StaffMemberViewSet(viewsets.ModelViewSet):
    queryset = StaffMember.objects.all()
    serializer_class = StaffMemberSerializer
    search_fields = ["employee_id", "first_name", "last_name", "department", "role"]
    filterset_fields = ["role", "employment_status", "department"]


class SalaryRecordViewSet(viewsets.ModelViewSet):
    queryset = SalaryRecord.objects.select_related("staff").all()
    serializer_class = SalaryRecordSerializer
    filterset_fields = ["payment_status", "pay_month", "staff"]


class LeaveRequestViewSet(viewsets.ModelViewSet):
    queryset = LeaveRequest.objects.select_related("staff").all()
    serializer_class = LeaveRequestSerializer
    filterset_fields = ["status", "leave_type", "staff"]


class AttendanceRecordViewSet(viewsets.ModelViewSet):
    queryset = AttendanceRecord.objects.select_related("staff").all()
    serializer_class = AttendanceRecordSerializer
    filterset_fields = ["status", "date", "staff"]


class HRActivityViewSet(viewsets.ModelViewSet):
    queryset = HRActivity.objects.select_related("staff").all()
    serializer_class = HRActivitySerializer
    filterset_fields = ["activity_type", "staff"]
