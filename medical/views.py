from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.core.exceptions import PermissionDenied
from .models import MedicalRecord, MedicalFile
from .serializers import MedicalRecordSerializer, MedicalFileSerializer
from accounts.permissions import HasEnumPermission
from accounts.models import PermissionEnum, Patient, Medecin, Receptionniste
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


class MedicalRecordCreateView(generics.CreateAPIView):
    queryset = MedicalRecord.objects.all()
    serializer_class = MedicalRecordSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.VIEW_MEDICAL_RECORDS.value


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


class MedicalFileDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _ensure_access(self, patient: Patient):
        user = self.request.user
        if getattr(user, 'is_superuser', False) or user.user_type == 'ADMIN':
            return
        if user.user_type == 'MANAGER':
            if not user.cliniques_administrees.filter(id=patient.clinique_id).exists():
                raise PermissionDenied("Patient hors de votre périmètre")
        elif user.user_type == 'DOCTOR':
            if user.clinique_id != patient.clinique_id:
                raise PermissionDenied("Patient hors de votre clinique")
        elif user.user_type == 'RECEPTIONIST':
            try:
                recep = Receptionniste.objects.get(user_ptr=user)
            except Receptionniste.DoesNotExist:
                raise PermissionDenied("Profil réceptionniste introuvable")
            if recep.clinique_id != patient.clinique_id:
                raise PermissionDenied("Patient hors de votre clinique")
        else:
            raise PermissionDenied("Accès réservé au personnel médical")

    def get_object(self, patient_id: int) -> MedicalFile:
        patient = get_object_or_404(Patient, id=patient_id)
        self._ensure_access(patient)
        medical_file, _ = MedicalFile.objects.get_or_create(
            patient=patient,
            defaults={'clinique': patient.clinique}
        )
        return medical_file

    def get(self, request, patient_id: int):
        medical_file = self.get_object(patient_id)
        return Response(MedicalFileSerializer(medical_file).data)

    def patch(self, request, patient_id: int):
        medical_file = self.get_object(patient_id)
        user = request.user
        allowed_receptionist_fields = {
            'allergies',
            'antecedents_familiaux',
            'antecedents_personnels',
            'traitements_en_cours',
            'notes_importantes',
        }

        if user.user_type == 'RECEPTIONIST':
            disallowed = set(request.data.keys()) - allowed_receptionist_fields
            if disallowed:
                raise PermissionDenied(
                    "Les réceptionnistes ne peuvent modifier que les informations générales de la fiche médicale"
                )
        elif user.user_type not in ['DOCTOR', 'MANAGER', 'ADMIN'] and not getattr(user, 'is_superuser', False):
            raise PermissionDenied("Seuls les médecins ou managers peuvent mettre à jour la fiche médicale")

        serializer = MedicalFileSerializer(medical_file, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated_file = serializer.save()

        if user.user_type == 'DOCTOR':
            try:
                medecin = Medecin.objects.get(pk=user.id)
            except Medecin.DoesNotExist:
                medecin = None
            updated_file.updated_by = medecin
        updated_file.save(update_fields=[
            'allergies', 'antecedents_familiaux', 'antecedents_personnels',
            'traitements_en_cours', 'notes_importantes', 'updated_by', 'updated_at'
        ])

        return Response(MedicalFileSerializer(updated_file).data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def latest_medical_record(request, patient_id):
    user = request.user

    if user.user_type != 'DOCTOR':
        return Response({'detail': "Accès réservé aux médecins"}, status=status.HTTP_403_FORBIDDEN)

    patient = get_object_or_404(Patient, id=patient_id)
    if patient.clinique_id != getattr(user, 'clinique_id', None):
        return Response({'detail': "Patient hors de votre clinique"}, status=status.HTTP_403_FORBIDDEN)

    record = (
        MedicalRecord.objects
        .filter(patient_id=patient_id, medecin_id=user.id)
        .select_related('medecin', 'patient', 'clinique')
        .order_by('-date')
        .first()
    )

    if not record:
        return Response({'detail': "Aucun dossier médical trouvé"}, status=status.HTTP_404_NOT_FOUND)

    serializer = MedicalRecordSerializer(record)
    return Response(serializer.data)

