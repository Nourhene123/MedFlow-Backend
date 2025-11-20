# appointment/signals.py
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Appointment
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
import json
import logging

logger = logging.getLogger(__name__)

@receiver([post_save, post_delete], sender=Appointment)
def broadcast_appointment_update(sender, instance, **kwargs):
    print(f" SIGNAL DÉCLENCHÉ ! RDV {instance.id} pour le médecin {instance.medecin.id}")  # ← AJOUTE ÇA

    channel_layer = get_channel_layer()
    if not channel_layer:
        print(" ERREUR : channel_layer est None ! Redis pas connecté ?")
        logger.warning("Appointment signal triggered but no channel layer is configured.")
        return

    group_name = f"doctor_{instance.medecin.id}"
    appointment_data = {
        "id": str(instance.id),
        "patient_name": f"{instance.patient.firstname} {instance.patient.lastname}",
        "date": instance.date.isoformat(),
        "status": instance.status,
        "duration_minutes": 30,
        "patient_id": str(instance.patient.id)
    }

    print(f" Envoi message au groupe → {group_name}")  

    try:
        async_to_sync(channel_layer.group_send)(
            group_name,
            {
                'type': 'appointment_update',
                'appointment': appointment_data
            }
        )
        print(" Message envoyé avec succès !")  
    except Exception as exc:
        logger.warning(
            "Échec de l'envoi du signal WebSocket pour le groupe %s : %s",
            group_name,
            exc,
        )