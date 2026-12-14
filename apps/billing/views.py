from rest_framework import viewsets

from apps.billing.models import Invoice
from apps.billing.serializers import InvoiceSerializer
from apps.common.permissions import CursorIdentityAuthentication, IsCursorAuthenticated


class InvoiceViewSet(viewsets.ModelViewSet):
    queryset = Invoice.objects.all()
    serializer_class = InvoiceSerializer
    authentication_classes = [CursorIdentityAuthentication]
    permission_classes = [IsCursorAuthenticated]
    search_fields = ["invoice_number", "patient_mrn", "patient_name", "appointment_code"]
    filterset_fields = ["status", "currency", "patient_mrn"]
    ordering_fields = ["issued_at", "amount", "due_at"]
