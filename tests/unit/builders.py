from datetime import datetime, timezone

from app.modules.auth.models import Role, Utilisateur
from app.modules.colis.models import Colis, PrioriteColis, StatutColis

MAINTENANT = datetime(2026, 1, 15, 10, 30, tzinfo=timezone.utc)


def faire_colis(**champs) -> Colis:
    valeurs = dict(
        id=1,
        numero_suivi="SDMS-20260115-ABC123",
        description="Téléphone portable",
        poids=1.5,
        statut=StatutColis.CREE,
        priorite=PrioriteColis.NORMALE,
        ville_destination="Casablanca",
        preuve_livraison=None,
        date_creation=MAINTENANT,
        livreur_id=None,
        client_expediteur_id=10,
        destinataire_id=20,
        zone_id=1,
    )
    valeurs.update(champs)
    return Colis(**valeurs)


def faire_utilisateur(role: Role, **champs) -> Utilisateur:
    valeurs = dict(
        id=1,
        email="user@example.com",
        mot_de_passe_hash="hash-factice",
        role=role,
        actif=True,
        date_creation=MAINTENANT,
        livreur_id=None,
        client_expediteur_id=None,
    )
    valeurs.update(champs)
    return Utilisateur(**valeurs)


def un_gestionnaire() -> Utilisateur:
    return faire_utilisateur(Role.GESTIONNAIRE, id=1)


def un_client(client_id: int = 10) -> Utilisateur:
    return faire_utilisateur(Role.CLIENT_EXPEDITEUR, id=2, client_expediteur_id=client_id)


def un_livreur(livreur_id: int = 5) -> Utilisateur:
    return faire_utilisateur(Role.LIVREUR, id=3, livreur_id=livreur_id)


def avec_id(objet, id_: int = 1):
    objet.id = id_
    if hasattr(objet, "date_creation") and objet.date_creation is None:
        objet.date_creation = MAINTENANT
    if hasattr(objet, "actif") and objet.actif is None:
        objet.actif = True
    return objet