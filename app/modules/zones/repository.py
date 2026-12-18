from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.zones.models import Zone


class ZoneRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, zone_id: int) -> Zone | None:
        return self.db.get(Zone, zone_id)

    def get_by_nom(self, nom: str) -> Zone | None:
        return self.db.scalar(select(Zone).where(Zone.nom == nom))

    def get_all(self) -> list[Zone]:
        return list(self.db.scalars(select(Zone).order_by(Zone.id)))

    def create(self, zone: Zone) -> Zone:
        self.db.add(zone)
        self.db.commit()
        self.db.refresh(zone)  
        return zone

    def update(self, zone: Zone) -> Zone:
        self.db.commit()
        self.db.refresh(zone)
        return zone

    def delete(self, zone: Zone) -> None:
        self.db.delete(zone)
        self.db.commit()