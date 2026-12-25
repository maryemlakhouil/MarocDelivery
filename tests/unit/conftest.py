from types import SimpleNamespace
from unittest.mock import create_autospec

import pytest

from app.modules.clients.repository import ClientRepository
from app.modules.colis.repository import ColisRepository
from app.modules.colis.service import ColisService
from app.modules.destinataires.repository import DestinataireRepository
from app.modules.historique.repository import HistoriqueRepository
from app.modules.livreurs.repository import LivreurRepository
from app.modules.zones.repository import ZoneRepository
from tests.unit.builders import avec_id


@pytest.fixture
def colis_service() -> ColisService:
    service = ColisService(
        create_autospec(ColisRepository, instance=True),
        create_autospec(HistoriqueRepository, instance=True),
        create_autospec(ZoneRepository, instance=True),
        create_autospec(ClientRepository, instance=True),
        create_autospec(DestinataireRepository, instance=True),
        create_autospec(LivreurRepository, instance=True),
    )
    service.zone_repository.get_by_id.return_value = SimpleNamespace(id=1)
    service.client_repository.get_by_id.return_value = SimpleNamespace(id=10)
    service.destinataire_repository.get_by_id.return_value = SimpleNamespace(id=3)
    service.repository.add.side_effect = lambda colis: avec_id(colis, 1)
    service.repository.save.side_effect = lambda colis: colis
    service.destinataire_repository.add.side_effect = lambda dest: avec_id(dest, 7)
    return service