from decimal import Decimal

from django.test import TestCase

from apps.billing.models import Invoice


class InvoiceTests(TestCase):
    def test_balance_due(self):
        inv = Invoice.objects.create(
            invoice_number="INV-T1",
            patient_mrn="MRN-1",
            patient_name="Test",
            amount=Decimal("100.00"),
            tax=Decimal("10.00"),
            discount=Decimal("5.00"),
            amount_paid=Decimal("20.00"),
        )
        self.assertEqual(inv.balance_due, Decimal("85.00"))
