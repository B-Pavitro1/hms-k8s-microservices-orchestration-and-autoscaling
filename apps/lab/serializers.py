from rest_framework import serializers

from apps.lab.models import LabTestOrder


class LabTestOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = LabTestOrder
        fields = "__all__"
