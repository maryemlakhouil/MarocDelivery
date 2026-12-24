import logging

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.auth import mapper
from app.modules.auth.models import Role, Utilisateur
from app.modules.auth.repository import UtilisateurRepository
from app.modules.clients.repository import ClientRepository
from app.core.exceptions import (BusinessRuleException,ConflictException,ForbiddenException,NotFoundException,UnauthorizedException,)
from app.modules.auth.schemas import (RegisterRequest,TokenResponse,UserCreateRequest,UserResponse,)
from app.modules.livreurs.repository import LivreurRepository
logger = logging.getLogger(__name__)

_HASH_FACTICE = hash_password("mot-de-passe-factice")

class AuthService:

    def __init__(self,repository: UtilisateurRepository,client_repository: ClientRepository,livreur_repository: LivreurRepository,):
        self.repository = repository
        self.client_repository = client_repository
        self.livreur_repository = livreur_repository

    def register(self, data: RegisterRequest) -> UserResponse:
        email = data.email.strip().lower()

        if self.repository.get_by_email(email):
            raise ConflictException("Un compte avec cet email existe déjà")

        if self.client_repository.get_by_email(email):
            raise ConflictException("Cet email correspond déjà à un client enregistré, contactez SmartLogi")

        # Profil client + compte dans UNE transaction : tout ou rien
        client = self.client_repository.add(mapper.register_to_client(data, email))
        user = self.repository.add(
            Utilisateur(
                email=email,
                mot_de_passe_hash=hash_password(data.password),
                role=Role.CLIENT_EXPEDITEUR,
                client_expediteur_id=client.id,
            )
        )
        user = self.repository.save(user)

        logger.info("Inscription : utilisateur id=%s (client id=%s)", user.id, client.id)
        return mapper.user_to_response(user)

    def login(self, email: str, password: str) -> TokenResponse:
        user = self.repository.get_by_email(email.strip().lower())

        hash_a_verifier = user.mot_de_passe_hash if user else _HASH_FACTICE
        mot_de_passe_ok = verify_password(password, hash_a_verifier)

        if user is None or not mot_de_passe_ok:
            logger.warning("Échec de connexion (utilisateur id=%s)", user.id if user else None)
            raise UnauthorizedException("Email ou mot de passe incorrect")

        if not user.actif:
            raise ForbiddenException("Ce compte est désactivé")

        token = create_access_token(user.id, user.role.value)
        logger.info("Connexion : utilisateur id=%s role=%s", user.id, user.role.value)
        return TokenResponse(
            access_token=token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    def get_profile(self, user: Utilisateur) -> UserResponse:
        return mapper.user_to_response(user)

    def create_user(self, data: UserCreateRequest) -> UserResponse:
        email = data.email.strip().lower()

        if self.repository.get_by_email(email):
            raise ConflictException("Un compte avec cet email existe déjà")

        if data.role == Role.LIVREUR:
            if self.livreur_repository.get_by_id(data.livreur_id) is None:
                raise NotFoundException(f"Livreur {data.livreur_id} introuvable")
            if self.repository.get_by_livreur_id(data.livreur_id):
                raise ConflictException(f"Le livreur {data.livreur_id} a déjà un compte")

        user = self.repository.add(
            Utilisateur(
                email=email,
                mot_de_passe_hash=hash_password(data.password),
                role=data.role,
                livreur_id=data.livreur_id,
            )
        )
        user = self.repository.save(user)
        logger.info("Compte créé : utilisateur id=%s role=%s", user.id, user.role.value)
        return mapper.user_to_response(user)

    def set_actif(self, user_id: int, actif: bool, acteur: Utilisateur) -> UserResponse:
        user = self.repository.get_by_id(user_id)
        if user is None:
            raise NotFoundException(f"Utilisateur {user_id} introuvable")
        if user.id == acteur.id and not actif:
            raise BusinessRuleException("Vous ne pouvez pas désactiver votre propre compte")

        user.actif = actif
        user = self.repository.save(user)
        logger.info("Compte id=%s : actif=%s (par utilisateur id=%s)", user.id, actif, acteur.id)
        return mapper.user_to_response(user)