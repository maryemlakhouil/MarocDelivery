import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class StatutColis(str, enum.Enum):
    CREE = "cree"
    COLLECTE = "collecte"
    EN_STOCK = "en_stock"
    EN_TRANSIT = "en_transit"
    LIVRE = "livre"


class PrioriteColis(str, enum.Enum):
    BASSE = "basse"
    NORMALE = "normale"
    HAUTE = "haute"


def _valeurs(enum_class):
    """Stocke en base la valeur ('en_stock') et non le nom ('EN_STOCK')."""
    return [membre.value for membre in enum_class]


class Colis(Base):
    __tablename__ = "colis"

    id: Mapped[int] = mapped_column(primary_key=True)
    numero_suivi: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    description: Mapped[str] = mapped_column(String(255))
    poids: Mapped[float] = mapped_column(Float)
    statut: Mapped[StatutColis] = mapped_column(
        Enum(StatutColis, native_enum=False, length=20, values_callable=_valeurs),
        default=StatutColis.CREE,
    )
    priorite: Mapped[PrioriteColis] = mapped_column(
        Enum(PrioriteColis, native_enum=False, length=20, values_callable=_valeurs),
        default=PrioriteColis.NORMALE,
    )
    ville_destination: Mapped[str] = mapped_column(String(100))
    preuve_livraison: Mapped[str | None] = mapped_column(String(255), nullable=True)
    date_creation: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Clés étrangères 
    livreur_id: Mapped[int | None] = mapped_column(
        ForeignKey("livreurs.id"), nullable=True
    )
    client_expediteur_id: Mapped[int] = mapped_column(
        ForeignKey("clients_expediteurs.id")
    )
    destinataire_id: Mapped[int] = mapped_column(ForeignKey("destinataires.id"))
    zone_id: Mapped[int] = mapped_column(ForeignKey("zones.id"))