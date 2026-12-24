from datetime import datetime

from pydantic import BaseModel, Field , model_validator
from fastapi import Query
from app.modules.colis.models import PrioriteColis, StatutColis

from app.modules.destinataires.schemas import DestinataireCreate



class ColisCreate(BaseModel):
    description: str = Field(min_length=3, max_length=255, examples=["Téléphone portable"])
    poids: float = Field(gt=0, examples=[1.5])
    priorite: PrioriteColis = PrioriteColis.NORMALE
    ville_destination: str = Field(min_length=2, max_length=100, examples=["Casablanca"])
    zone_id: int = Field(gt=0, examples=[1])
    client_expediteur_id: int | None = Field(default=None, gt=0, description="Réservé au gestionnaire (un client est son propre expéditeur)")
    destinataire_id: int | None = Field(default=None, gt=0, description="Réservé au gestionnaire : destinataire déjà enregistré")
    destinataire: DestinataireCreate | None = Field(default=None, description="Coordonnées du destinataire (obligatoire pour un client)")

    @model_validator(mode="after")
    def un_seul_destinataire(self):
        if (self.destinataire_id is None) == (self.destinataire is None):
            raise ValueError("Fournir soit 'destinataire_id', soit 'destinataire' (un seul des deux)")
        return self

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

class StatutPublicResponse(BaseModel):
    statut: StatutColis
    derniere_mise_a_jour: datetime
    ville_destination: str