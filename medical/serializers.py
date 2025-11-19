from rest_framework import serializers
from .models import MedicalRecord, Consultation, Ordonnance, Traitement, Medicament
from accounts.models import Medecin, Patient
from accounts.serializers import MedecinSerializer, PatientSerializer
from appointment.models import Appointment
from appointment.serializers import AppointmentSerializer
from billing.models import Invoice
from billing.serializers import InvoiceSerializer
from clinique.models import Clinique
from clinique.serializers import CliniqueSerializer

class MedicalRecordSerializer(serializers.ModelSerializer):
    medecin_name = serializers.CharField(source='medecin.get_full_name', read_only=True, allow_null=True)
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    clinique_name = serializers.CharField(source='clinique.name', read_only=True)

    class Meta:
        model = MedicalRecord
        fields = '__all__'
        read_only_fields = ['clinique', 'created_at', 'updated_at']


# ─── CONSULTATIONS ─────────────────────────────────────
class ConsultationListSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    medecin_name = serializers.CharField(source='medecin.get_full_name', read_only=True)
    traitements = serializers.StringRelatedField(many=True, read_only=True)
    ordonnance_exists = serializers.SerializerMethodField()

    class Meta:
        model = Consultation
        fields = [
            'id', 'patient_name', 'medecin_name', 'date', 'status',
            'duration_minutes', 'room_number', 'ordonnance_exists', 'traitements'
        ]

    def get_ordonnance_exists(self, obj):
        return hasattr(obj, 'ordonnance')


# AJOUTE CECI : ConsultationDetailSerializer
class ConsultationDetailSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    medecin_name = serializers.CharField(source='medecin.get_full_name', read_only=True)
    patient_email = serializers.EmailField(source='patient.email', read_only=True)
    medecin_email = serializers.EmailField(source='medecin.email', read_only=True)
    traitements = serializers.StringRelatedField(many=True)
    ordonnance = serializers.SerializerMethodField()

    class Meta:
        model = Consultation
        fields = [
            'id', 'patient_name', 'patient_email', 'medecin_name', 'medecin_email',
            'date', 'status', 'duration_minutes', 'room_number',
            'notes', 'symptoms', 'diagnosis', 'traitements', 'ordonnance'
        ]

    def get_ordonnance(self, obj):
        if hasattr(obj, 'ordonnance'):
            return {
                'id': obj.ordonnance.id,
                'content': obj.ordonnance.content,
                'pdf_url': obj.ordonnance.pdf_url,
                'valid_until': obj.ordonnance.valid_until,
                'created_at': obj.ordonnance.created_at,
            }
        return None


class ConsultationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Consultation
        fields = [
            'patient', 'medecin', 'traitements', 'date', 'notes', 
            'symptoms', 'diagnosis', 'duration_minutes', 'room_number'
        ]
    
    def create(self, validated_data):
        traitements = validated_data.pop('traitements', [])
        consultation = Consultation.objects.create(**validated_data)
        if traitements:
            consultation.traitements.set(traitements)
        return consultation


# ─── ORDONNANCE ───────────────────────────────────────
class MedicamentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Medicament
        fields = '__all__'


class OrdonnanceSerializer(serializers.ModelSerializer):
    medicaments = MedicamentSerializer(many=True, read_only=True)

    class Meta:
        model = Ordonnance
        fields = '__all__'


# ─── TRAITEMENT ───────────────────────────────────────
class TraitementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Traitement
        fields = '__all__'