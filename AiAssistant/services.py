import aiohttp
import json
from django.conf import settings
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class AIModelService:
    def __init__(self):
        self.ollama_url = getattr(settings, 'OLLAMA_URL', 'http://localhost:11434')
        self.model_name = "biomistral:7b"
        self.timeout = aiohttp.ClientTimeout(total=60)  # 60 seconds timeout

    async def generate_chat_response(self, messages: List[Dict[str, str]]) -> str:
        """Generate a response using the Ollama chat API asynchronously"""
        url = f"{self.ollama_url}/api/chat"
        payload = {
            "model": self.model_name,
            "messages": messages,
            "stream": False
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, timeout=self.timeout) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"Ollama API error: {error_text}")
                        return "Désolé, une erreur est survenue lors de la génération de la réponse."

                    response_data = await response.json()
                    return response_data.get('message', {}).get('content', '')
        
        except aiohttp.ClientError as e:
            logger.error(f"Failed to connect to Ollama: {str(e)}")
            return "Désolé, le service d'assistance est actuellement indisponible."

    async def generate_medical_suggestion(self, prompt: str) -> str:
        """Generate a medical suggestion using the Ollama API asynchronously"""
        messages = [
            {
                "role": "system",
                "content": "Vous êtes un assistant médical expert. Fournissez des réponses précises et professionnelles."
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
        
        return await self.generate_chat_response(messages)

    async def generate_medical_response(self, prompt_type: str, patient_info: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a structured medical response based on the prompt type"""
        try:
            if prompt_type == "diagnostic":
                system_prompt = """Vous êtes un assistant médical expert. Analysez les symptômes et fournissez :
1. Un diagnostic différentiel
2. Les examens complémentaires recommandés
3. Un plan de traitement détaillé"""
                
                user_prompt = f"""Patient: {patient_info.get('symptoms', 'Aucun symptôme spécifié')}
Antécédents: {patient_info.get('medical_history', 'Non spécifiés')}
Traitements en cours: {patient_info.get('current_medications', 'Aucun')}
Allergies: {patient_info.get('allergies', 'Aucune connue')}

Veuillez fournir :
1. Diagnostic différentiel
2. Examens recommandés
3. Plan de traitement"""
            
            elif prompt_type == "prescription":
                system_prompt = """Générez une ordonnance médicale complète incluant :
1. Médicaments avec posologie précise
2. Durée du traitement
3. Instructions particulières
4. Renouvellement si nécessaire"""
                
                user_prompt = f"""Informations patient: {patient_info.get('patient_info', 'Non fournies')}
Diagnostic: {patient_info.get('diagnosis', 'Non spécifié')}
Allergies: {patient_info.get('allergies', 'Aucune connue')}
Traitements actuels: {patient_info.get('current_medications', 'Aucun')}

Veuillez générer une ordonnance médicale appropriée."""
            
            else:
                system_prompt = "Vous êtes un assistant médical expert fournissant des conseils professionnels."
                user_prompt = str(patient_info)

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]

            response = await self.generate_chat_response(messages)
            return {
                "type": prompt_type,
                "content": response,
                "metadata": {
                    "model": self.model_name,
                    "prompt_type": prompt_type
                }
            }

        except Exception as e:
            logger.error(f"Error in generate_medical_response: {str(e)}")
            return {
                "error": "Une erreur est survenue lors de la génération de la réponse médicale.",
                "details": str(e)
            }