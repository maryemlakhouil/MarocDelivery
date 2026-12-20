import logging

import httpx

from app.core.config import settings
from app.core.exceptions import (
    ExternalServiceException,
    ExternalTimeoutException,
    ServiceUnavailableException,
)

logger = logging.getLogger(__name__)


class LLMClient:

    def generate(self, system_prompt: str, user_message: str) -> str:
        if not settings.LLM_API_URL:
            raise ServiceUnavailableException("Le chatbot n'est pas configuré")

        headers = {"Content-Type": "application/json"}
        api_key = settings.LLM_API_KEY.get_secret_value()
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload: dict = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "temperature": 0.3,
        }
        if settings.LLM_MODEL:
            payload["model"] = settings.LLM_MODEL

        try:
            with httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
                response = client.post(settings.LLM_API_URL, json=payload, headers=headers)
                response.raise_for_status()  
        except httpx.TimeoutException:
            logger.error("LLM : délai dépassé (%ss)", settings.LLM_TIMEOUT_SECONDS)
            raise ExternalTimeoutException("Le chatbot a mis trop de temps à répondre")
        except httpx.HTTPStatusError as exc:
            logger.error("LLM : statut HTTP %s", exc.response.status_code)
            raise ExternalServiceException("Le service de chatbot a renvoyé une erreur")
        except httpx.RequestError as exc:
            logger.error("LLM injoignable : %s", type(exc).__name__)
            raise ExternalServiceException("Le service de chatbot est injoignable")

        return self._extraire_reponse(response)

    @staticmethod
    def _extraire_reponse(response: httpx.Response) -> str:
        try:
            texte = response.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, ValueError):
            logger.error("LLM : format de réponse inattendu")
            raise ExternalServiceException("Réponse invalide du service de chatbot")

        if not isinstance(texte, str) or not texte.strip():
            logger.error("LLM : réponse vide")
            raise ExternalServiceException("Réponse vide du service de chatbot")
        return texte.strip()