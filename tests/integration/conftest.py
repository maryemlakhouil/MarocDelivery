from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

import app.core.all_models  
from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app
from app.modules.chatbot.router import get_llm_client
from tests.integration.helpers import (
    creer_client,
    creer_gestionnaire,
    creer_livreur,
    creer_zone,
)

# --- Base de test : même serveur, autre base (sdms_test) ---
TEST_DB_NAME = "sdms_test"
test_url = make_url(settings.DATABASE_URL).set(database=TEST_DB_NAME)

# Garde-fou : on ne touche JAMAIS à la base de développement
assert test_url.database != settings.POSTGRES_DB

engine = create_engine(test_url, pool_pre_ping=True)
TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@pytest.fixture(scope="session", autouse=True)
def creer_tables():
    """Crée les tables au début de la session de tests, les supprime à la fin."""
    try:
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
    except OperationalError:
        pytest.exit(
            "Base de test introuvable. Crée-la avec :\n"
            "  docker exec sdms_postgres createdb -U sdms_user sdms_test",
            returncode=1,
        )
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def vider_tables():
    """Après CHAQUE test : vide toutes les tables et remet les id à 1."""
    yield
    noms = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {noms} RESTART IDENTITY CASCADE"))


@pytest.fixture
def db():
    """Session pour préparer des données directement en base."""
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()


class FakeLLMClient:
    """Faux LLM : mémorise les appels, renvoie une réponse fixe ou lève `erreur`."""

    def __init__(self):
        self.calls: list[tuple[str, str]] = []
        self.erreur: Exception | None = None

    def generate(self, system_prompt: str, user_message: str) -> str:
        self.calls.append((system_prompt, user_message))
        if self.erreur is not None:
            raise self.erreur
        return "Réponse simulée"


@pytest.fixture
def fake_llm():
    fake = FakeLLMClient()
    app.dependency_overrides[get_llm_client] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_llm_client, None)


@pytest.fixture
def client(fake_llm):
    """Client HTTP branché sur la base de test. Le vrai LLM n'est JAMAIS appelé."""

    def override_get_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    # raise_server_exceptions=False : une erreur interne renvoie la réponse 500 du handler global
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


@pytest.fixture
def monde(db):
    """Le décor : 2 zones, 1 gestionnaire, 2 clients, 3 livreurs (tous avec un compte)."""
    zone1 = creer_zone(db, "Gueliz", "40000")
    zone2 = creer_zone(db, "Hivernage", "40001")
    return SimpleNamespace(
        zone_id=zone1,
        zone2_id=zone2,
        gest=creer_gestionnaire(db),
        sara=creer_client(db, "sara.benani@example.com", "Benani", "Sara"),
        karim=creer_client(db, "karim.idrissi@example.com", "Idrissi", "Karim"),
        liv=creer_livreur(db, zone1, "youssef@example.com", "Alaoui"),      # zone 1
        liv2=creer_livreur(db, zone1, "hamza@example.com", "Berrada"),      # zone 1
        liv_z2=creer_livreur(db, zone2, "nadia@example.com", "Chraibi"),    # zone 2
    )