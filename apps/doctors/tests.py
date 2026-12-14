from django.test import TestCase

from apps.doctors.models import Doctor


class DoctorTests(TestCase):
    def test_full_name(self):
        d = Doctor.objects.create(
            employee_id="DOC-T1",
            first_name="Grace",
            last_name="Hopper",
            specialty="Informatics",
            department="Research",
        )
        self.assertTrue(d.full_name.startswith("Dr."))
