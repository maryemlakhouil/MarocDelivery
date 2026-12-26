from tests.integration.helpers import DESTINATAIRE, items

LIVREUR = {"nom": "Fassi", "prenom": "Anas", "telephone": "0600000002", "vehicule": "Camionnette"}
CLIENT = {
    "nom": "Lahlou", "prenom": "Meryem", "email": "meryem@example.com",
    "telephone": "0600000003", "adresse": "9 rue de la Liberté, Fes",
}


# =================== ZONES ===================

def test_zones_crud(client, monde):
    h = monde.gest.headers
    r = client.post("/zones", json={"nom": "Menara", "code_postal": "40050"}, headers=h)
    assert r.status_code == 201
    zone = r.json()

    assert client.post("/zones", json={"nom": "Menara", "code_postal": "40050"}, headers=h).status_code == 409
    assert client.post("/zones", json={"nom": "A", "code_postal": "1"}, headers=h).status_code == 422
    assert client.get("/zones/9999", headers=h).status_code == 404

    r = client.put(f"/zones/{zone['id']}", json={"code_postal": "40051"}, headers=h)
    assert r.status_code == 200
    assert (r.json()["nom"], r.json()["code_postal"]) == ("Menara", "40051")
    assert client.put(f"/zones/{zone['id']}", json={"nom": "Gueliz"}, headers=h).status_code == 409
    assert client.put(f"/zones/{zone['id']}", json={"nom": "Menara"}, headers=h).status_code == 200
    assert client.put("/zones/9999", json={"code_postal": "1"}, headers=h).status_code == 404

    assert client.delete(f"/zones/{zone['id']}", headers=h).status_code == 204
    assert client.get(f"/zones/{zone['id']}", headers=h).status_code == 404
    assert client.delete(f"/zones/{zone['id']}", headers=h).status_code == 404


def test_une_zone_qui_a_des_livreurs_ne_peut_pas_etre_supprimee(client, monde):
    r = client.delete(f"/zones/{monde.zone_id}", headers=monde.gest.headers)
    assert r.status_code == 409
    assert "livreur" in r.json()["detail"]


def test_liste_des_zones(client, monde):
    assert len(items(client.get("/zones", headers=monde.gest.headers))) == 2


# =================== LIVREURS ===================

def test_livreurs_crud(client, monde):
    h = monde.gest.headers
    r = client.post("/livreurs", json={**LIVREUR, "zone_id": monde.zone_id}, headers=h)
    assert r.status_code == 201
    livreur = r.json()

    assert client.post("/livreurs", json={**LIVREUR, "zone_id": 9999}, headers=h).status_code == 404
    assert client.get("/livreurs/9999", headers=h).status_code == 404
    assert client.get(f"/livreurs/{livreur['id']}", headers=h).json()["nom"] == "Fassi"

    r = client.put(f"/livreurs/{livreur['id']}", json={"telephone": "0611111111"}, headers=h)
    assert r.status_code == 200
    assert (r.json()["telephone"], r.json()["nom"]) == ("0611111111", "Fassi")
    r = client.put(f"/livreurs/{livreur['id']}", json={"zone_id": monde.zone2_id}, headers=h)
    assert r.json()["zone_id"] == monde.zone2_id
    assert client.put(f"/livreurs/{livreur['id']}", json={"zone_id": 9999}, headers=h).status_code == 404
    assert client.put("/livreurs/9999", json={"nom": "Xx"}, headers=h).status_code == 404

    assert client.delete(f"/livreurs/{livreur['id']}", headers=h).status_code == 204
    assert client.delete(f"/livreurs/{livreur['id']}", headers=h).status_code == 404


