from django.db import models

# Create your models here.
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