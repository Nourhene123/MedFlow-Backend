"""
Admin interface configuration for the AI Assistant module.

This module registers the AI Assistant models with the Django admin interface,
allowing administrators to manage conversations, messages, and intents.
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import Conversation, Message, Intent


class MessageInline(admin.TabularInline):
    """Inline admin interface for viewing messages within a conversation."""
    model = Message
    extra = 0
    readonly_fields = ('timestamp', 'message_type', 'content_preview')
    fields = ('timestamp', 'message_type', 'content_preview')
    ordering = ('timestamp',)

    def content_preview(self, obj):
        """Display a preview of the message content."""
        return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
    content_preview.short_description = 'Content Preview'


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    """Admin interface for managing conversations."""
    list_display = ('id', 'user_display', 'message_count', 'is_active', 'created_at', 'updated_at')
    list_filter = ('is_active', 'created_at', 'updated_at')
    search_fields = ('user__username', 'user__email', 'session_id')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [MessageInline]
    
    def user_display(self, obj):
        """Display the user's username or 'Anonymous' if no user."""
        return obj.user.username if obj.user else 'Anonymous'
    user_display.short_description = 'User'
    
    def message_count(self, obj):
        """Display the number of messages in the conversation."""
        return obj.messages.count()
    message_count.short_description = 'Messages'


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    """Admin interface for managing messages."""
    list_display = ('id', 'conversation', 'message_type_display', 'content_preview', 'timestamp')
    list_filter = ('message_type', 'timestamp')
    search_fields = ('content', 'conversation__session_id')
    readonly_fields = ('timestamp',)
    date_hierarchy = 'timestamp'
    
    def message_type_display(self, obj):
        """Display a human-readable message type."""
        return dict(Message.MESSAGE_TYPES).get(obj.message_type, obj.message_type)
    message_type_display.short_description = 'Type'
    
    def content_preview(self, obj):
        """Display a preview of the message content."""
        return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
    content_preview.short_description = 'Content'


@admin.register(Intent)
class IntentAdmin(admin.ModelAdmin):
    """Admin interface for managing intents."""
    list_display = ('name', 'requires_follow_up', 'sample_phrases_preview')
    list_filter = ('requires_follow_up',)
    search_fields = ('name', 'description')
    
    def sample_phrases_preview(self, obj):
        """Display a preview of sample phrases."""
        phrases = obj.sample_phrases.split('\n')[:3]  # Show first 3 phrases
        return ', '.join(phrases) + ('...' if len(obj.sample_phrases.split('\n')) > 3 else '')
    sample_phrases_preview.short_description = 'Sample Phrases'
