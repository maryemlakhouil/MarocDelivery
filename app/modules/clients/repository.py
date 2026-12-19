from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.clients.models import ClientExpediteur


class ClientRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, client_id: int) -> ClientExpediteur | None:
        return self.db.get(ClientExpediteur, client_id)

    def get_by_email(self, email: str) -> ClientExpediteur | None:
        return self.db.scalar(select(ClientExpediteur).where(ClientExpediteur.email == email))

    def get_all(self) -> list[ClientExpediteur]:
        return list(self.db.scalars(select(ClientExpediteur).order_by(ClientExpediteur.id)))

    def create(self, client: ClientExpediteur) -> ClientExpediteur:
        self.db.add(client)
        self.db.commit()
        self.db.refresh(client)
        return client

    def update(self, client: ClientExpediteur) -> ClientExpediteur:
        self.db.commit()
        self.db.refresh(client)
        return client

    def delete(self, client: ClientExpediteur) -> None:
        self.db.delete(client)
        self.db.commit()