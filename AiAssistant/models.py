from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()

class Conversation(models.Model):
    """
    Represents a conversation session between a user and the AI assistant.
    """
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='ai_conversations',
        help_text='The user who is having the conversation'
    )
    session_id = models.CharField(
        max_length=255,
        unique=True,
        help_text='Unique identifier for the conversation session'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(
        default=True,
        help_text='Whether the conversation is currently active'
    )

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f"Conversation {self.id} - {self.user.username if self.user else 'Anonymous'}"


class MedicalContext(models.Model):
    """Stores medical context for conversations and suggestions"""
    conversation = models.OneToOneField(
        'Conversation',
        on_delete=models.CASCADE,
        related_name='medical_context',
        null=True,
        blank=True
    )
    patient_info = models.JSONField(
        default=dict,
        help_text='Structured patient information'
    )
    vital_signs = models.JSONField(
        default=dict,
        help_text='Latest vital signs if available'
    )
    medical_history = models.TextField(blank=True)
    current_medications = models.TextField(blank=True)
    known_allergies = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Medical Contexts"

    def __str__(self):
        return f"Medical Context for {self.conversation}"


class Suggestion(models.Model):
    """Stores AI-generated suggestions (diagnosis, prescriptions, etc.)"""
    SUGGESTION_TYPES = [
        ('diagnosis', 'Diagnostic'),
        ('prescription', 'Prescription'),
        ('examination', 'Examination'),
        ('other', 'Other')
    ]
    
    conversation = models.ForeignKey(
        'Conversation',
        on_delete=models.CASCADE,
        related_name='suggestions'
    )
    suggestion_type = models.CharField(
        max_length=20,
        choices=SUGGESTION_TYPES
    )
    content = models.TextField()
    is_accepted = models.BooleanField(default=False)
    feedback = models.TextField(blank=True)
    metadata = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_suggestion_type_display()} - {self.created_at}"


class Message(models.Model):
    """
    Represents a single message in a conversation.
    """
    MESSAGE_TYPES = [
        ('user', 'User Message'),
        ('ai', 'AI Response'),
        ('system', 'System Message'),
    ]

    conversation = models.ForeignKey(
        'Conversation',
        on_delete=models.CASCADE,
        related_name='messages',
        help_text='The conversation this message belongs to'
    )
    message_type = models.CharField(
        max_length=10,
        choices=MESSAGE_TYPES,
        help_text='Type of message (user, ai, or system)'
    )
    content = models.TextField(help_text='The message content')
    timestamp = models.DateTimeField(default=timezone.now)
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text='Additional metadata about the message'
    )
    is_medical_advice = models.BooleanField(
        default=False,
        help_text='Whether this message contains medical advice'
    )
    related_suggestion = models.ForeignKey(
        'Suggestion',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='messages'
    )

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.message_type.upper()}: {self.content[:50]}..."


class Intent(models.Model):
    """
    Represents an intent detected from user messages.
    (Kept for backward compatibility)
    """
    name = models.CharField(
        max_length=100,
        unique=True,
        help_text='The name/identifier of the intent'
    )
    description = models.TextField(
        blank=True,
        help_text='Description of what this intent represents'
    )
    sample_phrases = models.TextField(
        blank=True,
        help_text='Example phrases that would trigger this intent (one per line)'
    )
    requires_follow_up = models.BooleanField(
        default=False,
        help_text='Whether this intent requires additional information'
    )

    def __str__(self):
        return self.name