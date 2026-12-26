import pytest

PROTEGEES = [
    ("GET", "/auth/me"),
    ("POST", "/auth/users"), ("PATCH", "/auth/users/1/actif"),
    ("GET", "/zones"), ("GET", "/zones/1"), ("POST", "/zones"), ("PUT", "/zones/1"), ("DELETE", "/zones/1"),
    ("GET", "/livreurs"), ("GET", "/livreurs/1"), ("POST", "/livreurs"), ("PUT", "/livreurs/1"), ("DELETE", "/livreurs/1"),
    ("GET", "/clients"), ("GET", "/clients/1"), ("POST", "/clients"), ("PUT", "/clients/1"), ("DELETE", "/clients/1"),
    ("GET", "/destinataires"), ("GET", "/destinataires/1"), ("POST", "/destinataires"),
    ("PUT", "/destinataires/1"), ("DELETE", "/destinataires/1"),
    ("GET", "/colis"), ("GET", "/colis/1"), ("POST", "/colis"), ("PUT", "/colis/1"), ("DELETE", "/colis/1"),
    ("PATCH", "/colis/1/affectation"), ("PATCH", "/colis/1/statut"),
    ("GET", "/colis/1/historique"), ("GET", "/historique"),
]

# Routes que ni un client ni un livreur ne peuvent appeler (403)
RESERVEES_GESTIONNAIRE = [
    ("POST", "/auth/users"), ("PATCH", "/auth/users/1/actif"),
    ("POST", "/zones"), ("PUT", "/zones/1"), ("DELETE", "/zones/1"),
    ("GET", "/livreurs"), ("GET", "/livreurs/1"), ("POST", "/livreurs"), ("PUT", "/livreurs/1"), ("DELETE", "/livreurs/1"),
    ("GET", "/clients"), ("GET", "/clients/1"), ("POST", "/clients"), ("PUT", "/clients/1"), ("DELETE", "/clients/1"),
    ("GET", "/destinataires"), ("GET", "/destinataires/1"), ("POST", "/destinataires"),
    ("PUT", "/destinataires/1"), ("DELETE", "/destinataires/1"),
    ("PUT", "/colis/1"), ("DELETE", "/colis/1"), ("PATCH", "/colis/1/affectation"),
    ("GET", "/historique"),
]


def _ids(routes):
    return [f"{methode} {chemin}" for methode, chemin in routes]


def appeler(client, methode, chemin, headers=None):
    corps = {} if methode in ("POST", "PUT", "PATCH") else None
    return client.request(methode, chemin, json=corps, headers=headers)


# ---------- 401 : pas authentifié ----------

@pytest.mark.parametrize("methode, chemin", PROTEGEES, ids=_ids(PROTEGEES))
def test_sans_token_donne_401(client, methode, chemin):
    r = appeler(client, methode, chemin)
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"


# ---------- 403 : authentifié mais sans le bon rôle ----------

@pytest.mark.parametrize(
    "methode, chemin", RESERVEES_GESTIONNAIRE, ids=_ids(RESERVEES_GESTIONNAIRE)
)
def test_client_et_livreur_sont_refuses_donnent_403(client, monde, methode, chemin):
    for compte in (monde.sara, monde.liv):
        r = appeler(client, methode, chemin, compte.headers)
        assert r.status_code == 403, f"{methode} {chemin} a répondu {r.status_code}"
        assert "Droits insuffisants" in r.json()["detail"]


@pytest.mark.parametrize(
    "methode, chemin", RESERVEES_GESTIONNAIRE, ids=_ids(RESERVEES_GESTIONNAIRE)
)
def test_le_gestionnaire_passe_le_controle_de_role(client, monde, methode, chemin):
    r = appeler(client, methode, chemin, monde.gest.headers)
    assert r.status_code not in (401, 403)  # 404 ou 422 : la route a bien été atteinte


def test_un_client_ne_peut_pas_changer_un_statut(client, monde):
    assert appeler(client, "PATCH", "/colis/1/statut", monde.sara.headers).status_code == 403


def test_un_livreur_ne_peut_pas_creer_un_colis(client, monde):
    assert appeler(client, "POST", "/colis", monde.liv.headers).status_code == 403


def test_les_zones_sont_lisibles_par_tout_utilisateur_connecte(client, monde):
    for compte in (monde.gest, monde.sara, monde.liv):
        assert client.get("/zones", headers=compte.headers).status_code == 200


# ---------- Routes publiques ----------

def test_routes_publiques_sans_token(client):
    assert client.get("/").status_code == 200
    assert client.get("/health").status_code == 200
    assert client.get("/suivi/SDMS-00000000-XXXXXX").status_code == 404  # pas 401
    assert client.get("/public/colis/1/statut").status_code == 404       # pas 401
    assert client.post("/chatbot/messages", json={"message": "Bonjour"}).status_code == 200
    assert client.post("/auth/login", data={"username": "a@b.c", "password": "x"}).status_code == 401