from django.urls import path
from .views import (
    # Consultations
    ConsultationListView,
    ConsultationDetailView,
    ConsultationUpdateView,
    ConsultationCancelView,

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
    # ─── CONSULTATIONS ─────────────────────────────────────
    path('consultations/list/', ConsultationListView.as_view(), name='list_consultations'),
    path('consultations/<int:pk>/', ConsultationDetailView.as_view(), name='detail_consultation'),
    path('consultations/<int:pk>/update/', ConsultationUpdateView.as_view(), name='update_consultation'),
    path('consultations/<int:pk>/cancel/', ConsultationCancelView.as_view(), name='cancel_consultation'),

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