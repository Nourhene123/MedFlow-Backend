# appointment/serializers.py
from rest_framework import serializers
from .models import Appointment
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

    class Meta:
        model = Appointment
        fields = [
            'id',
            'patient', 'patient_id',
            'medecin', 'medecin_id',
            'date', 'status', 'status_display',
            'motif', 'notes',
            'clinique', 'clinique_name',
            'created_at'
        ]
        read_only_fields = ['clinique', 'created_at', 'clinique_name', 'status_display']