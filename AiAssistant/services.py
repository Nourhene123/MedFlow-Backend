from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

class AIModelService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AIModelService, cls).__new__(cls)
            cls._instance.model = None
            cls._instance.tokenizer = None
        return cls._instance

    def load_model(self):
        """Charge le modèle manuellement quand nécessaire"""
        if self.model is None or self.tokenizer is None:
            try:
                model_name = getattr(settings, 'BIOMISTRAL_MODEL', 'BioMistral/BioMistral-7B')
                self.tokenizer = AutoTokenizer.from_pretrained(model_name)
                self.model = AutoModelForCausalLM.from_pretrained(
                    model_name,
                    device_map="auto",
                    torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                    load_in_4bit=True,
                    trust_remote_code=True
                )
                logger.info("Modèle BioMistral chargé avec succès")
            except Exception as e:
                logger.error(f"Erreur lors du chargement du modèle: {str(e)}")
                raise

    def generate_medical_suggestion(self, prompt: str, max_length: int = 500, temperature: float = 0.7) -> str:
        """Génère une suggestion médicale basée sur le prompt"""
        if self.model is None or self.tokenizer is None:
            return "Le modèle n'est pas chargé. Veuillez d'abord appeler la méthode load_model()."
            
        try:
            # Formatage du prompt pour le modèle
            formatted_prompt = f"""
[INST] Vous êtes un assistant médical expert. Analysez les informations suivantes et fournissez des suggestions professionnelles.

Informations du patient:
{prompt}

Suggestions médicales (diagnostic, traitement, ordonnance): [/INST]"""

            # Génération de la réponse
            inputs = self.tokenizer(formatted_prompt, return_tensors="pt").to(self.model.device)
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_length,
                temperature=temperature,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id
            )

            # Décodage de la réponse
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            return response.split("[/INST]")[-1].strip()

        except Exception as e:
            logger.error(f"Erreur lors de la génération: {str(e)}")
            raise

# Instance globale du service
ai_service = AIModelService()