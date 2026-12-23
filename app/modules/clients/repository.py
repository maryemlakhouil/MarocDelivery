from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.clients.models import ClientExpediteur
from sqlalchemy import func, or_, select
from app.common.pagination import PaginationParams, execute_paginated

SORT_COLUMNS = {
    "id": ClientExpediteur.id,
    "nom": ClientExpediteur.nom,
    "prenom": ClientExpediteur.prenom,
}

class ClientRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, client_id: int) -> ClientExpediteur | None:
        return self.db.get(ClientExpediteur, client_id)

    def get_by_email(self, email: str) -> ClientExpediteur | None:
        return self.db.scalar(select(ClientExpediteur).where(func.lower(ClientExpediteur.email) == email.lower()))
        
    def search(self, q: str | None, sort_by: str, order: str, params: PaginationParams) -> tuple[list[ClientExpediteur], int]:
        requete = select(ClientExpediteur)

        if q:
            motif = f"%{q}%"
            requete = requete.where(
                or_(
                    ClientExpediteur.nom.ilike(motif),
                    ClientExpediteur.prenom.ilike(motif),
                    ClientExpediteur.email.ilike(motif),
                    ClientExpediteur.telephone.ilike(motif),
                )
            )

        colonne = SORT_COLUMNS[sort_by]
        ordre = colonne.desc() if order == "desc" else colonne.asc()
        requete = requete.order_by(ordre, ClientExpediteur.id)

        return execute_paginated(self.db, requete, params)
    
    def create(self, client: ClientExpediteur) -> ClientExpediteur:
        self.db.add(client)
        self.db.commit()
        self.db.refresh(client)
        return client
    
    def add(self, client: ClientExpediteur) -> ClientExpediteur:
        self.db.add(client)
        self.db.flush()
        return client

    def update(self, client: ClientExpediteur) -> ClientExpediteur:
        self.db.commit()
        self.db.refresh(client)
        return client

    def delete(self, client: ClientExpediteur) -> None:
        self.db.delete(client)
        self.db.commit()