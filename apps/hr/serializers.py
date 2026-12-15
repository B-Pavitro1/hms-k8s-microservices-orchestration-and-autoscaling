from rest_framework import serializers

from apps.common.validators import normalize_indian_phone
from apps.hr.models import (
    AttendanceRecord,
    HRActivity,
    LeaveRequest,
    SalaryRecord,
    StaffMember,
)


class StaffMemberSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    def validate_phone(self, value):
        try:
            return normalize_indian_phone(value)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc))

    class Meta:
        model = StaffMember
        fields = "__all__"


class SalaryRecordSerializer(serializers.ModelSerializer):
    staff_name = serializers.CharField(source="staff.full_name", read_only=True)

    class Meta:
        model = SalaryRecord
        fields = "__all__"


class LeaveRequestSerializer(serializers.ModelSerializer):
    staff_name = serializers.CharField(source="staff.full_name", read_only=True)

    class Meta:
        model = LeaveRequest
        fields = "__all__"


class AttendanceRecordSerializer(serializers.ModelSerializer):
    staff_name = serializers.CharField(source="staff.full_name", read_only=True)

    class Meta:
        model = AttendanceRecord
        fields = "__all__"


class HRActivitySerializer(serializers.ModelSerializer):
    class Meta:
        model = HRActivity
        fields = "__all__"
