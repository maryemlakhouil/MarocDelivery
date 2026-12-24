from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.destinataires.repository import DestinataireRepository
from app.modules.destinataires.schemas import (
    DestinataireCreate,
    DestinataireResponse,
    DestinataireUpdate,
)
from app.modules.auth.dependencies import require_gestionnaire
from app.modules.colis.repository import ColisRepository
from app.modules.destinataires.service import DestinataireService

router = APIRouter(prefix="/destinataires",tags=["Destinataires"],dependencies=[Depends(require_gestionnaire)],)

def get_destinataire_service(db: Session = Depends(get_db)) -> DestinataireService:
    return DestinataireService(DestinataireRepository(db), ColisRepository(db))

@router.post("", response_model=DestinataireResponse, status_code=status.HTTP_201_CREATED)
def create_destinataire(data: DestinataireCreate,service: DestinataireService = Depends(get_destinataire_service),):
    return service.create_destinataire(data)


@router.get("", response_model=list[DestinataireResponse])
def list_destinataires(service: DestinataireService = Depends(get_destinataire_service)):
    return service.list_destinataires()


@router.get("/{destinataire_id}", response_model=DestinataireResponse)
def get_destinataire(destinataire_id: int, service: DestinataireService = Depends(get_destinataire_service)):
    return service.get_destinataire(destinataire_id)


@router.put("/{destinataire_id}", response_model=DestinataireResponse)
def update_destinataire(destinataire_id: int,data: DestinataireUpdate,service: DestinataireService = Depends(get_destinataire_service),):
    return service.update_destinataire(destinataire_id, data)


@router.delete("/{destinataire_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_destinataire(destinataire_id: int, service: DestinataireService = Depends(get_destinataire_service)):
    service.delete_destinataire(destinataire_id)