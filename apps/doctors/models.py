from django.db import models


class Doctor(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        ON_LEAVE = "on_leave", "On Leave"
        BUSY = "busy", "Busy"

    employee_id = models.CharField(max_length=32, unique=True)
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    specialty = models.CharField(max_length=120)
    department = models.CharField(max_length=120)
    phone = models.CharField(max_length=32, blank=True)
    email = models.EmailField(blank=True)
    license_number = models.CharField(max_length=64, blank=True)
    years_experience = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return f"Dr. {self.first_name} {self.last_name} — {self.specialty}"

    @property
    def full_name(self):
        return f"Dr. {self.first_name} {self.last_name}"
