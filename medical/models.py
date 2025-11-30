# medical/models.py
from django.db import models
from django.utils import timezone
from accounts.models import Patient, Medecin


class MedicalRecord(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='medical_records')
    medecin = models.ForeignKey(Medecin, on_delete=models.SET_NULL, null=True, related_name='medical_records')
    clinique = models.ForeignKey("clinique.Clinique", on_delete=models.CASCADE, related_name='medical_records')

    date = models.DateTimeField(default=timezone.now)
    diagnostic = models.TextField(blank=True)
    traitement = models.TextField(blank=True)
    ordonnance = models.TextField(blank=True)   # Tu as déjà ça, parfait !
    notes = models.TextField(blank=True)

    poids = models.FloatField(null=True, blank=True)
    taille = models.FloatField(null=True, blank=True)
    tension = models.CharField(max_length=20, blank=True)
    temperature = models.FloatField(null=True, blank=True)
    heart_rate = models.PositiveIntegerField(null=True, blank=True)
    spo2 = models.PositiveIntegerField(null=True, blank=True)
    glycemia = models.FloatField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.patient} - {self.date.strftime('%d/%m/%Y')}"

    def save(self, *args, **kwargs):
        # Auto-remplir la clinique si vide
        if not self.clinique_id and self.medecin and self.medecin.clinique:
            self.clinique = self.medecin.clinique

        super().save(*args, **kwargs)

        # Marquer le RDV comme terminé (mais via l'Appointment, pas l'inverse)
        # On le fait ici seulement si on a passé un appointment dans le contexte
        if hasattr(self, '_current_appointment'):
            appointment = getattr(self, '_current_appointment')
            if appointment.status != 'TERMINE':
                appointment.status = 'TERMINE'
                appointment.save(update_fields=['status'])


class MedicalFile(models.Model):
    patient = models.OneToOneField(Patient, on_delete=models.CASCADE, related_name='medical_file')
    clinique = models.ForeignKey("clinique.Clinique", on_delete=models.CASCADE, null=True, blank=True, related_name='medical_files')
    allergies = models.TextField(blank=True)
    antecedents_familiaux = models.TextField(blank=True)
    antecedents_personnels = models.TextField(blank=True)
    traitements_en_cours = models.TextField(blank=True)
    notes_importantes = models.TextField(blank=True)
    updated_by = models.ForeignKey(Medecin, on_delete=models.SET_NULL, null=True, blank=True, related_name='updated_medical_files')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f"Fiche médicale de {self.patient.get_full_name()}"

    def save(self, *args, **kwargs):
        if not self.clinique_id and self.patient and self.patient.clinique_id:
            self.clinique = self.patient.clinique
        super().save(*args, **kwargs)