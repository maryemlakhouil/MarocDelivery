from app.modules.colis.models import Colis, StatutColis
from app.modules.colis.schemas import ColisCreate, ColisResponse


def create_to_model(data: ColisCreate, numero_suivi: str) -> Colis:
    return Colis(
        numero_suivi=numero_suivi,
        description=data.description,
        poids=data.poids,
        statut=StatutColis.CREE,
        priorite=data.priorite,
        ville_destination=data.ville_destination,
        client_expediteur_id=data.client_expediteur_id,
        destinataire_id=data.destinataire_id,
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