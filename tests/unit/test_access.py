import pytest

from app.modules.auth.models import Role
from app.modules.colis.access import peut_acceder
from tests.unit.builders import (
    faire_colis,
    faire_utilisateur,
    un_client,
    un_gestionnaire,
    un_livreur,
)


@pytest.mark.parametrize(
    "user, champs_colis, attendu",
    [
        pytest.param(un_gestionnaire(), {}, True, id="gestionnaire-voit-tout"),
        pytest.param(un_client(10), {"client_expediteur_id": 10}, True, id="client-proprietaire"),
        pytest.param(un_client(10), {"client_expediteur_id": 11}, False, id="client-autre"),
        pytest.param(un_livreur(5), {"livreur_id": 5}, True, id="livreur-assigne"),
        pytest.param(un_livreur(5), {"livreur_id": 6}, False, id="livreur-autre"),
        pytest.param(un_livreur(5), {"livreur_id": None}, False, id="colis-non-affecte"),
        pytest.param(
            faire_utilisateur(Role.LIVREUR, livreur_id=None),
            {"livreur_id": None},
            False,
            id="None-egal-None-ne-donne-pas-acces",
        ),
        pytest.param(
            faire_utilisateur(Role.CLIENT_EXPEDITEUR, client_expediteur_id=None),
            {},
            False,
            id="client-sans-profil",
        ),
    ],
)
def test_peut_acceder(user, champs_colis, attendu):
    assert peut_acceder(faire_colis(**champs_colis), user) is attendu