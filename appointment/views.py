# appointment/views.py
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status, serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from accounts.models import Patient, Medecin, Receptionniste, PermissionEnum
from accounts.permissions import HasEnumPermission
from .models import Appointment, DoctorAvailability
from .serializers import AppointmentSerializer, AppointmentHistorySerializer
from datetime import datetime, timedelta, time, date
from .serializers import AppointmentSerializer
from medical.models import MedicalRecord, MedicalFile
import jwt
from django.conf import settings


# === LISTE DES RDV (RÉCEPTIONNISTE / MANAGER) ===
class AppointmentListView(generics.ListAPIView):
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]
    pagination_class = None  # Pagination manuelle

    def required_permission(self):
        user = getattr(self.request, 'user', None)
        print(f"DEBUG: user={user}, user_type={getattr(user, 'user_type', None) if user else None}")
        if user and getattr(user, 'user_type', None) in ['DOCTOR', 'RECEPTIONIST']:
            print("DEBUG: Doctor or Receptionist detected - no permission required")
            return None
        required_perm = PermissionEnum.MANAGE_APPOINTMENTS.value
        print(f"DEBUG: Required permission: {required_perm}")
        print(f"DEBUG: User permissions: {getattr(user, 'permissions', None) if user else None}")
        return required_perm

    def get_queryset(self):
        user = self.request.user
        queryset = Appointment.objects.select_related('patient', 'medecin', 'clinique','invoice')

        # RÉCEPTIONNISTE : SA CLINIQUE
        if user.user_type == 'RECEPTIONIST':
            try:
                recep = Receptionniste.objects.get(user_ptr=user)
                if not recep.clinique:
                    return Appointment.objects.none()
                queryset = queryset.filter(clinique=recep.clinique)
            except Receptionniste.DoesNotExist:
                return Appointment.objects.none()

        # MANAGER : SES CLINIQUES
        elif user.user_type == 'MANAGER':
            cliniques = user.cliniques_administrees.all()
            if not cliniques.exists():
                return Appointment.objects.none()
            queryset = queryset.filter(clinique__in=cliniques)
        # DOCTEUR : SES RDV UNIQUEMENT
        elif user.user_type == 'DOCTOR':
            queryset = queryset.filter(medecin=user)
        else:
            return Appointment.objects.none()

        # FILTRES
        search = self.request.GET.get('search', '').strip()
        date = self.request.GET.get('date', '')
        status_filter = self.request.GET.get('status', '')

        if search:
            queryset = queryset.filter(
                Q(patient__firstname__icontains=search) |
                Q(patient__lastname__icontains=search) |
                Q(motif__icontains=search)
            )
        if date:
            queryset = queryset.filter(date__date=date)
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        return queryset.order_by('-date')

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = int(request.GET.get('page', 1))
        limit = int(request.GET.get('limit', 10))
        start = (page - 1) * limit
        total = queryset.count()
        results = queryset[start:start + limit]
        serializer = self.get_serializer(results, many=True)

        return Response({
            'count': total,
            'results': serializer.data,
            'page': page,
            'pages': (total + limit - 1) // limit
        })

class AppointmentCreateView(generics.CreateAPIView):
    queryset = Appointment.objects.all()
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        medecin = serializer.validated_data['medecin']
        appointment = serializer.save(clinique=medecin.clinique)
        
        # Create a default invoice for the appointment
        from billing.models import Invoice
        from decimal import Decimal
        
        # Try to get the doctor's consultation fee, default to 0 if not set
        default_amount = getattr(medecin, 'consultation_fee', Decimal('0'))
        
        # Create the invoice
        Invoice.objects.create(
            appointment=appointment,
            patient=appointment.patient,
            issued_by=self.request.user,
            clinique=appointment.clinique,
            montant_ht=default_amount,
            status='PENDING',
            description=f"Facture pour la consultation du {appointment.date.strftime('%d/%m/%Y')} avec Dr. {medecin.get_full_name()}",
            tva=20.0  # Default TVA rate of 20%
        )
        appointment.refresh_from_db()

# === DÉTAIL, MISE À JOUR, SUPPRESSION ===
class AppointmentRetrieveView(generics.RetrieveAPIView):
    queryset = Appointment.objects.select_related('patient', 'medecin', 'clinique')
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_APPOINTMENTS.value


class AppointmentUpdateView(generics.UpdateAPIView):
    queryset = Appointment.objects.select_related('patient', 'medecin', 'clinique')
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_APPOINTMENTS.value

    def perform_update(self, serializer):
        medecin = serializer.validated_data.get('medecin', serializer.instance.medecin)
        patient = serializer.validated_data.get('patient', serializer.instance.patient)

        if patient.clinique != medecin.clinique:
            raise serializers.ValidationError(
                "Le patient et le médecin doivent être dans la même clinique."
            )

        serializer.save(clinique=medecin.clinique)


