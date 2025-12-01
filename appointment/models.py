# appointments/models.py
from django.db import models
from django.utils import timezone
from accounts.models import Patient, Medecin
from clinique.models import Clinique

class DoctorAvailability(models.Model):
    medecin = models.ForeignKey(Medecin, on_delete=models.CASCADE, related_name='availabilities')
    day_of_week = models.IntegerField(choices=[(i, d) for i, d in enumerate(['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'])])
    start_time = models.TimeField()
    end_time = models.TimeField()
    duration_per_slot = models.IntegerField(default=30)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ['medecin', 'day_of_week', 'start_time']

    def __str__(self):
        return f"{self.medecin.get_full_name()} - {self.get_day_of_week_display()} {self.start_time}-{self.end_time}"

class Appointment(models.Model):
    STATUS_CHOICES = [('PROGRAMME', 'Programmé'), ('TERMINE', 'Terminé'), ('ANNULE', 'Annulé')]
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='appointments')
    medecin = models.ForeignKey(Medecin, on_delete=models.CASCADE, related_name='appointments')
    clinique = models.ForeignKey(Clinique, on_delete=models.CASCADE, editable=False)
    date = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PROGRAMME')
    motif = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    medical_record = models.OneToOneField(
        'medical.MedicalRecord',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='appointment'
    )

    class Meta:
        unique_together = ['medecin', 'date']
        ordering = ['-date']

    def save(self, *args, **kwargs):
        if self.medecin.clinique:
            self.clinique = self.medecin.clinique
        super().save(*args, **kwargs)

