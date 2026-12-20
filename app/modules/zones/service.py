import logging

from app.core.exceptions import ConflictException, NotFoundException
from app.modules.zones import mapper
from app.modules.zones.models import Zone
from app.modules.zones.repository import ZoneRepository
from app.modules.zones.schemas import ZoneCreate, ZoneResponse, ZoneUpdate
from app.modules.livreurs.repository import LivreurRepository
from app.modules.colis.repository import ColisRepository

logger = logging.getLogger(__name__)


class ZoneService:

    def __init__(self,repository: ZoneRepository,livreur_repository: LivreurRepository,colis_repository: ColisRepository,):
        self.repository = repository
        self.livreur_repository = livreur_repository
        self.colis_repository = colis_repository
    # 
    def _get_or_404(self, zone_id: int) -> Zone:

        zone = self.repository.get_by_id(zone_id)
        if zone is None:
            raise NotFoundException(f"Zone {zone_id} introuvable")
        return zone

    # 
    def create_zone(self, data: ZoneCreate) -> ZoneResponse:

        if self.repository.get_by_nom(data.nom):
            raise ConflictException(f"Une zone nommée '{data.nom}' existe déjà")
        zone = self.repository.create(mapper.create_to_model(data))
        logger.info("Zone créée : id=%s nom=%s", zone.id, zone.nom)
        return mapper.model_to_response(zone)

    #
    def list_zones(self) -> list[ZoneResponse]:

        return [mapper.model_to_response(z) for z in self.repository.get_all()]
    
    #
    def get_zone(self, zone_id: int) -> ZoneResponse:

        return mapper.model_to_response(self._get_or_404(zone_id))

    #
    def update_zone(self, zone_id: int, data: ZoneUpdate) -> ZoneResponse:

        zone = self._get_or_404(zone_id)

        # exclude_unset=True : on ne garde que les champs réellement envoyés
        changes = data.model_dump(exclude_unset=True)
        nouveau_nom = changes.get("nom")
        if nouveau_nom and nouveau_nom != zone.nom:
            if self.repository.get_by_nom(nouveau_nom):
                raise ConflictException(f"Une zone nommée '{nouveau_nom}' existe déjà")

        for champ, valeur in changes.items():
            setattr(zone, champ, valeur)

        zone = self.repository.update(zone)
        logger.info("Zone modifiée : id=%s", zone.id)
        return mapper.model_to_response(zone)

    # 
    def delete_zone(self, zone_id: int) -> None:
        zone = self._get_or_404(zone_id)

        nb_livreurs = self.livreur_repository.count_by_zone(zone_id)
        if nb_livreurs > 0:
            raise ConflictException(f"Impossible de supprimer la zone {zone_id} : {nb_livreurs} livreur(s) y sont rattachés")
        nb_colis = self.colis_repository.count_by_zone(zone_id)
        if nb_colis > 0:
            raise ConflictException(
                f"Impossible de supprimer la zone {zone_id} : {nb_colis} colis y sont rattachés"
            )
        self.repository.delete(zone)
        logger.info("Zone supprimée : id=%s", zone_id)