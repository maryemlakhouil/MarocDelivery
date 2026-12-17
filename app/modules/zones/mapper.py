from app.modules.zones.models import Zone
from app.modules.zones.schemas import ZoneCreate, ZoneResponse


def create_to_model(data: ZoneCreate) -> Zone:
    return Zone(nom=data.nom, code_postal=data.code_postal)

# Modèle SQLAlchemy -> schéma de réponse

def model_to_response(zone: Zone) -> ZoneResponse:
    return ZoneResponse(id=zone.id, nom=zone.nom, code_postal=zone.code_postal)