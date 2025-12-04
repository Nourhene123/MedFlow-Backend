from rest_framework.views import APIView
from rest_framework.response import Response
from asgiref.sync import sync_to_async
from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework_simplejwt.authentication import JWTAuthentication
from .models import Conversation, Message, Suggestion, MedicalContext
from .serializers import (
    ConversationDetailSerializer, MessageSerializer,
    SuggestionCreateSerializer, SuggestionUpdateSerializer,
    MedicalContextSerializer
)
from .services import AIModelService
import logging
import uuid

logger = logging.getLogger(__name__)
ai_service = AIModelService()

class AsyncJWTAuthentication(JWTAuthentication):
    async def authenticate(self, request):
        # Get the raw value from the sync function
        result = await sync_to_async(super().authenticate, thread_sensitive=True)(request)
        # If the result is None, return None
        if result is None:
            return None
        # Otherwise, unpack the tuple
        user, token = result
        return user, token

    async def get_user(self, validated_token):
        return await sync_to_async(super().get_user, thread_sensitive=True)(validated_token)

@method_decorator(csrf_exempt, name='dispatch')
class MedicalAssistantChatView(APIView):
    authentication_classes = [AsyncJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @sync_to_async
    def get_or_create_conversation(self, session_id, user):
        return Conversation.objects.get_or_create(
            session_id=session_id,
            defaults={'user': user}
        )

    @sync_to_async
    def create_medical_context(self, conversation, patient_info):
        if patient_info:
            return MedicalContext.objects.create(
                conversation=conversation,
                patient_info=patient_info
            )
        return None

    @sync_to_async
    def create_message(self, conversation, message_data):
        return Message.objects.create(
            conversation=conversation,
            message_type=message_data.get('role', 'user'),
            content=message_data.get('content', ''),
            is_medical_advice=message_data.get('is_medical_advice', False),
            metadata=message_data.get('metadata', {})
        )

    async def post(self, request):
        try:
            messages = request.data.get('messages', [])
            patient_info = request.data.get('patient_info', '')
            consultation_id = request.data.get('consultation_id', '')
            
            if not messages:
                return Response(
                    {"error": "At least one message is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            session_id = request.data.get('session_id') or str(uuid.uuid4())
            conversation, created = await self.get_or_create_conversation(session_id, request.user)
            
            if created and patient_info:
                await self.create_medical_context(conversation, patient_info)

            saved_messages = []
            for msg in messages:
                if not isinstance(msg, dict) or 'content' not in msg:
                    continue
                message = await self.create_message(conversation, msg)
                saved_messages.append(MessageSerializer(message).data)

            system_prompt = f"""Vous êtes un assistant médical expert francophone.
Médecin: Dr. {request.user.get_full_name() or request.user.username}"""
            
            if patient_info:
                system_prompt += f"\nInformations patient: {patient_info}"
            if consultation_id:
                system_prompt += f"\nID Consultation: {consultation_id}"
            
            full_messages = [{"role": "system", "content": system_prompt}] + messages
            ai_response = await ai_service.generate_chat_response(full_messages)
            
            ai_message = await self.create_message(
                conversation,
                {
                    'role': 'assistant',
                    'content': ai_response,
                    'is_medical_advice': True,
                    'metadata': {
                        'consultation_id': consultation_id,
                        'is_ai_generated': True
                    }
                }
            )

            return Response({
                "response": ai_response,
                "session_id": session_id,
                "message_id": str(ai_message.id),
                "status": "success"
            })

        except Exception as e:
            logger.error(f"Chat error: {str(e)}", exc_info=True)
            return Response(
                {"error": "Erreur lors de la génération de la réponse"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class MedicalSuggestionView(APIView):
    authentication_classes = [AsyncJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @sync_to_async
    def get_medical_context(self, session_id):
        try:
            conversation = Conversation.objects.get(session_id=session_id)
            return MedicalContext.objects.filter(conversation=conversation).first()
        except (Conversation.DoesNotExist, MedicalContext.DoesNotExist):
            return None

    @sync_to_async
    def create_suggestion(self, conversation, suggestion_type, content):
        return Suggestion.objects.create(
            conversation=conversation,
            suggestion_type=suggestion_type,
            content=content
        )

    async def post(self, request, suggestion_type):
        try:
            session_id = request.data.get('session_id')
            if not session_id:
                return Response(
                    {"error": "session_id is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            medical_context = await self.get_medical_context(session_id)
            
            prompt = self._build_suggestion_prompt(
                suggestion_type, 
                request.data.get('patient_info', ''),
                medical_context.patient_info if medical_context else '',
                request.data.get('additional_context', '')
            )
            
            ai_response = await ai_service.generate_medical_suggestion(prompt)
            
            conversation = await sync_to_async(Conversation.objects.get)(session_id=session_id)
            suggestion = await self.create_suggestion(
                conversation=conversation,
                suggestion_type=suggestion_type,
                content=ai_response
            )

            return Response({
                "suggestion": ai_response,
                "suggestion_id": str(suggestion.id),
                "status": "success"
            })

        except Exception as e:
            logger.error(f"Suggestion error: {str(e)}", exc_info=True)
            return Response(
                {"error": f"Erreur lors de la génération de la suggestion: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _build_suggestion_prompt(self, suggestion_type, patient_info, medical_context, additional_context):
        prompts = {
            'diagnostic': f"""En tant qu'expert médical, fournissez un diagnostic différentiel basé sur les informations suivantes:
Patient: {patient_info}
Contexte médical: {medical_context}
Informations supplémentaires: {additional_context}

Veuillez fournir:
1. Les diagnostics différentiels possibles par ordre de probabilité
2. Les examens complémentaires recommandés
3. Votre raisonnement clinique
""",
            'prescription': f"""En tant que médecin, générez une ordonnance médicale complète pour:
Patient: {patient_info}
Contexte médical: {medical_context}
Informations supplémentaires: {additional_context}

L'ordonnance doit inclure:
1. Les médicaments avec posologie précise
2. La durée du traitement
3. Les instructions particulières
4. Les recommandations de suivi
"""
        }
        return prompts.get(suggestion_type.lower(), "Type de suggestion non reconnu.")