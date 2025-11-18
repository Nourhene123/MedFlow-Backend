# appointment/consumers.py
import jwt
from django.conf import settings
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Appointment
from accounts.models import Medecin
import json

class DoctorAgendaConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        # === EXTRAIRE TOKEN DE query_string ===
        query_string = self.scope['query_string'].decode()
        token = None
        if 'token=' in query_string:
            token = query_string.split('token=')[-1].split('&')[0]

        if not token:
            print("WebSocket: Token manquant")
            await self.close()
            return

        # === DÉCODER JWT ===
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
            user_id = payload.get('user_id')
            if not user_id:
                print("WebSocket: user_id manquant dans token")
                await self.close()
                return

            # === RÉCUPÉRER MÉDECIN ===
            medecin = await database_sync_to_async(Medecin.objects.get)(id=user_id)

            # === AJOUTER AU GROUPE ===
            self.scope['user'] = medecin
            self.group_name = f"doctor_{medecin.id}"
            await self.channel_layer.group_add(self.group_name, self.channel_name)
            await self.accept()
            print(f"WebSocket: Médecin {medecin.get_full_name()} connecté")

            # === ENVOYER DONNÉES INITIALES ===
            appointments = await self.get_appointments()
            await self.send(text_data=json.dumps({
                'type': 'initial_data',
                'appointments': appointments
            }))

        except jwt.ExpiredSignatureError:
            print("WebSocket: Token expiré")
            await self.close()
        except jwt.InvalidTokenError as e:
            print(f"WebSocket: Token invalide: {e}")
            await self.close()
        except Medecin.DoesNotExist:
            print("WebSocket: Médecin non trouvé")
            await self.close()
        except Exception as e:
            print(f"WebSocket: Erreur: {e}")
            await self.close()

    async def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def appointment_update(self, event):
        await self.send(text_data=json.dumps({
            'type': 'update',
            'appointment': event['appointment']
        }))

    @database_sync_to_async
    def get_appointments(self):
        appointments = Appointment.objects.filter(
            medecin=self.scope['user']
        ).select_related('patient').order_by('date')

        return [
            {
                "id": str(a.id),
                "patient_name": f"{a.patient.firstname} {a.patient.lastname}",
                "date": a.date.isoformat(),
                "status": a.status,
                "duration_minutes": 30,
                "patient_id": str(a.patient.id)
            }
            for a in appointments
        ]