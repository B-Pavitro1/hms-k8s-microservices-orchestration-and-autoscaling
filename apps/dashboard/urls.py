from django.urls import path

from apps.dashboard import views

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("", views.home, name="home"),
    path("orchestration/", views.orchestration, name="orchestration"),
    path("architecture/", views.architecture, name="architecture"),
    path("patients/", views.patients_list, name="patients"),
    path("patients/<str:mrn>/", views.patient_detail, name="patient-detail"),
    path("doctors/", views.doctors_list, name="doctors"),
    path("appointments/", views.appointments_list, name="appointments"),
    path("appointments/new/", views.appointment_create, name="appointment-create"),
    path("billing/", views.billing_list, name="billing"),
    path("notifications/", views.notifications_list, name="notifications"),
]
