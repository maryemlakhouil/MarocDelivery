from unittest.mock import create_autospec

import pytest

from app.core.exceptions import NotFoundException
from app.modules.chatbot.client import LLMClient
from app.modules.chatbot.schemas import ChatRequest
from app.modules.chatbot.service import ChatbotService
from app.modules.colis.repository import ColisRepository
from app.modules.historique.repository import HistoriqueRepository
from tests.unit.builders import faire_colis


@pytest.fixture
def service() -> ChatbotService:
    service = ChatbotService(
        create_autospec(ColisRepository, instance=True),
        create_autospec(HistoriqueRepository, instance=True),
        create_autospec(LLMClient, instance=True), 
    )
    service.llm_client.generate.return_value = "Réponse simulée"
    return service


def test_question_sans_numero_de_suivi(service):
    reponse = service.repondre(ChatRequest(message="Quels sont vos services ?"))

    assert reponse.reply == "Réponse simulée"
    assert reponse.contexte_colis is False
    service.colis_repository.get_by_numero_suivi.assert_not_called()
    system, user = service.llm_client.generate.call_args.args
    assert "Aucun colis précis" in system
    assert user == "Quels sont vos services ?"  


def test_question_avec_numero_de_suivi_envoie_le_contexte(service):
    service.colis_repository.get_by_numero_suivi.return_value = faire_colis()
    service.historique_repository.get_by_colis.return_value = []

    reponse = service.repondre(ChatRequest(message="Où est mon colis ?", numero_suivi="sdms-20260115-abc123"))

    service.colis_repository.get_by_numero_suivi.assert_called_once_with("SDMS-20260115-ABC123")
    assert reponse.contexte_colis is True
    system, _ = service.llm_client.generate.call_args.args
    assert "CONTEXTE" in system and "SDMS-20260115-ABC123" in system


def test_numero_inconnu_n_appelle_pas_le_llm(service):
    service.colis_repository.get_by_numero_suivi.return_value = None
    with pytest.raises(NotFoundException):
        service.repondre(ChatRequest(message="Où est mon colis ?", numero_suivi="SDMS-00000000-XXXXXX"))
    service.llm_client.generate.assert_not_called()