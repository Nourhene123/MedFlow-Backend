"""
Serializers for the AI Assistant API.

This module defines the serializers used to convert model instances to Python
native datatypes that can then be easily rendered into JSON, XML, or other content types.
"""

from rest_framework import serializers
from .models import Conversation, Message, Intent


class MessageSerializer(serializers.ModelSerializer):
    """Serializer for the Message model."""
    
    class Meta:
        model = Message
        fields = [
            'id',
            'conversation',
            'message_type',
            'content',
            'timestamp',
            'metadata'
        ]
        read_only_fields = ['id', 'timestamp']
        extra_kwargs = {
            'conversation': {'required': False},  # Will be set in the view
            'message_type': {'read_only': True},  # Set by the system
            'metadata': {'required': False, 'default': dict}
        }
    
    def create(self, validated_data):
        """Create and return a new message instance."""
        return Message.objects.create(**validated_data)


class ConversationListSerializer(serializers.ModelSerializer):
    """Serializer for listing conversations with minimal information."""
    
    last_message = serializers.SerializerMethodField()
    message_count = serializers.IntegerField(source='messages.count', read_only=True)
    
    class Meta:
        model = Conversation
        fields = [
            'id',
            'session_id',
            'created_at',
            'updated_at',
            'is_active',
            'message_count',
            'last_message'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'is_active', 'message_count']
    
    def get_last_message(self, obj):
        """Get the most recent message in the conversation."""
        last_message = obj.messages.order_by('-timestamp').first()
        if last_message:
            return {
                'content': last_message.content[:100] + ('...' if len(last_message.content) > 100 else ''),
                'timestamp': last_message.timestamp,
                'type': last_message.message_type
            }
        return None


class ConversationSerializer(serializers.ModelSerializer):
    """Detailed serializer for a single conversation."""
    
    class Meta:
        model = Conversation
        fields = [
            'id',
            'session_id',
            'created_at',
            'updated_at',
            'is_active'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'is_active']


class IntentSerializer(serializers.ModelSerializer):
    """Serializer for the Intent model."""
    
    class Meta:
        model = Intent
        fields = [
            'id',
            'name',
            'description',
            'sample_phrases',
            'requires_follow_up',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class MessageCreateSerializer(serializers.Serializer):
    """Serializer for creating a new message."""
    
    content = serializers.CharField(required=True, max_length=10000)
    conversation_id = serializers.UUIDField(required=False, allow_null=True)
    metadata = serializers.DictField(required=False, default=dict)
    
    def validate(self, data):
        """Validate the message data."""
        # Add any custom validation here
        return data
