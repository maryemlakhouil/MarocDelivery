from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.modules.colis.models import StatutColis, _valeurs


class HistoriqueLivraison(Base):
    __tablename__ = "historique_livraisons"

    id: Mapped[int] = mapped_column(primary_key=True)
    colis_id: Mapped[int] = mapped_column(ForeignKey("colis.id"), index=True)
    statut: Mapped[StatutColis] = mapped_column(
        Enum(StatutColis, native_enum=False, length=20, values_callable=_valeurs)
    )
    date_changement: Mapped[datetime] = mapped_column( DateTime(timezone=True), server_default=func.now())
    commentaire: Mapped[str | None] = mapped_column(String(255), nullable=True)