import logging

from app.core.exceptions import NotFoundException
from app.modules.destinataires import mapper
from app.modules.destinataires.models import Destinataire
from app.modules.destinataires.repository import DestinataireRepository
from app.modules.destinataires.schemas import (DestinataireCreate,DestinataireResponse,DestinataireUpdate,)
from app.core.exceptions import ConflictException, NotFoundException
from app.modules.colis.repository import ColisRepository

logger = logging.getLogger(__name__)


class DestinataireService:

    def __init__(self, repository: DestinataireRepository, colis_repository: ColisRepository):
        self.repository = repository
        self.colis_repository = colis_repository

    def _get_or_404(self, destinataire_id: int) -> Destinataire:
        dest = self.repository.get_by_id(destinataire_id)
        if dest is None:
            raise NotFoundException(f"Destinataire {destinataire_id} introuvable")
        return dest

    def create_destinataire(self, data: DestinataireCreate) -> DestinataireResponse:
        dest = self.repository.create(mapper.create_to_model(data))
        logger.info("Destinataire créé : id=%s", dest.id)
        return mapper.model_to_response(dest)

    def list_destinataires(self) -> list[DestinataireResponse]:
        return [mapper.model_to_response(d) for d in self.repository.get_all()]

    def get_destinataire(self, destinataire_id: int) -> DestinataireResponse:
        return mapper.model_to_response(self._get_or_404(destinataire_id))

    def update_destinataire(self, destinataire_id: int, data: DestinataireUpdate) -> DestinataireResponse:
        dest = self._get_or_404(destinataire_id)
        for champ, valeur in data.model_dump(exclude_unset=True).items():
            setattr(dest, champ, valeur)
        dest = self.repository.update(dest)
        logger.info("Destinataire modifié : id=%s", dest.id)
        return mapper.model_to_response(dest)

    def delete_destinataire(self, destinataire_id: int) -> None:
        dest = self._get_or_404(destinataire_id)

        nb_colis = self.colis_repository.count_by_destinataire(destinataire_id)
        if nb_colis > 0:
            raise ConflictException(
                f"Impossible de supprimer le destinataire {destinataire_id} : il a {nb_colis} colis"
            )

        self.repository.delete(dest)
        logger.info("Destinataire supprimé : id=%s", destinataire_id)