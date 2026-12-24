from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.historique.models import HistoriqueLivraison


class HistoriqueRepository:
    def __init__(self, db: Session):
        self.db = db

#  Ajoute une ligne SANS commit : le service fera le commit final 

    def add(self, historique: HistoriqueLivraison) -> HistoriqueLivraison:
        self.db.add(historique)
        self.db.flush()
        return historique

    def get_by_colis(self, colis_id: int) -> list[HistoriqueLivraison]:
        requete = (
            select(HistoriqueLivraison)
            .where(HistoriqueLivraison.colis_id == colis_id)
            .order_by(HistoriqueLivraison.id)
        )
        return list(self.db.scalars(requete))

    def delete_by_colis(self, colis_id: int) -> None:
        self.db.execute(delete(HistoriqueLivraison).where(HistoriqueLivraison.colis_id == colis_id))

    def get_all(self) -> list[HistoriqueLivraison]:
        return list(
            self.db.scalars(select(HistoriqueLivraison).order_by(HistoriqueLivraison.id.desc()))
        )
    def get_last(self, colis_id: int) -> HistoriqueLivraison | None:
        return self.db.scalar(
            select(HistoriqueLivraison)
            .where(HistoriqueLivraison.colis_id == colis_id)
            .order_by(HistoriqueLivraison.id.desc())
            .limit(1)
        )