from rest_framework import serializers
from .models import MedicalRecord

class MedicalRecordSerializer(serializers.ModelSerializer):
    medecin_name = serializers.CharField(source='medecin.get_full_name', read_only=True, allow_null=True)
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    clinique_name = serializers.CharField(source='clinique.name', read_only=True)

    class Meta:
        model = MedicalRecord
        fields = '__all__'
        read_only_fields = ['clinique', 'created_at', 'updated_at']