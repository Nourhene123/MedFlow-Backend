# medical/views.py
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from .models import Consultation, Ordonnance, Traitement, Medicament
from .serializers import (
    ConsultationListSerializer, ConsultationDetailSerializer,
    OrdonnanceSerializer, TraitementSerializer, MedicamentSerializer
)

# ─── PERMISSION CUSTOM ────────────────────────────────
class ManagerPermission(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.user_type == 'MANAGER'

# ─── CONSULTATIONS ─────────────────────────────────────
class ConsultationListView(generics.ListAPIView):
    serializer_class = ConsultationListSerializer
    permission_classes = [ManagerPermission]

    def get_queryset(self):
        clinic_ids = self.request.user.clinics.values_list('id', flat=True)
        return Consultation.objects.filter(medecin__clinic__id__in=clinic_ids)

class ConsultationDetailView(generics.RetrieveAPIView):
    serializer_class = ConsultationDetailSerializer
    permission_classes = [ManagerPermission]
    lookup_field = 'pk'

    def get_queryset(self):
        clinic_ids = self.request.user.clinics.values_list('id', flat=True)
        return Consultation.objects.filter(medecin__clinic__id__in=clinic_ids)

class ConsultationUpdateView(generics.UpdateAPIView):
    serializer_class = ConsultationDetailSerializer
    permission_classes = [ManagerPermission]
    lookup_field = 'pk'

    def get_queryset(self):
        clinic_ids = self.request.user.clinics.values_list('id', flat=True)
        return Consultation.objects.filter(medecin__clinic__id__in=clinic_ids)

class ConsultationCancelView(generics.UpdateAPIView):
    permission_classes = [ManagerPermission]

    def patch(self, request, pk):
        consultation = get_object_or_404(
            Consultation.objects.filter(
                medecin__clinic__in=request.user.clinics.all()
            ), pk=pk
        )
        consultation.status = 'CANCELLED'
        consultation.save()
        return Response({"detail": "Consultation annulée."})


# ─── ORDONNANCES ───────────────────────────────────────
class OrdonnanceDetailView(generics.RetrieveAPIView):
    serializer_class = OrdonnanceSerializer
    permission_classes = [ManagerPermission]
    lookup_field = 'pk'

    def get_queryset(self):
        clinic_ids = self.request.user.clinics.values_list('id', flat=True)
        return Ordonnance.objects.filter(consultation__medecin__clinic__id__in=clinic_ids)

class OrdonnanceCreateView(generics.CreateAPIView):
    serializer_class = OrdonnanceSerializer
    permission_classes = [ManagerPermission]

    def perform_create(self, serializer):
        consultation = get_object_or_404(
            Consultation, id=self.kwargs['consultation_id'],
            medecin__clinic__in=self.request.user.clinics.all()
        )
        serializer.save(consultation=consultation)


# ─── TRAITEMENTS ───────────────────────────────────────
class TraitementListView(generics.ListAPIView):
    queryset = Traitement.objects.all()
    serializer_class = TraitementSerializer
    permission_classes = [ManagerPermission]

class TraitementCreateView(generics.CreateAPIView):
    queryset = Traitement.objects.all()
    serializer_class = TraitementSerializer
    permission_classes = [ManagerPermission]

class TraitementUpdateView(generics.UpdateAPIView):
    queryset = Traitement.objects.all()
    serializer_class = TraitementSerializer
    permission_classes = [ManagerPermission]
    lookup_field = 'pk'

class TraitementDeleteView(generics.DestroyAPIView):
    queryset = Traitement.objects.all()
    permission_classes = [ManagerPermission]
    lookup_field = 'pk'


# ─── MÉDICAMENTS ───────────────────────────────────────
class MedicamentCreateView(generics.CreateAPIView):
    serializer_class = MedicamentSerializer
    permission_classes = [ManagerPermission]

    def perform_create(self, serializer):
        ordonnance = get_object_or_404(
            Ordonnance, id=self.kwargs['ordonnance_id'],
            consultation__medecin__clinic__in=self.request.user.clinics.all()
        )
        serializer.save(ordonnance=ordonnance)

class MedicamentUpdateView(generics.UpdateAPIView):
    serializer_class = MedicamentSerializer
    permission_classes = [ManagerPermission]
    lookup_field = 'pk'

    def get_queryset(self):
        clinic_ids = self.request.user.clinics.values_list('id', flat=True)
        return Medicament.objects.filter(ordonnance__consultation__medecin__clinic__id__in=clinic_ids)

class MedicamentDeleteView(generics.DestroyAPIView):
    permission_classes = [ManagerPermission]
    lookup_field = 'pk'

    def get_queryset(self):
        clinic_ids = self.request.user.clinics.values_list('id', flat=True)
        return Medicament.objects.filter(ordonnance__consultation__medecin__clinic__id__in=clinic_ids)