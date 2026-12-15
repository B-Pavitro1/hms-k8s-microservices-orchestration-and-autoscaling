from django.db import models

from apps.common.ids import next_sequence_id


class LabTestOrder(models.Model):
    class Status(models.TextChoices):
        ORDERED = "ordered", "Ordered"
        SAMPLE_COLLECTED = "sample_collected", "Sample Collected"
        COMPLETED = "completed", "Completed"

    class PaymentMethod(models.TextChoices):
        UNPAID = "unpaid", "Unpaid"
        CASH = "cash", "Cash"
        UPI = "upi", "UPI"
        CARD = "card", "Card"

    class PaymentStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"

    order_code = models.CharField(max_length=32, unique=True, blank=True)
    patient_mrn = models.CharField(max_length=32, db_index=True)
    patient_name = models.CharField(max_length=160)
    doctor_employee_id = models.CharField(max_length=32, blank=True)
    doctor_name = models.CharField(max_length=160, blank=True)
    appointment_code = models.CharField(max_length=32, blank=True)
    test_name = models.CharField(max_length=160)
    test_category = models.CharField(max_length=80, default="Pathology")
    fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_method = models.CharField(
        max_length=16, choices=PaymentMethod.choices, default=PaymentMethod.UNPAID
    )
    payment_status = models.CharField(
        max_length=16, choices=PaymentStatus.choices, default=PaymentStatus.PENDING
    )
    invoice_number = models.CharField(max_length=32, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ORDERED)
    result_summary = models.TextField(blank=True)
    normal_range = models.CharField(max_length=120, blank=True)
    technician_name = models.CharField(max_length=120, blank=True)
    ordered_at = models.DateTimeField(auto_now_add=True)
    reported_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-ordered_at"]

    def __str__(self):
        return f"{self.order_code}: {self.test_name} ({self.patient_mrn})"

    def save(self, *args, **kwargs):
        if not self.order_code:
            self.order_code = next_sequence_id(
                LabTestOrder, "order_code", "LAB", start=3001, width=4
            )
        super().save(*args, **kwargs)
