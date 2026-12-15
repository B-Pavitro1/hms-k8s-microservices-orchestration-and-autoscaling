from django.db import models

from apps.common.ids import next_sequence_id


class Invoice(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ISSUED = "issued", "Issued"
        PARTIAL = "partial", "Partially Paid"
        PAID = "paid", "Paid"
        VOID = "void", "Void"
        OVERDUE = "overdue", "Overdue"

    class InvoiceType(models.TextChoices):
        APPOINTMENT = "appointment", "Appointment"
        LAB = "lab", "Lab Report"
        MEDICINE = "medicine", "Medicine"
        COMBINED = "combined", "Combined"

    class PaymentMethod(models.TextChoices):
        UNPAID = "unpaid", "Unpaid"
        CASH = "cash", "Cash"
        UPI = "upi", "UPI"
        CARD = "card", "Card"

    invoice_number = models.CharField(max_length=32, unique=True, blank=True)
    patient_mrn = models.CharField(max_length=32, db_index=True)
    patient_name = models.CharField(max_length=160)
    appointment_code = models.CharField(max_length=32, blank=True)
    reference_summary = models.CharField(max_length=255, blank=True)
    invoice_type = models.CharField(
        max_length=20, choices=InvoiceType.choices, default=InvoiceType.APPOINTMENT
    )
    payment_method = models.CharField(
        max_length=16, choices=PaymentMethod.choices, default=PaymentMethod.UNPAID
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    tax = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default="INR")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ISSUED)
    issued_at = models.DateTimeField(auto_now_add=True)
    due_at = models.DateField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    line_items = models.JSONField(default=list, blank=True)
    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-issued_at"]

    def __str__(self):
        return f"{self.invoice_number} ({self.status})"

    @property
    def balance_due(self):
        return self.amount + self.tax - self.discount - self.amount_paid

    @property
    def references_display(self) -> str:
        return self.reference_summary or self.appointment_code or "—"

    @property
    def item_names_display(self) -> str:
        if not self.line_items:
            return self.get_invoice_type_display()
        return ", ".join(str(item.get("item", "")) for item in self.line_items if item.get("item"))

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            self.invoice_number = next_sequence_id(
                Invoice, "invoice_number", "INV", start=9001, width=4
            )
        if not self.reference_summary and self.appointment_code:
            self.reference_summary = self.appointment_code
        super().save(*args, **kwargs)
