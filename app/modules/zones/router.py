from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.zones.repository import ZoneRepository
from app.modules.zones.schemas import ZoneCreate, ZoneResponse, ZoneUpdate
from app.modules.zones.service import ZoneService
from app.modules.livreurs.repository import LivreurRepository
from app.modules.colis.repository import ColisRepository
from app.modules.auth.dependencies import get_current_user, require_gestionnaire

router = APIRouter(prefix="/zones", tags=["Zones"])


def get_zone_service(db: Session = Depends(get_db)) -> ZoneService:
    return ZoneService(ZoneRepository(db), LivreurRepository(db), ColisRepository(db))


@router.post("", response_model=ZoneResponse, status_code=status.HTTP_201_CREATED,dependencies=[Depends(require_gestionnaire)])
def create_zone(data: ZoneCreate, service: ZoneService = Depends(get_zone_service)):
    return service.create_zone(data)


@router.get("", response_model=list[ZoneResponse],dependencies=[Depends(get_current_user)])
def list_zones(service: ZoneService = Depends(get_zone_service)):
    return service.list_zones()


@router.get("/{zone_id}", response_model=ZoneResponse,dependencies=[Depends(get_current_user)])
def get_zone(zone_id: int, service: ZoneService = Depends(get_zone_service)):
    return service.get_zone(zone_id)


@router.put("/{zone_id}", response_model=ZoneResponse,dependencies=[Depends(require_gestionnaire)])
def update_zone( zone_id: int, data: ZoneUpdate, service: ZoneService = Depends(get_zone_service)):
    return service.update_zone(zone_id, data)


@router.delete("/{zone_id}", status_code=status.HTTP_204_NO_CONTENT,dependencies=[Depends(require_gestionnaire)])
def delete_zone(zone_id: int, service: ZoneService = Depends(get_zone_service)):
    service.delete_zone(zone_id)