class AppointmentDeleteView(generics.DestroyAPIView):
    queryset = Appointment.objects.all()
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_APPOINTMENTS.value


# === RDV PAR PATIENT ===
class PatientAppointmentListView(generics.ListAPIView):
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_APPOINTMENTS.value

    def get_queryset(self):
        patient_id = self.kwargs['patient_id']
        patient = get_object_or_404(Patient, id=patient_id)
        user = self.request.user

        if user.user_type == 'MANAGER':
            if patient.clinique not in user.cliniques_administrees.all():
                return Appointment.objects.none()
        elif user.user_type == 'RECEPTIONIST':
            try:
                recep = Receptionniste.objects.get(user_ptr=user)
                if patient.clinique != recep.clinique:
                    return Appointment.objects.none()
            except Receptionniste.DoesNotExist:
                return Appointment.objects.none()
        else:
            return Appointment.objects.none()

        return Appointment.objects.filter(patient=patient).order_by('-date')





# === CRÉNEAUX DISPONIBLES (AVEC PAUSE DÉJEUNER) ===
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_available_slots(request):
    medecin_id = request.query_params.get('medecin')
    date_str = request.query_params.get('date')

    if not medecin_id or not date_str:
        return Response({'error': 'Paramètres manquants'}, status=400)

    try:
        date = datetime.strptime(date_str, '%Y-%m-%d').date()
        day_of_week = date.weekday()
    except ValueError:
        return Response({'error': 'Format de date invalide (YYYY-MM-DD)'}, status=400)

    availabilities = DoctorAvailability.objects.filter(
        medecin_id=medecin_id,
        day_of_week=day_of_week,
        is_active=True
    )

    if not availabilities.exists():
        return Response({'slots': []})

    slots = []
    LUNCH_START = time(12, 0)
    LUNCH_END = time(14, 0)

    for avail in availabilities:
        start_dt = datetime.combine(date, avail.start_time)
        end_dt = datetime.combine(date, avail.end_time)
        current = start_dt

        while current + timedelta(minutes=avail.duration_per_slot) <= end_dt:
            slot_end = current + timedelta(minutes=avail.duration_per_slot)

            # Ignorer si chevauche pause déjeuner
            if slot_end.time() > LUNCH_START and current.time() < LUNCH_END:
                current = max(current, datetime.combine(date, LUNCH_END))
                continue

            # Vérifier si déjà pris
            if not Appointment.objects.filter(
                medecin_id=medecin_id,
                date__gte=current,
                date__lt=slot_end
            ).exists():
                slots.append({
                    'time': current.isoformat(),
                    'label': current.strftime('%H:%M')
                })

            current += timedelta(minutes=avail.duration_per_slot)

    # Trier par heure
    slots.sort(key=lambda x: x['time'])
    return Response({'slots': slots})
