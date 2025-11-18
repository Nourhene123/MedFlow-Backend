from django.db import models
from django.utils import timezone
from accounts.models import Patient, User

class Invoice(models.Model):
    STATUS_CHOICES = [
        ('BROUILLON', 'Brouillon'),
        ('EMISE', 'Émise'),
        ('PAYEE', 'Payée'),
        ('ANNULEE', 'Annulée'),
    ]

    numero = models.CharField(max_length=20, unique=True, editable=False)
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='invoices')
    clinique = models.ForeignKey("clinique.Clinique", on_delete=models.CASCADE, related_name='invoices')
    issued_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='issued_invoices')

    date_emission = models.DateField(default=timezone.now)
    date_echeance = models.DateField(null=True, blank=True)

    montant_ht = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    tva = models.DecimalField(max_digits=5, decimal_places=2, default=20.0)
    montant_ttc = models.DecimalField(max_digits=10, decimal_places=2, editable=False)

    description = models.TextField(default="Consultation médicale")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='BROUILLON')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_emission']

    def __str__(self):
        return f"{self.numero} - {self.patient.get_full_name()}"

    def save(self, *args, **kwargs):
        if not self.numero:
            last = Invoice.objects.order_by('-id').first()
            seq = (last.id + 1) if last else 1
            self.numero = f"INV-{timezone.now().year}{seq:05d}"

        self.montant_ttc = self.montant_ht * (1 + self.tva / 100)

        if not self.clinique_id and self.patient.clinique:
            self.clinique = self.patient.clinique

        super().save(*args, **kwargs)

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