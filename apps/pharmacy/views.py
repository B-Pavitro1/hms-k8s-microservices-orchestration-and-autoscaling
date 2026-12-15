from rest_framework import viewsets

from apps.pharmacy.models import Medicine, MedicineDispense, Prescription
from apps.pharmacy.serializers import (
    MedicineDispenseSerializer,
    MedicineSerializer,
    PrescriptionSerializer,
)


class MedicineViewSet(viewsets.ModelViewSet):
    queryset = Medicine.objects.all()
    serializer_class = MedicineSerializer
    search_fields = ["sku", "name", "category", "manufacturer"]
    ordering_fields = ["name", "expiry_date", "stock_quantity"]


class PrescriptionViewSet(viewsets.ModelViewSet):
    queryset = Prescription.objects.all()
    serializer_class = PrescriptionSerializer
    search_fields = ["prescription_code", "patient_mrn", "doctor_employee_id"]
    filterset_fields = ["status", "patient_mrn", "doctor_employee_id"]


class MedicineDispenseViewSet(viewsets.ModelViewSet):
    queryset = MedicineDispense.objects.select_related("medicine").all()
    serializer_class = MedicineDispenseSerializer
    search_fields = ["dispense_code", "patient_mrn", "invoice_number"]
    filterset_fields = ["payment_method", "payment_status", "patient_mrn"]
