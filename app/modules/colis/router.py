from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from typing import Literal

from app.core.database import get_db
from app.modules.clients.repository import ClientRepository
from app.modules.colis.repository import ColisRepository
from app.modules.colis.schemas import (
    AffectationRequest,
    ColisCreate,
    ColisResponse,
    ColisUpdate,
    StatutRequest,
    SuiviResponse,
)
from app.modules.colis.service import ColisService
from app.modules.destinataires.repository import DestinataireRepository
from app.modules.historique.repository import HistoriqueRepository
from app.modules.livreurs.repository import LivreurRepository
from app.modules.zones.repository import ZoneRepository

from app.common.pagination import Page, PaginationParams
from app.modules.colis.schemas import ColisFilters
from app.modules.auth.dependencies import require_gestionnaire

router = APIRouter(prefix="/colis",tags=["Colis"],dependencies=[Depends(require_gestionnaire)],)

# Tous les repositories partagent la meme session db 

def get_colis_service(db: Session = Depends(get_db)) -> ColisService:
    return ColisService(
        ColisRepository(db),
        HistoriqueRepository(db),
        ZoneRepository(db),
        ClientRepository(db),
        DestinataireRepository(db),
        LivreurRepository(db),
    )


@router.post("", response_model=ColisResponse, status_code=status.HTTP_201_CREATED)
def create_colis(data: ColisCreate, service: ColisService = Depends(get_colis_service)):
    return service.create_colis(data)


@router.get("", response_model=Page[ColisResponse])
def list_colis(filters: ColisFilters = Depends(),sort_by: Literal["id", "date_creation", "poids", "ville_destination"] = "id",
    order: Literal["asc", "desc"] = "asc",
    params: PaginationParams = Depends(),
    service: ColisService = Depends(get_colis_service),
):
    return service.list_colis(filters, sort_by, order, params)

@router.get("/{colis_id}", response_model=ColisResponse)
def get_colis(colis_id: int, service: ColisService = Depends(get_colis_service)):
    return service.get_colis(colis_id)


@router.put("/{colis_id}", response_model=ColisResponse)
def update_colis(colis_id: int,data: ColisUpdate,service: ColisService = Depends(get_colis_service),):
    return service.update_colis(colis_id, data)


@router.patch("/{colis_id}/affectation", response_model=ColisResponse)
def affecter_livreur(colis_id: int,data: AffectationRequest,service: ColisService = Depends(get_colis_service),):
    return service.affecter_livreur(colis_id, data.livreur_id)

@router.patch("/{colis_id}/statut", response_model=ColisResponse)
def changer_statut(colis_id: int,data: StatutRequest,service: ColisService = Depends(get_colis_service),):
    return service.changer_statut(colis_id, data)

@router.delete("/{colis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_colis(colis_id: int, service: ColisService = Depends(get_colis_service)):
    service.delete_colis(colis_id)

suivi_router = APIRouter(prefix="/suivi", tags=["Suivi public"])

@suivi_router.get("/{numero_suivi}", response_model=SuiviResponse)
def suivre_colis(numero_suivi: str, service: ColisService = Depends(get_colis_service)):
    return service.suivre_colis(numero_suivi)