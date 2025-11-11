from django.shortcuts import render
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from accounts.permissions import IsPatientUserType
from accounts.models import Patient, Medecin
from medical.models import Consultation, Ordonnance, FicheMedicale
from billing.models import Facture
from .serializers import (
    PatientAppointmentSerializer,
    PatientDoctorSerializer,
    PatientOrdonnanceSerializer,
    PatientProfileSerializer,
    FactureSerializer,
)

# Create your views here.

# ─── PATIENT PORTAL ENDPOINTS ───────────────────────────
class PatientMixin:
    permission_classes = [IsAuthenticated, IsPatientUserType]

    def get_patient(self) -> Patient:
        return Patient.objects.select_related('fiche_medicale').get(pk=self.request.user.pk)


class PatientAppointmentsView(PatientMixin, generics.ListAPIView):
    serializer_class = PatientAppointmentSerializer

    def get_queryset(self):
        return (
            Consultation.objects
            .filter(patient_id=self.request.user.id)
            .select_related('medecin', 'medecin__clinique')
            .order_by('-date')
        )


class PatientDoctorsView(PatientMixin, generics.ListAPIView):
    serializer_class = PatientDoctorSerializer

    def get_queryset(self):
        return (
            Medecin.objects
            .filter(consultations__patient_id=self.request.user.id)
            .select_related('clinique')
            .distinct()
            .order_by('lastname', 'firstname')
        )


class PatientOrdonnancesView(PatientMixin, generics.ListAPIView):
    serializer_class = PatientOrdonnanceSerializer

    def get_queryset(self):
        return (
            Ordonnance.objects
            .filter(consultation__patient_id=self.request.user.id)
            .select_related('consultation__medecin', 'consultation__medecin__clinique')
            .order_by('-created_at')
        )


class PatientInvoicesView(PatientMixin, generics.ListAPIView):
    serializer_class = FactureSerializer

    def get_queryset(self):
        return (
            Facture.objects
            .filter(patient_id=self.request.user.id)
            .select_related('consultation__medecin')
            .order_by('-created_at')
        )


class PatientProfileView(PatientMixin, generics.RetrieveAPIView):
    serializer_class = PatientProfileSerializer

    def get_object(self):
        return Patient.objects.select_related('fiche_medicale').get(pk=self.request.user.pk)