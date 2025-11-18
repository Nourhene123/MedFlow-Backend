from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from .models import MedicalRecord, Consultation, Ordonnance, Traitement, Medicament
from .serializers import MedicalRecordSerializer
from accounts.permissions import HasEnumPermission
from accounts.models import PermissionEnum, Patient
from .serializers import (
    ConsultationListSerializer, ConsultationDetailSerializer,
    OrdonnanceSerializer, TraitementSerializer, MedicamentSerializer
)
from accounts.permissions import IsPatientUserType
from accounts.models import Medecin, Patient
from medical.models import MedicalRecord, Consultation, Ordonnance, Traitement, Medicament
from medical.serializers import MedicalRecordSerializer, ConsultationListSerializer, ConsultationDetailSerializer, OrdonnanceSerializer, TraitementSerializer, MedicamentSerializer
from accounts.permissions import HasEnumPermission
from accounts.models import PermissionEnum
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

# === LISTE ===
class MedicalRecordListView(generics.ListAPIView):
    serializer_class = MedicalRecordSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'MANAGER':
            return MedicalRecord.objects.filter(clinique__in=user.cliniques_administrees.all())
        return MedicalRecord.objects.filter(clinique=user.clinique)

    def get_required_permission_for_action(self):
        return PermissionEnum.VIEW_MEDICAL_RECORDS.value


# === CRÉER ===
class MedicalRecordCreateView(generics.CreateAPIView):
    queryset = MedicalRecord.objects.all()
    serializer_class = MedicalRecordSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.VIEW_MEDICAL_RECORDS.value

    def perform_create(self, serializer):
        serializer.save(medecin=self.request.user if self.request.user.user_type == 'DOCTOR' else None)


# === DÉTAIL ===
class MedicalRecordRetrieveView(generics.RetrieveAPIView):
    queryset = MedicalRecord.objects.all()
    serializer_class = MedicalRecordSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.VIEW_MEDICAL_RECORDS.value


# === MISE À JOUR ===
class MedicalRecordUpdateView(generics.UpdateAPIView):
    queryset = MedicalRecord.objects.all()
    serializer_class = MedicalRecordSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.VIEW_MEDICAL_RECORDS.value


# === SUPPRIMER ===
class MedicalRecordDeleteView(generics.DestroyAPIView):
    queryset = MedicalRecord.objects.all()
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.VIEW_MEDICAL_RECORDS.value


# === BONUS : Dossiers par patient ===
class PatientMedicalRecordListView(generics.ListAPIView):
    serializer_class = MedicalRecordSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_queryset(self):
        patient_id = self.kwargs['patient_id']
        patient = get_object_or_404(Patient, id=patient_id)

        user = self.request.user
        if user.user_type == 'MANAGER':
            if patient.clinique not in user.cliniques_administrees.all():
                return MedicalRecord.objects.none()
        else:
            if patient.clinique != user.clinique:
                return MedicalRecord.objects.none()

        return MedicalRecord.objects.filter(patient=patient).order_by('-date')

    def get_required_permission_for_action(self):
        return PermissionEnum.VIEW_MEDICAL_RECORDS.value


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
