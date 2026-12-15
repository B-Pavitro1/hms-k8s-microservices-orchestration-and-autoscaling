from django.conf import settings
from django.db import models

from apps.common.ids import next_sequence_id
from apps.common.validators import normalize_indian_phone


class Patient(models.Model):
    class BloodType(models.TextChoices):
        A_POS = "A+", "A+"
        A_NEG = "A-", "A-"
        B_POS = "B+", "B+"
        B_NEG = "B-", "B-"
        AB_POS = "AB+", "AB+"
        AB_NEG = "AB-", "AB-"
        O_POS = "O+", "O+"
        O_NEG = "O-", "O-"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        DISCHARGED = "discharged", "Discharged"
        INPATIENT = "inpatient", "Inpatient"
        OUTPATIENT = "outpatient", "Outpatient"

    class PatientType(models.TextChoices):
        OP = "OP", "Outpatient (OP)"
        IP = "IP", "Inpatient (IP)"

    class Gender(models.TextChoices):
        MALE = "Male", "Male"
        FEMALE = "Female", "Female"
        OTHER = "Other", "Other"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="patient_profile",
    )
    mrn = models.CharField("Medical Record Number", max_length=32, unique=True, blank=True)
    patient_type = models.CharField(
        max_length=4, choices=PatientType.choices, default=PatientType.OP
    )
    ip_op_id = models.CharField("IP / OP ID", max_length=32, unique=True, null=True, blank=True)
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=24, choices=Gender.choices, blank=True)
    blood_type = models.CharField(max_length=3, choices=BloodType.choices, blank=True)
    phone = models.CharField(max_length=16, blank=True)
    email = models.EmailField(blank=True)
    address = models.CharField(max_length=255, blank=True)
    emergency_contact = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    allergies = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return f"{self.last_name}, {self.first_name} ({self.mrn})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def save(self, *args, **kwargs):
        if self.phone:
            self.phone = normalize_indian_phone(self.phone)
        if not self.mrn:
            self.mrn = next_sequence_id(Patient, "mrn", "MRN", start=1001, width=4)
        if not self.ip_op_id:
            prefix = "IP" if self.patient_type == self.PatientType.IP else "OP"
            self.ip_op_id = next_sequence_id(Patient, "ip_op_id", prefix, start=1001, width=4)
        super().save(*args, **kwargs)
