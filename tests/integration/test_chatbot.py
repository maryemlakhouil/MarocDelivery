import pytest

from app.core.config import settings
from app.core.exceptions import ExternalServiceException, ExternalTimeoutException
from app.main import app
from app.modules.chatbot.router import get_llm_client
from tests.integration.helpers import creer_colis_client


def test_le_chatbot_est_public(client, fake_llm):
    r = client.post("/chatbot/messages", json={"message": "Quels sont vos services ?"})
    assert r.status_code == 200
    assert r.json() == {"reply": "Réponse simulée", "numero_suivi": None, "contexte_colis": False}
    system, user = fake_llm.calls[0]
    assert "Aucun colis précis" in system
    assert user == "Quels sont vos services ?"


def test_le_contexte_du_colis_ne_contient_aucune_donnee_personnelle(client, monde, fake_llm):
    numero = creer_colis_client(client, monde)["numero_suivi"]

    r = client.post(
        "/chatbot/messages",
        json={"message": "Où est mon colis ?", "numero_suivi": numero.lower()},
    )
    assert r.status_code == 200
    assert r.json()["contexte_colis"] is True

    system, _ = fake_llm.calls[0]
    assert numero in system and "cree" in system
    for secret in ("Benani", "Tazi", "Alaoui", "example.com", "Téléphone portable"):
        assert secret not in system


def test_numero_inconnu_donne_404_sans_appeler_le_llm(client, fake_llm):
    r = client.post(
        "/chatbot/messages",
        json={"message": "Où est mon colis ?", "numero_suivi": "SDMS-00000000-XXXXXX"},
    )
    assert r.status_code == 404
    assert fake_llm.calls == []


@pytest.mark.parametrize("message", ["a", "x" * 501])
def test_message_invalide_donne_422(client, fake_llm, message):
    assert client.post("/chatbot/messages", json={"message": message}).status_code == 422
    assert fake_llm.calls == []


def test_llm_trop_lent_donne_504(client, fake_llm):
    fake_llm.erreur = ExternalTimeoutException("Le chatbot a mis trop de temps à répondre")
    r = client.post("/chatbot/messages", json={"message": "Bonjour"})
    assert r.status_code == 504
    assert "trop de temps" in r.json()["detail"]


def test_llm_en_panne_donne_502(client, fake_llm):
    fake_llm.erreur = ExternalServiceException("Le service de chatbot est injoignable")
    assert client.post("/chatbot/messages", json={"message": "Bonjour"}).status_code == 502


def test_chatbot_non_configure_donne_503(client, monkeypatch):
    """Sans faux LLM et sans URL configurée : le vrai client refuse proprement (sans appel réseau)."""
    app.dependency_overrides.pop(get_llm_client, None)
    monkeypatch.setattr(settings, "LLM_API_URL", "")
    r = client.post("/chatbot/messages", json={"message": "Bonjour"})
    assert r.status_code == 503