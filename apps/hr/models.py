from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.ids import next_sequence_id
from apps.common.validators import normalize_indian_phone


class StaffMember(models.Model):
    class Role(models.TextChoices):
        ADMIN = "admin", "Administrator"
        DOCTOR = "doctor", "Doctor"
        NURSE = "nurse", "Nurse"
        RECEPTIONIST = "receptionist", "Receptionist"
        LAB_ASSISTANT = "lab_assistant", "Lab Assistant"
        PHARMACIST = "pharmacist", "Pharmacist"
        WORKER = "worker", "Support Worker"
        HR = "hr", "HR Manager"

    class EmploymentStatus(models.TextChoices):
        ACTIVE = "active", "Active"
        ON_LEAVE = "on_leave", "On Leave"
        INACTIVE = "inactive", "Inactive"

    class Gender(models.TextChoices):
        MALE = "Male", "Male"
        FEMALE = "Female", "Female"
        OTHER = "Other", "Other"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="staff_profile",
    )
    employee_id = models.CharField(max_length=32, unique=True, blank=True)
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    gender = models.CharField(max_length=24, choices=Gender.choices, blank=True)
    role = models.CharField(max_length=24, choices=Role.choices, default=Role.WORKER)
    department = models.CharField(max_length=120, blank=True)
    specialty = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=16, blank=True)
    email = models.EmailField(blank=True)
    base_salary = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    join_date = models.DateField(default=timezone.localdate)
    employment_status = models.CharField(
        max_length=20, choices=EmploymentStatus.choices, default=EmploymentStatus.ACTIVE
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["role", "last_name", "first_name"]

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.get_role_display()})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def save(self, *args, **kwargs):
        if self.phone:
            self.phone = normalize_indian_phone(self.phone)
        if not self.employee_id:
            if self.role == self.Role.DOCTOR:
                self.employee_id = next_sequence_id(
                    StaffMember, "employee_id", "DOC", start=201, width=3
                )
            else:
                self.employee_id = next_sequence_id(
                    StaffMember, "employee_id", "EMP", start=301, width=3
                )
        super().save(*args, **kwargs)


class SalaryRecord(models.Model):
    class PaymentStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"

    staff = models.ForeignKey(StaffMember, on_delete=models.CASCADE, related_name="salaries")
    pay_month = models.CharField(max_length=7)
    base_amount = models.DecimalField(max_digits=12, decimal_places=2)
    bonus = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_status = models.CharField(
        max_length=16, choices=PaymentStatus.choices, default=PaymentStatus.PENDING
    )
    paid_on = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pay_month", "-created_at"]

    def save(self, *args, **kwargs):
        self.net_amount = (
            Decimal(self.base_amount or 0) + Decimal(self.bonus or 0) - Decimal(self.deductions or 0)
        )
        super().save(*args, **kwargs)


class LeaveRequest(models.Model):
    class LeaveType(models.TextChoices):
        CASUAL = "casual", "Casual"
        SICK = "sick", "Sick"
        ANNUAL = "annual", "Annual"
        EMERGENCY = "emergency", "Emergency"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    staff = models.ForeignKey(StaffMember, on_delete=models.CASCADE, related_name="leaves")
    leave_type = models.CharField(max_length=24, choices=LeaveType.choices, default=LeaveType.CASUAL)
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class AttendanceRecord(models.Model):
    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        ABSENT = "absent", "Absent"
        HALF_DAY = "half_day", "Half Day"
        ON_LEAVE = "on_leave", "On Leave"

    staff = models.ForeignKey(StaffMember, on_delete=models.CASCADE, related_name="attendance")
    date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PRESENT)
    check_in = models.TimeField(null=True, blank=True)
    check_out = models.TimeField(null=True, blank=True)
    remarks = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-date", "staff__last_name"]
        unique_together = ("staff", "date")


class HRActivity(models.Model):
    class ActivityType(models.TextChoices):
        ONBOARDING = "onboarding", "Onboarding"
        TRAINING = "training", "Training"
        SHIFT_CHANGE = "shift_change", "Shift Change"
        APPRAISAL = "appraisal", "Appraisal"
        DISCIPLINARY = "disciplinary", "Disciplinary"
        OTHER = "other", "Other"

    staff = models.ForeignKey(
        StaffMember, on_delete=models.CASCADE, null=True, blank=True, related_name="activities"
    )
    activity_type = models.CharField(
        max_length=32, choices=ActivityType.choices, default=ActivityType.OTHER
    )
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    activity_date = models.DateField(default=timezone.localdate)
    recorded_by = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-activity_date", "-created_at"]
