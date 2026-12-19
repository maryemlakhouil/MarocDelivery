from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.livreurs.models import Livreur


class LivreurRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, livreur_id: int) -> Livreur | None:
        return self.db.get(Livreur, livreur_id)

    def get_all(self, zone_id: int | None = None) -> list[Livreur]:
        requete = select(Livreur).order_by(Livreur.id)
        if zone_id is not None:
            requete = requete.where(Livreur.zone_id == zone_id)
        return list(self.db.scalars(requete))

    def count_by_zone(self, zone_id: int) -> int:
        requete = select(func.count()).select_from(Livreur).where(Livreur.zone_id == zone_id)
        return self.db.scalar(requete) or 0

    def create(self, livreur: Livreur) -> Livreur:
        self.db.add(livreur)
        self.db.commit()
        self.db.refresh(livreur)
        return livreur

    def update(self, livreur: Livreur) -> Livreur:
        self.db.commit()
        self.db.refresh(livreur)
        return livreur

    def delete(self, livreur: Livreur) -> None:
        self.db.delete(livreur)
        self.db.commit()