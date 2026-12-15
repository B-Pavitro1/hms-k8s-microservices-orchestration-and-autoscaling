from django.db import models

from apps.common.ids import next_sequence_id


class Appointment(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        CHECKED_IN = "checked_in", "Checked In"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"
        NO_SHOW = "no_show", "No Show"

    class Priority(models.TextChoices):
        ROUTINE = "routine", "Routine"
        URGENT = "urgent", "Urgent"
        EMERGENCY = "emergency", "Emergency"

    class Mode(models.TextChoices):
        OFFLINE = "offline", "Offline (In-Person)"
        ONLINE = "online", "Online (Telehealth)"

    class PaymentStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"

    class PaymentMethod(models.TextChoices):
        UNPAID = "unpaid", "Unpaid"
        CASH = "cash", "Cash"
        UPI = "upi", "UPI"
        CARD = "card", "Card"

    confirmation_code = models.CharField(max_length=24, unique=True, blank=True)
    patient_mrn = models.CharField(max_length=32, db_index=True)
    patient_name = models.CharField(max_length=160)
    doctor_employee_id = models.CharField(max_length=32, db_index=True)
    doctor_name = models.CharField(max_length=160)
    department = models.CharField(max_length=120, blank=True)
    scheduled_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=30)
    consultation_mode = models.CharField(
        max_length=16, choices=Mode.choices, default=Mode.OFFLINE
    )
    booked_by_role = models.CharField(max_length=24, default="receptionist")
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_status = models.CharField(
        max_length=16, choices=PaymentStatus.choices, default=PaymentStatus.PENDING
    )
    payment_method = models.CharField(
        max_length=16, choices=PaymentMethod.choices, default=PaymentMethod.UNPAID
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SCHEDULED)
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.ROUTINE)
    reason = models.CharField(max_length=255, blank=True)
    location = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)
    diagnosis = models.TextField(blank=True)
    prescription_summary = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-scheduled_at"]

    def __str__(self):
        return f"{self.confirmation_code} @ {self.scheduled_at}"

    def save(self, *args, **kwargs):
        if not self.confirmation_code:
            self.confirmation_code = next_sequence_id(
                Appointment, "confirmation_code", "APT", start=24001, width=5
            )
        super().save(*args, **kwargs)
