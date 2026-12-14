from django.contrib import admin

from apps.doctors.models import Doctor


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ("employee_id", "last_name", "first_name", "specialty", "department", "status")
    search_fields = ("employee_id", "first_name", "last_name", "specialty")
    list_filter = ("status", "department", "specialty")
