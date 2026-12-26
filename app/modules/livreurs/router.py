from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.livreurs.repository import LivreurRepository
from app.modules.livreurs.schemas import LivreurCreate, LivreurResponse, LivreurUpdate
from app.modules.livreurs.service import LivreurService
from app.modules.zones.repository import ZoneRepository
from app.modules.colis.repository import ColisRepository
from typing import Literal
from fastapi import APIRouter, Depends, Query, status
from app.common.pagination import Page, PaginationParams
from app.modules.auth.dependencies import require_gestionnaire
from app.modules.auth.repository import UtilisateurRepository

router = APIRouter(prefix="/livreurs",tags=["Livreurs"],dependencies=[Depends(require_gestionnaire)],)

def get_livreur_service(db: Session = Depends(get_db)) -> LivreurService:
    return LivreurService(LivreurRepository(db),ZoneRepository(db),ColisRepository(db),UtilisateurRepository(db),)

@router.post("", response_model=LivreurResponse, status_code=status.HTTP_201_CREATED)
def create_livreur(data: LivreurCreate, service: LivreurService = Depends(get_livreur_service)):
    return service.create_livreur(data)


@router.get("", response_model=Page[LivreurResponse])
def list_livreurs(
    zone_id: int | None = Query(default=None, gt=0),
    q: str | None = Query(
        default=None,
        min_length=2,
        max_length=50,
        description="Mot-clé : nom, prénom, téléphone ou véhicule",
    ),
    sort_by: Literal["id", "nom", "prenom"] = "id",
    order: Literal["asc", "desc"] = "asc",
    params: PaginationParams = Depends(),
    service: LivreurService = Depends(get_livreur_service),
):
    return service.list_livreurs(zone_id, q, sort_by, order, params)

@router.get("/{livreur_id}", response_model=LivreurResponse)
def get_livreur(livreur_id: int, service: LivreurService = Depends(get_livreur_service)):
    return service.get_livreur(livreur_id)

def get_livreur_service(db: Session = Depends(get_db)) -> LivreurService:
    return LivreurService(LivreurRepository(db), ZoneRepository(db), ColisRepository(db),UtilisateurRepository(db))

@router.put("/{livreur_id}", response_model=LivreurResponse)
def update_livreur(livreur_id: int,data: LivreurUpdate,service: LivreurService = Depends(get_livreur_service),):
    return service.update_livreur(livreur_id, data)


@router.delete("/{livreur_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_livreur(livreur_id: int, service: LivreurService = Depends(get_livreur_service)):
    service.delete_livreur(livreur_id)