from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user, require_gestionnaire
from app.modules.auth.models import Utilisateur
from app.modules.colis.repository import ColisRepository
from app.modules.historique.repository import HistoriqueRepository
from app.modules.historique.schemas import HistoriqueResponse
from app.modules.historique.service import HistoriqueService

router = APIRouter(tags=["Historique"])


def get_historique_service(db: Session = Depends(get_db)) -> HistoriqueService:
    return HistoriqueService(HistoriqueRepository(db), ColisRepository(db))


@router.get("/colis/{colis_id}/historique", response_model=list[HistoriqueResponse])
def historique_du_colis(colis_id: int, user: Utilisateur = Depends(get_current_user),service: HistoriqueService = Depends(get_historique_service),):
    return service.get_historique_colis(colis_id, user)


@router.get("/historique",response_model=list[HistoriqueResponse],dependencies=[Depends(require_gestionnaire)],)
def historique_complet(service: HistoriqueService = Depends(get_historique_service)):
    return service.list_historique()