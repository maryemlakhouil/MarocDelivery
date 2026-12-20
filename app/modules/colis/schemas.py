from datetime import datetime

from pydantic import BaseModel, Field
from fastapi import Query
from app.modules.colis.models import PrioriteColis, StatutColis


class ColisCreate(BaseModel):
    description: str = Field(min_length=3, max_length=255, examples=["Téléphone portable"])
    poids: float = Field(gt=0, examples=[1.5])  
    priorite: PrioriteColis = PrioriteColis.NORMALE
    ville_destination: str = Field(min_length=2, max_length=100, examples=["Casablanca"])
    client_expediteur_id: int = Field(gt=0, examples=[1])
    destinataire_id: int = Field(gt=0, examples=[1])
    zone_id: int = Field(gt=0, examples=[1])


class ColisUpdate(BaseModel):
    description: str | None = Field(default=None, min_length=3, max_length=255)
    poids: float | None = Field(default=None, gt=0)
    priorite: PrioriteColis | None = None
    ville_destination: str | None = Field(default=None, min_length=2, max_length=100)


class AffectationRequest(BaseModel):
    livreur_id: int = Field(gt=0, examples=[1])


class ColisResponse(BaseModel):
    id: int
    numero_suivi: str
    description: str
    poids: float
    statut: StatutColis
    priorite: PrioriteColis
    ville_destination: str
    preuve_livraison: str | None
    date_creation: datetime
    livreur_id: int | None
    client_expediteur_id: int
    destinataire_id: int
    zone_id: int

class StatutRequest(BaseModel):
    statut: StatutColis
    preuve_livraison: str | None = Field(
        default=None,
        min_length=3,
        max_length=255,
        examples=["Signature de M. Tazi"],
    )
    commentaire: str | None = Field(default=None, max_length=255)


class SuiviEvenement(BaseModel):
    statut: StatutColis
    date_changement: datetime
    commentaire: str | None


class SuiviResponse(BaseModel):
    numero_suivi: str
    statut: StatutColis
    ville_destination: str
    date_creation: datetime
    historique: list[SuiviEvenement]

class ColisFilters:

    def __init__(
        self,
        statut: StatutColis | None = None,
        priorite: PrioriteColis | None = None,
        zone_id: int | None = Query(default=None, gt=0),
        livreur_id: int | None = Query(default=None, gt=0),
        ville: str | None = Query(default=None, min_length=2, max_length=100),
        q: str | None = Query(
            default=None,
            min_length=2,
            max_length=50,
            description="Mot-clé : numéro de suivi, description ou ville",
        ),
    ):
        self.statut = statut
        self.priorite = priorite
        self.zone_id = zone_id
        self.livreur_id = livreur_id
        self.ville = ville
        self.q = q