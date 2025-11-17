from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from .models import MedicalRecord
from .serializers import MedicalRecordSerializer
from accounts.permissions import HasEnumPermission
from accounts.models import PermissionEnum, Patient,Medecin
from rest_framework.decorators import api_view, permission_classes
from appointment.models import Appointment
from django.utils import timezone
from datetime import date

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
