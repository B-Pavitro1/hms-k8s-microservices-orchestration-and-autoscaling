from rest_framework import serializers

from apps.common.validators import normalize_indian_phone
from apps.patients.models import Patient


class PatientSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    def validate_phone(self, value):
        try:
            return normalize_indian_phone(value)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc))

    class Meta:
        model = Patient
        fields = "__all__"
