import os
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.appointments.models import Appointment
from apps.billing.models import Invoice
from apps.doctors.models import Doctor
from apps.notifications.models import Notification
from apps.patients.models import Patient


class Command(BaseCommand):
    help = "Seed demo hospital data and operator accounts for local/dev environments"

    def handle(self, *args, **options):
        User = get_user_model()
        admin_pw = os.environ.get("DEMO_ADMIN_PASSWORD", "Admin@12345")
        staff_pw = os.environ.get("DEMO_STAFF_PASSWORD", "Clinician@123")

        admin_user, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@medscale.example",
                "first_name": "Platform",
                "last_name": "Admin",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created or not admin_user.has_usable_password():
            admin_user.set_password(admin_pw)
            admin_user.save()

        staff_user, created = User.objects.get_or_create(
            username="clinician",
            defaults={
                "email": "clinician@medscale.example",
                "first_name": "Priya",
                "last_name": "Nair",
                "is_staff": True,
            },
        )
        if created or not staff_user.has_usable_password():
            staff_user.set_password(staff_pw)
            staff_user.save()

        Patient.objects.all().delete()
        Doctor.objects.all().delete()
        Appointment.objects.all().delete()
        Invoice.objects.all().delete()
        Notification.objects.all().delete()

        patients = [
            Patient(
                mrn="MRN-1001",
                first_name="Aisha",
                last_name="Rahman",
                date_of_birth=date(1990, 4, 12),
                gender="Female",
                blood_type="O+",
                phone="+1-415-555-0101",
                email="aisha.rahman@example.com",
                address="12 Harbor Way, Oakland, CA",
                emergency_contact="Omar Rahman (+1-415-555-0199)",
                status="outpatient",
                allergies="Penicillin",
            ),
            Patient(
                mrn="MRN-1002",
                first_name="James",
                last_name="Chen",
                date_of_birth=date(1978, 11, 3),
                gender="Male",
                blood_type="A+",
                phone="+1-628-555-0144",
                email="james.chen@example.com",
                address="88 Market St, San Francisco, CA",
                emergency_contact="Mei Chen",
                status="inpatient",
                allergies="",
            ),
            Patient(
                mrn="MRN-1003",
                first_name="Sofia",
                last_name="Martinez",
                date_of_birth=date(2001, 7, 21),
                gender="Female",
                blood_type="B-",
                phone="+1-510-555-0177",
                email="sofia.m@example.com",
                address="4 Cedar Lane, Berkeley, CA",
                emergency_contact="Luis Martinez",
                status="active",
                allergies="Latex",
            ),
            Patient(
                mrn="MRN-1004",
                first_name="Noah",
                last_name="Patel",
                date_of_birth=date(1985, 1, 30),
                gender="Male",
                blood_type="AB+",
                phone="+1-925-555-0112",
                email="noah.patel@example.com",
                address="210 Valley Rd, Walnut Creek, CA",
                emergency_contact="Priya Patel",
                status="outpatient",
            ),
            Patient(
                mrn="MRN-1005",
                first_name="Elena",
                last_name="Kowalski",
                date_of_birth=date(1969, 9, 9),
                gender="Female",
                blood_type="O-",
                phone="+1-650-555-0188",
                email="elena.k@example.com",
                address="77 Peninsula Ave, Redwood City, CA",
                emergency_contact="Adam Kowalski",
                status="active",
                allergies="Sulfa drugs",
            ),
        ]
        Patient.objects.bulk_create(patients)

        doctors = [
            Doctor(
                employee_id="DOC-201",
                first_name="Priya",
                last_name="Nair",
                specialty="Cardiology",
                department="Heart Center",
                phone="+1-415-555-2001",
                email="p.nair@medscale.example",
                license_number="CA-MD-44102",
                years_experience=14,
                status="available",
                consultation_fee=Decimal("250.00"),
            ),
            Doctor(
                employee_id="DOC-202",
                first_name="Marcus",
                last_name="Webb",
                specialty="Emergency Medicine",
                department="ER",
                phone="+1-415-555-2002",
                email="m.webb@medscale.example",
                license_number="CA-MD-38911",
                years_experience=9,
                status="busy",
                consultation_fee=Decimal("180.00"),
            ),
            Doctor(
                employee_id="DOC-203",
                first_name="Hannah",
                last_name="Lee",
                specialty="Pediatrics",
                department="Children's Wing",
                phone="+1-415-555-2003",
                email="h.lee@medscale.example",
                license_number="CA-MD-51220",
                years_experience=11,
                status="available",
                consultation_fee=Decimal("160.00"),
            ),
            Doctor(
                employee_id="DOC-204",
                first_name="Daniel",
                last_name="Okoye",
                specialty="Orthopedics",
                department="Surgery",
                phone="+1-415-555-2004",
                email="d.okoye@medscale.example",
                license_number="CA-MD-27844",
                years_experience=16,
                status="available",
                consultation_fee=Decimal("220.00"),
            ),
        ]
        Doctor.objects.bulk_create(doctors)

        now = timezone.now()
        appointments = [
            Appointment(
                confirmation_code="APT-24001",
                patient_mrn="MRN-1001",
                patient_name="Aisha Rahman",
                doctor_employee_id="DOC-201",
                doctor_name="Dr. Priya Nair",
                department="Heart Center",
                scheduled_at=now + timedelta(hours=5),
                status="scheduled",
                priority="routine",
                reason="Follow-up ECG review",
                location="Clinic B · Room 214",
            ),
            Appointment(
                confirmation_code="APT-24002",
                patient_mrn="MRN-1002",
                patient_name="James Chen",
                doctor_employee_id="DOC-202",
                doctor_name="Dr. Marcus Webb",
                department="ER",
                scheduled_at=now - timedelta(hours=1),
                status="in_progress",
                priority="urgent",
                reason="Chest discomfort triage",
                location="ER Bay 3",
            ),
            Appointment(
                confirmation_code="APT-24003",
                patient_mrn="MRN-1003",
                patient_name="Sofia Martinez",
                doctor_employee_id="DOC-203",
                doctor_name="Dr. Hannah Lee",
                department="Children's Wing",
                scheduled_at=now + timedelta(days=1, hours=2),
                status="scheduled",
                priority="routine",
                reason="Annual wellness visit",
                location="Pediatrics · Room 12",
            ),
            Appointment(
                confirmation_code="APT-24004",
                patient_mrn="MRN-1004",
                patient_name="Noah Patel",
                doctor_employee_id="DOC-204",
                doctor_name="Dr. Daniel Okoye",
                department="Surgery",
                scheduled_at=now + timedelta(days=2),
                status="scheduled",
                priority="routine",
                reason="Knee rehab consult",
                location="Ortho Suite 2",
            ),
            Appointment(
                confirmation_code="APT-24005",
                patient_mrn="MRN-1005",
                patient_name="Elena Kowalski",
                doctor_employee_id="DOC-201",
                doctor_name="Dr. Priya Nair",
                department="Heart Center",
                scheduled_at=now - timedelta(days=3),
                status="completed",
                priority="routine",
                reason="Blood pressure management",
                location="Clinic B · Room 210",
            ),
        ]
        Appointment.objects.bulk_create(appointments)

        invoices = [
            Invoice(
                invoice_number="INV-9001",
                patient_mrn="MRN-1005",
                patient_name="Elena Kowalski",
                appointment_code="APT-24005",
                amount=Decimal("250.00"),
                tax=Decimal("20.00"),
                amount_paid=Decimal("270.00"),
                status="paid",
                due_at=(now - timedelta(days=1)).date(),
                paid_at=now - timedelta(days=2),
                line_items=[
                    {"item": "Cardiology consult", "amount": "250.00"},
                ],
            ),
            Invoice(
                invoice_number="INV-9002",
                patient_mrn="MRN-1002",
                patient_name="James Chen",
                appointment_code="APT-24002",
                amount=Decimal("480.00"),
                tax=Decimal("38.40"),
                amount_paid=Decimal("100.00"),
                status="partial",
                due_at=(now + timedelta(days=14)).date(),
                line_items=[
                    {"item": "ER evaluation", "amount": "320.00"},
                    {"item": "Labs panel", "amount": "160.00"},
                ],
            ),
            Invoice(
                invoice_number="INV-9003",
                patient_mrn="MRN-1001",
                patient_name="Aisha Rahman",
                appointment_code="APT-24001",
                amount=Decimal("250.00"),
                tax=Decimal("20.00"),
                status="issued",
                due_at=(now + timedelta(days=21)).date(),
                line_items=[{"item": "Follow-up consult", "amount": "250.00"}],
            ),
        ]
        Invoice.objects.bulk_create(invoices)

        Notification.objects.bulk_create(
            [
                Notification(
                    recipient="aisha.rahman@example.com",
                    channel="email",
                    subject="Appointment reminder — APT-24001",
                    body="Your cardiology follow-up is today.",
                    status="sent",
                    related_entity="APT-24001",
                    sent_at=now - timedelta(hours=2),
                ),
                Notification(
                    recipient="james.chen@example.com",
                    channel="sms",
                    subject="ER check-in",
                    body="Please proceed to ER Bay 3.",
                    status="sent",
                    related_entity="APT-24002",
                    sent_at=now - timedelta(minutes=40),
                ),
                Notification(
                    recipient="ops@medscale.example",
                    channel="in_app",
                    subject="HPA scale-out: appointment-service",
                    body="CPU > 60% for 5m in production — desired replicas 4 → 6.",
                    status="sent",
                    related_entity="k8s/hpa",
                    sent_at=now - timedelta(minutes=10),
                    metadata={"environment": "production", "service": "appointment-service"},
                ),
            ]
        )

        self.stdout.write(self.style.SUCCESS("Demo hospital data seeded."))
