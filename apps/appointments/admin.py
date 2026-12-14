from django.contrib import admin

from apps.appointments.models import Appointment


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        "confirmation_code",
        "patient_name",
        "doctor_name",
        "scheduled_at",
        "status",
        "priority",
    )
    search_fields = ("confirmation_code", "patient_mrn", "patient_name", "doctor_name")
    list_filter = ("status", "priority", "department")
