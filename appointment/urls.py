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
    path('consultations/today/',views.consultations_today, name='consultations-today'),
    path('dashboard/', views.doctor_dashboard, name='doctor-dashboard'),
    # CRÉNEAUX DISPONIBLES
    path('available-slots/', views.get_available_slots, name='available-slots'),
]