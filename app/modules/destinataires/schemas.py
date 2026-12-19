from pydantic import BaseModel, EmailStr, Field


class DestinataireCreate(BaseModel):
    nom: str = Field(min_length=2, max_length=100, examples=["Tazi"])
    prenom: str = Field(min_length=2, max_length=100, examples=["Omar"])
    email: EmailStr = Field(examples=["omar.tazi@example.com"])
    telephone: str = Field(min_length=8, max_length=20, examples=["0678901234"])
    adresse: str = Field(min_length=5, max_length=255, examples=["5 avenue Hassan II, Casablanca"])


class DestinataireUpdate(BaseModel):
    nom: str | None = Field(default=None, min_length=2, max_length=100)
    prenom: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = None
    telephone: str | None = Field(default=None, min_length=8, max_length=20)
    adresse: str | None = Field(default=None, min_length=5, max_length=255)


class DestinataireResponse(BaseModel):
    id: int
    nom: str
    prenom: str
    email: str
    telephone: str
    adresse: str