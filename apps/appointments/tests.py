from django.test import TestCase
from django.utils import timezone

from apps.appointments.models import Appointment


class AppointmentTests(TestCase):
    def test_create(self):
        a = Appointment.objects.create(
            confirmation_code="APT-T1",
            patient_mrn="MRN-1",
            patient_name="Test Patient",
            doctor_employee_id="DOC-1",
            doctor_name="Dr. Test",
            scheduled_at=timezone.now(),
        )
        self.assertEqual(a.status, Appointment.Status.SCHEDULED)
