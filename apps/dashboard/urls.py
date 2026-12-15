from django.urls import path

from apps.dashboard import (
    views,
    views_doctor,
    views_hr,
    views_lab,
    views_patient,
    views_pharmacist,
    views_receptionist,
)

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.patient_register_view, name="register"),
    path("", views.home, name="home"),
    path("patients/", views.patients_list, name="patients"),
    path("patients/<str:mrn>/", views.patient_detail, name="patient-detail"),
    path("doctors/", views.doctors_list, name="doctors"),
    path("appointments/", views.appointments_list, name="appointments"),
    path("appointments/new/", views.appointment_create, name="appointment-create"),
    path("billing/", views.billing_list, name="billing"),
    path("invoices/<str:invoice_number>/", views.invoice_detail, name="invoice-detail"),
    path("notifications/", views.notifications_list, name="notifications"),
    path("portal/patient/", views_patient.patient_portal, name="patient-portal"),
    path("portal/doctor/", views_doctor.doctor_portal, name="doctor-portal"),
    path("portal/receptionist/", views_receptionist.receptionist_portal, name="receptionist-portal"),
    path("portal/pharmacist/", views_pharmacist.pharmacist_portal, name="pharmacist-portal"),
    path("portal/hr/", views_hr.hr_portal, name="hr-portal"),
    path("portal/hr/staff/<int:staff_id>/edit/", views_hr.hr_staff_edit, name="hr-staff-edit"),
    path("portal/lab/", views_lab.lab_portal, name="lab-portal"),
    path("portal/staff/", views.staff_portal, name="staff-portal"),
]
