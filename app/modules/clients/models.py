from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ClientExpediteur(Base):
    __tablename__ = "clients_expediteurs"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(100))
    prenom: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(150), unique=True)
    telephone: Mapped[str] = mapped_column(String(20))
    adresse: Mapped[str] = mapped_column(String(255))