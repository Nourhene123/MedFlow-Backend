# medical/urls.py
from django.urls import path
from .views import (
    MedicalRecordListView,
    MedicalRecordCreateView,
    MedicalRecordRetrieveView,
    MedicalRecordUpdateView,
    MedicalRecordDeleteView,
    PatientMedicalRecordListView,
    # Consultations
    ConsultationListView,
    ConsultationCreateView,
    ConsultationDetailView,
    ConsultationUpdateView,
    ConsultationCancelView,
    ConsultationCompleteView,

    # Ordonnances
    OrdonnanceDetailView,
    OrdonnanceCreateView,

    # Traitements
    TraitementListView,
    TraitementCreateView,
    TraitementUpdateView,
    TraitementDeleteView,

    # Médicaments
    MedicamentCreateView,
    MedicamentUpdateView,
    MedicamentDeleteView, 
)

urlpatterns = [
    path('list/', MedicalRecordListView.as_view(), name='list_medical_records'),
    path('create/', MedicalRecordCreateView.as_view(), name='create_medical_record'),
    path('<int:pk>/', MedicalRecordRetrieveView.as_view(), name='retrieve_medical_record'),
    path('<int:pk>/update/', MedicalRecordUpdateView.as_view(), name='update_medical_record'),
    path('<int:pk>/delete/', MedicalRecordDeleteView.as_view(), name='delete_medical_record'),
    path('patient/<int:patient_id>/', PatientMedicalRecordListView.as_view(), name='patient_medical_records'),
    # ─── CONSULTATIONS ─────────────────────────────────────
    path('consultations/list/', ConsultationListView.as_view(), name='list_consultations'),
    path('consultations/create/', ConsultationCreateView.as_view(), name='create_consultation'),
    path('consultations/<int:pk>/', ConsultationDetailView.as_view(), name='detail_consultation'),
    path('consultations/<int:pk>/update/', ConsultationUpdateView.as_view(), name='update_consultation'),
    path('consultations/<int:pk>/cancel/', ConsultationCancelView.as_view(), name='cancel_consultation'),
    path('consultations/<int:pk>/complete/', ConsultationCompleteView.as_view(), name='complete_consultation'),

    # ─── ORDONNANCES ───────────────────────────────────────
    path('ordonnances/<int:pk>/', OrdonnanceDetailView.as_view(), name='detail_ordonnance'),
    path('consultations/<int:consultation_id>/create-ordonnance/', OrdonnanceCreateView.as_view(), name='create_ordonnance'),

    # ─── TRAITEMENTS ───────────────────────────────────────
    path('traitements/list/', TraitementListView.as_view(), name='list_traitements'),
    path('traitements/create/', TraitementCreateView.as_view(), name='create_traitement'),
    path('traitements/<int:pk>/update/', TraitementUpdateView.as_view(), name='update_traitement'),
    path('traitements/<int:pk>/delete/', TraitementDeleteView.as_view(), name='delete_traitement'),

    # ─── MÉDICAMENTS (lié à ordonnance) ────────────────────
    path('ordonnances/<int:ordonnance_id>/medicaments/create/', MedicamentCreateView.as_view(), name='create_medicament'),
    path('medicaments/<int:pk>/update/', MedicamentUpdateView.as_view(), name='update_medicament'),
    path('medicaments/<int:pk>/delete/', MedicamentDeleteView.as_view(), name='delete_medicament'),
]