from rest_framework import viewsets

from apps.lab.models import LabTestOrder
from apps.lab.serializers import LabTestOrderSerializer


class LabTestOrderViewSet(viewsets.ModelViewSet):
    queryset = LabTestOrder.objects.all()
    serializer_class = LabTestOrderSerializer
    search_fields = ["order_code", "patient_mrn", "patient_name", "test_name"]
    filterset_fields = ["status", "payment_status", "patient_mrn"]
    ordering_fields = ["ordered_at", "reported_at"]
