from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from app.modules.auth.models import Role


class RegisterRequest(BaseModel):

    email: EmailStr = Field(examples=["sara.benani@example.com"])
    password: str = Field(min_length=8, max_length=72, examples=["MotDePasse123"])
    nom: str = Field(min_length=2, max_length=100, examples=["Benani"])
    prenom: str = Field(min_length=2, max_length=100, examples=["Sara"])
    telephone: str = Field(min_length=8, max_length=20, examples=["0661234567"])
    adresse: str = Field(min_length=5, max_length=255, examples=["12 rue Mohammed V, Marrakech"])

    # bcrypt ne lit que 72 OCTETS : les accents en prennent 2
    @field_validator("password")
    @classmethod
    def verifier_taille_en_octets(cls, valeur: str) -> str:
        if len(valeur.encode("utf-8")) > 72:
            raise ValueError("Le mot de passe ne doit pas dépasser 72 octets")
        return valeur


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int 


class UserResponse(BaseModel):
    id: int
    email: str
    role: Role
    actif: bool
    date_creation: datetime
    livreur_id: int | None
    client_expediteur_id: int | None

# Création d'un compte par le gestionnaire (livreur ou autre gestionnaire)

class UserCreateRequest(BaseModel):

    email: EmailStr = Field(examples=["youssef.alaoui@example.com"])
    password: str = Field(min_length=8, max_length=72, examples=["MotDePasse123"])
    role: Role
    livreur_id: int | None = Field(default=None, gt=0, description="Obligatoire pour le rôle LIVREUR")

    @field_validator("password")
    @classmethod
    def verifier_taille_en_octets(cls, valeur: str) -> str:
        if len(valeur.encode("utf-8")) > 72:
            raise ValueError("Le mot de passe ne doit pas dépasser 72 octets")
        return valeur

    @model_validator(mode="after")
    def verifier_role_et_profil(self):
        if self.role == Role.CLIENT_EXPEDITEUR:
            raise ValueError("Les clients expéditeurs s'inscrivent eux-mêmes via /auth/register")
        if self.role == Role.LIVREUR and self.livreur_id is None:
            raise ValueError("livreur_id est obligatoire pour le rôle LIVREUR")
        if self.role == Role.GESTIONNAIRE and self.livreur_id is not None:
            raise ValueError("livreur_id doit être vide pour le rôle GESTIONNAIRE")
        return self


class ActifRequest(BaseModel):
    actif: bool