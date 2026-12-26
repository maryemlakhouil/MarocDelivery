import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError, OperationalError

from app.core.exceptions import (
    BusinessRuleException,
    ConflictException,
    ExternalServiceException,
    ExternalTimeoutException,
    ForbiddenException,
    NotFoundException,
    ServiceUnavailableException,
    UnauthorizedException,
)
from app.core.handlers import register_exception_handlers

EXCEPTIONS = {
    400: BusinessRuleException,
    401: UnauthorizedException,
    403: ForbiddenException,
    404: NotFoundException,
    409: ConflictException,
    502: ExternalServiceException,
    503: ServiceUnavailableException,
    504: ExternalTimeoutException,
}


@pytest.fixture
def mini_client() -> TestClient:
    mini = FastAPI()
    register_exception_handlers(mini)

    @mini.get("/erreur/{code}")
    def erreur(code: int):
        raise EXCEPTIONS[code]("message précis")

    @mini.get("/bug")
    def bug():
        raise RuntimeError("secret interne : mot de passe=1234")

    @mini.get("/integrity")
    def integrity():
        raise IntegrityError("INSERT INTO zones ...", {}, Exception("duplicate key violates uq_zones_nom"))

    @mini.get("/base-indisponible")
    def base_indisponible():
        raise OperationalError("SELECT 1", {}, Exception("connection refused sur 10.0.0.5"))

    return TestClient(mini, raise_server_exceptions=False)


@pytest.mark.parametrize("code", sorted(EXCEPTIONS))
def test_les_exceptions_metier_donnent_le_bon_code_http(mini_client, code):
    r = mini_client.get(f"/erreur/{code}")
    assert r.status_code == code
    assert r.json() == {"detail": "message précis"}


def test_le_401_porte_l_en_tete_www_authenticate(mini_client):
    assert mini_client.get("/erreur/401").headers["www-authenticate"] == "Bearer"
    assert "www-authenticate" not in mini_client.get("/erreur/403").headers


def test_une_erreur_imprevue_ne_revele_aucun_detail(mini_client):
    r = mini_client.get("/bug")
    assert r.status_code == 500
    assert r.json() == {"detail": "Erreur interne du serveur"}
    assert "secret" not in r.text and "1234" not in r.text


def test_une_violation_d_integrite_donne_409_sans_sql(mini_client):
    r = mini_client.get("/integrity")
    assert r.status_code == 409
    assert "uq_zones_nom" not in r.text and "INSERT" not in r.text


def test_une_base_indisponible_donne_503_sans_detail(mini_client):
    r = mini_client.get("/base-indisponible")
    assert r.status_code == 503
    assert "10.0.0.5" not in r.text