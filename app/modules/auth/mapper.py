from app.modules.auth.models import Utilisateur
from app.modules.auth.schemas import RegisterRequest, UserResponse
from app.modules.clients.models import ClientExpediteur


def register_to_client(data: RegisterRequest, email: str) -> ClientExpediteur:
    return ClientExpediteur(
        nom=data.nom,
        prenom=data.prenom,
        email=email,
        telephone=data.telephone,
        adresse=data.adresse,
    )


def user_to_response(user: Utilisateur) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        role=user.role,
        actif=user.actif,
        date_creation=user.date_creation,
        livreur_id=user.livreur_id,
        client_expediteur_id=user.client_expediteur_id,
    )