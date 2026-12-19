from pydantic import BaseModel, EmailStr, Field


class ClientCreate(BaseModel):
    nom: str = Field(min_length=2, max_length=100, examples=["Benani"])
    prenom: str = Field(min_length=2, max_length=100, examples=["Sara"])
    email: EmailStr = Field(examples=["sara.benani@example.com"])
    telephone: str = Field(min_length=8, max_length=20, examples=["0661234567"])
    adresse: str = Field(min_length=5, max_length=255, examples=["12 rue Mohammed V, Marrakech"])


class ClientUpdate(BaseModel):
    nom: str | None = Field(default=None, min_length=2, max_length=100)
    prenom: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = None
    telephone: str | None = Field(default=None, min_length=8, max_length=20)
    adresse: str | None = Field(default=None, min_length=5, max_length=255)


class ClientResponse(BaseModel):
    id: int
    nom: str
    prenom: str
    email: str
    telephone: str
    adresse: str