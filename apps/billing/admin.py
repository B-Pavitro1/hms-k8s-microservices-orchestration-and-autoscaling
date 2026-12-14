from django.contrib import admin

from apps.billing.models import Invoice


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("invoice_number", "patient_name", "amount", "status", "issued_at", "due_at")
    search_fields = ("invoice_number", "patient_mrn", "patient_name")
    list_filter = ("status", "currency")
