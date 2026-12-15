"""HR portal: staff CRUD (doctors, nurses, receptionists, lab assistants, pharmacists, workers),
salaries, leaves, attendance/presents, and HR activities.
"""
from __future__ import annotations

from datetime import date, time
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.common.identity import require_role
from apps.common.validators import normalize_indian_phone
from apps.doctors.models import Doctor
from apps.hr.models import (
    AttendanceRecord,
    HRActivity,
    LeaveRequest,
    SalaryRecord,
    StaffMember,
)


def _sync_doctor_record(staff: StaffMember):
    """Keep Doctor roster synchronized when HR creates/updates a doctor staff member."""
    if staff.role == StaffMember.Role.DOCTOR:
        Doctor.objects.update_or_create(
            employee_id=staff.employee_id,
            defaults={
                "user": staff.user,
                "first_name": staff.first_name,
                "last_name": staff.last_name,
                "gender": staff.gender,
                "specialty": staff.specialty or "General Medicine",
                "department": staff.department or "General OPD",
                "phone": staff.phone,
                "email": staff.email,
                "status": "on_leave" if staff.employment_status == "on_leave" else "available",
            },
        )
    else:
        Doctor.objects.filter(employee_id=staff.employee_id).delete()


@require_role("hr")
@require_http_methods(["GET", "POST"])
def hr_portal(request):
    error = ""
    if request.method == "POST":
        action = request.POST.get("action", "")
        try:
            if action == "create_staff":
                role = request.POST["role"]
                with transaction.atomic():
                    linked_user = None
                    username = (request.POST.get("login_username") or "").strip()
                    password = request.POST.get("login_password") or ""
                    if username and password:
                        User = get_user_model()
                        if User.objects.filter(username=username).exists():
                            raise ValueError(f"Username '{username}' already exists.")
                        linked_user = User.objects.create_user(
                            username=username,
                            password=password,
                            email=(request.POST.get("email") or "").strip(),
                            first_name=request.POST["first_name"].strip(),
                            last_name=request.POST["last_name"].strip(),
                            is_staff=True,
                            is_superuser=(role == "admin"),
                        )

                    phone = normalize_indian_phone(request.POST.get("phone") or "")
                    emp_id = (request.POST.get("employee_id") or "").strip().upper()
                    staff = StaffMember.objects.create(
                        user=linked_user,
                        employee_id=emp_id,
                        first_name=request.POST["first_name"].strip(),
                        last_name=request.POST["last_name"].strip(),
                        gender=(request.POST.get("gender") or "").strip(),
                        role=role,
                        department=(request.POST.get("department") or "").strip(),
                        specialty=(request.POST.get("specialty") or "").strip(),
                        phone=phone,
                        email=(request.POST.get("email") or "").strip(),
                        base_salary=Decimal(request.POST.get("base_salary") or "0"),
                        join_date=date.fromisoformat(
                            request.POST.get("join_date") or timezone.localdate().isoformat()
                        ),
                        employment_status=request.POST.get("employment_status") or "active",
                    )
                    _sync_doctor_record(staff)
                    HRActivity.objects.create(
                        staff=staff,
                        activity_type=HRActivity.ActivityType.ONBOARDING,
                        title=f"Onboarded {staff.full_name} ({staff.get_role_display()})",
                        description=f"Department: {staff.department or 'General'}",
                        recorded_by=request.user.get_username(),
                    )
                messages.success(request, f"Staff member {staff.full_name} ({staff.employee_id}) created.")
                return redirect("hr-portal")

            if action == "delete_staff":
                staff = get_object_or_404(StaffMember, pk=request.POST["staff_id"])
                emp_id = staff.employee_id
                name = staff.full_name
                with transaction.atomic():
                    if staff.role == StaffMember.Role.DOCTOR:
                        Doctor.objects.filter(employee_id=emp_id).delete()
                    staff.delete()
                messages.success(request, f"Removed staff member {name} ({emp_id}).")
                return redirect("hr-portal")

            if action == "create_salary":
                staff = get_object_or_404(StaffMember, pk=request.POST["staff_id"])
                status = request.POST.get("payment_status") or "pending"
                SalaryRecord.objects.create(
                    staff=staff,
                    pay_month=request.POST["pay_month"].strip(),
                    base_amount=Decimal(request.POST.get("base_amount") or staff.base_salary),
                    bonus=Decimal(request.POST.get("bonus") or "0"),
                    deductions=Decimal(request.POST.get("deductions") or "0"),
                    payment_status=status,
                    paid_on=timezone.localdate() if status == "paid" else None,
                    notes=(request.POST.get("notes") or "").strip(),
                )
                messages.success(request, f"Salary record saved for {staff.full_name}.")
                return redirect("hr-portal")

            if action == "mark_salary_paid":
                sal = get_object_or_404(SalaryRecord, pk=request.POST["salary_id"])
                sal.payment_status = SalaryRecord.PaymentStatus.PAID
                sal.paid_on = timezone.localdate()
                sal.save(update_fields=["payment_status", "paid_on"])
                messages.success(request, f"Salary paid for {sal.staff.full_name} ({sal.pay_month}).")
                return redirect("hr-portal")

            if action == "create_leave":
                staff = get_object_or_404(StaffMember, pk=request.POST["staff_id"])
                LeaveRequest.objects.create(
                    staff=staff,
                    leave_type=request.POST.get("leave_type") or "casual",
                    start_date=date.fromisoformat(request.POST["start_date"]),
                    end_date=date.fromisoformat(request.POST["end_date"]),
                    reason=request.POST["reason"].strip(),
                )
                messages.success(request, f"Leave request submitted for {staff.full_name}.")
                return redirect("hr-portal")

            if action == "review_leave":
                leave = get_object_or_404(LeaveRequest, pk=request.POST["leave_id"])
                decision = request.POST["decision"]
                if decision in {"approved", "rejected"}:
                    leave.status = decision
                    leave.reviewed_by = request.user.get_username()
                    leave.save(update_fields=["status", "reviewed_by"])
                    if decision == "approved":
                        today = timezone.localdate()
                        if leave.start_date <= today <= leave.end_date:
                            leave.staff.employment_status = "on_leave"
                            leave.staff.save(update_fields=["employment_status"])
                            _sync_doctor_record(leave.staff)
                    messages.success(request, f"Leave for {leave.staff.full_name} marked {decision}.")
                return redirect("hr-portal")

            if action == "mark_attendance":
                staff = get_object_or_404(StaffMember, pk=request.POST["staff_id"])
                att_date = date.fromisoformat(request.POST.get("date") or timezone.localdate().isoformat())
                check_in_raw = (request.POST.get("check_in") or "").strip()
                check_out_raw = (request.POST.get("check_out") or "").strip()
                AttendanceRecord.objects.update_or_create(
                    staff=staff,
                    date=att_date,
                    defaults={
                        "status": request.POST.get("status") or "present",
                        "check_in": time.fromisoformat(check_in_raw) if check_in_raw else None,
                        "check_out": time.fromisoformat(check_out_raw) if check_out_raw else None,
                        "remarks": (request.POST.get("remarks") or "").strip(),
                    },
                )
                messages.success(request, f"Attendance updated for {staff.full_name} on {att_date}.")
                return redirect("hr-portal")

            if action == "log_activity":
                staff_id = (request.POST.get("staff_id") or "").strip()
                staff = StaffMember.objects.filter(pk=staff_id).first() if staff_id else None
                HRActivity.objects.create(
                    staff=staff,
                    activity_type=request.POST.get("activity_type") or "other",
                    title=request.POST["title"].strip(),
                    description=(request.POST.get("description") or "").strip(),
                    activity_date=date.fromisoformat(
                        request.POST.get("activity_date") or timezone.localdate().isoformat()
                    ),
                    recorded_by=request.user.get_username(),
                )
                messages.success(request, "HR activity logged.")
                return redirect("hr-portal")
        except Exception as exc:  # noqa: BLE001
            error = str(exc)

    role_filter = (request.GET.get("role") or "").strip()
    staff_qs = StaffMember.objects.all()
    if role_filter:
        staff_qs = staff_qs.filter(role=role_filter)

    today = timezone.localdate()
    return render(
        request,
        "dashboard/hr_portal.html",
        {
            "staff_list": staff_qs,
            "all_staff": StaffMember.objects.all(),
            "role_filter": role_filter,
            "roles": StaffMember.Role.choices,
            "genders": StaffMember.Gender.choices,
            "salaries": SalaryRecord.objects.select_related("staff").all()[:30],
            "leaves": LeaveRequest.objects.select_related("staff").all()[:30],
            "attendance": AttendanceRecord.objects.select_related("staff").all()[:40],
            "activities": HRActivity.objects.select_related("staff").all()[:30],
            "present_today": AttendanceRecord.objects.filter(date=today, status="present").count(),
            "today_iso": today.isoformat(),
            "pay_month_default": today.strftime("%Y-%m"),
            "error": error,
            "page": "hr-portal",
        },
    )


