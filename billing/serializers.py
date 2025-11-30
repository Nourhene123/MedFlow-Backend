# billing/serializers.py - CORRECTION COMPLÈTE
from rest_framework import serializers
from decimal import Decimal
from django.utils import timezone
from .models import Invoice, InvoiceItem
from accounts.models import Patient
from clinique.models import Clinique

# ==================== SÉRIALISEURS RENOMMÉS ====================

class BillingPatientSimpleSerializer(serializers.ModelSerializer):
    """Sérialiseur simplifié pour les patients dans les factures"""
    class Meta:
        model = Patient
        fields = ['id', 'firstname', 'lastname', 'email']


class BillingCliniqueSimpleSerializer(serializers.ModelSerializer):
    """Sérialiseur simplifié pour les cliniques dans les factures"""
    nom = serializers.CharField(source='name', read_only=True)
    
    class Meta:
        model = Clinique
        fields = ['id', 'nom']


# ==================== CHAMP PERSONNALISÉ POUR DATETIME ====================

class DateTimeField(serializers.Field):
    """Champ personnalisé pour gérer les DateTime"""
    def to_representation(self, value):
        if value is None:
            return None
        # Retourne en format ISO
        return value.isoformat()
    
    def to_internal_value(self, data):
        # Si vous avez besoin de créer/mettre à jour des objets
        return super().to_internal_value(data)


# ==================== SÉRIALISEURS FACTURES CORRIGÉS ====================

class InvoiceItemSerializer(serializers.ModelSerializer):
    """Sérialiseur pour les lignes de facture"""
    montant_total_ht = serializers.SerializerMethodField()
    montant_total_ttc = serializers.SerializerMethodField()
    
    class Meta:
        model = InvoiceItem
        fields = [
            'id', 'description', 'quantite', 'prix_unitaire_ht', 
            'montant_ht', 'montant_total_ht', 'montant_total_ttc'
        ]
        read_only_fields = ['montant_ht', 'montant_total_ht', 'montant_total_ttc']
    
    def get_montant_total_ht(self, obj):
        return float(obj.quantite * obj.prix_unitaire_ht)
    
    def get_montant_total_ttc(self, obj):
        total_ht = obj.quantite * obj.prix_unitaire_ht
        tva_rate = getattr(obj.invoice, 'tva', Decimal('20.00'))
        return float(total_ht * (Decimal('1') + (tva_rate / Decimal('100'))))


