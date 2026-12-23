from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import Utilisateur
from app.modules.auth.repository import UtilisateurRepository
from app.modules.auth.schemas import RegisterRequest, TokenResponse, UserResponse
from app.modules.auth.service import AuthService
from app.modules.clients.repository import ClientRepository

router = APIRouter(prefix="/auth", tags=["Authentification"])


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(UtilisateurRepository(db), ClientRepository(db))


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, service: AuthService = Depends(get_auth_service)):
    return service.register(data)


@router.post("/login", response_model=TokenResponse)
def login(form: OAuth2PasswordRequestForm = Depends(),service: AuthService = Depends(get_auth_service),):
    return service.login(form.username, form.password)


@router.get("/me", response_model=UserResponse)
def me(user: Utilisateur = Depends(get_current_user),service: AuthService = Depends(get_auth_service),):
    return service.get_profile(user)