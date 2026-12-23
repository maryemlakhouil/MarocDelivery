import enum
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Role(str, enum.Enum):
    GESTIONNAIRE = "GESTIONNAIRE"
    LIVREUR = "LIVREUR"
    CLIENT_EXPEDITEUR = "CLIENT_EXPEDITEUR"


class Utilisateur(Base):
    __tablename__ = "utilisateurs"
    __table_args__ = (
        CheckConstraint(
            "(role = 'GESTIONNAIRE' AND livreur_id IS NULL AND client_expediteur_id IS NULL) "
            "OR (role = 'LIVREUR' AND livreur_id IS NOT NULL AND client_expediteur_id IS NULL) "
            "OR (role = 'CLIENT_EXPEDITEUR' AND client_expediteur_id IS NOT NULL AND livreur_id IS NULL)",
            name="ck_utilisateur_role_profil",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(150), unique=True, index=True)
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(
        Enum(Role, native_enum=False, length=20, values_callable=lambda e: [m.value for m in e])
    )
    actif: Mapped[bool] = mapped_column(default=True, server_default=text("true"))
    date_creation: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    livreur_id: Mapped[int | None] = mapped_column(ForeignKey("livreurs.id"), unique=True, nullable=True)
    client_expediteur_id: Mapped[int | None] = mapped_column(ForeignKey("clients_expediteurs.id"), unique=True, nullable=True)