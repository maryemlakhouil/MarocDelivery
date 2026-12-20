from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.livreurs.models import Livreur
from sqlalchemy import func, or_, select
from app.common.pagination import PaginationParams, execute_paginated


SORT_COLUMNS = {
    "id": Livreur.id,
    "nom": Livreur.nom,
    "prenom": Livreur.prenom,
} 

class LivreurRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, livreur_id: int) -> Livreur | None:
        return self.db.get(Livreur, livreur_id)

    def search(self,zone_id: int | None,q: str | None,sort_by: str,order: str,params: PaginationParams,) -> tuple[list[Livreur], int]:
        requete = select(Livreur)

        if zone_id is not None:
            requete = requete.where(Livreur.zone_id == zone_id)

        if q:
            motif = f"%{q}%"
            requete = requete.where(
                or_(
                    Livreur.nom.ilike(motif),
                    Livreur.prenom.ilike(motif),
                    Livreur.telephone.ilike(motif),
                    Livreur.vehicule.ilike(motif),
                )
            )

        colonne = SORT_COLUMNS[sort_by]
        ordre = colonne.desc() if order == "desc" else colonne.asc()
        requete = requete.order_by(ordre, Livreur.id)

        return execute_paginated(self.db, requete, params)
    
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