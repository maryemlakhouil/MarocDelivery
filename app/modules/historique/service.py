from app.core.exceptions import NotFoundException
from app.modules.colis.repository import ColisRepository
from app.modules.historique import mapper
from app.modules.historique.repository import HistoriqueRepository
from app.modules.historique.schemas import HistoriqueResponse
from app.modules.auth.models import Utilisateur
from app.modules.colis.access import peut_acceder

class HistoriqueService:
    def __init__(self, repository: HistoriqueRepository, colis_repository: ColisRepository):
        self.repository = repository
        self.colis_repository = colis_repository

    def get_historique_colis(self, colis_id: int, user: Utilisateur) -> list[HistoriqueResponse]:
        colis = self.colis_repository.get_by_id(colis_id)
        if colis is None or not peut_acceder(colis, user):
            raise NotFoundException(f"Colis {colis_id} introuvable")
        return [mapper.model_to_response(h) for h in self.repository.get_by_colis(colis_id)]
    
    def list_historique(self) -> list[HistoriqueResponse]:
        return [mapper.model_to_response(h) for h in self.repository.get_all()]