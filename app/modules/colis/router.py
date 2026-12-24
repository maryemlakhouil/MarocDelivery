from typing import Literal

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.common.pagination import Page, PaginationParams
from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user, require_gestionnaire, require_roles
from app.modules.auth.models import Role, Utilisateur
from app.modules.clients.repository import ClientRepository
from app.modules.colis.repository import ColisRepository
from app.modules.colis.schemas import (AffectationRequest,ColisCreate,ColisFilters,ColisResponse,ColisUpdate,StatutPublicResponse,StatutRequest,SuiviResponse,)
from app.modules.colis.service import ColisService
from app.modules.destinataires.repository import DestinataireRepository
from app.modules.historique.repository import HistoriqueRepository
from app.modules.livreurs.repository import LivreurRepository
from app.modules.zones.repository import ZoneRepository

router = APIRouter(prefix="/colis", tags=["Colis"])

peut_creer = require_roles(Role.GESTIONNAIRE, Role.CLIENT_EXPEDITEUR)
peut_changer_statut = require_roles(Role.GESTIONNAIRE, Role.LIVREUR)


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
def create_colis(data: ColisCreate,user: Utilisateur = Depends(peut_creer),service: ColisService = Depends(get_colis_service),):
    return service.create_colis(data, user)


@router.get("", response_model=Page[ColisResponse])
def list_colis(filters: ColisFilters = Depends(),sort_by: Literal["id", "date_creation", "poids", "ville_destination"] = "id",order: Literal["asc", "desc"] = "asc",
    params: PaginationParams = Depends(),
    user: Utilisateur = Depends(get_current_user),
    service: ColisService = Depends(get_colis_service),
):
    return service.list_colis(filters, sort_by, order, params, user)


@router.get("/{colis_id}", response_model=ColisResponse)
def get_colis(colis_id: int,user: Utilisateur = Depends(get_current_user),service: ColisService = Depends(get_colis_service),):
    return service.get_colis(colis_id, user)


@router.put( "/{colis_id}",response_model=ColisResponse,dependencies=[Depends(require_gestionnaire)],)
def update_colis(colis_id: int,data: ColisUpdate,service: ColisService = Depends(get_colis_service),):
    return service.update_colis(colis_id, data)

@router.patch("/{colis_id}/affectation",response_model=ColisResponse,dependencies=[Depends(require_gestionnaire)],)
def affecter_livreur(colis_id: int,data: AffectationRequest,service: ColisService = Depends(get_colis_service),):
    return service.affecter_livreur(colis_id, data.livreur_id)


@router.patch("/{colis_id}/statut", response_model=ColisResponse)
def changer_statut(colis_id: int,data: StatutRequest,user: Utilisateur = Depends(peut_changer_statut),service: ColisService = Depends(get_colis_service),):
    return service.changer_statut(colis_id, data, user)

@router.delete("/{colis_id}",status_code=status.HTTP_204_NO_CONTENT,dependencies=[Depends(require_gestionnaire)],)
def delete_colis(colis_id: int, service: ColisService = Depends(get_colis_service)):
    service.delete_colis(colis_id)


# ---------- Accès public 

suivi_router = APIRouter(prefix="/suivi", tags=["Suivi public"])


@suivi_router.get("/{numero_suivi}", response_model=SuiviResponse)
def suivre_colis(numero_suivi: str, service: ColisService = Depends(get_colis_service)):
    return service.suivre_colis(numero_suivi)


public_router = APIRouter(prefix="/public", tags=["Suivi public"])


@public_router.get("/colis/{colis_id}/statut", response_model=StatutPublicResponse)
def statut_public(colis_id: int, service: ColisService = Depends(get_colis_service)):
    return service.statut_public(colis_id)