from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.livreurs.repository import LivreurRepository
from app.modules.livreurs.schemas import LivreurCreate, LivreurResponse, LivreurUpdate
from app.modules.livreurs.service import LivreurService
from app.modules.zones.repository import ZoneRepository
from app.modules.colis.repository import ColisRepository
router = APIRouter(prefix="/livreurs", tags=["Livreurs"])


def get_livreur_service(db: Session = Depends(get_db)) -> LivreurService:
    return LivreurService(LivreurRepository(db), ZoneRepository(db))


@router.post("", response_model=LivreurResponse, status_code=status.HTTP_201_CREATED)
def create_livreur(data: LivreurCreate, service: LivreurService = Depends(get_livreur_service)):
    return service.create_livreur(data)


@router.get("", response_model=list[LivreurResponse])
def list_livreurs(zone_id: int | None = None,service: LivreurService = Depends(get_livreur_service),):
    return service.list_livreurs(zone_id)


@router.get("/{livreur_id}", response_model=LivreurResponse)
def get_livreur(livreur_id: int, service: LivreurService = Depends(get_livreur_service)):
    return service.get_livreur(livreur_id)

def get_livreur_service(db: Session = Depends(get_db)) -> LivreurService:
    return LivreurService(LivreurRepository(db), ZoneRepository(db), ColisRepository(db))

@router.put("/{livreur_id}", response_model=LivreurResponse)
def update_livreur(livreur_id: int,data: LivreurUpdate,service: LivreurService = Depends(get_livreur_service),):
    return service.update_livreur(livreur_id, data)


@router.delete("/{livreur_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_livreur(livreur_id: int, service: LivreurService = Depends(get_livreur_service)):
    service.delete_livreur(livreur_id)