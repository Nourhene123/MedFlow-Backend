from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.db.models import Sum, F, Q, Case, When, Count
from django.core.exceptions import ValidationError
from accounts.models import Patient, User

class Invoice(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
        ('FAILED', 'Failed'),
    ]
    
    PAYMENT_TYPE_CHOICES = [
        ('FULL', 'Paiement complet'),
        ('HALF', 'Acompte 50%'),
    ]

    # === CHAMPS EXISTANTS (100% CONSERVÉS) ===
    appointment = models.OneToOneField(
        "appointment.Appointment",
        on_delete=models.CASCADE,
        related_name="invoice",
        null=True,
        blank=True,
    )
    numero = models.CharField(max_length=20, unique=True, editable=False)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='invoices')
    clinique = models.ForeignKey("clinique.Clinique", on_delete=models.CASCADE, related_name='invoices')
    issued_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='issued_invoices')

    # ✅ CONSERVER DateTimeField pour date et heure
    date_emission = models.DateTimeField(default=timezone.now)
    date_echeance = models.DateTimeField(null=True, blank=True)

    montant_ht = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    tva = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('20.00'))
    montant_ttc = models.DecimalField(max_digits=10, decimal_places=2, editable=False, default=Decimal('0.00'))

    description = models.TextField(default="Consultation médicale", blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='BROUILLON')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    stripe_payment_intent_id = models.CharField(max_length=255, null=True, blank=True)
    stripe_checkout_session_id = models.CharField(max_length=255, null=True, blank=True)
    payment_type = models.CharField(
        max_length=4,
        choices=PAYMENT_TYPE_CHOICES,
        default='FULL',
        verbose_name="Type de paiement"
    )

    class Meta:
        ordering = ['-date_emission']
        verbose_name = "Facture"
        verbose_name_plural = "Factures"
        indexes = [
            models.Index(fields=['status', 'date_emission']),
            models.Index(fields=['patient', 'clinique']),
            models.Index(fields=['date_echeance', 'status']),  # Pour les requêtes de retard
        ]

    def __str__(self):
        return f"{self.numero} - {self.patient.get_full_name()}"

    def clean(self):
        """Validation des données avant sauvegarde"""
        if self.date_echeance and self.date_echeance < self.date_emission:
            raise ValidationError("La date d'échéance ne peut pas être antérieure à la date d'émission.")
        
        if self.montant_ht < 0:
            raise ValidationError("Le montant HT ne peut pas être négatif.")
        
        if self.tva < 0:
            raise ValidationError("Le taux de TVA ne peut pas être négatif.")

    def recalculer_montants(self):
        """Recalcule les totaux à partir des lignes d'articles (InvoiceItem)"""
        total_ht = self.items.aggregate(
            total=Sum(F('quantite') * F('prix_unitaire_ht'), output_field=models.DecimalField())
        )['total'] or Decimal('0.00')

        self.montant_ht = total_ht
        self.montant_ttc = total_ht * (Decimal('1') + (self.tva / Decimal('100')))

    # === NOUVELLES MÉTHODES OPTIMISÉES ===
    
    def is_overdue(self):
        """Vérifie si la facture est en retard"""
        if self.status in ['EMISE', 'BROUILLON'] and self.date_echeance:
            return self.date_echeance < timezone.now()
        return False
    
    def get_days_overdue(self):
        """Retourne le nombre de jours de retard"""
        if self.is_overdue():
            return (timezone.now() - self.date_echeance).days
        return 0
    
    def get_payment_status_display(self):
        """Statut de paiement simplifié pour le frontend"""
        if self.status == 'PAYEE':
            return 'paid'
        elif self.is_overdue():
            return 'overdue'
        elif self.status == 'EMISE':
            return 'unpaid'
        else:
            return 'draft'
    
    def can_be_edited(self):
        """Détermine si la facture peut être modifiée"""
        return self.status in ['BROUILLON', 'EMISE']
    
    def can_be_deleted(self):
        """Détermine si la facture peut être supprimée"""
        return self.status in ['BROUILLON']

    @classmethod
    def get_overdue_invoices(cls, user):
        """Retourne les factures en retard selon les permissions utilisateur"""
        qs = cls.objects.filter(
            Q(status='EMISE') | Q(status='BROUILLON'),
            date_echeance__lt=timezone.now()
        ).select_related('patient', 'clinique')
        
        return cls._filter_by_user_permissions(qs, user)
    
    @classmethod
    def get_period_stats(cls, user, period='all'):
        """Statistiques par période optimisées"""
        qs = cls.objects.all()
        qs = cls._filter_by_user_permissions(qs, user)
        
        if not qs.exists():
            return {}
        
        # Filtrage par période
        now = timezone.now()
        if period == 'today':
            qs = qs.filter(date_emission__date=now.date())
        elif period == 'week':
            qs = qs.filter(date_emission__gte=now - timezone.timedelta(days=7))
        elif period == 'month':
            qs = qs.filter(date_emission__gte=now - timezone.timedelta(days=30))
        elif period == 'year':
            qs = qs.filter(date_emission__gte=now - timezone.timedelta(days=365))
        
        return qs.aggregate(
            total_ttc=Sum('montant_ttc'),
            total_paid=Sum(
                Case(
                    When(status='PAYEE', then=F('montant_ttc')),
                    default=Decimal('0'),
                    output_field=models.DecimalField()
                )
            ),
            total_invoices=Count('id'),
            paid_invoices=Count('id', filter=Q(status='PAYEE')),
            overdue_invoices=Count('id', filter=Q(
                Q(status='EMISE') | Q(status='BROUILLON'),
                date_echeance__lt=now
            ))
        )
    
    @classmethod
    def _filter_by_user_permissions(cls, queryset, user):
        """Filtre le queryset selon les permissions utilisateur"""
        if user.user_type == 'MANAGER':
            return queryset.filter(clinique__in=user.cliniques_administrees.all())
        elif hasattr(user, 'clinique') and user.clinique:
            return queryset.filter(clinique=user.clinique)
        else:
            return cls.objects.none()

    def save(self, *args, **kwargs):
        # Validation avant sauvegarde
        self.clean()
        
        is_new = self.pk is None

        # Génération du numéro de facture (INV-2025-000001)
        if not self.numero:
            year = timezone.now().year
            prefix = f"INV-{year}-"
            last_invoice = Invoice.objects.filter(numero__startswith=prefix).order_by('-numero').first()
            if last_invoice:
                last_num = int(last_invoice.numero.split('-')[-1])
                seq = last_num + 1
            else:
                seq = 1
            self.numero = f"{prefix}{seq:06d}"

        # Attribution automatique de la clinique depuis le patient
        if not self.clinique_id and hasattr(self.patient, 'clinique') and self.patient.clinique:
            self.clinique = self.patient.clinique

        # Sauvegarde classique
        super().save(*args, **kwargs)
            def set_status(self, status, save=True):
        """Set the status of the invoice and handle any related logic."""
        if status not in dict(self.STATUS_CHOICES).keys():
            raise ValueError(f"Invalid status: {status}. Must be one of {list(dict(self.STATUS_CHOICES).keys())}")
            
        self.status = status
        
        # If status is being set to PAID, update the payment date
        if status == 'PAID' and not self.date_emission:
            self.date_emission = timezone.now()
            
        if save:
            self.save(update_fields=['status', 'date_emission', 'updated_at'] if status == 'PAID' else ['status', 'updated_at'])
    
    def get_remaining_balance(self):
        """Calculate remaining balance for partial payments."""
        if self.payment_type == 'HALF':
            return self.montant_ht  # Returns the other half (since montant_ht is half the total)
        return Decimal('0.00')
        
    def get_total_amount(self):
        """Get the total amount including any remaining balance."""
        if self.payment_type == 'HALF':
            return self.montant_ht * 2
        return self.montant_ht

        # Recalcul des montants après sauvegarde si des items existent
        if self.items.exists():
            self.recalculer_montants()
            # Mise à jour directe en DB pour éviter la boucle infinie
            Invoice.objects.filter(pk=self.pk).update(
                montant_ht=self.montant_ht,
                montant_ttc=self.montant_ttc,
                updated_at=timezone.now()
            )


