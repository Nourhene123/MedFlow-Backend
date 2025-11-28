from decimal import Decimal

from django.db import models
from django.utils import timezone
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

    date_emission = models.DateTimeField(default=timezone.now)
    date_echeance = models.DateTimeField(null=True, blank=True)

    montant_ht = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    tva = models.DecimalField(max_digits=5, decimal_places=2, default=20.0)
    montant_ttc = models.DecimalField(max_digits=10, decimal_places=2, editable=False)

    description = models.TextField(default="Consultation médicale")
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

    def __str__(self):
        return f"{self.numero} - {self.patient.get_full_name()}"
    def save(self, *args, **kwargs):
        if not self.numero:
            last = Invoice.objects.order_by('-id').first()
            seq = (last.id + 1) if last else 1
            self.numero = f"INV-{timezone.now().year}{seq:05d}"

        montant_ht = Decimal(self.montant_ht or 0)
        tva_value = Decimal(self.tva or 0)
        self.montant_ttc = montant_ht * (Decimal('1') + (tva_value / Decimal('100')))

        if not self.clinique_id and self.patient.clinique:
            self.clinique = self.patient.clinique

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
