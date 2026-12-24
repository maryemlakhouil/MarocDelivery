from app.modules.auth.models import Role, Utilisateur
from app.modules.colis.models import Colis


def peut_acceder(colis: Colis, user: Utilisateur) -> bool:
    if user.role == Role.GESTIONNAIRE:
        return True
    if user.role == Role.CLIENT_EXPEDITEUR:
        return (
            user.client_expediteur_id is not None
            and colis.client_expediteur_id == user.client_expediteur_id
        )
    if user.role == Role.LIVREUR:
        return (
            user.livreur_id is not None
            and colis.livreur_id is not None
            and colis.livreur_id == user.livreur_id
        )
    return False
