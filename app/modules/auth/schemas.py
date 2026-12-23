from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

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