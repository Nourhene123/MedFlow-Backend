"""
Views for the AI Assistant API.

This module defines the API endpoints for interacting with the AI Assistant.
It handles HTTP requests, authentication, and response formatting.
"""

import logging
from typing import Dict, Any

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication, TokenAuthentication

from .services import ai_service
from .models import Conversation, Message
from .serializers import (
    MessageSerializer,
    ConversationSerializer,
    ConversationListSerializer
)

logger = logging.getLogger(__name__)


class BaseAPIView(APIView):
    """Base view class with common functionality for all API views."""
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

# Move this class after BaseAPIView
class GenerateMedicalSuggestionView(BaseAPIView):
    """
    API endpoint for generating medical suggestions based on symptoms.
    
    POST /api/ai/generate-suggestion/ - Generate a medical suggestion
    """
    
    def post(self, request, format=None):
        """Generate a medical suggestion based on symptoms and patient history."""
        symptoms = request.data.get('symptoms', '')
        patient_history = request.data.get('patient_history', '')
        
        if not symptoms:
            return Response(
                {'error': 'Symptoms are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Generate the suggestion using the global ai_service instance
            suggestion = ai_service.generate_suggestion(
                symptoms=symptoms,
                patient_history=patient_history,
                user=request.user
            )
            
            return Response({
                'suggestion': suggestion,
                'status': 'success'
            })
            
        except Exception as e:
            logger.error(f"Error generating suggestion: {str(e)}", exc_info=True)
            return Response(
                {'error': 'Failed to generate suggestion'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
class ConversationListView(BaseAPIView):
    """
    API endpoint for listing and creating conversations.
    
    GET /api/conversations/ - List all conversations for the current user
    POST /api/conversations/ - Create a new conversation
    """
    
    def get(self, request, format=None):
        """List all conversations for the current user."""
        conversations = Conversation.objects.filter(
            user=request.user,
            is_active=True
        ).order_by('-updated_at')
        
        serializer = ConversationListSerializer(conversations, many=True)
        return Response(serializer.data)
    
    def post(self, request, format=None):
        """Create a new conversation."""
        conversation = Conversation.objects.create(
            user=request.user,
            is_active=True
        )
        
        serializer = ConversationSerializer(conversation)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ConversationDetailView(BaseAPIView):
    """
    API endpoint for retrieving, updating, or deleting a conversation.
    
    GET /api/conversations/<id>/ - Retrieve a conversation
    DELETE /api/conversations/<id>/ - Delete (soft delete) a conversation
    """
    
    def get(self, request, conversation_id, format=None):
        """Retrieve a specific conversation with its messages."""
        try:
            conversation = Conversation.objects.get(
                id=conversation_id,
                user=request.user,
                is_active=True
            )
            
            # Get the conversation history
            messages = conversation.messages.all().order_by('timestamp')
            
            conversation_serializer = ConversationSerializer(conversation)
            message_serializer = MessageSerializer(messages, many=True)
            
            response_data = conversation_serializer.data
            response_data['messages'] = message_serializer.data
            
            return Response(response_data)
            
        except Conversation.DoesNotExist:
            return Response(
                {'error': 'Conversation not found or access denied'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    def delete(self, request, conversation_id, format=None):
        """Soft delete a conversation."""
        try:
            conversation = Conversation.objects.get(
                id=conversation_id,
                user=request.user,
                is_active=True
            )
            
            conversation.is_active = False
            conversation.save()
            
            return Response(status=status.HTTP_204_NO_CONTENT)
            
        except Conversation.DoesNotExist:
            return Response(
                {'error': 'Conversation not found or access denied'},
                status=status.HTTP_404_NOT_FOUND
            )


class MessageView(BaseAPIView):
    """
    API endpoint for sending messages to the AI assistant.
    
    POST /api/messages/ - Send a message to the AI assistant
    """
    
    def post(self, request, format=None):
        """Process a user message and return the AI's response."""
        serializer = MessageSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {'error': 'Invalid input', 'details': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Process the message using the global ai_service instance
            result = ai_service.process_message(
                user_message=serializer.validated_data['content'],
                conversation_id=serializer.validated_data.get('conversation_id'),
                user=request.user,
                metadata={
                    'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                    'ip_address': self._get_client_ip(request)
                }
            )
            
            return Response(result)
            
        except Exception as e:
            logger.error(f"Error processing message: {str(e)}", exc_info=True)
            return Response(
                {'error': 'Failed to process message'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def _get_client_ip(self, request) -> str:
        """Get the client's IP address from the request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0]
        return request.META.get('REMOTE_ADDR', '')
