from datetime import datetime

from tests.integration.helpers import affecter, changer_statut, creer_colis_client

PERSONNEL = ("Tazi", "Benani", "example.com", "Alaoui", "Marrakech", "0678901234")


def _date(texte: str) -> datetime:
    return datetime.fromisoformat(texte)


def test_statut_public_expose_exactement_trois_champs(client, monde):
    colis = creer_colis_client(client, monde)

    r = client.get(f"/public/colis/{colis['id']}/statut")  # aucun token
    assert r.status_code == 200
    assert set(r.json()) == {"statut", "derniere_mise_a_jour", "ville_destination"}
    assert r.json()["statut"] == "cree"
    assert r.json()["ville_destination"] == "Casablanca"
    assert not any(mot in r.text for mot in PERSONNEL)


def test_la_derniere_mise_a_jour_suit_les_changements_de_statut(client, monde):
    cid = creer_colis_client(client, monde)["id"]
    avant = _date(client.get(f"/public/colis/{cid}/statut").json()["derniere_mise_a_jour"])

    affecter(client, monde, cid, monde.liv)
    changer_statut(client, monde.liv.headers, cid, "collecte")

    apres = client.get(f"/public/colis/{cid}/statut").json()
    assert apres["statut"] == "collecte"
    assert _date(apres["derniere_mise_a_jour"]) > avant


def test_statut_public_d_un_colis_inexistant(client):
    assert client.get("/public/colis/99999/statut").status_code == 404


def test_suivi_par_numero_sans_donnee_personnelle(client, monde):
    colis = creer_colis_client(client, monde)

    r = client.get(f"/suivi/{colis['numero_suivi']}")  # aucun token
    assert r.status_code == 200
    assert set(r.json()) == {"numero_suivi", "statut", "ville_destination", "date_creation", "historique"}
    assert len(r.json()["historique"]) == 1
    assert not any(mot in r.text for mot in PERSONNEL)
    assert "livreur_id" not in r.text and "client_expediteur_id" not in r.text


def test_suivi_accepte_les_minuscules_et_les_espaces(client, monde):
    numero = creer_colis_client(client, monde)["numero_suivi"]
    assert client.get(f"/suivi/{numero.lower()}").status_code == 200
    assert client.get(f"/suivi/%20{numero}%20").status_code == 200


def test_suivi_numero_inconnu(client):
    assert client.get("/suivi/SDMS-00000000-XXXXXX").status_code == 404