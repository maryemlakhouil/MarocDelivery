import re

import pytest

from tests.integration.helpers import (
    affecter,
    changer_statut,
    creer_colis_client,
    creer_colis_gestionnaire,
    creer_destinataire,
    items,
    livrer,
    payload_colis,
)

STATUTS_COMPLETS = ["cree", "cree", "collecte", "en_stock", "en_transit", "livre"]


# =================== CRÉATION ===================

def test_un_client_cree_un_colis_avec_son_destinataire(client, monde):
    colis = creer_colis_client(client, monde)

    assert colis["statut"] == "cree"
    assert colis["livreur_id"] is None
    assert colis["client_expediteur_id"] == monde.sara.profil_id  # vient du compte, pas de la requête
    assert re.fullmatch(r"SDMS-\d{8}-[0-9A-F]{6}", colis["numero_suivi"])

    # Le destinataire a été créé en même temps que le colis
    dest = client.get(f"/destinataires/{colis['destinataire_id']}", headers=monde.gest.headers)
    assert dest.status_code == 200
    assert dest.json()["nom"] == "Tazi"

    # Règle métier : une ligne d'historique à la création
    hist = client.get(f"/colis/{colis['id']}/historique", headers=monde.sara.headers).json()
    assert [h["statut"] for h in hist] == ["cree"]


def test_le_gestionnaire_cree_un_colis_pour_un_client_existant(client, monde):
    colis = creer_colis_gestionnaire(client, monde)
    assert colis["client_expediteur_id"] == monde.sara.profil_id


def test_le_gestionnaire_doit_preciser_le_client(client, monde):
    r = client.post("/colis", json=payload_colis(monde.zone_id), headers=monde.gest.headers)
    assert r.status_code == 400
    assert "client_expediteur_id" in r.json()["detail"]


def test_references_inexistantes_donnent_404_et_n_ecrivent_rien(client, monde):
    h = monde.gest.headers
    base = payload_colis(monde.zone_id, client_expediteur_id=monde.sara.profil_id, destinataire=None)

    assert client.post("/colis", json={**base, "destinataire_id": 9999}, headers=h).status_code == 404
    assert client.post("/colis", json={**payload_colis(9999), "destinataire_id": None,
                       "client_expediteur_id": monde.sara.profil_id}, headers=h).status_code == 404
    dest = creer_destinataire(client, monde)
    corps = {**base, "destinataire_id": dest["id"], "client_expediteur_id": 9999}
    assert client.post("/colis", json=corps, headers=h).status_code == 404

    assert client.get("/colis", headers=h).json()["total"] == 0
    assert items(client.get("/historique", headers=h)) == []


@pytest.mark.parametrize(
    "changement, code",
    [
        ({"poids": -2}, 422),
        ({"poids": 0}, 422),
        ({"priorite": "urgente"}, 422),
        ({"description": "ab"}, 422),
        ({"zone_id": 0}, 422),
        ({"zone_id": 9999}, 404),
        ({"destinataire_id": 1}, 422),   # destinataire ET destinataire_id : un seul des deux
        ({"destinataire": None}, 422),   # aucun des deux
    ],
    ids=["poids-negatif", "poids-nul", "priorite-inconnue", "description-courte",
         "zone-0", "zone-inconnue", "les-deux-destinataires", "aucun-destinataire"],
)
def test_creation_invalide(client, monde, changement, code):
    zone_id = changement.pop("zone_id", monde.zone_id)
    corps = payload_colis(zone_id, **changement)
    assert client.post("/colis", json=corps, headers=monde.sara.headers).status_code == code


# =================== AFFECTATION ===================

def test_affectation_d_un_livreur_de_la_meme_zone(client, monde):
    cid = creer_colis_client(client, monde)["id"]
    r = affecter(client, monde, cid, monde.liv)
    assert r.status_code == 200
    assert r.json()["livreur_id"] == monde.liv.profil_id


def test_affectation_refusee_pour_un_livreur_d_une_autre_zone(client, monde):
    cid = creer_colis_client(client, monde)["id"]
    r = affecter(client, monde, cid, monde.liv_z2)
    assert r.status_code == 400
    assert "n'appartient pas à la zone" in r.json()["detail"]
    assert client.get(f"/colis/{cid}", headers=monde.gest.headers).json()["livreur_id"] is None


def test_affectation_livreur_ou_colis_inexistant(client, monde):
    cid = creer_colis_client(client, monde)["id"]
    h = monde.gest.headers
    assert client.patch(f"/colis/{cid}/affectation", json={"livreur_id": 9999}, headers=h).status_code == 404
    assert client.patch("/colis/9999/affectation", json={"livreur_id": 1}, headers=h).status_code == 404


# =================== STATUTS ===================

def test_statut_refuse_tant_que_le_colis_n_est_pas_affecte(client, monde):
    cid = creer_colis_client(client, monde)["id"]
    r = changer_statut(client, monde.gest.headers, cid, "collecte")
    assert r.status_code == 400
    assert "affecté" in r.json()["detail"]


def test_saut_de_statut_interdit(client, monde):
    cid = creer_colis_client(client, monde)["id"]
    affecter(client, monde, cid, monde.liv)
    r = changer_statut(client, monde.liv.headers, cid, "en_transit")
    assert r.status_code == 400
    assert "Transition interdite" in r.json()["detail"]


def test_statut_inconnu_donne_422(client, monde):
    cid = creer_colis_client(client, monde)["id"]
    assert changer_statut(client, monde.gest.headers, cid, "livraison").status_code == 422


