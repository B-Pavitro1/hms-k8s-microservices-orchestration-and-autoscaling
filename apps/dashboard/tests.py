from datetime import date, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.utils import timezone

from apps.appointments.models import Appointment
from apps.billing.models import Invoice
from apps.doctors.models import Doctor
from apps.hr.models import AttendanceRecord, HRActivity, LeaveRequest, SalaryRecord, StaffMember
from apps.lab.models import LabTestOrder
from apps.patients.models import Patient
from apps.pharmacy.models import Medicine, MedicineDispense


class RoleModuleTests(TestCase):
    def setUp(self):
        self.client = Client()
        User = get_user_model()

        self.admin_user = User.objects.create_superuser("adm", "adm@example.com", "AdminPass!123")
        self.patient_user = User.objects.create_user("pat1", "pat1@example.com", "PatPass!123")
        self.patient2_user = User.objects.create_user("pat2", "pat2@example.com", "PatPass!123")
        self.doctor_user = User.objects.create_user("doc1", "doc1@example.com", "DocPass!123", is_staff=True)
        self.recep_user = User.objects.create_user("rec1", "rec1@example.com", "RecPass!123", is_staff=True)
        self.pharma_user = User.objects.create_user("pha1", "pha1@example.com", "PhaPass!123", is_staff=True)
        self.hr_user = User.objects.create_user("hr1", "hr1@example.com", "HrPass!123", is_staff=True)

        self.patient = Patient.objects.create(
            user=self.patient_user,
            patient_type="OP",
            first_name="Alice",
            last_name="Pat",
            gender="Female",
            date_of_birth=date(1995, 5, 5),
            phone="9876543210",
            blood_type="O+",
        )
        self.other_patient = Patient.objects.create(
            user=self.patient2_user,
            patient_type="IP",
            first_name="Bob",
            last_name="Other",
            gender="Male",
            date_of_birth=date(1988, 2, 2),
            phone="9876543211",
            blood_type="A+",
        )
        self.doctor = Doctor.objects.create(
            user=self.doctor_user,
            first_name="Priya",
            last_name="Nair",
            gender="Female",
            specialty="Cardiology",
            department="Heart",
            phone="9876543220",
            consultation_fee=Decimal("800.00"),
            shift_start=time(9, 0),
            shift_end=time(17, 0),
        )

        StaffMember.objects.create(
            user=self.doctor_user,
            employee_id=self.doctor.employee_id,
            first_name="Priya",
            last_name="Nair",
            gender="Female",
            role="doctor",
            phone="9876543220",
        )
        StaffMember.objects.create(
            user=self.recep_user, first_name="Maya", last_name="Rec", gender="Female", role="receptionist", phone="9876543230"
        )
        StaffMember.objects.create(
            user=self.pharma_user, first_name="Rohan", last_name="Pha", gender="Male", role="pharmacist", phone="9876543240"
        )
        StaffMember.objects.create(
            user=self.hr_user, first_name="Elena", last_name="HR", gender="Female", role="hr", phone="9876543250"
        )

    def test_ascending_auto_ids_and_phone_prefix(self):
        self.assertEqual(self.patient.mrn, "MRN-1001")
        self.assertEqual(self.patient.ip_op_id, "OP-1001")
        self.assertEqual(self.patient.phone, "+919876543210")
        self.assertEqual(self.other_patient.mrn, "MRN-1002")
        self.assertEqual(self.other_patient.ip_op_id, "IP-1001")
        self.assertEqual(self.doctor.employee_id, "DOC-201")

        emp_ids = list(
            StaffMember.objects.filter(employee_id__startswith="EMP-")
            .order_by("employee_id")
            .values_list("employee_id", flat=True)
        )
        self.assertEqual(emp_ids, ["EMP-301", "EMP-302", "EMP-303"])

    def test_clean_ui_and_medeepovi_branding(self):
        login_resp = self.client.get("/login/")
        self.assertEqual(login_resp.status_code, 200)
        self.assertContains(login_resp, "Medeepovi HMS")
        self.assertNotContains(login_resp, "Admin@12345")
        self.assertNotContains(login_resp, "demo-hint")

        self.client.force_login(self.admin_user)
        home_resp = self.client.get("/")
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, "Medeepovi HMS")
        self.assertContains(home_resp, "₹")
        self.assertNotContains(home_resp, "topbar-actions")
        self.assertNotContains(home_resp, "Python · Django · MySQL · Kubernetes")
        self.assertNotContains(home_resp, "/orchestration/")
        self.assertNotContains(home_resp, "Django Admin")

        for url in [
            "/",
            "/portal/patient/",
            "/portal/doctor/",
            "/portal/receptionist/",
            "/portal/pharmacist/",
            "/portal/hr/",
            "/portal/lab/",
        ]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Admin denied on {url}")

    def test_healthz_and_metrics_auth(self):
        self.assertEqual(self.client.get("/healthz").status_code, 200)
        self.client.force_login(self.admin_user)
        self.assertEqual(self.client.get("/metrics").status_code, 200)

    def test_patient_portal_booking_and_isolation(self):
        self.client.force_login(self.patient_user)
        self.assertEqual(self.client.get("/portal/hr/").status_code, 403)
        self.assertEqual(self.client.get("/portal/pharmacist/").status_code, 403)

        dt = (timezone.now() + timedelta(days=1)).replace(hour=11, minute=0).strftime("%Y-%m-%dT%H:%M")
        resp = self.client.post(
            "/portal/patient/",
            {
                "doctor_employee_id": self.doctor.employee_id,
                "consultation_mode": "online",
                "priority": "routine",
                "scheduled_at": dt,
                "reason": "Chest checkup",
            },
        )
        self.assertEqual(resp.status_code, 302)
        appt = Appointment.objects.get(patient_mrn=self.patient.mrn, booked_by_role="patient")
        self.assertEqual(appt.confirmation_code, "APT-24001")

        other_inv = Invoice.objects.create(
            patient_mrn=self.other_patient.mrn,
            patient_name=self.other_patient.full_name,
            amount=Decimal("500.00"),
        )
        self.assertEqual(self.client.get(f"/invoices/{other_inv.invoice_number}/").status_code, 403)

    def test_doctor_sees_belonging_patients_and_prescribes(self):
        appt = Appointment.objects.create(
            patient_mrn=self.patient.mrn,
            patient_name=self.patient.full_name,
            doctor_employee_id=self.doctor.employee_id,
            doctor_name=self.doctor.full_name,
            scheduled_at=timezone.now() + timedelta(hours=2),
            booked_by_role="patient",
        )
        self.client.force_login(self.doctor_user)
        resp = self.client.get("/portal/doctor/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.patient.full_name)
        self.assertContains(resp, "Female")

        self.client.post(
            "/portal/doctor/",
            {
                "action": "update_consultation",
                "confirmation_code": appt.confirmation_code,
                "status": "completed",
                "diagnosis": "Mild viral fever",
                "prescription_summary": "Paracetamol 500mg",
                "order_lab_test": "CBC Panel",
            },
        )
        appt.refresh_from_db()
        self.assertEqual(appt.status, "completed")
        self.assertTrue(LabTestOrder.objects.filter(patient_mrn=self.patient.mrn, test_name="CBC Panel").exists())

    def test_receptionist_patient_phone_gender_and_multi_select_lab_tests(self):
        self.client.force_login(self.recep_user)

        # Reject invalid phone not having 10 digits
        bad_resp = self.client.post(
            "/portal/receptionist/",
            {
                "action": "create_patient",
                "patient_type": "IP",
                "first_name": "Bad",
                "last_name": "Phone",
                "gender": "Male",
                "phone": "12345",
                "address": "10 Main St",
                "blood_type": "B+",
                "date_of_birth": "1992-01-15",
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertContains(bad_resp, "10 digits")

        self.client.post(
            "/portal/receptionist/",
            {
                "action": "create_patient",
                "patient_type": "IP",
                "first_name": "Kiran",
                "last_name": "Rao",
                "gender": "Male",
                "phone": "9988776655",
                "email": "",
                "address": "10 MG Road",
                "blood_type": "B+",
                "date_of_birth": "1992-01-15",
            },
        )
        new_pat = Patient.objects.get(first_name="Kiran", last_name="Rao")
        self.assertEqual(new_pat.ip_op_id, "IP-1002")
        self.assertEqual(new_pat.mrn, "MRN-1003")
        self.assertEqual(new_pat.gender, "Male")
        self.assertEqual(new_pat.phone, "+919988776655")

        self.client.post(
            "/portal/receptionist/",
            {
                "action": "book_lab_test",
                "patient_mrn": new_pat.mrn,
                "lab_tests": ["CBC", "LIPID"],
                "payment_method": "card",
            },
        )
        orders = list(LabTestOrder.objects.filter(patient_mrn=new_pat.mrn).order_by("order_code"))
        self.assertEqual(len(orders), 2)
        self.assertEqual([o.order_code for o in orders], ["LAB-3001", "LAB-3002"])

        inv = Invoice.objects.get(patient_mrn=new_pat.mrn, invoice_type="lab")
        self.assertEqual(inv.currency, "INR")
        self.assertEqual(inv.amount_paid, Decimal("1000.00"))
        self.assertIn("LAB-3001", inv.reference_summary)
        self.assertIn("LAB-3002", inv.reference_summary)
        self.assertIn("Complete Blood Count (CBC)", inv.item_names_display)
        self.assertIn("Lipid Profile", inv.item_names_display)

        inv_page = self.client.get(f"/invoices/{inv.invoice_number}/")
        self.assertContains(inv_page, "LAB-3001")
        self.assertContains(inv_page, "₹1000.00")

    def test_pharmacist_multi_select_dispense_and_invoice_details(self):
        self.client.force_login(self.pharma_user)
        exp = (timezone.localdate() + timedelta(days=90)).isoformat()
        self.client.post(
            "/portal/pharmacist/",
            {
                "action": "add_medicine",
                "name": "Amoxicillin 500mg",
                "unit_price": "200.00",
                "discount_percent": "10.00",
                "stock_quantity": "15",
                "expiry_date": exp,
            },
        )
        self.client.post(
            "/portal/pharmacist/",
            {
                "action": "add_medicine",
                "name": "Paracetamol 500mg",
                "unit_price": "40.00",
                "discount_percent": "0.00",
                "stock_quantity": "20",
                "expiry_date": exp,
            },
        )
        m1 = Medicine.objects.get(name="Amoxicillin 500mg")
        m2 = Medicine.objects.get(name="Paracetamol 500mg")
        self.assertEqual(m1.sku, "MED-101")
        self.assertEqual(m2.sku, "MED-102")

        self.client.post(
            "/portal/pharmacist/",
            {
                "action": "dispense_medicine",
                "patient_mrn": self.patient.mrn,
                "medicine_ids": [str(m1.id), str(m2.id)],
                f"qty_{m1.id}": "2",
                f"qty_{m2.id}": "3",
                "payment_method": "cash",
            },
        )
        m1.refresh_from_db()
        m2.refresh_from_db()
        self.assertEqual(m1.stock_quantity, 13)
        self.assertEqual(m2.stock_quantity, 17)

        dispenses = list(MedicineDispense.objects.filter(patient_mrn=self.patient.mrn).order_by("dispense_code"))
        self.assertEqual([d.dispense_code for d in dispenses], ["DISP-7001", "DISP-7002"])

        inv = Invoice.objects.get(patient_mrn=self.patient.mrn, invoice_type="medicine")
        self.assertEqual(inv.amount_paid, Decimal("480.00"))
        self.assertIn("DISP-7001", inv.reference_summary)
        self.assertIn("DISP-7002", inv.reference_summary)
        self.assertIn("Amoxicillin 500mg x2", inv.item_names_display)
        self.assertIn("Paracetamol 500mg x3", inv.item_names_display)

    def test_hr_crud_gender_phone_salaries_leaves_attendance_and_activities(self):
        self.client.force_login(self.hr_user)
        self.client.post(
            "/portal/hr/",
            {
                "action": "create_staff",
                "role": "nurse",
                "first_name": "Nina",
                "last_name": "Roy",
                "gender": "Female",
                "phone": "9123456789",
                "department": "ICU",
                "base_salary": "36000.00",
            },
        )
        nurse = StaffMember.objects.get(first_name="Nina", last_name="Roy")
        self.assertEqual(nurse.employee_id, "EMP-304")
        self.assertEqual(nurse.gender, "Female")
        self.assertEqual(nurse.phone, "+919123456789")

        self.client.post(
            f"/portal/hr/staff/{nurse.id}/edit/",
            {
                "first_name": "Nina",
                "last_name": "Roy",
                "gender": "Female",
                "role": "nurse",
                "phone": "9123456780",
                "department": "NICU",
                "base_salary": "38000.00",
                "employment_status": "active",
            },
        )
        nurse.refresh_from_db()
        self.assertEqual(nurse.department, "NICU")
        self.assertEqual(nurse.phone, "+919123456780")

        self.client.post(
            "/portal/hr/",
            {"action": "create_salary", "staff_id": nurse.id, "pay_month": "2026-12", "bonus": "2000.00"},
        )
        self.assertTrue(SalaryRecord.objects.filter(staff=nurse, net_amount=Decimal("40000.00")).exists())

        self.client.post(
            "/portal/hr/",
            {
                "action": "create_leave",
                "staff_id": nurse.id,
                "leave_type": "sick",
                "start_date": timezone.localdate().isoformat(),
                "end_date": timezone.localdate().isoformat(),
                "reason": "Flu",
            },
        )
        leave = LeaveRequest.objects.get(staff=nurse)
        self.client.post(
            "/portal/hr/",
            {"action": "review_leave", "leave_id": leave.id, "decision": "approved"},
        )
        leave.refresh_from_db()
        self.assertEqual(leave.status, "approved")

        self.client.post(
            "/portal/hr/",
            {"action": "mark_attendance", "staff_id": nurse.id, "status": "present"},
        )
        self.assertTrue(AttendanceRecord.objects.filter(staff=nurse, status="present").exists())

        self.client.post(
            "/portal/hr/",
            {"action": "log_activity", "staff_id": nurse.id, "activity_type": "training", "title": "NICU Safety"},
        )
        self.assertTrue(HRActivity.objects.filter(staff=nurse, title="NICU Safety").exists())

        self.client.post("/portal/hr/", {"action": "delete_staff", "staff_id": nurse.id})
        self.assertFalse(StaffMember.objects.filter(pk=nurse.id).exists())
