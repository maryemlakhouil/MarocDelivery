from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy import func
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

    def _count(self, condition) -> int:
        requete = select(func.count()).select_from(Colis).where(condition)
        return self.db.scalar(requete) or 0

    def count_by_livreur(self, livreur_id: int) -> int:
        return self._count(Colis.livreur_id == livreur_id)

    def count_by_client(self, client_id: int) -> int:
        return self._count(Colis.client_expediteur_id == client_id)

    def count_by_destinataire(self, destinataire_id: int) -> int:
        return self._count(Colis.destinataire_id == destinataire_id)

    def count_by_zone(self, zone_id: int) -> int:
        return self._count(Colis.zone_id == zone_id)