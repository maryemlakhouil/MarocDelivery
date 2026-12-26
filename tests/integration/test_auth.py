from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import settings
from app.core.security import decode_access_token
from tests.integration.helpers import MOT_DE_PASSE

INSCRIPTION = {
    "email": "nadia.alami@example.com",
    "password": MOT_DE_PASSE,
    "nom": "Alami",
    "prenom": "Nadia",
    "telephone": "0661000000",
    "adresse": "8 rue Ibn Tofail, Marrakech",
}


def se_connecter(client, email, password=MOT_DE_PASSE):
    """Le login utilise le formulaire OAuth2 : le champ 'username' contient l'email."""
    return client.post("/auth/login", data={"username": email, "password": password})


def signer(payload: dict, cle: str | None = None) -> str:
    cle = cle or settings.JWT_SECRET_KEY.get_secret_value()
    return jwt.encode(payload, cle, algorithm=settings.JWT_ALGORITHM)


def en_tete(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def dans(minutes: int) -> datetime:
    return datetime.now(timezone.utc) + timedelta(minutes=minutes)


# =================== INSCRIPTION ===================

def test_inscription_puis_connexion(client):
    r = client.post("/auth/register", json=INSCRIPTION)
    assert r.status_code == 201, r.text
    corps = r.json()
    assert corps["role"] == "CLIENT_EXPEDITEUR"
    assert corps["client_expediteur_id"] is not None
    assert corps["livreur_id"] is None
    assert corps["actif"] is True
    assert "password" not in r.text and "mot_de_passe" not in r.text

    token = se_connecter(client, INSCRIPTION["email"]).json()["access_token"]
    me = client.get("/auth/me", headers=en_tete(token))
    assert me.status_code == 200
    assert me.json()["email"] == INSCRIPTION["email"]


def test_l_inscription_cree_aussi_le_profil_client(client, monde):
    client.post("/auth/register", json=INSCRIPTION)
    r = client.get("/clients?q=alami", headers=monde.gest.headers)
    assert r.json()["total"] == 1
    assert r.json()["items"][0]["email"] == INSCRIPTION["email"]


def test_inscription_en_double_donne_409_meme_avec_d_autres_majuscules(client):
    assert client.post("/auth/register", json=INSCRIPTION).status_code == 201
    assert client.post("/auth/register", json=INSCRIPTION).status_code == 409
    autre_casse = {**INSCRIPTION, "email": "NADIA.Alami@Example.com"}
    assert client.post("/auth/register", json=autre_casse).status_code == 409


def test_inscription_ne_rattache_pas_un_client_deja_enregistre(client, monde):
    """Un client créé par le gestionnaire n'est pas récupérable par inscription."""
    r = client.post(
        "/clients",
        json={
            "nom": "Alami", "prenom": "Nadia", "email": INSCRIPTION["email"],
            "telephone": "0661000000", "adresse": "8 rue Ibn Tofail, Marrakech",
        },
        headers=monde.gest.headers,
    )
    assert r.status_code == 201
    r = client.post("/auth/register", json=INSCRIPTION)
    assert r.status_code == 409
    assert "client enregistré" in r.json()["detail"]


@pytest.mark.parametrize(
    "changement",
    [
        {"password": "abc"},                      # trop court
        {"password": "é" * 40},                   # 40 caractères mais 80 octets (limite bcrypt : 72)
        {"email": "pas-un-email"},
        {"nom": "A"},
        {"telephone": "123"},
    ],
    ids=["mdp-court", "mdp-trop-long-en-octets", "email-invalide", "nom-court", "telephone-court"],
)
def test_inscription_invalide_donne_422(client, changement):
    assert client.post("/auth/register", json={**INSCRIPTION, **changement}).status_code == 422


# =================== CONNEXION ===================

def test_connexion_reussie(client, monde):
    r = se_connecter(client, monde.sara.email)
    assert r.status_code == 200
    corps = r.json()
    assert corps["token_type"] == "bearer"
    assert corps["expires_in"] == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60

    payload = decode_access_token(corps["access_token"])
    assert payload["sub"] == str(monde.sara.user_id)
    assert payload["role"] == "CLIENT_EXPEDITEUR"


def test_l_email_est_normalise_a_la_connexion(client, monde):
    assert se_connecter(client, "  SARA.Benani@EXAMPLE.com ").status_code == 200


def test_mauvais_mot_de_passe_et_email_inconnu_donnent_le_meme_401(client, monde):
    mauvais = se_connecter(client, monde.sara.email, "mauvais-mot-de-passe")
    inconnu = se_connecter(client, "inconnu@example.com", "mauvais-mot-de-passe")
    assert mauvais.status_code == inconnu.status_code == 401
    assert mauvais.json() == inconnu.json()
    assert mauvais.headers["www-authenticate"] == "Bearer"


# =================== /auth/me ET TOKENS ===================

def test_me_renvoie_le_profil_de_chaque_role(client, monde):
    for compte, role in ((monde.gest, "GESTIONNAIRE"), (monde.sara, "CLIENT_EXPEDITEUR"), (monde.liv, "LIVREUR")):
        r = client.get("/auth/me", headers=compte.headers)
        assert r.status_code == 200
        assert r.json()["role"] == role
        assert r.json()["id"] == compte.user_id


def test_me_sans_token_donne_401(client):
    r = client.get("/auth/me")
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"


def test_token_n_importe_quoi_donne_401(client):
    assert client.get("/auth/me", headers=en_tete("n-importe-quoi")).status_code == 401


def test_token_expire_donne_401(client, monde):
    token = signer({"sub": str(monde.sara.user_id), "role": "CLIENT_EXPEDITEUR", "exp": dans(-1)})
    r = client.get("/auth/me", headers=en_tete(token))
    assert r.status_code == 401
    assert "expiré" in r.json()["detail"]


def test_token_signe_avec_une_autre_cle_donne_401(client, monde):
    token = signer(
        {"sub": str(monde.sara.user_id), "role": "CLIENT_EXPEDITEUR", "exp": dans(5)},
        cle="une-autre-cle-secrete-de-quarante-caracteres-minimum",
    )
    assert client.get("/auth/me", headers=en_tete(token)).status_code == 401


def test_token_d_un_utilisateur_inexistant_donne_401(client):
    token = signer({"sub": "99999", "role": "GESTIONNAIRE", "exp": dans(5)})
    assert client.get("/auth/me", headers=en_tete(token)).status_code == 401


def test_token_dont_le_sub_n_est_pas_un_entier_donne_401(client):
    token = signer({"sub": "abc", "role": "GESTIONNAIRE", "exp": dans(5)})
    assert client.get("/auth/me", headers=en_tete(token)).status_code == 401


def test_le_role_du_token_est_ignore_au_profit_de_la_base(client, monde):
    """Un token correctement signé qui prétend être GESTIONNAIRE ne donne aucun droit en plus."""
    token = signer({"sub": str(monde.sara.user_id), "role": "GESTIONNAIRE", "exp": dans(5)})
    h = en_tete(token)
    assert client.get("/auth/me", headers=h).json()["role"] == "CLIENT_EXPEDITEUR"
    r = client.post("/zones", json={"nom": "Pirate", "code_postal": "1"}, headers=h)
    assert r.status_code == 403


# =================== COMPTES CRÉÉS PAR LE GESTIONNAIRE ===================

def _profil_livreur_sans_compte(client, monde) -> int:
    r = client.post(
        "/livreurs",
        json={
            "nom": "Fassi", "prenom": "Anas", "telephone": "0600000002",
            "vehicule": "Camionnette", "zone_id": monde.zone_id,
        },
        headers=monde.gest.headers,
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _creation(email="anas@example.com", role="LIVREUR", **extra):
    return {"email": email, "password": MOT_DE_PASSE, "role": role, **extra}


def test_le_gestionnaire_cree_un_compte_livreur_qui_peut_se_connecter(client, monde):
    livreur_id = _profil_livreur_sans_compte(client, monde)
    r = client.post("/auth/users", json=_creation(livreur_id=livreur_id), headers=monde.gest.headers)
    assert r.status_code == 201, r.text
    assert r.json()["role"] == "LIVREUR"
    assert r.json()["livreur_id"] == livreur_id

    token = se_connecter(client, "anas@example.com").json()["access_token"]
    assert decode_access_token(token)["role"] == "LIVREUR"


def test_le_gestionnaire_cree_un_autre_gestionnaire(client, monde):
    r = client.post("/auth/users", json=_creation("chef@example.com", "GESTIONNAIRE"), headers=monde.gest.headers)
    assert r.status_code == 201
    assert r.json()["role"] == "GESTIONNAIRE"


def test_creation_de_compte_conflits_et_introuvables(client, monde):
    h = monde.gest.headers
    livreur_id = _profil_livreur_sans_compte(client, monde)
    assert client.post("/auth/users", json=_creation(livreur_id=livreur_id), headers=h).status_code == 201

    # même email
    assert client.post("/auth/users", json=_creation(livreur_id=livreur_id), headers=h).status_code == 409
    # même profil livreur, autre email : un profil n'a qu'un compte
    r = client.post("/auth/users", json=_creation("autre@example.com", livreur_id=livreur_id), headers=h)
    assert r.status_code == 409
    # profil inexistant
    assert client.post("/auth/users", json=_creation("x@example.com", livreur_id=9999), headers=h).status_code == 404


@pytest.mark.parametrize(
    "corps",
    [
        _creation("c@example.com", "CLIENT_EXPEDITEUR"),      # les clients s'inscrivent eux-mêmes
        _creation("l@example.com", "LIVREUR"),                # livreur_id manquant
        _creation("g@example.com", "GESTIONNAIRE", livreur_id=1),  # livreur_id interdit
        _creation("r@example.com", "ROLE_INCONNU"),
    ],
    ids=["role-client", "livreur-sans-profil", "gestionnaire-avec-profil", "role-inconnu"],
)
def test_creation_de_compte_invalide_donne_422(client, monde, corps):
    assert client.post("/auth/users", json=corps, headers=monde.gest.headers).status_code == 422


def test_seul_le_gestionnaire_cree_des_comptes(client, monde):
    corps = _creation(livreur_id=monde.liv.profil_id)
    assert client.post("/auth/users", json=corps, headers=monde.sara.headers).status_code == 403
    assert client.post("/auth/users", json=corps, headers=monde.liv.headers).status_code == 403
    assert client.post("/auth/users", json=corps).status_code == 401


# =================== ACTIVATION / DÉSACTIVATION ===================

def test_compte_desactive_est_refuse_immediatement(client, monde):
    h = monde.gest.headers
    r = client.patch(f"/auth/users/{monde.liv.user_id}/actif", json={"actif": False}, headers=h)
    assert r.status_code == 200
    assert r.json()["actif"] is False

    # Le token n'a pas expiré, mais le compte est désactivé : refus immédiat
    assert client.get("/auth/me", headers=monde.liv.headers).status_code == 401
    # Même avec le bon mot de passe
    r = se_connecter(client, monde.liv.email)
    assert r.status_code == 403
    assert "désactivé" in r.json()["detail"]

    # Réactivation : tout refonctionne, y compris l'ancien token
    client.patch(f"/auth/users/{monde.liv.user_id}/actif", json={"actif": True}, headers=h)
    assert se_connecter(client, monde.liv.email).status_code == 200
    assert client.get("/auth/me", headers=monde.liv.headers).status_code == 200


def test_le_gestionnaire_ne_peut_pas_se_desactiver_lui_meme(client, monde):
    r = client.patch(
        f"/auth/users/{monde.gest.user_id}/actif", json={"actif": False}, headers=monde.gest.headers
    )
    assert r.status_code == 400


def test_activation_d_un_utilisateur_inexistant(client, monde):
    r = client.patch("/auth/users/9999/actif", json={"actif": False}, headers=monde.gest.headers)
    assert r.status_code == 404


def test_un_client_ne_peut_pas_desactiver_un_compte(client, monde):
    r = client.patch(
        f"/auth/users/{monde.liv.user_id}/actif", json={"actif": False}, headers=monde.sara.headers
    )
    assert r.status_code == 403