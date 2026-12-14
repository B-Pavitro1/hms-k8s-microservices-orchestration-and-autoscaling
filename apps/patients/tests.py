from datetime import date

from django.test import TestCase

from apps.patients.models import Patient


class PatientModelTests(TestCase):
    def test_full_name(self):
        p = Patient.objects.create(
            mrn="MRN-T1",
            first_name="Ada",
            last_name="Lovelace",
            date_of_birth=date(1815, 12, 10),
        )
        self.assertEqual(p.full_name, "Ada Lovelace")
