import email

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.destinataires.models import Destinataire


class DestinataireRepository:
    
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, destinataire_id: int) -> Destinataire | None:
        return self.db.get(Destinataire, destinataire_id)
    
    def get_by_email(self, email: str):
        return (self.db.query(Destinataire).filter(Destinataire.email == email).first())
    
    def get_all(self) -> list[Destinataire]:
        return list(self.db.scalars(select(Destinataire).order_by(Destinataire.id)))

    def create(self, dest: Destinataire) -> Destinataire:
        self.db.add(dest)
        self.db.commit()
        self.db.refresh(dest)
        return dest
    
    def add(self, dest: Destinataire) -> Destinataire:
        self.db.add(dest)
        self.db.flush()
        return dest
    
    def update(self, dest: Destinataire) -> Destinataire:
        self.db.commit()
        self.db.refresh(dest)
        return dest

    def delete(self, dest: Destinataire) -> None:
        self.db.delete(dest)
        self.db.commit()
   