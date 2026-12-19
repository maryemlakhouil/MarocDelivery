from app.modules.livreurs.models import Livreur
from app.modules.livreurs.schemas import LivreurCreate, LivreurResponse


def create_to_model(data: LivreurCreate) -> Livreur:
    return Livreur(
        nom=data.nom,
        prenom=data.prenom,
        telephone=data.telephone,
        vehicule=data.vehicule,
        zone_id=data.zone_id,
    )


def model_to_response(livreur: Livreur) -> LivreurResponse:
    return LivreurResponse(
        id=livreur.id,
        nom=livreur.nom,
        prenom=livreur.prenom,
        telephone=livreur.telephone,
        vehicule=livreur.vehicule,
        zone_id=livreur.zone_id,
    )