@require_role("hr")
@require_http_methods(["GET", "POST"])
def hr_staff_edit(request, staff_id: int):
    staff = get_object_or_404(StaffMember, pk=staff_id)
    error = ""
    if request.method == "POST":
        try:
            with transaction.atomic():
                staff.first_name = request.POST["first_name"].strip()
                staff.last_name = request.POST["last_name"].strip()
                staff.gender = (request.POST.get("gender") or "").strip()
                staff.role = request.POST["role"]
                staff.department = (request.POST.get("department") or "").strip()
                staff.specialty = (request.POST.get("specialty") or "").strip()
                staff.phone = normalize_indian_phone(request.POST.get("phone") or "")
                staff.email = (request.POST.get("email") or "").strip()
                staff.base_salary = Decimal(request.POST.get("base_salary") or "0")
                staff.employment_status = request.POST.get("employment_status") or "active"
                staff.save()
                _sync_doctor_record(staff)
            messages.success(request, f"Updated {staff.full_name}.")
            return redirect("hr-portal")
        except Exception as exc:  # noqa: BLE001
            error = str(exc)

    return render(
        request,
        "dashboard/hr_staff_edit.html",
        {
            "staff": staff,
            "roles": StaffMember.Role.choices,
            "genders": StaffMember.Gender.choices,
            "statuses": StaffMember.EmploymentStatus.choices,
            "error": error,
            "page": "hr-portal",
        },
    )
