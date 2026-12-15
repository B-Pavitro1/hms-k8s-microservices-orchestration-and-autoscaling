from django.contrib import admin

from apps.hr.models import (
    AttendanceRecord,
    HRActivity,
    LeaveRequest,
    SalaryRecord,
    StaffMember,
)

admin.site.register(StaffMember)
admin.site.register(SalaryRecord)
admin.site.register(LeaveRequest)
admin.site.register(AttendanceRecord)
admin.site.register(HRActivity)
