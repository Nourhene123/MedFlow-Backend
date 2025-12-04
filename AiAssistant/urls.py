from django.urls import path
from . import views

urlpatterns = [
    path('chat/', views.MedicalAssistantChatView.as_view(), name='ai-chat'),
    path('suggest/<str:suggestion_type>/', views.MedicalSuggestionView.as_view(), name='medical-suggestion'),
]