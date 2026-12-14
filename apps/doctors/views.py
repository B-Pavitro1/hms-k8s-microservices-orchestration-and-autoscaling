from rest_framework import viewsets

from apps.common.permissions import CursorIdentityAuthentication, IsCursorAuthenticated
from apps.doctors.models import Doctor
from apps.doctors.serializers import DoctorSerializer


class DoctorViewSet(viewsets.ModelViewSet):
    queryset = Doctor.objects.all()
    serializer_class = DoctorSerializer
    authentication_classes = [CursorIdentityAuthentication]
    permission_classes = [IsCursorAuthenticated]
    search_fields = ["employee_id", "first_name", "last_name", "specialty", "department"]
    filterset_fields = ["status", "specialty", "department"]
    ordering_fields = ["last_name", "specialty", "years_experience"]