class InvoiceListSerializer(serializers.ModelSerializer):
    """Sérialiseur optimisé pour la liste des factures"""
    patient = BillingPatientSimpleSerializer(read_only=True)
    clinique = BillingCliniqueSimpleSerializer(read_only=True)
    issued_by_name = serializers.CharField(source='issued_by.get_full_name', read_only=True, allow_null=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    payment_status = serializers.SerializerMethodField()
    is_overdue = serializers.SerializerMethodField()
    days_overdue = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()
    can_delete = serializers.SerializerMethodField()
    items_count = serializers.SerializerMethodField()
    
    # ✅ CORRECTION : Utiliser DateTimeField personnalisé ou SerializerMethodField
    date_emission = serializers.SerializerMethodField()
    date_echeance = serializers.SerializerMethodField()
    
    # Champs formatés pour l'affichage
    date_emission_formatted = serializers.SerializerMethodField()
    date_echeance_formatted = serializers.SerializerMethodField()
    date_emission_short = serializers.SerializerMethodField()
    date_echeance_short = serializers.SerializerMethodField()
    
    class Meta:
        model = Invoice
        fields = [
            'id', 'numero', 'patient', 'clinique', 'issued_by_name',
            'date_emission', 'date_echeance', 
            'date_emission_formatted', 'date_echeance_formatted',
            'date_emission_short', 'date_echeance_short',
            'montant_ht', 'montant_ttc', 'tva', 'description', 'status', 'status_display', 
            'payment_status', 'is_overdue', 'days_overdue', 'can_edit', 'can_delete', 'items_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['numero', 'montant_ht', 'montant_ttc', 'created_at', 'updated_at']
    
    def get_date_emission(self, obj):
        """Retourne la date d'émission en format ISO"""
        return obj.date_emission.isoformat() if obj.date_emission else None
    
    def get_date_echeance(self, obj):
        """Retourne la date d'échéance en format ISO"""
        return obj.date_echeance.isoformat() if obj.date_echeance else None
    
    def get_date_emission_formatted(self, obj):
        """Format de date et heure complet"""
        if obj.date_emission:
            return obj.date_emission.strftime('%d/%m/%Y à %H:%M')
        return None
    
    def get_date_echeance_formatted(self, obj):
        """Format de date et heure complet"""
        if obj.date_echeance:
            return obj.date_echeance.strftime('%d/%m/%Y à %H:%M')
        return None
    
    def get_date_emission_short(self, obj):
        """Format de date court"""
        if obj.date_emission:
            return obj.date_emission.strftime('%d/%m/%Y')
        return None
    
    def get_date_echeance_short(self, obj):
        """Format de date court"""
        if obj.date_echeance:
            return obj.date_echeance.strftime('%d/%m/%Y')
        return None
    
    def get_payment_status(self, obj):
        return obj.get_payment_status_display()
    
    def get_is_overdue(self, obj):
        return obj.is_overdue()
    
    def get_days_overdue(self, obj):
        return obj.get_days_overdue()
    
    def get_can_edit(self, obj):
        return obj.can_be_edited()
    
    def get_can_delete(self, obj):
        return obj.can_be_deleted()
    
    def get_items_count(self, obj):
        return obj.items.count()


class InvoiceDetailSerializer(serializers.ModelSerializer):
    """Sérialiseur détaillé pour une facture spécifique"""
    patient = BillingPatientSimpleSerializer(read_only=True)
    clinique = BillingCliniqueSimpleSerializer(read_only=True)
    issued_by_name = serializers.CharField(source='issued_by.get_full_name', read_only=True, allow_null=True)
    items = InvoiceItemSerializer(many=True, read_only=True)
    payment_status = serializers.SerializerMethodField()
    is_overdue = serializers.SerializerMethodField()
    days_overdue = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()
    can_delete = serializers.SerializerMethodField()
    total_items = serializers.SerializerMethodField()
    
    # ✅ CORRECTION : Même approche que InvoiceListSerializer
    date_emission = serializers.SerializerMethodField()
    date_echeance = serializers.SerializerMethodField()
    
    # Champs formatés
    date_emission_formatted = serializers.SerializerMethodField()
    date_echeance_formatted = serializers.SerializerMethodField()
    date_emission_short = serializers.SerializerMethodField()
    date_echeance_short = serializers.SerializerMethodField()
    
    class Meta:
        model = Invoice
        fields = '__all__'
        read_only_fields = [
            'numero', 'montant_ht', 'montant_ttc', 'clinique', 
            'created_at', 'updated_at', 'issued_by'
        ]
    
    def get_date_emission(self, obj):
        return obj.date_emission.isoformat() if obj.date_emission else None
    
    def get_date_echeance(self, obj):
        return obj.date_echeance.isoformat() if obj.date_echeance else None
    
    def get_date_emission_formatted(self, obj):
        if obj.date_emission:
            return obj.date_emission.strftime('%d/%m/%Y à %H:%M')
        return None
    
    def get_date_echeance_formatted(self, obj):
        if obj.date_echeance:
            return obj.date_echeance.strftime('%d/%m/%Y à %H:%M')
        return None
    
    def get_date_emission_short(self, obj):
        if obj.date_emission:
            return obj.date_emission.strftime('%d/%m/%Y')
        return None
    
    def get_date_echeance_short(self, obj):
        if obj.date_echeance:
            return obj.date_echeance.strftime('%d/%m/%Y')
        return None
    
    def get_payment_status(self, obj):
        return obj.get_payment_status_display()
    
    def get_is_overdue(self, obj):
        return obj.is_overdue()
    
    def get_days_overdue(self, obj):
        return obj.get_days_overdue()
    
    def get_can_edit(self, obj):
        return obj.can_be_edited()
    
    def get_can_delete(self, obj):
        return obj.can_be_deleted()
    
    def get_total_items(self, obj):
        return obj.items.count()


class InvoiceCreateUpdateSerializer(serializers.ModelSerializer):
    """Sérialiseur pour la création et modification de factures"""
    items = InvoiceItemSerializer(many=True, required=False)
    montant_total_ht = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True, source='montant_ht'
    )
    montant_total_ttc = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True, source='montant_ttc'
    )
    
    class Meta:
        model = Invoice
        fields = [
            'patient', 'appointment', 'date_emission', 'date_echeance',
            'tva', 'description', 'status', 'items',
            'montant_total_ht', 'montant_total_ttc'
        ]
        read_only_fields = ['montant_total_ht', 'montant_total_ttc']
    
    def validate(self, data):
        date_echeance = data.get('date_echeance')
        date_emission = data.get('date_emission', timezone.now())
        
        if date_echeance and date_emission and date_echeance < date_emission:
            raise serializers.ValidationError({
                'date_echeance': "La date d'échéance ne peut pas être antérieure à la date d'émission."
            })
        
        tva_value = data.get('tva')
        if tva_value is not None and tva_value < 0:
            raise serializers.ValidationError({
                'tva': "Le taux de TVA ne peut pas être négatif."
            })
        
        return data

    def create(self, validated_data):
        items_data = validated_data.pop('items', [])
        
        user = self.context['request'].user
        clinique = getattr(user, 'clinique', None)
        
        if 'date_emission' not in validated_data:
            validated_data['date_emission'] = timezone.now()
        
        invoice = Invoice.objects.create(
            **validated_data,
            issued_by=user,
            clinique=clinique
        )

        for item_data in items_data:
            InvoiceItem.objects.create(invoice=invoice, **item_data)

        invoice.recalculer_montants()
        invoice.save()

        return invoice

    def update(self, instance, validated_data):
        items_data = validated_data.pop('items', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.issued_by = self.context['request'].user

        if items_data is not None:
            instance.items.all().delete()
            for item_data in items_data:
                InvoiceItem.objects.create(invoice=instance, **item_data)

        instance.recalculer_montants()
        instance.save()

        return instance