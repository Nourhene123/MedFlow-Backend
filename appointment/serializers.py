# appointment/serializers.py
from rest_framework import serializers
from .models import Appointment
from medical.models import MedicalRecord

from accounts.models import Patient, Medecin
from accounts.serializers import PatientSerializer, MedecinSerializer


class AppointmentSerializer(serializers.ModelSerializer):
    # === LECTURE : Afficher les objets complets ===
    patient = PatientSerializer(read_only=True)
    medecin = MedecinSerializer(read_only=True)

    # === ÉCRITURE : Recevoir les IDs ===
    patient_id = serializers.PrimaryKeyRelatedField(
        queryset=Patient.objects.all(),
        source='patient',
        write_only=True  # UNIQUEMENT pour POST/PUT
    )
    medecin_id = serializers.PrimaryKeyRelatedField(
        queryset=Medecin.objects.all(),
        source='medecin',
        write_only=True  # UNIQUEMENT pour POST/PUT
    )

    # === CHAMPS CALCULÉS ===
    clinique_name = serializers.CharField(source='clinique.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    invoice_status = serializers.SerializerMethodField()
    is_paid = serializers.SerializerMethodField()

    def get_invoice_status(self, obj):
        invoice = getattr(obj, 'invoice', None)
        return getattr(invoice, 'status', None)

    def get_is_paid(self, obj):
        invoice = getattr(obj, 'invoice', None)
        return bool(invoice and getattr(invoice, 'status', '').upper() == 'PAYEE')

    class Meta:
        model = Appointment
        fields = [
            'id',
            'patient', 'patient_id',
            'medecin', 'medecin_id',
            'date', 'status', 'status_display',
            'motif', 'notes',
            'clinique', 'clinique_name',
            'created_at',
            'invoice_status', 'is_paid'
        ]
        read_only_fields = ['clinique', 'created_at', 'clinique_name', 'status_display', 'invoice_status', 'is_paid']


class MedicalRecordSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicalRecord
        fields = [
            'poids', 'taille', 'tension', 'temperature',
            'heart_rate', 'spo2', 'glycemia',
            'diagnostic', 'traitement', 'ordonnance', 'notes'
        ]


class AppointmentHistorySerializer(serializers.ModelSerializer):
    medecin_name = serializers.SerializerMethodField()
    medical_record = MedicalRecordSummarySerializer(read_only=True)

    class Meta:
        model = Appointment
        fields = ['id', 'date', 'motif', 'medecin_name', 'medical_record']

    def get_medecin_name(self, obj):
        medecin = getattr(obj, 'medecin', None)
        if medecin:
            return medecin.get_full_name()
        return None