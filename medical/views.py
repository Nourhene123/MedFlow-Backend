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
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_from_consultation(request):
    appointment_id = request.data.get('appointment_id') or request.data.get('appointment')
    ordonnance_text = request.data.get('ordonnance', '').strip()

    if not appointment_id:
        return Response({"error": "appointment_id est requis"}, status=status.HTTP_400_BAD_REQUEST)

    # Vérifier que c'est bien le médecin du RDV
    try:
        appointment = Appointment.objects.select_related(
            'medecin', 'medical_record', 'patient', 'clinique'
        ).get(id=appointment_id, medecin__user_ptr=request.user)
    except Appointment.DoesNotExist:
        return Response({"error": "Consultation introuvable ou accès refusé"}, status=status.HTTP_404_NOT_FOUND)

    # Créer ou récupérer le MedicalRecord
    if not appointment.medical_record:
        medical_record = MedicalRecord.objects.create(
            patient=appointment.patient,
            medecin=appointment.medecin,
            clinique=appointment.clinique,
            _current_appointment=appointment  # On passe l'appointment dans le contexte
        )
        appointment.medical_record = medical_record
        appointment.save(update_fields=['medical_record'])
    else:
        medical_record = appointment.medical_record
        # On passe l'appointment pour le save() personnalisé
        medical_record._current_appointment = appointment

    # Mettre à jour uniquement l'ordonnance
    if ordonnance_text:
        medical_record.ordonnance = ordonnance_text
        medical_record.save()
    else:
        return Response({"error": "L'ordonnance ne peut pas être vide"}, status=status.HTTP_400_BAD_REQUEST)

    return Response({
        "success": true,
        "message": "Ordonnance enregistrée avec succès",
        "ordonnance": medical_record.ordonnance,
        "appointment_id": appointment.id
    }, status=status.HTTP_200_OK)