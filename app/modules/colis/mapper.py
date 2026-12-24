from app.modules.colis.models import Colis, StatutColis
from app.modules.colis.schemas import ColisCreate, ColisResponse, StatutPublicResponse
from datetime import datetime
from app.modules.colis.schemas import SuiviEvenement, SuiviResponse
from app.modules.historique.models import HistoriqueLivraison


def create_to_model(data: ColisCreate,numero_suivi: str,client_expediteur_id: int,destinataire_id: int,) -> Colis:
    return Colis(
        numero_suivi=numero_suivi,
        description=data.description,
        poids=data.poids,
        statut=StatutColis.CREE,
        priorite=data.priorite,
        ville_destination=data.ville_destination,
        client_expediteur_id=client_expediteur_id,
        destinataire_id=destinataire_id,
        zone_id=data.zone_id,
    )

def model_to_response(colis: Colis) -> ColisResponse:
    return ColisResponse(
        id=colis.id,
        numero_suivi=colis.numero_suivi,
        description=colis.description,
        poids=colis.poids,
        statut=colis.statut,
        priorite=colis.priorite,
        ville_destination=colis.ville_destination,
        preuve_livraison=colis.preuve_livraison,
        date_creation=colis.date_creation,
        livreur_id=colis.livreur_id,
        client_expediteur_id=colis.client_expediteur_id,
        destinataire_id=colis.destinataire_id,
        zone_id=colis.zone_id,
    )


def to_suivi_response(colis: Colis, historiques: list[HistoriqueLivraison]) -> SuiviResponse:
    return SuiviResponse(
        numero_suivi=colis.numero_suivi,
        statut=colis.statut,
        ville_destination=colis.ville_destination,
        date_creation=colis.date_creation,
        historique=[
            SuiviEvenement(
                statut=h.statut,
                date_changement=h.date_changement,
                commentaire=h.commentaire,
            )
            for h in historiques
        ],
    )

def to_statut_public(colis: Colis, derniere_mise_a_jour: datetime) -> StatutPublicResponse:
    return StatutPublicResponse(
        statut=colis.statut,
        derniere_mise_a_jour=derniere_mise_a_jour,
        ville_destination=colis.ville_destination,
    )