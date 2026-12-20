from app.modules.historique.models import HistoriqueLivraison
from app.modules.historique.schemas import HistoriqueResponse


def model_to_response(h: HistoriqueLivraison) -> HistoriqueResponse:
    return HistoriqueResponse(
        id=h.id,
        colis_id=h.colis_id,
        statut=h.statut,
        date_changement=h.date_changement,
        commentaire=h.commentaire,
    )