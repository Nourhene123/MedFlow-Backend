from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import NotFound

from accounts.permissions import IsPatientUserType
from accounts.models import Patient, Medecin
from accounts.serializers import AssignDoctorSerializer
from appointment.models import Appointment
from medical.models import MedicalRecord
from billing.models import Invoice
from .serializers import (
    PatientAppointmentSerializer,
    PatientDoctorSerializer,
    PatientOrdonnanceSerializer,
    PatientProfileSerializer,
    PatientInvoiceSerializer,
)


class PatientMixin:
    permission_classes = [IsAuthenticated, IsPatientUserType]

    def get_patient(self) -> Patient:
        try:
            return Patient.objects.get(pk=self.request.user.pk)
        except Patient.DoesNotExist as exc:
            raise NotFound("Profil patient introuvable pour cet utilisateur.") from exc


class PatientAppointmentsView(PatientMixin, generics.ListAPIView):
    serializer_class = PatientAppointmentSerializer

    def get_queryset(self):
        return (
            Appointment.objects
            .filter(patient_id=self.request.user.id)
            .select_related('medecin', 'medecin__clinique')
            .order_by('-date')
        )


class PatientDoctorsView(PatientMixin, generics.ListAPIView):
    serializer_class = PatientDoctorSerializer

    def get_queryset(self):
        scope = self.request.query_params.get('scope', 'related').lower()
        base_qs = Medecin.objects.select_related('clinique').order_by('lastname', 'firstname')

        if scope == 'all':
            clinic_id = getattr(self.request.user, 'clinique_id', None)
            if clinic_id:
                base_qs = base_qs.filter(clinique_id=clinic_id)
            return base_qs.distinct()

        patient = self.get_patient()
        return (
            base_qs
            .filter(
                Q(appointments__patient_id=patient.id) |
                Q(patients__id=patient.id)
            )
            .distinct()
        )


class PatientDoctorAssignView(PatientMixin, generics.GenericAPIView):
    serializer_class = AssignDoctorSerializer

    def post(self, request):
        patient = self.get_patient()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        doctor = get_object_or_404(
            Medecin.objects.select_related('clinique'),
            pk=serializer.validated_data['doctor_id'],
            clinique=patient.clinique
        )

        patient.medecins.add(doctor)

        return Response(
            {
                "message": "Doctor assigned successfully.",
                "patient_id": patient.id,
                "doctor_id": doctor.id,
            },
            status=status.HTTP_200_OK
        )


class PatientOrdonnancesView(PatientMixin, generics.ListAPIView):
    serializer_class = PatientOrdonnanceSerializer

    def get_queryset(self):
        return (
            MedicalRecord.objects
            .filter(patient_id=self.request.user.id)
            .select_related('medecin', 'clinique')
            .order_by('-date')
        )


class PatientInvoicesView(PatientMixin, generics.ListAPIView):
    serializer_class = PatientInvoiceSerializer

    def get_queryset(self):
        return (
            Invoice.objects
            .filter(patient_id=self.request.user.id)
            .select_related('patient', 'clinique')
            .order_by('-date_emission')
        )


class PatientProfileView(PatientMixin, generics.RetrieveAPIView):
    serializer_class = PatientProfileSerializer

    def get_object(self):
        return self.get_patient()
