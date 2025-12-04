# In serializers.py
from rest_framework import serializers
from .models import Conversation, Message, Intent, MedicalContext, Suggestion

class MedicalContextSerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicalContext
        fields = [
            'id', 'patient_info', 'vital_signs', 'medical_history',
            'current_medications', 'known_allergies', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class SuggestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Suggestion
        fields = [
            'id', 'suggestion_type', 'content', 'is_accepted',
            'feedback', 'metadata', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class MessageSerializer(serializers.ModelSerializer):
    """Updated Message serializer with medical context support"""
    suggestion = SuggestionSerializer(
        source='related_suggestion',
        read_only=True
    )
    
    class Meta:
        model = Message
        fields = [
            'id', 'conversation', 'message_type', 'content',
            'timestamp', 'metadata', 'is_medical_advice', 'suggestion'
        ]
        read_only_fields = ['id', 'timestamp']
        extra_kwargs = {
            'conversation': {'required': False},
            'message_type': {'read_only': True},
            'metadata': {'required': False, 'default': dict}
        }


class ConversationListSerializer(serializers.ModelSerializer):
    """Serializer for listing conversations with minimal information."""
    last_message = serializers.SerializerMethodField()
    message_count = serializers.IntegerField(source='messages.count', read_only=True)
    
    class Meta:
        model = Conversation
        fields = [
            'id', 'session_id', 'created_at', 'updated_at',
            'is_active', 'last_message', 'message_count'
        ]

    def get_last_message(self, obj):
        last_msg = obj.messages.last()
        if last_msg:
            return MessageSerializer(last_msg).data
        return None


class ConversationDetailSerializer(serializers.ModelSerializer):
    """Extended conversation serializer with medical context and messages"""
    messages = MessageSerializer(many=True, read_only=True)
    medical_context = MedicalContextSerializer(read_only=True)
    suggestions = SuggestionSerializer(
        source='suggestions.all',
        many=True,
        read_only=True
    )
    
    class Meta:
        model = Conversation
        fields = [
            'id', 'session_id', 'created_at', 'updated_at',
            'is_active', 'messages', 'medical_context', 'suggestions'
        ]


class SuggestionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new suggestions"""
    class Meta:
        model = Suggestion
        fields = [
            'conversation', 'suggestion_type', 'content',
            'metadata'
        ]
        extra_kwargs = {
            'conversation': {'required': True},
            'suggestion_type': {'required': True},
            'content': {'required': True}
        }


class SuggestionUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating suggestions (e.g., accepting/rejecting)"""
    class Meta:
        model = Suggestion
        fields = ['is_accepted', 'feedback']
        extra_kwargs = {
            'feedback': {'required': False, 'allow_blank': True}
        }