@api_view(['GET'])
def doctor_agenda_view(request):
    token = request.GET.get('token')
    if not token:
        return Response({'error': 'Token manquant'}, status=400)

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
        user_id = payload['user_id']
        user_type = payload.get('user_type')

        if user_type != 'DOCTOR':
            return Response({'error': 'Accès refusé'}, status=403)

        # Récupérer les RDV du médecin
        appointments = Appointment.objects.filter(medecin_id=user_id).select_related('patient')
        serializer = AppointmentSerializer(appointments, many=True)
        return Response(serializer.data)

    except jwt.ExpiredSignatureError:
        return Response({'error': 'Token expiré'}, status=401)
    except jwt.InvalidTokenError:
        return Response({'error': 'Token invalide'}, status=401)
    except Exception as e:
        return Response({'error': str(e)}, status=500)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def doctor_dashboard_summary(request):
    if request.user.user_type != 'DOCTOR':
        return Response({'detail': "Accès réservé aux médecins"}, status=status.HTTP_403_FORBIDDEN)

    try:
        medecin = Medecin.objects.get(id=request.user.id)
    except Medecin.DoesNotExist:
        return Response({'detail': "Profil médecin introuvable"}, status=status.HTTP_403_FORBIDDEN)

    today = date.today()

    today_consultations = Appointment.objects.filter(
        medecin=medecin,
        date__date=today
    ).count()

    total_patients = (
        Appointment.objects
        .filter(medecin=medecin)
        .values('patient_id')
        .distinct()
        .count()
    )

    pending_prescriptions = Appointment.objects.filter(
        medecin=medecin,
        status='PROGRAMME'
    ).filter(
        Q(medical_record__isnull=True) |
        Q(medical_record__ordonnance__isnull=True) |
        Q(medical_record__ordonnance__exact='')
    ).count()

    active_treatments = MedicalRecord.objects.filter(
        medecin=medecin
    ).exclude(
        Q(traitement__isnull=True) | Q(traitement__exact='')
    ).count()

    return Response({
        "today_consultations": today_consultations,
        "total_patients": total_patients,
        "pending_prescriptions": pending_prescriptions,
        "active_treatments": active_treatments,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def consultations_today(request):
    try:
        medecin = Medecin.objects.get(id=request.user.id)
    except Medecin.DoesNotExist:
        return Response({'error': 'Accès réservé aux médecins'}, status=403)

    today = date.today()
    appointments = Appointment.objects.filter(
        medecin=medecin,
        date__date=today
    ).select_related('patient').order_by('date')

    data = []
    for a in appointments:
        data.append({
            "id": a.id,
            "patient_name": f"{a.patient.firstname} {a.patient.lastname}",
            "date": a.date.isoformat(),
            "status": a.status,
            "patient": {"id": a.patient.id}
        })
    return Response(data)



@api_view(['GET'])
@permission_classes([IsAuthenticated])
def open_consultation(request, appointment_id):
    user = request.user

    if user.user_type != 'DOCTOR':
        return Response({"error": "Accès réservé aux médecins"}, status=403)

    try:
        medecin = Medecin.objects.get(id=user.id)
    except Medecin.DoesNotExist:
        return Response({"error": "Profil médecin introuvable"}, status=403)

    # On charge juste 'patient' et 'medical_record'
    appointment = get_object_or_404(
        Appointment.objects.select_related('patient', 'medical_record'),
        id=appointment_id,
        medecin=medecin
    )

    patient = appointment.patient  # C'est déjà un objet Patient → tous les champs sont là !
    medical_file = getattr(patient, 'medical_file', None)

    return Response({
        "appointment": {
            "id": appointment.id,
            "date": appointment.date.isoformat(),
            "motif": appointment.motif or "",
            "status": appointment.status
        },
        "patient": {
            "id": patient.id,
            "firstname": patient.firstname or "",
            "lastname": patient.lastname or "",
        },
        "patient_profile": {  # On renvoie les infos directement depuis Patient
            "allergies": getattr(patient, 'allergies', '') or "Aucune connue",
            "chronic_conditions": getattr(patient, 'chronic_conditions', '') or "Aucun",
            "medications": getattr(patient, 'medications', '') or "Aucun",
            "blood_type": patient.blood_type or "",
            "emergency_contact": patient.emergency_contact or "",
            "insurance_provider": patient.insurance_provider or "",
            "insurance_number": patient.insurance_number or "",
        },
        "medical_file": medical_file and {
            "allergies": medical_file.allergies or "",
            "antecedents_familiaux": medical_file.antecedents_familiaux or "",
            "antecedents_personnels": medical_file.antecedents_personnels or "",
            "traitements_en_cours": medical_file.traitements_en_cours or "",
            "notes_importantes": medical_file.notes_importantes or "",
        } or None,
        "medical_record": appointment.medical_record and {
            "diagnostic": appointment.medical_record.diagnostic or "",
            "traitement": appointment.medical_record.traitement or "",
            "ordonnance": appointment.medical_record.ordonnance or "",
            "notes": appointment.medical_record.notes or "",
            "poids": appointment.medical_record.poids or "",
            "taille": appointment.medical_record.taille or "",
            "tension": appointment.medical_record.tension or "",
            "temperature": appointment.medical_record.temperature or "",
            "heart_rate": appointment.medical_record.heart_rate or "",
            "spo2": appointment.medical_record.spo2 or "",
            "glycemia": appointment.medical_record.glycemia or "",
        } or None
    })
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def save_medical_record(request):

    appointment_id = request.data.get('appointment')
    if not appointment_id:
        return Response({'error': 'appointment requis'}, status=400)

    try:
        appointment = Appointment.objects.select_related(
            'patient', 'medecin', 'clinique', 'medical_record'
        ).get(id=appointment_id, medecin__id=request.user.id)  # On cherche par medecin.id
    except Appointment.DoesNotExist:
        return Response({'error': 'RDV introuvable ou accès refusé'}, status=404)

    # Récupérer l'instance Medecin (pas User)
    try:
        medecin_instance = Medecin.objects.get(id=request.user.id)
    except Medecin.DoesNotExist:
        return Response({'error': 'Profil médecin introuvable'}, status=403)

    # Créer ou récupérer le MedicalRecord
    if appointment.medical_record:
        medical_record = appointment.medical_record
    else:
        medical_record = MedicalRecord.objects.create(
            patient=appointment.patient,
            medecin=medecin_instance,  # Medecin instance, PAS User !
            clinique=appointment.clinique,
        )
        appointment.medical_record = medical_record
        appointment.save(update_fields=['medical_record'])

    # Mise à jour des champs
    updated = False
    for field in ['diagnostic', 'traitement', 'ordonnance', 'notes', 'poids', 'taille', 'tension', 'temperature', 'heart_rate', 'spo2', 'glycemia']:
        if field in request.data:
            value = request.data[field] if request.data[field] not in [None, ''] else ''
            if getattr(medical_record, field) != value:
                setattr(medical_record, field, value)
                updated = True

    if updated:
        medical_record.save()

    # Ensure patient has an up-to-date medical file when the consultation ends
    medical_file, _ = MedicalFile.objects.get_or_create(
        patient=appointment.patient,
        defaults={'clinique': appointment.clinique}
    )

    medical_file_updates = {}

    if medical_file.clinique_id is None and appointment.clinique_id:
        medical_file_updates['clinique'] = appointment.clinique

    # Allow explicit overrides from request payload
    if 'notes_importantes' in request.data:
        medical_file_updates['notes_importantes'] = request.data.get('notes_importantes', '')
    elif medical_record.notes:
        medical_file_updates['notes_importantes'] = medical_record.notes

    if 'traitements_en_cours' in request.data:
        medical_file_updates['traitements_en_cours'] = request.data.get('traitements_en_cours', '')
    elif medical_record.traitement:
        medical_file_updates['traitements_en_cours'] = medical_record.traitement

    for field in ['allergies', 'antecedents_familiaux', 'antecedents_personnels']:
        if field in request.data:
            medical_file_updates[field] = request.data.get(field, '')

    if medical_file_updates:
        for field, value in medical_file_updates.items():
            setattr(medical_file, field, value)
        medical_file.updated_by = medecin_instance
        medical_file.save()

    return Response({
        "success": True,
        "message": "Consultation terminée avec succès !"
    })
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def finish_appointment(request, pk):
    try:
        appointment = Appointment.objects.get(id=pk, doctor=request.user)
        if appointment.status != "PROGRAMME":
            return Response({"detail": "Cette consultation n'est pas en cours."}, status=status.HTTP_400_BAD_REQUEST)
        
        appointment.status = "TERMINE"
        appointment.save()
        
        return Response({"detail": "Consultation terminée avec succès"}, status=status.HTTP_200_OK)
    except Appointment.DoesNotExist:
        return Response({"detail": "Consultation introuvable"}, status=status.HTTP_404_NOT_FOUND)
# Version plus propre avec serializer
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def patient_history(request, patient_id):
    user = request.user

    if user.user_type != 'DOCTOR':
        return Response({'detail': "Accès réservé aux médecins"}, status=status.HTTP_403_FORBIDDEN)

    appointments = Appointment.objects.filter(
        patient_id=patient_id,
        medecin_id=user.id,
        status='TERMINE'
    ).select_related('medical_record', 'medecin').order_by('-date')

    serializer = AppointmentHistorySerializer(appointments, many=True)
    return Response(serializer.data)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def check_appointment_availability(request):
    """Vérifie s'il existe déjà un rendez-vous sur le créneau demandé.

    Paramètres requis (query string) :
    - doctor_id : ID du médecin
    - date_time : datetime ISO (ex: 2025-12-01T14:30:00)
    - duration  : durée en minutes (optionnel, défaut 30)
    """
    doctor_id = request.GET.get('doctor_id')
    date_time_str = request.GET.get('date_time')
    duration = int(request.GET.get('duration', 30))

    if not doctor_id or not date_time_str:
        return Response(
            {'error': 'Les paramètres doctor_id et date_time sont obligatoires'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        doctor = Medecin.objects.get(id=doctor_id)
        requested_datetime = timezone.make_aware(datetime.fromisoformat(date_time_str))
    except (Medecin.DoesNotExist, ValueError, TypeError):
        return Response(
            {'error': 'ID de médecin invalide ou format de date incorrect'},
            status=status.HTTP_400_BAD_REQUEST
        )

    end_datetime = requested_datetime + timedelta(minutes=duration)

    overlapping_appointments = Appointment.objects.filter(
        medecin=doctor,
        date__lt=end_datetime,
        date__gte=requested_datetime,
        status__in=['PROGRAMME', 'CONFIRME']
    ).exists()

    return Response({
        'available': not overlapping_appointments,
        'message': 'Créneau déjà réservé' if overlapping_appointments else 'Créneau disponible'
    })