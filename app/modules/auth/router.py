from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import Utilisateur
from app.modules.auth.repository import UtilisateurRepository
from app.modules.auth.service import AuthService
from app.modules.clients.repository import ClientRepository
from app.modules.auth.dependencies import get_current_user, require_gestionnaire
from app.modules.auth.schemas import (ActifRequest,RegisterRequest,TokenResponse,UserCreateRequest,UserResponse,)
from app.modules.livreurs.repository import LivreurRepository

router = APIRouter(prefix="/auth", tags=["Authentification"])

def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(UtilisateurRepository(db), ClientRepository(db), LivreurRepository(db))

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, service: AuthService = Depends(get_auth_service)):
    return service.register(data)


@router.post("/login", response_model=TokenResponse)
def login(form: OAuth2PasswordRequestForm = Depends(),service: AuthService = Depends(get_auth_service),):
    return service.login(form.username, form.password)


@router.get("/me", response_model=UserResponse)
def me(user: Utilisateur = Depends(get_current_user),service: AuthService = Depends(get_auth_service),):
    return service.get_profile(user)

# Créer un compte livreur ou gestionnaire (réservé au gestionnaire)

@router.post("/users",response_model=UserResponse,status_code=status.HTTP_201_CREATED,dependencies=[Depends(require_gestionnaire)],)
def create_user(data: UserCreateRequest, service: AuthService = Depends(get_auth_service)):
    return service.create_user(data)

# Activer ou désactiver un compte

@router.patch("/users/{user_id}/actif", response_model=UserResponse)
def set_actif(user_id: int,data: ActifRequest,admin: Utilisateur = Depends(require_gestionnaire),service: AuthService = Depends(get_auth_service),):
    return service.set_actif(user_id, data.actif, admin)