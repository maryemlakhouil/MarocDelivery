from dataclasses import dataclass

from app.core.security import create_access_token, hash_password
from app.modules.auth.models import Role, Utilisateur
from app.modules.clients.models import ClientExpediteur
from app.modules.livreurs.models import Livreur
from app.modules.zones.models import Zone

MOT_DE_PASSE = "MotDePasse123"
_HASH = hash_password(MOT_DE_PASSE)  
DESTINATAIRE = {
    "nom": "Tazi",
    "prenom": "Omar",
    "email": "omar.tazi@example.com",
    "telephone": "0678901234",
    "adresse": "5 avenue Hassan II, Casablanca",
}


@dataclass
class Compte:
    user_id: int
    email: str
    profil_id: int | None 
    headers: dict


def items(reponse):
    """Liste des éléments, que la route soit paginée ({"items": [...]}) ou non."""
    corps = reponse.json()
    return corps["items"] if isinstance(corps, dict) else corps


# ---------- Comptes insérés directement en base ----------

def _creer_compte(db, email, role, livreur_id=None, client_id=None) -> Compte:
    user = Utilisateur(
        email=email,
        mot_de_passe_hash=_HASH,
        role=role,
        livreur_id=livreur_id,
        client_expediteur_id=client_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id, user.role.value)
    return Compte(user.id, email, livreur_id or client_id, {"Authorization": f"Bearer {token}"})


def creer_zone(db, nom="Gueliz", code_postal="40000") -> int:
    zone = Zone(nom=nom, code_postal=code_postal)
    db.add(zone)
    db.commit()
    db.refresh(zone)
    return zone.id


def creer_gestionnaire(db, email="gestionnaire@example.com") -> Compte:
    return _creer_compte(db, email, Role.GESTIONNAIRE)


def creer_client(db, email="sara.benani@example.com", nom="Benani", prenom="Sara") -> Compte:
    profil = ClientExpediteur(
        nom=nom, prenom=prenom, email=email,
        telephone="0661234567", adresse="12 rue Mohammed V, Marrakech",
    )
    db.add(profil)
    db.commit()
    db.refresh(profil)
    return _creer_compte(db, email, Role.CLIENT_EXPEDITEUR, client_id=profil.id)


def creer_livreur(db, zone_id, email="youssef@example.com", nom="Alaoui") -> Compte:
    profil = Livreur(
        nom=nom, prenom="Youssef", telephone="0612345678", vehicule="Moto", zone_id=zone_id
    )
    db.add(profil)
    db.commit()
    db.refresh(profil)
    return _creer_compte(db, email, Role.LIVREUR, livreur_id=profil.id)


# ---------- Colis, via l'API ----------

def payload_colis(zone_id, **extra) -> dict:
    donnees = {
        "description": "Téléphone portable",
        "poids": 1.5,
        "priorite": "normale",
        "ville_destination": "Casablanca",
        "zone_id": zone_id,
        "destinataire": DESTINATAIRE,
    }
    donnees.update(extra)
    return donnees


def creer_colis_client(client, monde, compte=None, **extra) -> dict:
    """Un client crée un colis (destinataire intégré). Par défaut : Sara."""
    compte = compte or monde.sara
    r = client.post("/colis", json=payload_colis(monde.zone_id, **extra), headers=compte.headers)
    assert r.status_code == 201, r.text
    return r.json()


def creer_destinataire(client, monde, **extra) -> dict:
    r = client.post("/destinataires", json={**DESTINATAIRE, **extra}, headers=monde.gest.headers)
    assert r.status_code == 201, r.text
    return r.json()


def creer_colis_gestionnaire(client, monde, destinataire_id=None, **extra) -> dict:
    """Le gestionnaire crée un colis pour Sara avec un destinataire déjà enregistré."""
    if destinataire_id is None:
        destinataire_id = creer_destinataire(client, monde)["id"]
    donnees = payload_colis(
        monde.zone_id,
        client_expediteur_id=monde.sara.profil_id,
        destinataire_id=destinataire_id,
        destinataire=None,
    )
    donnees.update(extra)
    r = client.post("/colis", json=donnees, headers=monde.gest.headers)
    assert r.status_code == 201, r.text
    return r.json()


def affecter(client, monde, colis_id, livreur: Compte):
    return client.patch(
        f"/colis/{colis_id}/affectation",
        json={"livreur_id": livreur.profil_id},
        headers=monde.gest.headers,
    )


def changer_statut(client, headers, colis_id, statut, **extra):
    return client.patch(
        f"/colis/{colis_id}/statut", json={"statut": statut, **extra}, headers=headers
    )


def livrer(client, monde, colis_id, livreur: Compte) -> None:
    """Fait parcourir tout le cycle de vie à un colis, jusqu'à « livré »."""
    assert affecter(client, monde, colis_id, livreur).status_code == 200
    for statut in ("collecte", "en_stock", "en_transit"):
        assert changer_statut(client, livreur.headers, colis_id, statut).status_code == 200
    r = changer_statut(
        client, livreur.headers, colis_id, "livre", preuve_livraison="Signature de M. Tazi"
    )
    assert r.status_code == 200, r.text