 # appointment/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('list/', views.AppointmentListView.as_view(), name='appointment-list'),
    path('create/', views.AppointmentCreateView.as_view(), name='appointment-create'),
    path('<int:pk>/', views.AppointmentRetrieveView.as_view(), name='appointment-detail'),
    path('<int:pk>/update/', views.AppointmentUpdateView.as_view(), name='appointment-update'),
    path('<int:pk>/delete/', views.AppointmentDeleteView.as_view(), name='appointment-delete'),
    path('patient/<int:patient_id>/', views.PatientAppointmentListView.as_view(), name='patient-appointments'),
    path('dashboard/', views.doctor_dashboard_summary, name='doctor-dashboard-summary'),
    path('consultations/today/',views.consultations_today, name='consultations-today'),
    # CRÉNEAUX DISPONIBLES
    path('available-slots/', views.get_available_slots, name='available-slots'),
    path('consultation/<int:appointment_id>/', views.open_consultation, name='open-consultation'),
    path('save-medical-record/', views.save_medical_record, name='save-medical-record'),
    path('<int:pk>/finish/', views.finish_appointment, name='finish-appointment'),
    path('patients/<int:patient_id>/history/', views.patient_history, name='patient-history'),
    path('check-availability/', views.check_appointment_availability, name='check-availability'),

]

