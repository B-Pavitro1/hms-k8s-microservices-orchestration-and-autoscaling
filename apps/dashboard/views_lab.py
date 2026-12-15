"""Lab assistant portal: manage lab orders and publish patient lab test reports."""
from __future__ import annotations

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.common.identity import require_role
from apps.lab.models import LabTestOrder


@require_role("lab_assistant", "doctor")
@require_http_methods(["GET", "POST"])
def lab_portal(request):
    if request.method == "POST":
        order = get_object_or_404(LabTestOrder, order_code=request.POST["order_code"])
        order.status = request.POST.get("status") or order.status
        order.result_summary = (request.POST.get("result_summary") or "").strip()
        order.normal_range = (request.POST.get("normal_range") or "").strip()
        order.technician_name = (
            (request.POST.get("technician_name") or "").strip() or request.user.get_username()
        )
        if order.status == LabTestOrder.Status.COMPLETED and order.reported_at is None:
            order.reported_at = timezone.now()
        order.save()
        messages.success(request, f"Lab report {order.order_code} updated ({order.get_status_display()}).")
        return redirect("lab-portal")

    orders = LabTestOrder.objects.all()[:60]
    return render(
        request,
        "dashboard/lab_portal.html",
        {
            "orders": orders,
            "statuses": LabTestOrder.Status.choices,
            "page": "lab-portal",
        },
    )
