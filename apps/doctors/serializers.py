from rest_framework import serializers

from apps.common.validators import normalize_indian_phone
from apps.doctors.models import Doctor


class DoctorSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    def validate_phone(self, value):
        try:
            return normalize_indian_phone(value)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc))

    class Meta:
        model = Doctor
        fields = "__all__"
