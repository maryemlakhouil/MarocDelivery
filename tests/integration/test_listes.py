from tests.integration.helpers import (
    affecter,
    changer_statut,
    creer_colis_gestionnaire,
    creer_destinataire,
)


def _ids(page: dict) -> list[int]:
    return [c["id"] for c in page["items"]]


def test_pagination(client, monde):
    dest = creer_destinataire(client, monde)["id"]
    for _ in range(12):
        creer_colis_gestionnaire(client, monde, destinataire_id=dest)
    h = monde.gest.headers

    p1 = client.get("/colis?page=1&size=5", headers=h).json()
    assert (p1["total"], p1["pages"], p1["page"], p1["size"], len(p1["items"])) == (12, 3, 1, 5, 5)

    p2 = client.get("/colis?page=2&size=5", headers=h).json()
    p3 = client.get("/colis?page=3&size=5", headers=h).json()
    assert len(p3["items"]) == 2
    # aucun doublon ni trou : les 3 pages couvrent exactement les 12 colis
    assert len(set(_ids(p1) + _ids(p2) + _ids(p3))) == 12

    hors_limite = client.get("/colis?page=99", headers=h).json()
    assert hors_limite["items"] == []
    assert hors_limite["total"] == 12


def test_parametres_de_pagination_invalides(client, monde):
    h = monde.gest.headers
    assert client.get("/colis?page=0", headers=h).status_code == 422
    assert client.get("/colis?size=0", headers=h).status_code == 422
    assert client.get("/colis?size=500", headers=h).status_code == 422


def test_filtres_et_recherche(client, monde):
    dest = creer_destinataire(client, monde)["id"]
    c1 = creer_colis_gestionnaire(
        client, monde, dest, priorite="haute", ville_destination="Rabat",
        poids=5.0, description="Livre de cuisine",
    )
    creer_colis_gestionnaire(client, monde, dest, priorite="haute", ville_destination="Fes")
    c3 = creer_colis_gestionnaire(client, monde, dest, priorite="basse", ville_destination="Rabat")
    affecter(client, monde, c3["id"], monde.liv)
    changer_statut(client, monde.liv.headers, c3["id"], "collecte")
    h = monde.gest.headers

    def total(requete: str) -> int:
        return client.get(f"/colis?{requete}", headers=h).json()["total"]

    assert total("") == 3
    assert total("priorite=haute") == 2
    assert total("priorite=basse") == 1
    assert total("ville=RAB") == 2                       # partiel et insensible à la casse
    assert total("statut=collecte") == 1
    assert total(f"statut=collecte&zone_id={monde.zone_id}") == 1
    assert total("statut=collecte&priorite=haute") == 0   # filtres combinés (ET)
    assert total(f"livreur_id={monde.liv.profil_id}") == 1
    assert total(f"zone_id={monde.zone2_id}") == 0

    r = client.get(f"/colis?statut=collecte", headers=h).json()
    assert _ids(r) == [c3["id"]]

    # recherche par mot-clé : description, ville et numéro de suivi
    assert total("q=cuisine") == 1
    assert total("q=rabat") == 2
    assert total("q=SDMS-") == 3
    assert total(f"q={c1['numero_suivi']}") == 1


def test_filtres_invalides_donnent_422(client, monde):
    h = monde.gest.headers
    for requete in ("statut=livraison", "priorite=urgente", "zone_id=0", "livreur_id=0", "ville=a", "q=a"):
        assert client.get(f"/colis?{requete}", headers=h).status_code == 422, requete


def test_tri(client, monde):
    dest = creer_destinataire(client, monde)["id"]
    creer_colis_gestionnaire(client, monde, dest, poids=5.0)
    creer_colis_gestionnaire(client, monde, dest, poids=0.5)
    creer_colis_gestionnaire(client, monde, dest, poids=1.5)
    h = monde.gest.headers

    def poids(requete: str) -> list[float]:
        return [c["poids"] for c in client.get(f"/colis?{requete}", headers=h).json()["items"]]

    assert poids("sort_by=poids&order=desc") == [5.0, 1.5, 0.5]
    assert poids("sort_by=poids&order=asc") == [0.5, 1.5, 5.0]

    recents = client.get("/colis?sort_by=date_creation&order=desc", headers=h).json()
    assert _ids(recents) == sorted(_ids(recents), reverse=True)


def test_tri_sur_une_colonne_non_autorisee_donne_422(client, monde):
    h = monde.gest.headers
    assert client.get("/colis?sort_by=mot_de_passe", headers=h).status_code == 422
    assert client.get("/colis?order=sideways", headers=h).status_code == 422