def test_livre_sans_preuve_donne_400(client, monde):
    cid = creer_colis_client(client, monde)["id"]
    affecter(client, monde, cid, monde.liv)
    for statut in ("collecte", "en_stock", "en_transit"):
        changer_statut(client, monde.liv.headers, cid, statut)

    r = changer_statut(client, monde.liv.headers, cid, "livre")
    assert r.status_code == 400
    assert "preuve de livraison" in r.json()["detail"]
    assert client.get(f"/colis/{cid}", headers=monde.gest.headers).json()["statut"] == "en_transit"


def test_preuve_trop_courte_donne_422(client, monde):
    cid = creer_colis_client(client, monde)["id"]
    r = changer_statut(client, monde.gest.headers, cid, "livre", preuve_livraison="ab")
    assert r.status_code == 422


def test_cycle_de_vie_complet_et_historique(client, monde):
    colis = creer_colis_client(client, monde)
    cid = colis["id"]
    livrer(client, monde, cid, monde.liv)

    final = client.get(f"/colis/{cid}", headers=monde.sara.headers).json()
    assert final["statut"] == "livre"
    assert final["preuve_livraison"] == "Signature de M. Tazi"

    # créé + affecté + collecte + en_stock + en_transit + livre = 6 lignes
    for compte in (monde.sara, monde.liv, monde.gest):
        hist = client.get(f"/colis/{cid}/historique", headers=compte.headers).json()
        assert [h["statut"] for h in hist] == STATUTS_COMPLETS


def test_le_commentaire_personnalise_est_dans_l_historique(client, monde):
    cid = creer_colis_client(client, monde)["id"]
    affecter(client, monde, cid, monde.liv)
    changer_statut(client, monde.liv.headers, cid, "collecte", commentaire="Récupéré chez l'expéditeur")
    hist = client.get(f"/colis/{cid}/historique", headers=monde.liv.headers).json()
    assert hist[-1]["commentaire"] == "Récupéré chez l'expéditeur"


def test_un_colis_livre_est_fige(client, monde):
    cid = creer_colis_client(client, monde)["id"]
    livrer(client, monde, cid, monde.liv)
    h = monde.gest.headers

    assert client.put(f"/colis/{cid}", json={"priorite": "haute"}, headers=h).status_code == 400
    assert client.delete(f"/colis/{cid}", headers=h).status_code == 400
    assert affecter(client, monde, cid, monde.liv2).status_code == 400
    assert changer_statut(client, h, cid, "collecte").status_code == 400


# =================== MODIFICATION ET SUPPRESSION ===================

def test_modification_partielle_par_le_gestionnaire(client, monde):
    cid = creer_colis_client(client, monde)["id"]
    r = client.put(f"/colis/{cid}", json={"priorite": "haute"}, headers=monde.gest.headers)
    assert r.status_code == 200
    assert r.json()["priorite"] == "haute"
    assert r.json()["poids"] == 1.5  # inchangé
    assert client.put("/colis/9999", json={"priorite": "haute"}, headers=monde.gest.headers).status_code == 404


def test_suppression_d_un_colis_cree_supprime_aussi_son_historique(client, monde):
    cid = creer_colis_client(client, monde)["id"]
    h = monde.gest.headers
    assert client.delete(f"/colis/{cid}", headers=h).status_code == 204
    assert client.get(f"/colis/{cid}", headers=h).status_code == 404
    assert items(client.get("/historique", headers=h)) == []


def test_un_colis_deja_collecte_ne_peut_pas_etre_supprime(client, monde):
    cid = creer_colis_client(client, monde)["id"]
    affecter(client, monde, cid, monde.liv)
    changer_statut(client, monde.liv.headers, cid, "collecte")
    assert client.delete(f"/colis/{cid}", headers=monde.gest.headers).status_code == 400
    assert client.delete("/colis/9999", headers=monde.gest.headers).status_code == 404


def test_historique_complet_reserve_au_gestionnaire(client, monde):
    creer_colis_client(client, monde)
    lignes = items(client.get("/historique", headers=monde.gest.headers))
    assert len(lignes) == 1
    assert client.get("/colis/9999/historique", headers=monde.gest.headers).status_code == 404


# =================== SUPPRESSIONS PROTÉGÉES ===================

def test_suppression_refusee_tant_qu_il_y_a_des_colis(client, monde):
    colis = creer_colis_client(client, monde)
    affecter(client, monde, colis["id"], monde.liv)
    h = monde.gest.headers

    r = client.delete(f"/livreurs/{monde.liv.profil_id}", headers=h)
    assert r.status_code == 409 and "colis" in r.json()["detail"]
    r = client.delete(f"/clients/{monde.sara.profil_id}", headers=h)
    assert r.status_code == 409 and "colis" in r.json()["detail"]
    r = client.delete(f"/destinataires/{colis['destinataire_id']}", headers=h)
    assert r.status_code == 409 and "colis" in r.json()["detail"]


def test_suppression_d_une_zone_qui_contient_des_colis(client, monde):
    """Zone sans livreur mais avec un colis : c'est la règle « colis » qui bloque."""
    h = monde.gest.headers
    zone = client.post("/zones", json={"nom": "Menara", "code_postal": "40050"}, headers=h).json()
    r = client.post("/colis", json=payload_colis(zone["id"]), headers=monde.sara.headers)
    assert r.status_code == 201

    r = client.delete(f"/zones/{zone['id']}", headers=h)
    assert r.status_code == 409
    assert "colis" in r.json()["detail"]


def test_suppression_refusee_tant_qu_un_compte_est_rattache(client, monde):
    h = monde.gest.headers
    r = client.delete(f"/livreurs/{monde.liv2.profil_id}", headers=h)   # pas de colis, mais un compte
    assert r.status_code == 409 and "compte" in r.json()["detail"]
    r = client.delete(f"/clients/{monde.karim.profil_id}", headers=h)
    assert r.status_code == 409 and "compte" in r.json()["detail"]