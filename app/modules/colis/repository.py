from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.colis.models import Colis


class ColisRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, colis_id: int) -> Colis | None:
        return self.db.get(Colis, colis_id)

    def get_by_numero_suivi(self, numero_suivi: str) -> Colis | None:
        return self.db.scalar(select(Colis).where(Colis.numero_suivi == numero_suivi))

    def get_all(self) -> list[Colis]:
        return list(self.db.scalars(select(Colis).order_by(Colis.id)))

    def add(self, colis: Colis) -> Colis:
        self.db.add(colis)
        self.db.flush()
        return colis

    def save(self, colis: Colis) -> Colis:
        self.db.commit()
        self.db.refresh(colis)
        return colis

    def delete(self, colis: Colis) -> None:
        self.db.delete(colis)
        self.db.commit()