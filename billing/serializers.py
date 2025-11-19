from rest_framework import serializers
from .models import Invoice, InvoiceItem, Facture
from accounts.models import Patient
from accounts.serializers import PatientSerializer
from clinique.serializers import CliniqueSerializer

# SÉRIALISEUR POUR L'ANCIEN MODÈLE (pour votre collègue)
class FactureSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    receptionniste_name = serializers.CharField(source='receptionniste.get_full_name', read_only=True)

    class Meta:
        model = Facture
        fields = '__all__'

# SÉRIALISEURS POUR LE NOUVEAU MODÈLE (pour votre implémentation)
class InvoiceItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoiceItem
        fields = ['id', 'description', 'quantity', 'unit_price', 'total_price']
        read_only_fields = ['total_price']

class InvoiceSerializer(serializers.ModelSerializer):
    # Champs en lecture seule pour l'affichage
    patient_details = PatientSerializer(source='patient', read_only=True)
    clinique_details = CliniqueSerializer(source='clinique', read_only=True)
    issued_by_name = serializers.CharField(source='issued_by.get_full_name', read_only=True)
    items = InvoiceItemSerializer(many=True, read_only=True)
    
    # Champs pour l'écriture
    patient_id = serializers.PrimaryKeyRelatedField(
        queryset=Patient.objects.all(),
        source='patient', 
        write_only=True
    )
    
    # Propriétés calculées
    is_overdue = serializers.BooleanField(read_only=True)
    days_overdue = serializers.IntegerField(read_only=True)

    class Meta:
        model = Invoice
        fields = [
            'id', 'numero', 'patient_id', 'patient_details', 
            'clinique', 'clinique_details', 'issued_by', 'issued_by_name',
            'date_emission', 'date_echeance', 'payment_date', 'montant_ht', 
            'tva', 'tax_amount', 'montant_ttc', 'status', 
            'payment_method', 'notes', 'terms', 'is_overdue', 'days_overdue',
            'items', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'numero', 'tax_amount', 'montant_ttc', 'clinique',
            'created_at', 'updated_at', 'is_overdue', 'days_overdue'
        ]

    def validate_date_echeance(self, value):
        """Valide que la date d'échéance est après la date d'émission"""
        if 'date_emission' in self.initial_data:
            date_emission = serializers.DateField().to_internal_value(self.initial_data['date_emission'])
            if value < date_emission:
                raise serializers.ValidationError("La date d'échéance doit être après la date d'émission.")
        return value

class InvoiceCreateSerializer(serializers.ModelSerializer):
    items = InvoiceItemSerializer(many=True)

    class Meta:
        model = Invoice
        fields = [
            'patient', 'date_emission', 'date_echeance', 'montant_ht', 'tva',
            'notes', 'terms', 'items'
        ]

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        invoice = Invoice.objects.create(**validated_data)
        
        for item_data in items_data:
            InvoiceItem.objects.create(invoice=invoice, **item_data)
        
        return invoice

class InvoiceSummarySerializer(serializers.Serializer):
    """Sérialiseur pour les statistiques financières"""
    period = serializers.CharField()
    total_invoices = serializers.IntegerField()
    total_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    paid_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    overdue_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    average_invoice = serializers.DecimalField(max_digits=10, decimal_places=2)