# medical/urls.py
from django.urls import path
from .views import (
    MedicalRecordListView,
    MedicalRecordCreateView,
    MedicalRecordRetrieveView,
    MedicalRecordUpdateView,
    MedicalRecordDeleteView,
    PatientMedicalRecordListView,
    create_from_consultation,
)

urlpatterns = [
    path('list/', MedicalRecordListView.as_view(), name='list_medical_records'),
    path('create/', MedicalRecordCreateView.as_view(), name='create_medical_record'),
    path('<int:pk>/', MedicalRecordRetrieveView.as_view(), name='retrieve_medical_record'),
    path('<int:pk>/update/', MedicalRecordUpdateView.as_view(), name='update_medical_record'),
    path('<int:pk>/delete/', MedicalRecordDeleteView.as_view(), name='delete_medical_record'),
    path('create-from-consultation/', create_from_consultation, name='create-ordonnance-from-consultation'),
    path('patient/<int:patient_id>/', PatientMedicalRecordListView.as_view(), name='patient_medical_records'),
]