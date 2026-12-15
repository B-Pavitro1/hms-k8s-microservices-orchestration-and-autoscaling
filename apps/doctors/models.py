from datetime import time

from django.conf import settings
from django.db import models

from apps.common.ids import next_sequence_id
from apps.common.validators import normalize_indian_phone


class Doctor(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        ON_LEAVE = "on_leave", "On Leave"
        BUSY = "busy", "Busy"

    class ConsultationMode(models.TextChoices):
        BOTH = "both", "Online & Offline"
        ONLINE = "online", "Online Only"
        OFFLINE = "offline", "Offline Only"

    class Gender(models.TextChoices):
        MALE = "Male", "Male"
        FEMALE = "Female", "Female"
        OTHER = "Other", "Other"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="doctor_profile",
    )
    employee_id = models.CharField(max_length=32, unique=True, blank=True)
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    gender = models.CharField(max_length=24, choices=Gender.choices, blank=True)
    specialty = models.CharField(max_length=120)
    department = models.CharField(max_length=120)
    phone = models.CharField(max_length=16, blank=True)
    email = models.EmailField(blank=True)
    license_number = models.CharField(max_length=64, blank=True)
    years_experience = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    available_days = models.CharField(max_length=120, default="Mon, Tue, Wed, Thu, Fri")
    shift_start = models.TimeField(default=time(9, 0))
    shift_end = models.TimeField(default=time(17, 0))
    slot_duration_minutes = models.PositiveIntegerField(default=30)
    consultation_mode = models.CharField(
        max_length=16, choices=ConsultationMode.choices, default=ConsultationMode.BOTH
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return f"Dr. {self.first_name} {self.last_name} — {self.specialty}"

    @property
    def full_name(self):
        return f"Dr. {self.first_name} {self.last_name}"

    @property
    def timing_label(self):
        return f"{self.available_days} · {self.shift_start.strftime('%H:%M')}–{self.shift_end.strftime('%H:%M')}"

    def save(self, *args, **kwargs):
        if self.phone:
            self.phone = normalize_indian_phone(self.phone)
        if not self.employee_id:
            self.employee_id = next_sequence_id(Doctor, "employee_id", "DOC", start=201, width=3)
        super().save(*args, **kwargs)
