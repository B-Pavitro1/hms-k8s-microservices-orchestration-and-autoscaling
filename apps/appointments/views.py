from rest_framework import viewsets

from apps.appointments.models import Appointment
from apps.appointments.serializers import AppointmentSerializer
from apps.common.metrics import ACTIVE_APPOINTMENTS
from apps.common.permissions import CursorIdentityAuthentication, IsCursorAuthenticated


class AppointmentViewSet(viewsets.ModelViewSet):
    queryset = Appointment.objects.all()
    serializer_class = AppointmentSerializer
    authentication_classes = [CursorIdentityAuthentication]
    permission_classes = [IsCursorAuthenticated]
    search_fields = ["confirmation_code", "patient_mrn", "patient_name", "doctor_name"]
    filterset_fields = ["status", "priority", "doctor_employee_id", "patient_mrn"]
    ordering_fields = ["scheduled_at", "created_at"]

    def list(self, request, *args, **kwargs):
        active = Appointment.objects.filter(
            status__in=[
                Appointment.Status.SCHEDULED,
                Appointment.Status.CHECKED_IN,
                Appointment.Status.IN_PROGRESS,
            ]
        ).count()
        ACTIVE_APPOINTMENTS.set(active)
        return super().list(request, *args, **kwargs)
