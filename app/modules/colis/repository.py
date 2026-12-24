from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.modules.colis.models import Colis
from sqlalchemy import func, or_, select
from app.common.pagination import PaginationParams, execute_paginated
from app.modules.colis.schemas import ColisFilters
from sqlalchemy import or_, select


SORT_COLUMNS = {
    "id": Colis.id,
    "date_creation": Colis.date_creation,
    "poids": Colis.poids,
    "ville_destination": Colis.ville_destination,
}


class ColisRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, colis_id: int) -> Colis | None:
        return self.db.get(Colis, colis_id)

    def get_by_numero_suivi(self, numero_suivi: str) -> Colis | None:
        return self.db.scalar(select(Colis).where(Colis.numero_suivi == numero_suivi))

    def search(self,filters: ColisFilters,sort_by: str,order: str,params: PaginationParams, client_expediteur_id: int | None = None,) -> tuple[list[Colis], int]:
        requete = select(Colis)

        if client_expediteur_id is not None:
            requete = requete.where(Colis.client_expediteur_id == client_expediteur_id)
        if filters.statut is not None:
            requete = requete.where(Colis.statut == filters.statut)
        if filters.priorite is not None:
            requete = requete.where(Colis.priorite == filters.priorite)
        if filters.zone_id is not None:
            requete = requete.where(Colis.zone_id == filters.zone_id)
        if filters.livreur_id is not None:
            requete = requete.where(Colis.livreur_id == filters.livreur_id)

        # (ilike = insensible à la casse)
        if filters.ville:
            requete = requete.where(Colis.ville_destination.ilike(f"%{filters.ville}%"))

        # Recherche par mot-clé sur plusieurs colonnes (OU)
        if filters.q:
            motif = f"%{filters.q}%"
            requete = requete.where(
                or_(
                    Colis.numero_suivi.ilike(motif),
                    Colis.description.ilike(motif),
                    Colis.ville_destination.ilike(motif),
                )
            )

        # Tri : colonne de la liste blanche + id pour un tri stable
        colonne = SORT_COLUMNS[sort_by]
        ordre = colonne.desc() if order == "desc" else colonne.asc()
        requete = requete.order_by(ordre, Colis.id)

        return execute_paginated(self.db, requete, params)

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