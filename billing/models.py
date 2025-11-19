from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator
from accounts.models import Patient, Medecin, Receptionniste, User
from clinique.models import Clinique

class Facture(models.Model):
    PAYMENT_STATUS = [
        ("PAID", "Paid"),
        ("UNPAID", "Unpaid"),
        ("PENDING", "Pending"),
        ("REFUNDED", "Refunded"),
    ]

    consultation = models.OneToOneField("medical.Consultation", on_delete=models.CASCADE, related_name="facture")
    patient = models.ForeignKey("accounts.Patient", on_delete=models.CASCADE, related_name="factures")
    receptionniste = models.ForeignKey("accounts.Receptionniste", on_delete=models.SET_NULL, null=True, related_name="factures")
    amount = models.FloatField(default=0.0)
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default="UNPAID")
    created_at = models.DateTimeField(auto_now_add=True)
    payment_date = models.DateTimeField(null=True, blank=True)
    payment_method = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return f"Facture {self.id} - {self.patient.get_full_name()}"

# NOUVEAU MODÈLE - Pour votre nouvelle implémentation (noms compatibles)
class Invoice(models.Model):
    STATUS_CHOICES = [
        ('BROUILLON', 'Brouillon'),
        ('EMISE', 'Émise'),
        ('PAYEE', 'Payée'),
        ('ANNULEE', 'Annulée'),
    ]

    PAYMENT_METHODS = [
        ('CASH', 'Espèces'),
        ('CARD', 'Carte bancaire'),
        ('CHECK', 'Chèque'),
        ('TRANSFER', 'Virement'),
        ('INSURANCE', 'Assurance'),
    ]

    # Informations de base (noms compatibles)
    numero = models.CharField(max_length=20, unique=True, editable=False)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='invoices')
    clinique = models.ForeignKey(Clinique, on_delete=models.CASCADE, related_name='invoices')
    issued_by = models.ForeignKey(Receptionniste, on_delete=models.SET_NULL, null=True, related_name='issued_invoices')
    
    # Dates importantes (noms compatibles)
    date_emission = models.DateField(default=timezone.now)
    date_echeance = models.DateField(null=True, blank=True)
    payment_date = models.DateField(null=True, blank=True)
    
    # Montants (noms compatibles)
    montant_ht = models.DecimalField(max_digits=10, decimal_places=2, default=0.0, validators=[MinValueValidator(0)])
    tva = models.DecimalField(max_digits=5, decimal_places=2, default=0.0, validators=[MinValueValidator(0)])
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.0, editable=False)
    montant_ttc = models.DecimalField(max_digits=10, decimal_places=2, default=0.0, editable=False)
    
    # Statut et paiement
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='BROUILLON')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, blank=True)
    
    # Informations supplémentaires
    notes = models.TextField(blank=True)
    terms = models.TextField(default="Paiement sous 30 jours")
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_emission', '-created_at']
        indexes = [
            models.Index(fields=['numero']),
            models.Index(fields=['patient', 'status']),
            models.Index(fields=['date_emission']),
        ]

    def __str__(self):
        return f"{self.numero} - {self.patient.get_full_name()} - {self.montant_ttc}€"

    def save(self, *args, **kwargs):
        # Génération automatique du numéro de facture
        if not self.numero:
            last_invoice = Invoice.objects.order_by('-id').first()
            sequence_number = (last_invoice.id + 1) if last_invoice else 1
            self.numero = f"INV-{timezone.now().year}-{sequence_number:06d}"
        
        # Calcul des montants
        self.tax_amount = (self.montant_ht * self.tva) / 100
        self.montant_ttc = self.montant_ht + self.tax_amount
        
        # Attribution automatique de la clinique
        if not self.clinique_id and self.patient.clinique:
            self.clinique = self.patient.clinique
        
        # Mise à jour automatique du statut si payé
        if self.payment_date and self.status != 'PAYEE':
            self.status = 'PAYEE'
        
        super().save(*args, **kwargs)

    @property
    def is_overdue(self):
        """Vérifie si la facture est en retard de paiement"""
        if self.status in ['PAYEE', 'ANNULEE']:
            return False
        return timezone.now().date() > self.date_echeance

    @property
    def days_overdue(self):
        """Nombre de jours de retard"""
        if not self.is_overdue:
            return 0
        return (timezone.now().date() - self.date_echeance).days

class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    description = models.CharField(max_length=255)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(0)])
    total_price = models.DecimalField(max_digits=10, decimal_places=2, editable=False)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f"{self.description} - {self.quantity} x {self.unit_price}€"

    def save(self, *args, **kwargs):
        self.total_price = self.quantity * self.unit_price
        super().save(*args, **kwargs)
        
        # Mettre à jour le sous-total de la facture
        self.invoice.montant_ht = sum(item.total_price for item in self.invoice.items.all())
        self.invoice.save()

    def delete(self, *args, **kwargs):
        invoice = self.invoice
        super().delete(*args, **kwargs)
        
        # Mettre à jour le sous-total de la facture après suppression
        invoice.montant_ht = sum(item.total_price for item in invoice.items.all())
        invoice.save()