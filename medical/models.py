from django.db import models

# Create your models here.
class FicheMedicale(models.Model):
    patient = models.OneToOneField("accounts.Patient", on_delete=models.CASCADE, related_name="fiche_medicale")
    taille = models.FloatField(null=True, blank=True)
    poids = models.FloatField(null=True, blank=True)
    allergies = models.TextField(blank=True)
    antecedents_medicaux = models.TextField(blank=True)
    groupe_sanguin = models.CharField(max_length=5, blank=True)
    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

class Consultation(models.Model):
    STATUS_CHOICES = [
        ("SCHEDULED", "Scheduled"),
        ("IN_PROGRESS", "In Progress"),
        ("COMPLETED", "Completed"),
        ("CANCELLED", "Cancelled"),
        ("NO_SHOW", "No Show"),
    ]

    patient = models.ForeignKey("accounts.Patient", on_delete=models.CASCADE, related_name="consultations")
    medecin = models.ForeignKey("accounts.Medecin", on_delete=models.CASCADE, related_name="consultations")
    traitements = models.ManyToManyField("medical.Traitement", related_name="consultations")

    date = models.DateTimeField()
    notes = models.TextField(blank=True)
    symptoms = models.TextField(blank=True)
    diagnosis = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="SCHEDULED")
    duration_minutes = models.PositiveIntegerField(default=30)
    room_number = models.CharField(max_length=20, blank=True)


class Ordonnance(models.Model):
    consultation = models.OneToOneField(
        "medical.Consultation",
        on_delete=models.CASCADE,
        related_name="ordonnance"
    )
    content = models.TextField(blank=True)
    pdf_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    valid_until = models.DateField(null=True, blank=True)


class Traitement(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    duration = models.CharField(max_length=100, blank=True)
    cost = models.FloatField(default=0.0)
    dosage = models.CharField(max_length=100, blank=True)
    frequency = models.CharField(max_length=100, blank=True)


class Medicament(models.Model):
    ordonnance = models.ForeignKey(
        "medical.Ordonnance",
        on_delete=models.CASCADE,
        related_name="medicaments"
    )
    name = models.CharField(max_length=255)
    dosage = models.CharField(max_length=100)
    frequency = models.CharField(max_length=100)
    duration = models.CharField(max_length=100, blank=True)
    form = models.CharField(max_length=100, blank=True)  # e.g., tablet, syrup
    manufacturer = models.CharField(max_length=255, blank=True)
    cost = models.FloatField(default=0.0)
    expiration_date = models.DateField(null=True, blank=True)
