from rest_framework import serializers
from .models import Invoice, Facture

class InvoiceSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    issued_by_name = serializers.CharField(source='issued_by.get_full_name', read_only=True, allow_null=True)
    clinique_name = serializers.CharField(source='clinique.name', read_only=True)

    class Meta:
        model = Invoice
        fields = '__all__'
        read_only_fields = ['numero', 'montant_ttc', 'clinique', 'created_at', 'updated_at']

class FactureSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    consultation_info = serializers.CharField(source='consultation.__str__', read_only=True)
    receptionniste_name = serializers.CharField(source='receptionniste.get_full_name', read_only=True, allow_null=True)

    class Meta:
        model = Facture
        fields = '__all__'
        read_only_fields = ['created_at']