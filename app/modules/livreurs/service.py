import logging

from app.core.exceptions import NotFoundException
from app.modules.livreurs import mapper
from app.modules.livreurs.models import Livreur
from app.modules.livreurs.repository import LivreurRepository
from app.modules.livreurs.schemas import LivreurCreate, LivreurResponse, LivreurUpdate
from app.modules.zones.repository import ZoneRepository
from app.core.exceptions import ConflictException, NotFoundException
from app.modules.colis.repository import ColisRepository
from app.common.pagination import PaginationParams, build_page
from app.modules.auth.repository import UtilisateurRepository

logger = logging.getLogger(__name__)


class LivreurService:
   
    def __init__(self,repository: LivreurRepository,zone_repository: ZoneRepository,colis_repository: ColisRepository,utilisateur_repository: UtilisateurRepository,):
        self.repository = repository
        self.zone_repository = zone_repository
        self.colis_repository = colis_repository
        self.utilisateur_repository = utilisateur_repository

    def _get_or_404(self, livreur_id: int) -> Livreur:
        livreur = self.repository.get_by_id(livreur_id)
        if livreur is None:
            raise NotFoundException(f"Livreur {livreur_id} introuvable")
        return livreur

    def _verifier_zone(self, zone_id: int) -> None:
        if self.zone_repository.get_by_id(zone_id) is None:
            raise NotFoundException(f"Zone {zone_id} introuvable")

    def create_livreur(self, data: LivreurCreate) -> LivreurResponse:
        self._verifier_zone(data.zone_id)
        livreur = self.repository.create(mapper.create_to_model(data))
        logger.info("Livreur créé : id=%s zone=%s", livreur.id, livreur.zone_id)
        return mapper.model_to_response(livreur)

    def list_livreurs(self,zone_id: int | None,q: str | None,sort_by: str,order: str,params: PaginationParams, ) -> dict:
        livreurs, total = self.repository.search(zone_id, q, sort_by, order, params)
        items = [mapper.model_to_response(l) for l in livreurs]
        return build_page(items, total, params)

    def get_livreur(self, livreur_id: int) -> LivreurResponse:
        return mapper.model_to_response(self._get_or_404(livreur_id))

    def update_livreur(self, livreur_id: int, data: LivreurUpdate) -> LivreurResponse:
        livreur = self._get_or_404(livreur_id)
        changes = data.model_dump(exclude_unset=True)

        # Si on change de zone, la nouvelle zone doit exister
        if "zone_id" in changes and changes["zone_id"] is not None:
            self._verifier_zone(changes["zone_id"])

        for champ, valeur in changes.items():
            setattr(livreur, champ, valeur)

        livreur = self.repository.update(livreur)
        logger.info("Livreur modifié : id=%s", livreur.id)
        return mapper.model_to_response(livreur)

    def delete_livreur(self, livreur_id: int) -> None:
        livreur = self._get_or_404(livreur_id)

        nb_colis = self.colis_repository.count_by_livreur(livreur_id)
        if nb_colis > 0:
            raise ConflictException(
                f"Impossible de supprimer le livreur {livreur_id} : {nb_colis} colis lui sont affectés"
            )
        if self.utilisateur_repository.get_by_livreur_id(livreur_id):
            raise ConflictException(
                f"Impossible de supprimer le livreur {livreur_id} : un compte utilisateur lui est rattaché "
                "(désactivez le compte plutôt)"
            )
        self.repository.delete(livreur)
        logger.info("Livreur supprimé : id=%s", livreur_id)