class InvoiceItem(models.Model):
    # === CHAMPS EXISTANTS (100% CONSERVÉS) ===
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    description = models.CharField(max_length=255)
    quantite = models.PositiveIntegerField(default=1)
    prix_unitaire_ht = models.DecimalField(max_digits=10, decimal_places=2)
    montant_ht = models.DecimalField(max_digits=10, decimal_places=2, editable=False, default=Decimal('0.00'))

    class Meta:
        verbose_name = "Ligne de facture"
        verbose_name_plural = "Lignes de facture"
        ordering = ['id']  # Ordre de création

    def __str__(self):
        return f"{self.description} × {self.quantite} ({self.prix_unitaire_ht} € HT)"

    def clean(self):
        """Validation des données de l'item"""
        if self.quantite <= 0:
            raise ValidationError("La quantité doit être supérieure à zéro.")
        
        if self.prix_unitaire_ht < 0:
            raise ValidationError("Le prix unitaire ne peut pas être négatif.")

    # === NOUVELLES MÉTHODES UTILES ===
    
    def get_total_ht(self):
        """Calcule le total HT de la ligne"""
        return Decimal(self.quantite) * self.prix_unitaire_ht
    
    def get_total_ttc(self, tva_rate=20):
        """Calcule le total TTC de la ligne"""
        total_ht = self.get_total_ht()
        return total_ht * (Decimal('1') + (Decimal(tva_rate) / Decimal('100')))

    def save(self, *args, **kwargs):
        # Validation avant sauvegarde
        self.clean()
        
        # Calcul du montant HT de la ligne
        self.montant_ht = self.get_total_ht()
        
        super().save(*args, **kwargs)

        # Recalcul des totaux de la facture parente
        if self.invoice:
            self.invoice.recalculer_montants()
            Invoice.objects.filter(pk=self.invoice.pk).update(
                montant_ht=self.invoice.montant_ht,
                montant_ttc=self.invoice.montant_ttc,
                updated_at=timezone.now()
            )

    def delete(self, *args, **kwargs):
        invoice = self.invoice
        super().delete(*args, **kwargs)
        
        # Recalcul après suppression
        if invoice:
            invoice.recalculer_montants()
            Invoice.objects.filter(pk=invoice.pk).update(
                montant_ht=invoice.montant_ht,
                montant_ttc=invoice.montant_ttc,
                updated_at=timezone.now()
            )