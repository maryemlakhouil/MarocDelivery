import logging

from app.core.exceptions import ConflictException, NotFoundException
from app.modules.clients import mapper
from app.modules.clients.models import ClientExpediteur
from app.modules.clients.repository import ClientRepository
from app.modules.clients.schemas import ClientCreate, ClientResponse, ClientUpdate

logger = logging.getLogger(__name__)


class ClientService:
    
    def __init__(self, repository: ClientRepository):
        self.repository = repository

    def _get_or_404(self, client_id: int) -> ClientExpediteur:
        client = self.repository.get_by_id(client_id)
        if client is None:
            raise NotFoundException(f"Client {client_id} introuvable")
        return client

    def create_client(self, data: ClientCreate) -> ClientResponse:
        if self.repository.get_by_email(data.email):
            raise ConflictException(f"Un client avec l'email '{data.email}' existe déjà")
        client = self.repository.create(mapper.create_to_model(data))
        logger.info("Client créé : id=%s", client.id)
        return mapper.model_to_response(client)

    def list_clients(self) -> list[ClientResponse]:
        return [mapper.model_to_response(c) for c in self.repository.get_all()]

    def get_client(self, client_id: int) -> ClientResponse:
        return mapper.model_to_response(self._get_or_404(client_id))

    def update_client(self, client_id: int, data: ClientUpdate) -> ClientResponse:
        client = self._get_or_404(client_id)
        changes = data.model_dump(exclude_unset=True)

        nouvel_email = changes.get("email")
        if nouvel_email and nouvel_email != client.email:
            if self.repository.get_by_email(nouvel_email):
                raise ConflictException(f"Un client avec l'email '{nouvel_email}' existe déjà")

        for champ, valeur in changes.items():
            setattr(client, champ, valeur)

        client = self.repository.update(client)
        logger.info("Client modifié : id=%s", client.id)
        return mapper.model_to_response(client)

    def delete_client(self, client_id: int) -> None:
        client = self._get_or_404(client_id)
        self.repository.delete(client)
        logger.info("Client supprimé : id=%s", client_id)