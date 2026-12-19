from app.modules.clients.models import ClientExpediteur
from app.modules.clients.schemas import ClientCreate, ClientResponse


def create_to_model(data: ClientCreate) -> ClientExpediteur:
    return ClientExpediteur(
        nom=data.nom,
        prenom=data.prenom,
        email=data.email,
        telephone=data.telephone,
        adresse=data.adresse,
    )


def model_to_response(client: ClientExpediteur) -> ClientResponse:
    return ClientResponse(
        id=client.id,
        nom=client.nom,
        prenom=client.prenom,
        email=client.email,
        telephone=client.telephone,
        adresse=client.adresse,
    )