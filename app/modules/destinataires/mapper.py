from app.modules.destinataires.models import Destinataire
from app.modules.destinataires.schemas import DestinataireCreate, DestinataireResponse


def create_to_model(data: DestinataireCreate) -> Destinataire:
    return Destinataire(
        nom=data.nom,
        prenom=data.prenom,
        email=data.email,
        telephone=data.telephone,
        adresse=data.adresse,
    )


def model_to_response(dest: Destinataire) -> DestinataireResponse:
    return DestinataireResponse(
        id=dest.id,
        nom=dest.nom,
        prenom=dest.prenom,
        email=dest.email,
        telephone=dest.telephone,
        adresse=dest.adresse,
    )