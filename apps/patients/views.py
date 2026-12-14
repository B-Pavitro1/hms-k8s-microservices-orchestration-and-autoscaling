from rest_framework import viewsets

from apps.patients.models import Patient
from apps.patients.serializers import PatientSerializer


class PatientViewSet(viewsets.ModelViewSet):
    queryset = Patient.objects.all()
    serializer_class = PatientSerializer
    search_fields = ["mrn", "first_name", "last_name", "email", "phone"]
    filterset_fields = ["status", "blood_type", "gender"]
    ordering_fields = ["last_name", "created_at", "mrn"]
