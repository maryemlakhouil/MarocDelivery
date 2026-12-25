from app.modules.auth import mapper as auth_mapper
from app.modules.auth.schemas import RegisterRequest
from app.modules.chatbot.mapper import colis_to_context
from app.modules.colis import mapper as colis_mapper
from app.modules.colis.models import PrioriteColis, StatutColis
from app.modules.colis.schemas import ColisCreate
from app.modules.historique.models import HistoriqueLivraison
from app.modules.zones import mapper as zone_mapper
from app.modules.zones.models import Zone
from app.modules.zones.schemas import ZoneCreate
from tests.unit.builders import MAINTENANT, faire_colis, un_livreur


def _historique() -> list[HistoriqueLivraison]:
    return [
        HistoriqueLivraison(
            id=1, colis_id=1, statut=StatutColis.CREE, date_changement=MAINTENANT, commentaire="Colis créé"
        )
    ]


# ---------- Colis ----------

def test_creation_de_colis_commence_toujours_au_statut_cree():
    data = ColisCreate(
        description="Livre", poids=0.8, ville_destination="Rabat", zone_id=1,
        client_expediteur_id=10, destinataire_id=3,
    )
    colis = colis_mapper.create_to_model(data, "SDMS-20260115-AAAAAA", client_expediteur_id=10, destinataire_id=3)

    assert colis.statut == StatutColis.CREE
    assert colis.priorite == PrioriteColis.NORMALE
    assert colis.numero_suivi == "SDMS-20260115-AAAAAA"
    assert (colis.client_expediteur_id, colis.destinataire_id, colis.zone_id) == (10, 3, 1)


def test_colis_vers_reponse():
    reponse = colis_mapper.model_to_response(faire_colis(livreur_id=5))
    assert reponse.id == 1
    assert reponse.livreur_id == 5
    assert reponse.statut == StatutColis.CREE


def test_suivi_public_ne_contient_aucune_donnee_personnelle():
    reponse = colis_mapper.to_suivi_response(faire_colis(livreur_id=5), _historique())

    assert set(reponse.model_dump()) == {
        "numero_suivi", "statut", "ville_destination", "date_creation", "historique",
    }
    assert len(reponse.historique) == 1


def test_statut_public():
    reponse = colis_mapper.to_statut_public(faire_colis(), MAINTENANT)
    assert reponse.ville_destination == "Casablanca"
    assert reponse.derniere_mise_a_jour == MAINTENANT


# ---------- Authentification ----------

def test_la_reponse_utilisateur_ne_contient_jamais_le_hash():
    reponse = auth_mapper.user_to_response(un_livreur(5))
    assert "mot_de_passe_hash" not in reponse.model_dump()
    assert reponse.livreur_id == 5


def test_inscription_vers_profil_client():
    data = RegisterRequest(
        email="sara@example.com", password="MotDePasse123", nom="Benani", prenom="Sara",
        telephone="0661234567", adresse="12 rue Mohammed V, Marrakech",
    )
    client = auth_mapper.register_to_client(data, "sara@example.com")
    assert (client.nom, client.prenom, client.email) == ("Benani", "Sara", "sara@example.com")


# ---------- Zones ----------

def test_mapper_zone():
    zone = zone_mapper.create_to_model(ZoneCreate(nom="Gueliz", code_postal="40000"))
    assert (zone.nom, zone.code_postal) == ("Gueliz", "40000")

    reponse = zone_mapper.model_to_response(Zone(id=3, nom="Gueliz", code_postal="40000"))
    assert reponse.id == 3


# ---------- Contexte du chatbot ----------

def test_le_contexte_du_chatbot_ne_contient_que_des_donnees_publiques():
    contexte = colis_to_context(faire_colis(livreur_id=5), _historique())

    assert "SDMS-20260115-ABC123" in contexte
    assert "cree" in contexte
    assert "15/01/2026" in contexte
    assert "Téléphone portable" not in contexte  # la description n'est pas communiquée
    assert "livreur" not in contexte.lower()