import re

from tests.integration.helpers import (
    affecter,
    changer_statut,
    creer_colis_client,
    creer_destinataire,
    creer_colis_gestionnaire,
    items,
    payload_colis,
)


def normaliser(texte: str) -> str:
    return re.sub(r"\d+", "N", texte)


# =================== CLIENTS ===================

def test_un_client_ne_voit_que_ses_colis(client, monde):
    colis_sara = creer_colis_client(client, monde, monde.sara)
    colis_karim = creer_colis_client(client,monde,monde.karim,description="Secret de Karim",)

    sara = client.get("/colis", headers=monde.sara.headers)

    assert sara.status_code == 200
    assert sara.json()["total"] == 1

    ids_visibles = [c["id"] for c in sara.json()["items"]]

    assert colis_sara["id"] in ids_visibles
    assert colis_karim["id"] not in ids_visibles
    
def test_la_recherche_et_les_filtres_ne_sortent_pas_du_perimetre(client, monde):
    creer_colis_client(client, monde, monde.karim, description="Secret de Karim")
    h = monde.sara.headers
    assert client.get("/colis?q=Secret", headers=h).json()["total"] == 0
    assert client.get(f"/colis?zone_id={monde.zone_id}", headers=h).json()["total"] == 0
    assert client.get("/colis?statut=cree", headers=h).json()["total"] == 0


def test_la_pagination_d_un_client_ne_compte_que_ses_colis(client, monde):
    for _ in range(3):
        creer_colis_client(client, monde, monde.sara)
    creer_colis_client(client, monde, monde.karim)

    page = client.get("/colis?size=2", headers=monde.sara.headers).json()
    assert (page["total"], page["pages"], len(page["items"])) == (3, 2, 2)


def test_le_colis_d_autrui_est_introuvable_comme_un_colis_inexistant(client, monde):
    """404 (et pas 403) : on ne révèle pas qu'un colis appartenant à quelqu'un d'autre existe."""
    cid = creer_colis_client(client, monde, monde.sara)["id"]
    karim = monde.karim.headers

    etranger = client.get(f"/colis/{cid}", headers=karim)
    inexistant = client.get("/colis/99999", headers=karim)
    assert etranger.status_code == inexistant.status_code == 404
    assert normaliser(etranger.json()["detail"]) == normaliser(inexistant.json()["detail"])

    etranger = client.get(f"/colis/{cid}/historique", headers=karim)
    inexistant = client.get("/colis/99999/historique", headers=karim)
    assert etranger.status_code == inexistant.status_code == 404
    assert normaliser(etranger.json()["detail"]) == normaliser(inexistant.json()["detail"])


def test_le_proprietaire_et_le_gestionnaire_accedent_au_colis(client, monde):
    cid = creer_colis_client(client, monde, monde.sara)["id"]
    for compte in (monde.sara, monde.gest):
        assert client.get(f"/colis/{cid}", headers=compte.headers).status_code == 200
        assert client.get(f"/colis/{cid}/historique", headers=compte.headers).status_code == 200


def test_un_client_ne_peut_pas_choisir_l_expediteur_ni_un_destinataire_existant(client, monde):
    dest = creer_destinataire(client, monde)

    # il tente d'utiliser un destinataire déjà enregistré
    corps = payload_colis(monde.zone_id, destinataire=None, destinataire_id=dest["id"])
    assert client.post("/colis", json=corps, headers=monde.sara.headers).status_code == 403

    # il tente d'usurper l'expéditeur
    corps = payload_colis(monde.zone_id, client_expediteur_id=monde.karim.profil_id)
    assert client.post("/colis", json=corps, headers=monde.sara.headers).status_code == 403

    # aucun colis n'a été créé
    assert client.get("/colis", headers=monde.gest.headers).json()["total"] == 0


# =================== LIVREURS ===================

def test_un_livreur_ne_voit_que_les_colis_qui_lui_sont_assignes(client, monde):
    a = creer_colis_client(client, monde)["id"]
    b = creer_colis_client(client, monde)["id"]
    c = creer_colis_client(client, monde)["id"]  # jamais affecté
    affecter(client, monde, a, monde.liv)
    affecter(client, monde, b, monde.liv2)

    h = monde.liv.headers
    assert [x["id"] for x in client.get("/colis", headers=h).json()["items"]] == [a]
    assert [x["id"] for x in client.get("/colis", headers=monde.liv2.headers).json()["items"]] == [b]

    # Il essaie de sortir de son périmètre avec le filtre : sans effet
    r = client.get(f"/colis?livreur_id={monde.liv2.profil_id}", headers=h).json()
    assert [x["id"] for x in r["items"]] == [a]

    assert client.get(f"/colis/{a}", headers=h).status_code == 200
    assert client.get(f"/colis/{b}", headers=h).status_code == 404   # colis d'un collègue
    assert client.get(f"/colis/{c}", headers=h).status_code == 404   # colis non affecté
    assert client.get(f"/colis/{a}/historique", headers=h).status_code == 200
    assert client.get(f"/colis/{b}/historique", headers=h).status_code == 404


def test_un_livreur_ne_modifie_que_le_statut_de_ses_colis(client, monde):
    a = creer_colis_client(client, monde)["id"]
    b = creer_colis_client(client, monde)["id"]
    c = creer_colis_client(client, monde)["id"]
    affecter(client, monde, a, monde.liv)
    affecter(client, monde, b, monde.liv2)
    h = monde.liv.headers

    assert changer_statut(client, h, b, "collecte").status_code == 404
    assert changer_statut(client, h, c, "collecte").status_code == 404
    assert client.get(f"/colis/{b}", headers=monde.gest.headers).json()["statut"] == "cree"  # intact

    assert changer_statut(client, h, a, "collecte").status_code == 200


def test_le_gestionnaire_change_le_statut_de_n_importe_quel_colis(client, monde):
    cid = creer_colis_client(client, monde)["id"]
    affecter(client, monde, cid, monde.liv)
    assert changer_statut(client, monde.gest.headers, cid, "collecte").status_code == 200