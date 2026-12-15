import os
from datetime import date, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.appointments.models import Appointment
from apps.billing.models import Invoice
from apps.doctors.models import Doctor
from apps.hr.models import (
    AttendanceRecord,
    HRActivity,
    LeaveRequest,
    SalaryRecord,
    StaffMember,
)
from apps.lab.models import LabTestOrder
from apps.notifications.models import Notification
from apps.patients.models import Patient
from apps.pharmacy.models import Medicine, MedicineDispense, Prescription


def _ensure_user(
    User,
    username: str,
    password: str,
    email: str,
    first: str,
    last: str,
    *,
    is_staff=False,
    is_superuser=False,
):
    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            "email": email,
            "first_name": first,
            "last_name": last,
            "is_staff": is_staff,
            "is_superuser": is_superuser,
        },
    )
    user.email = email
    user.first_name = first
    user.last_name = last
    user.is_staff = is_staff
    user.is_superuser = is_superuser
    if created or not user.has_usable_password():
        user.set_password(password)
    user.save()
    return user


class Command(BaseCommand):
    help = "Seed demo Medeepovi HMS data and all role accounts"

    def handle(self, *args, **options):
        User = get_user_model()

        admin_user = _ensure_user(
            User,
            "admin",
            os.environ.get("DEMO_ADMIN_PASSWORD", "Admin@12345"),
            "admin@medeepovi.example",
            "Platform",
            "Admin",
            is_staff=True,
            is_superuser=True,
        )
        patient1_user = _ensure_user(
            User, "patient1", "Patient@123", "aisha.rahman@example.com", "Aisha", "Rahman"
        )
        patient2_user = _ensure_user(
            User, "patient2", "Patient@123", "james.chen@example.com", "James", "Chen"
        )
        dr_priya_user = _ensure_user(
            User, "dr_priya", "Doctor@123", "p.nair@medeepovi.example", "Priya", "Nair", is_staff=True
        )
        dr_marcus_user = _ensure_user(
            User, "dr_marcus", "Doctor@123", "m.webb@medeepovi.example", "Marcus", "Webb", is_staff=True
        )
        receptionist_user = _ensure_user(
            User, "receptionist", "Reception@123", "frontdesk@medeepovi.example", "Maya", "Lin", is_staff=True
        )
        pharmacist_user = _ensure_user(
            User, "pharmacist", "Pharma@123", "pharmacy@medeepovi.example", "Rohan", "Verma", is_staff=True
        )
        hr_user = _ensure_user(
            User, "hr_manager", "HrAdmin@123", "hr@medeepovi.example", "Elena", "Brooks", is_staff=True
        )
        lab_user = _ensure_user(
            User, "lab_tech", "LabTech@123", "lab@medeepovi.example", "Sam", "Carter", is_staff=True
        )

        # Clean domain tables in safe FK order
        MedicineDispense.objects.all().delete()
        Prescription.objects.all().delete()
        Medicine.objects.all().delete()
        LabTestOrder.objects.all().delete()
        AttendanceRecord.objects.all().delete()
        LeaveRequest.objects.all().delete()
        SalaryRecord.objects.all().delete()
        HRActivity.objects.all().delete()
        StaffMember.objects.all().delete()
        Notification.objects.all().delete()
        Invoice.objects.all().delete()
        Appointment.objects.all().delete()
        Doctor.objects.all().delete()
        Patient.objects.all().delete()

        patients = [
            Patient(
                user=patient1_user,
                mrn="MRN-1001",
                patient_type="OP",
                ip_op_id="OP-1001",
                first_name="Aisha",
                last_name="Rahman",
                date_of_birth=date(1990, 4, 12),
                gender="Female",
                blood_type="O+",
                phone="+919876501001",
                email="aisha.rahman@example.com",
                address="12 MG Road, Bengaluru, KA",
                emergency_contact="Omar Rahman (+919876501099)",
                status="outpatient",
                allergies="Penicillin",
            ),
            Patient(
                user=patient2_user,
                mrn="MRN-1002",
                patient_type="IP",
                ip_op_id="IP-1002",
                first_name="James",
                last_name="Chen",
                date_of_birth=date(1978, 11, 3),
                gender="Male",
                blood_type="A+",
                phone="+919876501002",
                email="james.chen@example.com",
                address="88 Park Street, Kolkata, WB",
                emergency_contact="Mei Chen",
                status="inpatient",
                allergies="",
            ),
            Patient(
                mrn="MRN-1003",
                patient_type="OP",
                ip_op_id="OP-1003",
                first_name="Sofia",
                last_name="Martinez",
                date_of_birth=date(2001, 7, 21),
                gender="Female",
                blood_type="B-",
                phone="+919876501003",
                email="sofia.m@example.com",
                address="4 Jubilee Hills, Hyderabad, TS",
                emergency_contact="Luis Martinez",
                status="active",
                allergies="Latex",
            ),
            Patient(
                mrn="MRN-1004",
                patient_type="OP",
                ip_op_id="OP-1004",
                first_name="Noah",
                last_name="Patel",
                date_of_birth=date(1985, 1, 30),
                gender="Male",
                blood_type="AB+",
                phone="+919876501004",
                email="noah.patel@example.com",
                address="210 CG Road, Ahmedabad, GJ",
                emergency_contact="Priya Patel",
                status="outpatient",
            ),
            Patient(
                mrn="MRN-1005",
                patient_type="IP",
                ip_op_id="IP-1005",
                first_name="Elena",
                last_name="Kowalski",
                date_of_birth=date(1969, 9, 9),
                gender="Female",
                blood_type="O-",
                phone="+919876501005",
                email="elena.k@example.com",
                address="77 Anna Salai, Chennai, TN",
                emergency_contact="Adam Kowalski",
                status="active",
                allergies="Sulfa drugs",
            ),
        ]
        Patient.objects.bulk_create(patients)

        doctors = [
            Doctor(
                user=dr_priya_user,
                employee_id="DOC-201",
                first_name="Priya",
                last_name="Nair",
                gender="Female",
                specialty="Cardiology",
                department="Heart Center",
                phone="+919876502001",
                email="p.nair@medeepovi.example",
                license_number="NMC-MD-44102",
                years_experience=14,
                status="available",
                consultation_fee=Decimal("800.00"),
                available_days="Mon, Tue, Wed, Thu, Fri",
                shift_start=time(9, 0),
                shift_end=time(17, 0),
                slot_duration_minutes=30,
                consultation_mode="both",
            ),
            Doctor(
                user=dr_marcus_user,
                employee_id="DOC-202",
                first_name="Marcus",
                last_name="Webb",
                gender="Male",
                specialty="Emergency Medicine",
                department="ER",
                phone="+919876502002",
                email="m.webb@medeepovi.example",
                license_number="NMC-MD-38911",
                years_experience=9,
                status="busy",
                consultation_fee=Decimal("600.00"),
                available_days="Mon, Tue, Wed, Thu, Fri, Sat",
                shift_start=time(8, 0),
                shift_end=time(20, 0),
                slot_duration_minutes=20,
                consultation_mode="offline",
            ),
            Doctor(
                employee_id="DOC-203",
                first_name="Hannah",
                last_name="Lee",
                gender="Female",
                specialty="Pediatrics",
                department="Children's Wing",
                phone="+919876502003",
                email="h.lee@medeepovi.example",
                license_number="NMC-MD-51220",
                years_experience=11,
                status="available",
                consultation_fee=Decimal("500.00"),
                available_days="Mon, Wed, Fri",
                shift_start=time(10, 0),
                shift_end=time(18, 0),
                slot_duration_minutes=30,
                consultation_mode="both",
            ),
            Doctor(
                employee_id="DOC-204",
                first_name="Daniel",
                last_name="Okoye",
                gender="Male",
                specialty="Orthopedics",
                department="Surgery",
                phone="+919876502004",
                email="d.okoye@medeepovi.example",
                license_number="NMC-MD-27844",
                years_experience=16,
                status="available",
                consultation_fee=Decimal("700.00"),
                available_days="Tue, Thu, Sat",
                shift_start=time(9, 30),
                shift_end=time(16, 30),
                slot_duration_minutes=30,
                consultation_mode="both",
            ),
        ]
        Doctor.objects.bulk_create(doctors)

        now = timezone.now()
        today = timezone.localdate()

        appointments = [
            Appointment(
                confirmation_code="APT-24001",
                patient_mrn="MRN-1001",
                patient_name="Aisha Rahman",
                doctor_employee_id="DOC-201",
                doctor_name="Dr. Priya Nair",
                department="Heart Center",
                scheduled_at=now + timedelta(hours=5),
                consultation_mode="online",
                booked_by_role="patient",
                consultation_fee=Decimal("800.00"),
                payment_status="paid",
                payment_method="upi",
                status="scheduled",
                priority="routine",
                reason="Follow-up ECG review",
                location="Telehealth Video Room",
            ),
            Appointment(
                confirmation_code="APT-24002",
                patient_mrn="MRN-1002",
                patient_name="James Chen",
                doctor_employee_id="DOC-202",
                doctor_name="Dr. Marcus Webb",
                department="ER",
                scheduled_at=now - timedelta(hours=1),
                consultation_mode="offline",
                booked_by_role="receptionist",
                consultation_fee=Decimal("600.00"),
                payment_status="paid",
                payment_method="card",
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
                consultation_mode="offline",
                booked_by_role="receptionist",
                consultation_fee=Decimal("500.00"),
                payment_status="pending",
                payment_method="unpaid",
                status="scheduled",
                priority="routine",
                reason="Annual wellness visit",
                location="Pediatrics · Room 12",
            ),
            Appointment(
                confirmation_code="APT-24005",
                patient_mrn="MRN-1005",
                patient_name="Elena Kowalski",
                doctor_employee_id="DOC-201",
                doctor_name="Dr. Priya Nair",
                department="Heart Center",
                scheduled_at=now - timedelta(days=3),
                consultation_mode="offline",
                booked_by_role="receptionist",
                consultation_fee=Decimal("800.00"),
                payment_status="paid",
                payment_method="cash",
                status="completed",
                priority="routine",
                reason="Blood pressure management",
                location="Clinic B · Room 210",
                diagnosis="Stage 1 Hypertension (controlled)",
                prescription_summary="Amlodipine 5mg OD",
            ),
        ]
        Appointment.objects.bulk_create(appointments)

        Medicine.objects.create(
            sku="MED-101",
            name="Amlodipine 5mg",
            category="Cardiovascular",
            manufacturer="CardioCare Pharma",
            unit_price=Decimal("120.00"),
            discount_percent=Decimal("10.00"),
            stock_quantity=120,
            expiry_date=today + timedelta(days=365),
        )
        med2 = Medicine.objects.create(
            sku="MED-102",
            name="Paracetamol 500mg",
            category="Analgesic",
            manufacturer="MedCore Labs",
            unit_price=Decimal("40.00"),
            discount_percent=Decimal("5.00"),
            stock_quantity=250,
            expiry_date=today + timedelta(days=540),
        )
        Medicine.objects.create(
            sku="MED-103",
            name="Azithromycin 250mg",
            category="Antibiotic",
            manufacturer="BioHealth Inc",
            unit_price=Decimal("180.00"),
            discount_percent=Decimal("0.00"),
            stock_quantity=8,
            expiry_date=today + timedelta(days=180),
        )
        Medicine.objects.create(
            sku="MED-104",
            name="Atorvastatin 10mg",
            category="Cholesterol",
            manufacturer="CardioCare Pharma",
            unit_price=Decimal("150.00"),
            discount_percent=Decimal("10.00"),
            stock_quantity=75,
            expiry_date=today + timedelta(days=300),
        )

        Prescription.objects.create(
            prescription_code="RX-5001",
            patient_mrn="MRN-1001",
            patient_name="Aisha Rahman",
            doctor_employee_id="DOC-201",
            doctor_name="Dr. Priya Nair",
            appointment_code="APT-24001",
            medicines_text="Atorvastatin 10mg, Paracetamol 500mg",
            dosage_instructions="1 tablet nightly after dinner",
            status="pending",
        )
        MedicineDispense.objects.create(
            dispense_code="DISP-7001",
            patient_mrn="MRN-1001",
            patient_name="Aisha Rahman",
            medicine=med2,
            quantity=2,
            unit_price=med2.unit_price,
            discount_percent=med2.discount_percent,
            total_amount=(med2.discounted_price * 2),
            payment_method="upi",
            payment_status="paid",
            invoice_number="INV-9004",
            dispensed_by="pharmacist",
        )

        LabTestOrder.objects.bulk_create(
            [
                LabTestOrder(
                    order_code="LAB-3001",
                    patient_mrn="MRN-1001",
                    patient_name="Aisha Rahman",
                    doctor_employee_id="DOC-201",
                    doctor_name="Dr. Priya Nair",
                    appointment_code="APT-24001",
                    test_name="Lipid Profile & ECG Panel",
                    test_category="Cardiology Lab",
                    fee=Decimal("650.00"),
                    payment_method="upi",
                    payment_status="paid",
                    invoice_number="INV-9005",
                    status="completed",
                    result_summary="Total Cholesterol 172 mg/dL, LDL 96 mg/dL — Normal",
                    normal_range="< 200 mg/dL",
                    technician_name="Sam Carter",
                    reported_at=now - timedelta(days=1),
                ),
                LabTestOrder(
                    order_code="LAB-3002",
                    patient_mrn="MRN-1002",
                    patient_name="James Chen",
                    doctor_employee_id="DOC-202",
                    doctor_name="Dr. Marcus Webb",
                    appointment_code="APT-24002",
                    test_name="Troponin-I & CBC",
                    test_category="Emergency Diagnostics",
                    fee=Decimal("900.00"),
                    payment_method="card",
                    payment_status="paid",
                    invoice_number="INV-9002",
                    status="sample_collected",
                    technician_name="Sam Carter",
                ),
            ]
        )

        invoices = [
            Invoice(
                invoice_number="INV-9001",
                patient_mrn="MRN-1005",
                patient_name="Elena Kowalski",
                appointment_code="APT-24005",
                reference_summary="APT-24005",
                invoice_type="appointment",
                payment_method="cash",
                currency="INR",
                amount=Decimal("800.00"),
                tax=Decimal("0.00"),
                amount_paid=Decimal("800.00"),
                status="paid",
                due_at=(now - timedelta(days=1)).date(),
                paid_at=now - timedelta(days=2),
                line_items=[{"item": "Cardiology consult (offline)", "ref": "APT-24005", "amount": "800.00"}],
            ),
            Invoice(
                invoice_number="INV-9002",
                patient_mrn="MRN-1002",
                patient_name="James Chen",
                appointment_code="LAB-3002",
                reference_summary="LAB-3002",
                invoice_type="lab",
                payment_method="card",
                currency="INR",
                amount=Decimal("900.00"),
                amount_paid=Decimal("900.00"),
                status="paid",
                paid_at=now - timedelta(hours=1),
                line_items=[{"item": "Troponin-I & CBC", "ref": "LAB-3002", "amount": "900.00"}],
            ),
            Invoice(
                invoice_number="INV-9004",
                patient_mrn="MRN-1001",
                patient_name="Aisha Rahman",
                appointment_code="DISP-7001",
                reference_summary="DISP-7001",
                invoice_type="medicine",
                payment_method="upi",
                currency="INR",
                amount=Decimal("80.00"),
                discount=Decimal("4.00"),
                amount_paid=Decimal("76.00"),
                status="paid",
                paid_at=now - timedelta(hours=3),
                line_items=[{"item": "Paracetamol 500mg x2", "ref": "DISP-7001", "amount": "76.00"}],
            ),
            Invoice(
                invoice_number="INV-9005",
                patient_mrn="MRN-1001",
                patient_name="Aisha Rahman",
                appointment_code="LAB-3001",
                reference_summary="LAB-3001",
                invoice_type="lab",
                payment_method="upi",
                currency="INR",
                amount=Decimal("650.00"),
                amount_paid=Decimal("650.00"),
                status="paid",
                paid_at=now - timedelta(days=1),
                line_items=[{"item": "Lipid Profile & ECG Panel", "ref": "LAB-3001", "amount": "650.00"}],
            ),
            Invoice(
                invoice_number="INV-9003",
                patient_mrn="MRN-1001",
                patient_name="Aisha Rahman",
                appointment_code="APT-24001",
                reference_summary="APT-24001",
                invoice_type="appointment",
                payment_method="upi",
                currency="INR",
                amount=Decimal("800.00"),
                amount_paid=Decimal("800.00"),
                status="paid",
                paid_at=now - timedelta(hours=4),
                line_items=[{"item": "Dr. Priya Nair (online consultation)", "ref": "APT-24001", "amount": "800.00"}],
            ),
        ]
        Invoice.objects.bulk_create(invoices)

        staff_records = [
            StaffMember(
                user=admin_user,
                employee_id="EMP-001",
                first_name="Platform",
                last_name="Admin",
                gender="Other",
                role="admin",
                department="Administration",
                phone="+919876500001",
                email="admin@medeepovi.example",
                base_salary=Decimal("95000.00"),
            ),
            StaffMember(
                user=dr_priya_user,
                employee_id="DOC-201",
                first_name="Priya",
                last_name="Nair",
                gender="Female",
                role="doctor",
                department="Heart Center",
                specialty="Cardiology",
                phone="+919876502001",
                email="p.nair@medeepovi.example",
                base_salary=Decimal("145000.00"),
            ),
            StaffMember(
                user=dr_marcus_user,
                employee_id="DOC-202",
                first_name="Marcus",
                last_name="Webb",
                gender="Male",
                role="doctor",
                department="ER",
                specialty="Emergency Medicine",
                phone="+919876502002",
                email="m.webb@medeepovi.example",
                base_salary=Decimal("132000.00"),
            ),
            StaffMember(
                user=receptionist_user,
                employee_id="EMP-301",
                first_name="Maya",
                last_name="Lin",
                gender="Female",
                role="receptionist",
                department="Front Desk",
                phone="+919876503001",
                email="frontdesk@medeepovi.example",
                base_salary=Decimal("28000.00"),
            ),
            StaffMember(
                user=pharmacist_user,
                employee_id="EMP-302",
                first_name="Rohan",
                last_name="Verma",
                gender="Male",
                role="pharmacist",
                department="Pharmacy",
                phone="+919876504001",
                email="pharmacy@medeepovi.example",
                base_salary=Decimal("42000.00"),
            ),
            StaffMember(
                user=hr_user,
                employee_id="EMP-303",
                first_name="Elena",
                last_name="Brooks",
                gender="Female",
                role="hr",
                department="Human Resources",
                phone="+919876505001",
                email="hr@medeepovi.example",
                base_salary=Decimal("55000.00"),
            ),
            StaffMember(
                user=lab_user,
                employee_id="EMP-304",
                first_name="Sam",
                last_name="Carter",
                gender="Male",
                role="lab_assistant",
                department="Diagnostics Lab",
                phone="+919876506001",
                email="lab@medeepovi.example",
                base_salary=Decimal("32000.00"),
            ),
            StaffMember(
                employee_id="EMP-305",
                first_name="Clara",
                last_name="Joseph",
                gender="Female",
                role="nurse",
                department="ICU",
                phone="+919876507001",
                email="c.joseph@medeepovi.example",
                base_salary=Decimal("36000.00"),
            ),
            StaffMember(
                employee_id="EMP-306",
                first_name="Victor",
                last_name="Reyes",
                gender="Male",
                role="worker",
                department="Facility & Support",
                phone="+919876508001",
                base_salary=Decimal("20000.00"),
            ),
        ]
        StaffMember.objects.bulk_create(staff_records)

        dr_staff = StaffMember.objects.get(employee_id="DOC-201")
        nurse_staff = StaffMember.objects.get(employee_id="EMP-305")
        recep_staff = StaffMember.objects.get(employee_id="EMP-301")

        SalaryRecord.objects.create(
            staff=dr_staff,
            pay_month=today.strftime("%Y-%m"),
            base_amount=dr_staff.base_salary,
            bonus=Decimal("5000.00"),
            payment_status="paid",
            paid_on=today,
        )
        SalaryRecord.objects.create(
            staff=nurse_staff,
            pay_month=today.strftime("%Y-%m"),
            base_amount=nurse_staff.base_salary,
            bonus=Decimal("2000.00"),
            payment_status="pending",
        )
        LeaveRequest.objects.create(
            staff=nurse_staff,
            leave_type="annual",
            start_date=today + timedelta(days=5),
            end_date=today + timedelta(days=7),
            reason="Family travel",
            status="pending",
        )
        for s in (dr_staff, recep_staff, nurse_staff):
            AttendanceRecord.objects.create(
                staff=s,
                date=today,
                status="present",
                check_in=time(8, 55),
                remarks="Checked in on time",
            )
        HRActivity.objects.create(
            staff=nurse_staff,
            activity_type="training",
            title="Annual ICU Emergency Drill",
            description="Completed ACLS refresher certification.",
            recorded_by="hr_manager",
        )

        Notification.objects.bulk_create(
            [
                Notification(
                    recipient="aisha.rahman@example.com",
                    channel="email",
                    subject="Appointment reminder — APT-24001",
                    body="Your online cardiology follow-up is scheduled.",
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
            ]
        )

        self.stdout.write(self.style.SUCCESS("Demo Medeepovi HMS data and role accounts seeded."))
