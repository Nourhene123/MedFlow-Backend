# appointment/views.py
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status, serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from accounts.models import Patient, Medecin, Receptionniste
from accounts.permissions import HasEnumPermission
from accounts.models import PermissionEnum
from .models import Appointment, DoctorAvailability
from .serializers import AppointmentSerializer
from datetime import datetime, timedelta, time


# === LISTE DES RDV (RÉCEPTIONNISTE / MANAGER) ===
class AppointmentListView(generics.ListAPIView):
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]
    pagination_class = None  # Pagination manuelle

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_APPOINTMENTS.value

    def get_queryset(self):
        user = self.request.user
        queryset = Appointment.objects.select_related('patient', 'medecin', 'clinique')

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
        serializer.save(clinique=medecin.clinique)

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


# === RDV PAR MÉDECIN ===
class DoctorAppointmentListView(generics.ListAPIView):
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_APPOINTMENTS.value

    def get_queryset(self):
        medecin_id = self.kwargs['medecin_id']
        medecin = get_object_or_404(Medecin, id=medecin_id)
        user = self.request.user

        if user.user_type == 'MANAGER':
            if medecin.clinique not in user.cliniques_administrees.all():
                return Appointment.objects.none()
        elif user.user_type == 'RECEPTIONIST':
            try:
                recep = Receptionniste.objects.get(user_ptr=user)
                if medecin.clinique != recep.clinique:
                    return Appointment.objects.none()
            except Receptionniste.DoesNotExist:
                return Appointment.objects.none()
        else:
            return Appointment.objects.none()

        return Appointment.objects.filter(medecin=medecin).order_by('-date')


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