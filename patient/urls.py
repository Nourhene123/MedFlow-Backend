from django.urls import path
from .views import (
    PatientAppointmentsView,
    PatientDoctorsView,
    PatientOrdonnancesView,
    PatientInvoicesView,
    PatientProfileView,
    PatientDoctorAssignView,
)


urlpatterns = [
    path('appointments/', PatientAppointmentsView.as_view(), name='patient_appointments'),
    path('doctors/', PatientDoctorsView.as_view(), name='patient_doctors'),
    path('doctors/assign/', PatientDoctorAssignView.as_view(), name='patient_assign_doctor'),
    path('analyses/', PatientOrdonnancesView.as_view(), name='patient_analyses'),
    path('invoices/', PatientInvoicesView.as_view(), name='patient_invoices'),
    path('profile/', PatientProfileView.as_view(), name='patient_profile'),
]
