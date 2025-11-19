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
    ordonnance = models.TextField(blank=True)
    notes = models.TextField(blank=True)

    poids = models.FloatField(null=True, blank=True)
    taille = models.FloatField(null=True, blank=True)
    tension = models.CharField(max_length=20, blank=True)
    temperature = models.FloatField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.patient} - {self.date.strftime('%d/%m/%Y')}"

    def save(self, *args, **kwargs):
        if not self.clinique_id and self.medecin and self.medecin.clinique:
            self.clinique = self.medecin.clinique

        # NOUVEAU : quand on sauvegarde une consultation → RDV = TERMINÉ
        if hasattr(self, 'appointment') and self.appointment:
            if self.appointment.status != 'TERMINE':
                self.appointment.status = 'TERMINE'
                self.appointment.save(update_fields=['status'])

        super().save(*args, **kwargs)