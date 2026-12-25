from types import SimpleNamespace
from unittest.mock import create_autospec

import pytest

from app.core.config import settings
from app.core.exceptions import (
    BusinessRuleException,
    ConflictException,
    ForbiddenException,
    NotFoundException,
    UnauthorizedException,
)
from app.core.security import decode_access_token, hash_password, verify_password
from app.modules.auth.models import Role
from app.modules.auth.repository import UtilisateurRepository
from app.modules.auth.schemas import RegisterRequest, UserCreateRequest
from app.modules.auth.service import AuthService
from app.modules.clients.repository import ClientRepository
from app.modules.livreurs.repository import LivreurRepository
from tests.unit.builders import avec_id, faire_utilisateur, un_gestionnaire

MOT_DE_PASSE = "MotDePasse123"
HASH = hash_password(MOT_DE_PASSE) 


@pytest.fixture
def service() -> AuthService:
    service = AuthService(
        create_autospec(UtilisateurRepository, instance=True),
        create_autospec(ClientRepository, instance=True),
        create_autospec(LivreurRepository, instance=True),
    )
    # Par défaut : aucun email ni profil existant
    service.repository.get_by_email.return_value = None
    service.client_repository.get_by_email.return_value = None
    service.repository.get_by_livreur_id.return_value = None
    service.client_repository.add.side_effect = lambda client: avec_id(client, 10)
    service.repository.add.side_effect = lambda user: avec_id(user, 2)
    service.repository.save.side_effect = lambda user: user
    return service


def _inscription() -> RegisterRequest:
    return RegisterRequest(
        email="Sara.Benani@Example.com", password=MOT_DE_PASSE, nom="Benani", prenom="Sara",
        telephone="0661234567", adresse="12 rue Mohammed V, Marrakech",
    )


def _utilisateur_connu(**champs):
    return faire_utilisateur(
        Role.CLIENT_EXPEDITEUR, id=2, email="sara@example.com",
        mot_de_passe_hash=HASH, client_expediteur_id=10, **champs,
    )


# =================== INSCRIPTION ===================

def test_inscription_cree_le_profil_et_le_compte(service):
    reponse = service.register(_inscription())

    assert reponse.role == Role.CLIENT_EXPEDITEUR
    assert reponse.client_expediteur_id == 10
    assert reponse.email == "sara.benani@example.com"  

    compte = service.repository.add.call_args.args[0]
    assert compte.mot_de_passe_hash != MOT_DE_PASSE
    assert verify_password(MOT_DE_PASSE, compte.mot_de_passe_hash)
    service.repository.save.assert_called_once()  


def test_inscription_refusee_si_le_compte_existe(service):
    service.repository.get_by_email.return_value = SimpleNamespace(id=1)
    with pytest.raises(ConflictException):
        service.register(_inscription())
    service.client_repository.add.assert_not_called()


def test_inscription_ne_rattache_pas_un_client_deja_enregistre(service):
    """Sinon n'importe qui pourrait s'approprier les colis d'un client existant."""
    service.client_repository.get_by_email.return_value = SimpleNamespace(id=10)
    with pytest.raises(ConflictException, match="client enregistré"):
        service.register(_inscription())
    service.repository.add.assert_not_called()


# =================== CONNEXION ===================

def test_connexion_reussie_renvoie_un_token_valide(service):
    service.repository.get_by_email.return_value = _utilisateur_connu()

    reponse = service.login("  SARA@Example.com ", MOT_DE_PASSE)

    service.repository.get_by_email.assert_called_with("sara@example.com")
    payload = decode_access_token(reponse.access_token)
    assert payload["sub"] == "2"
    assert payload["role"] == "CLIENT_EXPEDITEUR"
    assert reponse.token_type == "bearer"
    assert reponse.expires_in == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60


def test_mauvais_mot_de_passe(service):
    service.repository.get_by_email.return_value = _utilisateur_connu()
    with pytest.raises(UnauthorizedException, match="incorrect"):
        service.login("sara@example.com", "mauvais-mot-de-passe")


def test_email_inconnu_et_mauvais_mot_de_passe_donnent_le_meme_message(service):
    """On ne révèle pas quels emails existent."""
    service.repository.get_by_email.return_value = _utilisateur_connu()
    with pytest.raises(UnauthorizedException) as mauvais_mdp:
        service.login("sara@example.com", "mauvais")

    service.repository.get_by_email.return_value = None
    with pytest.raises(UnauthorizedException) as inconnu:
        service.login("inconnu@example.com", "mauvais")

    assert mauvais_mdp.value.message == inconnu.value.message


def test_compte_desactive_refuse_avec_le_bon_mot_de_passe(service):
    service.repository.get_by_email.return_value = _utilisateur_connu(actif=False)
    with pytest.raises(ForbiddenException, match="désactivé"):
        service.login("sara@example.com", MOT_DE_PASSE)


def test_compte_desactive_avec_mauvais_mot_de_passe_reste_un_401(service):
    """Sans le bon mot de passe, on ne révèle rien sur l'état du compte."""
    service.repository.get_by_email.return_value = _utilisateur_connu(actif=False)
    with pytest.raises(UnauthorizedException):
        service.login("sara@example.com", "mauvais")


# =================== COMPTES CRÉÉS PAR LE GESTIONNAIRE ===================

def _creation_livreur() -> UserCreateRequest:
    return UserCreateRequest(
        email="youssef@example.com", password=MOT_DE_PASSE, role=Role.LIVREUR, livreur_id=5
    )


def test_creation_d_un_compte_livreur(service):
    service.livreur_repository.get_by_id.return_value = SimpleNamespace(id=5)

    reponse = service.create_user(_creation_livreur())

    assert reponse.role == Role.LIVREUR
    assert reponse.livreur_id == 5


def test_creation_compte_livreur_pour_un_profil_inexistant(service):
    service.livreur_repository.get_by_id.return_value = None
    with pytest.raises(NotFoundException, match="Livreur"):
        service.create_user(_creation_livreur())


def test_un_livreur_ne_peut_avoir_qu_un_compte(service):
    service.livreur_repository.get_by_id.return_value = SimpleNamespace(id=5)
    service.repository.get_by_livreur_id.return_value = SimpleNamespace(id=9)
    with pytest.raises(ConflictException, match="déjà un compte"):
        service.create_user(_creation_livreur())


def test_un_gestionnaire_ne_peut_pas_se_desactiver_lui_meme(service):
    moi = un_gestionnaire()
    service.repository.get_by_id.return_value = moi
    with pytest.raises(BusinessRuleException, match="propre compte"):
        service.set_actif(moi.id, False, moi)
    service.repository.save.assert_not_called()


def test_desactivation_d_un_autre_compte(service):
    cible = _utilisateur_connu()
    service.repository.get_by_id.return_value = cible

    reponse = service.set_actif(2, False, un_gestionnaire())

    assert reponse.actif is False


def test_activation_d_un_utilisateur_inexistant(service):
    service.repository.get_by_id.return_value = None
    with pytest.raises(NotFoundException):
        service.set_actif(99, True, un_gestionnaire())