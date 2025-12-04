from django.test import TestCase, TransactionTestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from unittest.mock import patch, MagicMock
import json

User = get_user_model()

class AiAssistantTests(TransactionTestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='doctor@test.com',
            password='testpass123',
            firstname='Test',
            lastname='Doctor',
            user_type='DOCTOR'
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    @patch('AiAssistant.views.ai_service')
    def test_chat_endpoint(self, mock_ai_service):
        """Test the AI assistant chat endpoint"""
        # Mock the AI service response - make it async
        async def mock_generate_chat_response(messages):
            return "Test AI response"
        
        mock_ai_service.generate_chat_response = mock_generate_chat_response
        
        url = '/api/ai/chat/'
        data = {
            "messages": [
                {"role": "user", "content": "Patient avec fièvre et maux de tête"}
            ],
            "patient_info": "Patient de 35 ans, fièvre depuis 2 jours"
        }
        
        # Use the async_to_sync wrapper for testing async views
        from asgiref.sync import async_to_sync
        from AiAssistant.views import MedicalAssistantChatView
        
        view = MedicalAssistantChatView()
        view.request = self.client.request
        
        # Create a mock request object
        request = MagicMock()
        request.user = self.user
        request.data = data
        
        # Run the async post method
        response = async_to_sync(view.post)(request)
        
        # Check that the endpoint responds correctly
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('response', response.data)
        self.assertIn('session_id', response.data)
        self.assertEqual(response.data['response'], "Test AI response")
