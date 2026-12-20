from datetime import datetime

from pydantic import BaseModel

from app.modules.colis.models import StatutColis


class HistoriqueResponse(BaseModel):
    id: int
    colis_id: int
    statut: StatutColis
    date_changement: datetime
    commentaire: str | None