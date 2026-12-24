from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.clients.repository import ClientRepository
from app.modules.colis.repository import ColisRepository
from app.modules.clients.schemas import ClientCreate, ClientResponse, ClientUpdate
from app.modules.clients.service import ClientService
from app.modules.colis.repository import ColisRepository
from typing import Literal
from fastapi import APIRouter, Depends, Query, status
from app.common.pagination import Page, PaginationParams
from app.modules.auth.dependencies import require_gestionnaire
from app.modules.auth.repository import UtilisateurRepository

router = APIRouter(prefix="/clients",tags=["Clients expéditeurs"],dependencies=[Depends(require_gestionnaire)],)

def get_client_service(db: Session = Depends(get_db)) -> ClientService:
    return ClientService(ClientRepository(db), ColisRepository(db), UtilisateurRepository(db))

@router.post("", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
def create_client(data: ClientCreate, service: ClientService = Depends(get_client_service)):
    return service.create_client(data)


@router.get("", response_model=Page[ClientResponse])
def list_clients(
    q: str | None = Query(
        default=None,
        min_length=2,
        max_length=50,
        description="Mot-clé : nom, prénom, email ou téléphone",
    ),
    sort_by: Literal["id", "nom", "prenom"] = "id",
    order: Literal["asc", "desc"] = "asc",
    params: PaginationParams = Depends(),
    service: ClientService = Depends(get_client_service),
):
    return service.list_clients(q, sort_by, order, params)

@router.get("/{client_id}", response_model=ClientResponse)
def get_client(client_id: int, service: ClientService = Depends(get_client_service)):
    return service.get_client(client_id)


@router.put("/{client_id}", response_model=ClientResponse)
def update_client(client_id: int,data: ClientUpdate,service: ClientService = Depends(get_client_service),):
    return service.update_client(client_id, data)


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_client(client_id: int, service: ClientService = Depends(get_client_service)):
    service.delete_client(client_id)

def get_client_service(db: Session = Depends(get_db)) -> ClientService:
    return ClientService(ClientRepository(db), ColisRepository(db))