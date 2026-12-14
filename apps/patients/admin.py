from django.contrib import admin

from apps.patients.models import Patient


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("mrn", "last_name", "first_name", "status", "blood_type", "updated_at")
    search_fields = ("mrn", "first_name", "last_name", "email")
    list_filter = ("status", "blood_type", "gender")
