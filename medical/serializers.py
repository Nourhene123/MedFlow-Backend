from rest_framework import serializers
from .models import MedicalRecord, MedicalFile

class MedicalRecordSerializer(serializers.ModelSerializer):
    medecin_name = serializers.CharField(source='medecin.get_full_name', read_only=True, allow_null=True)
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    clinique_name = serializers.CharField(source='clinique.name', read_only=True)

    class Meta:
        model = MedicalRecord
        fields = '__all__'
        read_only_fields = ['clinique', 'created_at', 'updated_at']

class MedicalRecordSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicalRecord
        fields = [
            'poids', 'taille', 'tension', 'temperature',
            'heart_rate', 'spo2', 'glycemia',
            'diagnostic', 'traitement', 'ordonnance', 'notes'
        ]

class MedicalFileSerializer(serializers.ModelSerializer):
    patient_id = serializers.IntegerField(source='patient.id', read_only=True)
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    patient_email = serializers.EmailField(source='patient.email', read_only=True)
    patient_phone = serializers.CharField(source='patient.phone', read_only=True, allow_blank=True)
    clinique_name = serializers.CharField(source='clinique.name', read_only=True, allow_null=True)

    class Meta:
        model = MedicalFile
        fields = [
            'id', 'patient_id', 'patient_name', 'patient_email', 'patient_phone',
            'clinique', 'clinique_name',
            'allergies', 'antecedents_familiaux', 'antecedents_personnels',
            'traitements_en_cours', 'notes_importantes',
            'updated_by', 'created_at', 'updated_at'
        ]
        read_only_fields = ['patient_id', 'patient_name', 'patient_email', 'patient_phone', 'clinique', 'clinique_name', 'updated_by', 'created_at', 'updated_at']