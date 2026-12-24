from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.modules.auth.models import Utilisateur
from app.modules.auth.repository import UtilisateurRepository
import logging
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.modules.auth.models import Role

logger = logging.getLogger(__name__) 
# auto_error=False : c'est NOUS qui renvoyons le 401 
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


def get_current_user(token: str | None = Depends(oauth2_scheme),db: Session = Depends(get_db),) -> Utilisateur:
    if token is None:
        raise UnauthorizedException("Authentification requise")

    payload = decode_access_token(token)  

    try:
        user_id = int(payload["sub"])
    except (KeyError, ValueError):
        raise UnauthorizedException("Token invalide")

    # On relit l'utilisateur en base : 
    user = UtilisateurRepository(db).get_by_id(user_id)
    if user is None or not user.actif:
        raise UnauthorizedException("Compte introuvable ou désactivé")
    return user

def require_roles(*roles: Role):

    def verifier_role(user: Utilisateur = Depends(get_current_user)) -> Utilisateur:
        if user.role not in roles:
            logger.warning("Accès refusé : utilisateur id=%s role=%s", user.id, user.role.value)
            raise ForbiddenException("Droits insuffisants pour cette opération")
        return user

    return verifier_role


# Raccourci réutilisé dans plusieurs routers
require_gestionnaire = require_roles(Role.GESTIONNAIRE)