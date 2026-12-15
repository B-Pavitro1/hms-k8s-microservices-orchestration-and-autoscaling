"""Pharmacist desk: medicine stock management and multi-select paid dispensing."""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.billing.models import Invoice
from apps.common.identity import require_role
from apps.notifications.models import Notification
from apps.notifications.tasks import enqueue_notification
from apps.patients.models import Patient
from apps.pharmacy.models import Medicine, MedicineDispense, Prescription


@require_role("pharmacist")
@require_http_methods(["GET", "POST"])
def pharmacist_portal(request):
    error = ""
    if request.method == "POST":
        action = request.POST.get("action", "")
        try:
            if action == "add_medicine":
                med = Medicine.objects.create(
                    name=request.POST["name"].strip(),
                    category=(request.POST.get("category") or "").strip(),
                    manufacturer=(request.POST.get("manufacturer") or "").strip(),
                    unit_price=Decimal(request.POST["unit_price"]),
                    discount_percent=Decimal(request.POST.get("discount_percent") or "0"),
                    stock_quantity=int(request.POST["stock_quantity"]),
                    expiry_date=date.fromisoformat(request.POST["expiry_date"]),
                )
                messages.success(request, f"Medicine {med.name} ({med.sku}) added to stock.")
                return redirect("pharmacist-portal")

            if action == "update_stock":
                med = Medicine.objects.get(pk=request.POST["medicine_id"])
                med.unit_price = Decimal(request.POST.get("unit_price") or med.unit_price)
                med.discount_percent = Decimal(request.POST.get("discount_percent") or med.discount_percent)
                med.stock_quantity = int(request.POST.get("stock_quantity") or med.stock_quantity)
                if request.POST.get("expiry_date"):
                    med.expiry_date = date.fromisoformat(request.POST["expiry_date"])
                med.save()
                messages.success(request, f"Updated stock for {med.name}.")
                return redirect("pharmacist-portal")

            if action == "dispense_medicine":
                payment_method = (request.POST.get("payment_method") or "").strip().lower()
                if payment_method not in {"cash", "upi", "card"}:
                    raise ValueError("Collect Cash, UPI, or Card payment before dispensing medicines.")

                patient = Patient.objects.get(mrn=request.POST["patient_mrn"])
                med_ids = [mid for mid in request.POST.getlist("medicine_ids") if mid]
                if not med_ids and request.POST.get("medicine_id"):
                    med_ids = [request.POST["medicine_id"]]
                if not med_ids:
                    raise ValueError("Select at least one medicine to dispense.")

                items_requested: list[tuple[int, int]] = []
                for mid in med_ids:
                    raw_qty = request.POST.get(f"qty_{mid}") or request.POST.get("quantity") or "1"
                    qty = int(raw_qty)
                    if qty <= 0:
                        raise ValueError("Quantity for each selected medicine must be at least 1.")
                    items_requested.append((int(mid), qty))

                rx_code = (request.POST.get("prescription_code") or "").strip()
                notes = (request.POST.get("notes") or "").strip()

                with transaction.atomic():
                    locked_meds = {
                        m.id: m
                        for m in Medicine.objects.select_for_update().filter(
                            id__in=[mid for mid, _ in items_requested]
                        )
                    }

                    gross_total = Decimal("0.00")
                    net_total = Decimal("0.00")
                    line_items = []
                    disp_codes = []
                    disp_names = []

                    invoice = Invoice.objects.create(
                        patient_mrn=patient.mrn,
                        patient_name=patient.full_name,
                        invoice_type=Invoice.InvoiceType.MEDICINE,
                        payment_method=payment_method,
                        amount=Decimal("0.00"),
                        discount=Decimal("0.00"),
                        amount_paid=Decimal("0.00"),
                        status=Invoice.Status.PAID,
                        paid_at=timezone.now(),
                    )

                    for mid, qty in items_requested:
                        med = locked_meds[mid]
                        if med.is_expired:
                            raise ValueError(f"{med.name} is expired ({med.expiry_date}) and cannot be dispensed.")
                        if med.stock_quantity < qty:
                            raise ValueError(
                                f"Insufficient stock for {med.name} (available: {med.stock_quantity})."
                            )

                        unit_after_discount = med.discounted_price
                        gross = (med.unit_price * qty).quantize(Decimal("0.01"))
                        total = (unit_after_discount * qty).quantize(Decimal("0.01"))

                        med.stock_quantity -= qty
                        med.save(update_fields=["stock_quantity", "updated_at"])

                        disp = MedicineDispense.objects.create(
                            patient_mrn=patient.mrn,
                            patient_name=patient.full_name,
                            medicine=med,
                            quantity=qty,
                            unit_price=med.unit_price,
                            discount_percent=med.discount_percent,
                            total_amount=total,
                            payment_method=payment_method,
                            payment_status=MedicineDispense.PaymentStatus.PAID,
                            invoice_number=invoice.invoice_number,
                            prescription_code=rx_code,
                            dispensed_by=request.user.get_username(),
                            notes=notes,
                        )
                        gross_total += gross
                        net_total += total
                        disp_codes.append(disp.dispense_code)
                        disp_names.append(f"{med.name} x{qty}")
                        line_items.append(
                            {
                                "item": f"{med.name} x{qty} (disc {med.discount_percent}%)",
                                "ref": disp.dispense_code,
                                "amount": str(total),
                            }
                        )

                    invoice.appointment_code = disp_codes[0]
                    invoice.reference_summary = ", ".join(disp_codes)[:255]
                    invoice.amount = gross_total
                    invoice.discount = (gross_total - net_total).quantize(Decimal("0.01"))
                    invoice.amount_paid = net_total
                    invoice.line_items = line_items
                    invoice.save()

                    if rx_code:
                        Prescription.objects.filter(prescription_code=rx_code).update(
                            status=Prescription.Status.DISPENSED
                        )

                    notif = Notification.objects.create(
                        recipient=patient.email or patient.phone or patient.full_name,
                        channel="email" if patient.email else "in_app",
                        subject=f"Medicines dispensed ({invoice.reference_summary})",
                        body=f"Dispensed {', '.join(disp_names)}. Paid ₹{net_total} via {payment_method.upper()} ({invoice.invoice_number}).",
                        status=Notification.Status.PENDING,
                        related_entity=invoice.invoice_number,
                    )
                    enqueue_notification(notif.id)

                messages.success(
                    request,
                    f"Dispensed {', '.join(disp_names)} ({invoice.reference_summary}). Invoice {invoice.invoice_number} paid ({payment_method.upper()}).",
                )
                return redirect("pharmacist-portal")
        except Exception as exc:  # noqa: BLE001
            error = str(exc)

    q = (request.GET.get("q") or "").strip()
    medicines = Medicine.objects.all()
    if q:
        medicines = medicines.filter(Q(name__icontains=q) | Q(sku__icontains=q) | Q(category__icontains=q))

    return render(
        request,
        "dashboard/pharmacist_portal.html",
        {
            "medicines": medicines,
            "q": q,
            "patients": Patient.objects.all()[:50],
            "pending_prescriptions": Prescription.objects.filter(status="pending")[:30],
            "recent_dispenses": MedicineDispense.objects.select_related("medicine").all()[:30],
            "medicine_invoices": Invoice.objects.filter(invoice_type="medicine")[:20],
            "error": error,
            "page": "pharmacist-portal",
        },
    )
