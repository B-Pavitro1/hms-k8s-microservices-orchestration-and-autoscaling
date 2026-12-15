from decimal import Decimal

from django.db import models
from django.utils import timezone

from apps.common.ids import next_sequence_id


class Medicine(models.Model):
    sku = models.CharField(max_length=32, unique=True, blank=True)
    name = models.CharField(max_length=160)
    category = models.CharField(max_length=80, blank=True)
    manufacturer = models.CharField(max_length=120, blank=True)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    stock_quantity = models.PositiveIntegerField(default=0)
    expiry_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.sku})"

    @property
    def discounted_price(self) -> Decimal:
        factor = (Decimal("100") - (self.discount_percent or Decimal("0"))) / Decimal("100")
        return (self.unit_price * factor).quantize(Decimal("0.01"))

    @property
    def is_expired(self) -> bool:
        return self.expiry_date < timezone.localdate()

    @property
    def is_low_stock(self) -> bool:
        return self.stock_quantity <= 10

    def save(self, *args, **kwargs):
        if not self.sku:
            self.sku = next_sequence_id(Medicine, "sku", "MED", start=101, width=3)
        super().save(*args, **kwargs)


class Prescription(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending Dispense"
        DISPENSED = "dispensed", "Dispensed"

    prescription_code = models.CharField(max_length=32, unique=True, blank=True)
    patient_mrn = models.CharField(max_length=32, db_index=True)
    patient_name = models.CharField(max_length=160)
    doctor_employee_id = models.CharField(max_length=32, db_index=True)
    doctor_name = models.CharField(max_length=160)
    appointment_code = models.CharField(max_length=32, blank=True)
    medicines_text = models.TextField()
    dosage_instructions = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.prescription_code} ({self.patient_mrn})"

    def save(self, *args, **kwargs):
        if not self.prescription_code:
            self.prescription_code = next_sequence_id(
                Prescription, "prescription_code", "RX", start=5001, width=4
            )
        super().save(*args, **kwargs)


class MedicineDispense(models.Model):
    class PaymentMethod(models.TextChoices):
        CASH = "cash", "Cash"
        UPI = "upi", "UPI"
        CARD = "card", "Card"

    class PaymentStatus(models.TextChoices):
        PAID = "paid", "Paid"
        PENDING = "pending", "Pending"

    dispense_code = models.CharField(max_length=32, unique=True, blank=True)
    patient_mrn = models.CharField(max_length=32, db_index=True)
    patient_name = models.CharField(max_length=160)
    medicine = models.ForeignKey(Medicine, on_delete=models.PROTECT, related_name="dispenses")
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(
        max_length=16, choices=PaymentMethod.choices, default=PaymentMethod.CASH
    )
    payment_status = models.CharField(
        max_length=16, choices=PaymentStatus.choices, default=PaymentStatus.PAID
    )
    invoice_number = models.CharField(max_length=32, blank=True)
    prescription_code = models.CharField(max_length=32, blank=True)
    dispensed_by = models.CharField(max_length=80, blank=True)
    notes = models.TextField(blank=True)
    dispensed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-dispensed_at"]

    def __str__(self):
        return f"{self.dispense_code}: {self.medicine.name} x{self.quantity}"

    def save(self, *args, **kwargs):
        if not self.dispense_code:
            self.dispense_code = next_sequence_id(
                MedicineDispense, "dispense_code", "DISP", start=7001, width=4
            )
        super().save(*args, **kwargs)
