from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import UnauthorizedException
from app.core.security import decode_access_token
from app.modules.auth.models import Utilisateur
from app.modules.auth.repository import UtilisateurRepository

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