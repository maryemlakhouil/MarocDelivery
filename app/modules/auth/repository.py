from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.auth.models import Utilisateur


class UtilisateurRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int) -> Utilisateur | None:
        return self.db.get(Utilisateur, user_id)

    def get_by_email(self, email: str) -> Utilisateur | None:
        return self.db.scalar(select(Utilisateur).where(Utilisateur.email == email))

    def add(self, user: Utilisateur) -> Utilisateur:
        self.db.add(user)
        self.db.flush()
        return user
    
    # Valide la transaction

    def save(self, user: Utilisateur) -> Utilisateur:
        self.db.commit()
        self.db.refresh(user)
        return user
        
    def get_by_livreur_id(self, livreur_id: int) -> Utilisateur | None:
        return self.db.scalar(select(Utilisateur).where(Utilisateur.livreur_id == livreur_id))

    def get_by_client_id(self, client_id: int) -> Utilisateur | None:
        return self.db.scalar(
            select(Utilisateur).where(Utilisateur.client_expediteur_id == client_id)
        )