def test_livreurs_filtre_recherche_tri_et_pagination(client, monde):
    h = monde.gest.headers

    zone1 = client.get(f"/livreurs?zone_id={monde.zone_id}", headers=h).json()
    assert zone1["total"] == 2
    assert client.get(f"/livreurs?zone_id={monde.zone2_id}", headers=h).json()["total"] == 1

    assert client.get("/livreurs?q=berrada", headers=h).json()["total"] == 1
    assert client.get("/livreurs?q=moto", headers=h).json()["total"] == 3  # véhicule

    noms = [l["nom"] for l in client.get("/livreurs?sort_by=nom&order=desc", headers=h).json()["items"]]
    assert noms == ["Chraibi", "Berrada", "Alaoui"]

    page = client.get("/livreurs?size=2&page=2", headers=h).json()
    assert (page["total"], page["pages"], len(page["items"])) == (3, 2, 1)

    assert client.get("/livreurs?sort_by=telephone", headers=h).status_code == 422
    assert client.get("/livreurs?zone_id=0", headers=h).status_code == 422


def test_un_livreur_avec_un_compte_ne_peut_pas_etre_supprime(client, monde):
    r = client.delete(f"/livreurs/{monde.liv2.profil_id}", headers=monde.gest.headers)
    assert r.status_code == 409
    assert "compte" in r.json()["detail"]


# =================== CLIENTS ===================

def test_clients_crud(client, monde):
    h = monde.gest.headers
    r = client.post("/clients", json=CLIENT, headers=h)
    assert r.status_code == 201
    cl = r.json()

    assert client.post("/clients", json=CLIENT, headers=h).status_code == 409           # email déjà pris
    assert client.post("/clients", json={**CLIENT, "email": "pas-un-email"}, headers=h).status_code == 422
    assert client.get("/clients/9999", headers=h).status_code == 404

    r = client.put(f"/clients/{cl['id']}", json={"telephone": "0622222222"}, headers=h)
    assert r.status_code == 200 and r.json()["telephone"] == "0622222222"
    assert client.put(f"/clients/{cl['id']}", json={"email": CLIENT["email"]}, headers=h).status_code == 200
    r = client.put(f"/clients/{cl['id']}", json={"email": monde.sara.email}, headers=h)
    assert r.status_code == 409                                                          # email d'un autre client
    assert client.put("/clients/9999", json={"nom": "Xx"}, headers=h).status_code == 404

    assert client.delete(f"/clients/{cl['id']}", headers=h).status_code == 204
    assert client.delete(f"/clients/{cl['id']}", headers=h).status_code == 404


def test_clients_recherche_tri_et_pagination(client, monde):
    h = monde.gest.headers
    r = client.get("/clients?q=idrissi", headers=h).json()
    assert r["total"] == 1 and r["items"][0]["prenom"] == "Karim"
    assert client.get("/clients?q=example.com", headers=h).json()["total"] == 2

    noms = [c["nom"] for c in client.get("/clients?sort_by=nom&order=asc", headers=h).json()["items"]]
    assert noms == ["Benani", "Idrissi"]

    page = client.get("/clients?size=1&page=2", headers=h).json()
    assert (page["total"], page["pages"], len(page["items"])) == (2, 2, 1)
    assert client.get("/clients?q=a", headers=h).status_code == 422


# =================== DESTINATAIRES ===================

def test_destinataires_crud(client, monde):
    h = monde.gest.headers
    r = client.post("/destinataires", json=DESTINATAIRE, headers=h)
    assert r.status_code == 201
    dest = r.json()

    assert client.post("/destinataires", json={**DESTINATAIRE, "email": "x"}, headers=h).status_code == 422
    assert client.get("/destinataires/9999", headers=h).status_code == 404
    assert len(items(client.get("/destinataires", headers=h))) == 1

    r = client.put(f"/destinataires/{dest['id']}", json={"telephone": "0633333333"}, headers=h)
    assert r.status_code == 200
    assert (r.json()["telephone"], r.json()["nom"]) == ("0633333333", "Tazi")
    assert client.put("/destinataires/9999", json={"nom": "Xx"}, headers=h).status_code == 404

    assert client.delete(f"/destinataires/{dest['id']}", headers=h).status_code == 204
    assert client.delete(f"/destinataires/{dest['id']}", headers=h).status_code == 404