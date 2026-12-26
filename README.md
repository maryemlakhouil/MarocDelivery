# Smart Delivery Management System (SDMS)

API REST de gestion des livraisons de colis pour **SmartLogi**, une société de livraison opérant à travers le Maroc.

SDMS remplace les fichiers Excel et les registres papier par une application centralisée : gestion des clients, destinataires, livreurs et zones, cycle de vie complet des colis, traçabilité de chaque changement de statut, suivi public par numéro de suivi, et chatbot de support client connecté à un LLM.

---

## Sommaire

1. [Fonctionnalités](#1-fonctionnalités)
2. [Technologies](#2-technologies)
3. [Architecture](#3-architecture)
4. [Démarrage rapide avec Docker](#4-démarrage-rapide-avec-docker)
5. [Installation pour le développement](#5-installation-pour-le-développement)
6. [Configuration (`.env`)](#6-configuration-env)
7. [Authentification et rôles](#7-authentification-et-rôles)
8. [Règles métier](#8-règles-métier)
9. [Référence de l'API](#9-référence-de-lapi)
10. [Chatbot](#10-chatbot)
11. [Tests](#11-tests)
12. [Sécurité](#12-sécurité)
13. [Gestion des erreurs](#13-gestion-des-erreurs)
14. [Limites connues et améliorations](#14-limites-connues-et-améliorations)
15. [Commandes utiles](#15-commandes-utiles)
16. [Équipe et suivi du projet](#16-équipe-et-suivi-du-projet)

---

## 1. Fonctionnalités

- **Gestion centralisée** : clients expéditeurs, destinataires, livreurs, zones de livraison et colis (CRUD complet).
- **Cycle de vie des colis** : `cree` → `collecte` → `en_stock` → `en_transit` → `livre`, avec transitions contrôlées.
- **Historique automatique** : chaque création et chaque changement de statut génèrent une entrée.
- **Affectation par zone** : un colis ne peut être confié qu'à un livreur de sa zone.
- **Preuve de livraison** obligatoire pour passer à `livre`.
- **Recherche, filtres, tri et pagination** sur les listes principales.
- **Authentification JWT** et **contrôle d'accès par rôle** (RBAC), avec isolation des données.
- **Suivi public** sans compte, par numéro de suivi, sans aucune donnée personnelle.
- **Chatbot de support client** branché sur un LLM via API REST.
- **Documentation OpenAPI/Swagger** automatique sur `/docs`.
- **Dockerisation** complète (API + PostgreSQL + migrations).

---

## 2. Technologies

| Domaine | Outil |
|---|---|
| API | FastAPI |
| Validation | Pydantic 2 |
| ORM | SQLAlchemy 2 |
| Base de données | PostgreSQL 16 |
| Migrations | Alembic |
| Authentification | PyJWT (tokens) et bcrypt (mots de passe) |
| Client HTTP (chatbot) | httpx |
| Configuration | pydantic-settings (`.env`) |
| Tests | pytest, pytest-cov, TestClient |
| Conteneurs | Docker et Docker Compose |
| Versioning et suivi | Git/GitHub, Jira |

---

## 3. Architecture

**Monolithe modulaire par fonctionnalité** (*feature-based*), avec une approche légère de la Clean Architecture.

```
Requête HTTP
    │
    ▼
Router      → reçoit la requête, valide (Pydantic), contrôle le RÔLE  (401 / 403)
    │
    ▼
Service     → logique métier, contrôle de la PROPRIÉTÉ des ressources (404), exceptions
    │
    ▼
Repository  → accès aux données uniquement (requêtes SQLAlchemy)
    │
    ▼
PostgreSQL
```

Chaque couche ne parle qu'à celle du dessous. **Aucune logique métier** n'est présente dans les routers ni dans les repositories. Un service peut utiliser les repositories d'autres modules, jamais leurs services ni leurs routers.

### Structure du projet

```
.
├── app/
│   ├── main.py                    # point d'entrée FastAPI
│   ├── common/
│   │   ├── pagination.py          # pagination réutilisable (Page, PaginationParams)
│   │   └── schemas.py             # schéma d'erreur (ErrorResponse)
│   ├── core/
│   │   ├── config.py              # configuration (pydantic-settings)
│   │   ├── database.py            # engine, session, Base, get_db
│   │   ├── security.py            # hashage bcrypt et JWT
│   │   ├── exceptions.py          # exceptions personnalisées
│   │   ├── handlers.py            # handlers globaux d'exceptions
│   │   ├── logging_config.py      # configuration du logging
│   │   └── all_models.py          # importe tous les modèles (Alembic, tests)
│   └── modules/
│       ├── auth/                  # inscription, connexion, RBAC
│       ├── zones/
│       ├── livreurs/
│       ├── clients/               # clients expéditeurs
│       ├── destinataires/
│       ├── colis/                 # cœur métier, suivi public
│       ├── historique/
│       └── chatbot/               # client LLM + service
│           └── (chaque module) router.py, schemas.py, models.py,
│                               repository.py, service.py, mapper.py
├── alembic/                       # migrations
├── scripts/
│   └── create_gestionnaire.py     # création du premier compte gestionnaire
├── tools/
│   └── fake_llm.py                # faux LLM pour les essais locaux
├── tests/
│   ├── unit/                      # repositories simulés, sans base de données
│   └── integration/               # PostgreSQL de test et vrais tokens
├── Dockerfile
├── docker-compose.yml
├── alembic.ini
├── pytest.ini
├── .coveragerc
├── requirements.txt
├── .env.example
└── README.md
```

### Rôle des fichiers d'un module

| Fichier | Rôle |
|---|---|
| `models.py` | Tables SQL (SQLAlchemy) |
| `schemas.py` | Validation des entrées et sorties (Pydantic) |
| `mapper.py` | Conversion explicite modèle ↔ schéma |
| `repository.py` | Requêtes à la base de données |
| `service.py` | Règles métier et exceptions |
| `router.py` | Endpoints HTTP et dépendances (`Depends`) |

### Modèle de données

```
Zone (1) ────────< (N) Livreur
Zone (1) ────────< (N) Colis
Livreur (1) ─────< (N) Colis
ClientExpediteur (1) ─< (N) Colis
Destinataire (1) ─────< (N) Colis
Colis (1) ────────< (N) HistoriqueLivraison
Utilisateur (0..1) ── (1) Livreur  ou  ClientExpediteur
```

| Table | Champs principaux |
|---|---|
| `zones` | id, nom (unique), code_postal |
| `livreurs` | id, nom, prenom, telephone, vehicule, zone_id |
| `clients_expediteurs` | id, nom, prenom, email (unique), telephone, adresse |
| `destinataires` | id, nom, prenom, email, telephone, adresse |
| `colis` | id, numero_suivi (unique), description, poids, statut, priorite, ville_destination, preuve_livraison, date_creation, livreur_id, client_expediteur_id, destinataire_id, zone_id |
| `historique_livraisons` | id, colis_id, statut, date_changement, commentaire |
| `utilisateurs` | id, email (unique), mot_de_passe_hash, role, actif, date_creation, livreur_id, client_expediteur_id |

Deux champs ont été ajoutés au cahier des charges : `colis.numero_suivi` (suivi par le destinataire) et `colis.preuve_livraison` (règle de la preuve de livraison). Une contrainte `CHECK` sur `utilisateurs` garantit la cohérence entre le rôle et le profil rattaché (un livreur a un `livreur_id`, un client a un `client_expediteur_id`, un gestionnaire n'a ni l'un ni l'autre).

---

## 4. Démarrage rapide avec Docker

### Prérequis

- Docker et Docker Compose (plugin `docker compose`)

Installation sur **Fedora** :

```bash
sudo dnf -y install dnf-plugins-core
sudo dnf config-manager addrepo --from-repofile=https://download.docker.com/linux/fedora/docker-ce.repo
sudo dnf install docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker $USER      # puis fermer et rouvrir la session
```

Fedora fournit **Podman** par défaut. Les commandes Docker de ce document sont données pour Docker.

### Lancement

```bash
git clone <URL_DU_DEPOT>
cd <NOM_DU_DOSSIER>

cp .env.example .env
```

Éditer `.env` et renseigner au minimum :

```bash
POSTGRES_PASSWORD=<un mot de passe solide>
JWT_SECRET_KEY=<généré avec : openssl rand -hex 32>
```

Puis :

```bash
docker compose up --build
```

Trois services démarrent dans l'ordre :

| Service | Rôle |
|---|---|
| `db` | PostgreSQL 16 avec volume persistant et healthcheck |
| `migrate` | exécute `alembic upgrade head`, puis s'arrête |
| `api` | FastAPI, démarre seulement si la base est prête **et** les migrations réussies |

### Vérifier

```bash
docker compose ps -a                       # db et api "healthy", migrate "Exited (0)"
curl http://127.0.0.1:8000/health          # {"status":"ok","database":"connected"}
```

La documentation interactive est sur **http://127.0.0.1:8000/docs**.

### Créer le premier gestionnaire

L'inscription publique ne crée que des clients. Le premier compte gestionnaire se crée en ligne de commande :

```bash
docker compose exec api python -m scripts.create_gestionnaire
```

### Arrêt et données

```bash
docker compose down        # supprime les conteneurs, CONSERVE les données
docker compose down -v     # supprime aussi le volume : toutes les données sont perdues
```

---

## 5. Installation pour le développement

### Prérequis

- Python **3.13 ou 3.14** (en cas d'échec d'installation d'un paquet avec 3.14, utiliser 3.13 : `sudo dnf install python3.13`)
- Docker (pour PostgreSQL)

### Étapes

```bash
# 1. Environnement virtuel
python3 -m venv .venv
source .venv/bin/activate

# 2. Dépendances
pip install --upgrade pip
pip install -r requirements.txt

# 3. Configuration
cp .env.example .env
# Éditer .env : POSTGRES_PASSWORD, JWT_SECRET_KEY (openssl rand -hex 32)

# 4. Base de données seule (sans l'API en conteneur)
docker compose up -d db

# 5. Migrations
alembic upgrade head

# 6. Premier gestionnaire
python -m scripts.create_gestionnaire

# 7. Lancer l'API avec rechargement automatique
uvicorn app.main:app --reload
```

L'API est disponible sur http://127.0.0.1:8000. Dans ce mode, `POSTGRES_HOST` vaut `localhost` dans le `.env`. Dans Docker, Compose le remplace automatiquement par `db`.

> Le fichier `.env` n'est lu **qu'au démarrage**. Après toute modification, redémarrer l'API (`--reload` ne surveille que les fichiers `.py`).

### Migrations Alembic

```bash
alembic revision --autogenerate -m "description du changement"   # générer
alembic upgrade head                                              # appliquer
alembic downgrade -1                                              # annuler la dernière
alembic current                                                   # version actuelle
alembic history                                                   # liste des migrations
```

Toujours relire le fichier généré dans `alembic/versions/` avant de l'appliquer. Un nouveau modèle doit être importé dans `app/core/all_models.py`, sinon Alembic ne le voit pas.

---

## 6. Configuration (`.env`)

Toute la configuration passe par des variables d'environnement, lues avec `pydantic-settings`. Le fichier `.env.example` sert de modèle (il est versionné) ; le vrai `.env` ne l'est **jamais**.

| Variable | Obligatoire | Défaut | Description |
|---|---|---|---|
| `POSTGRES_USER` | oui | | Utilisateur PostgreSQL |
| `POSTGRES_PASSWORD` | oui | | Mot de passe PostgreSQL |
| `POSTGRES_DB` | oui | | Nom de la base |
| `POSTGRES_HOST` | non | `localhost` | Hôte (`db` dans Docker, géré par Compose) |
| `POSTGRES_PORT` | non | `5432` | Port exposé sur la machine |
| `APP_NAME` | non | `Smart Delivery Management System` | Nom affiché dans Swagger |
| `DEBUG` | non | `false` | Active les logs SQL détaillés |
| `JWT_SECRET_KEY` | **oui** | | Clé de signature, **32 caractères minimum** (pas de valeur par défaut) |
| `JWT_ALGORITHM` | non | `HS256` | Algorithme de signature |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | non | `30` | Durée de validité du token |
| `LLM_API_URL` | non | vide | URL complète du endpoint de chat du LLM |
| `LLM_API_KEY` | non | vide | Clé API du LLM (jamais loggée ni affichée) |
| `LLM_MODEL` | non | vide | Identifiant du modèle (obligatoire pour la plupart des fournisseurs) |
| `LLM_TIMEOUT_SECONDS` | non | `30` | Délai maximal d'un appel au LLM |
| `API_PORT` | non | `8000` | Port de l'API exposé par Docker |

Sans `JWT_SECRET_KEY`, l'application **refuse de démarrer** : c'est voulu, une clé par défaut finirait un jour en production.

---

## 7. Authentification et rôles

### Fonctionnement

1. `POST /auth/login` (formulaire OAuth2, champ `username` = email) renvoie un **access token JWT**.
2. Chaque requête protégée envoie `Authorization: Bearer <token>`.
3. `get_current_user` décode le token, **recharge l'utilisateur en base** et utilise son rôle **actuel**.

Le token contient `sub` (id utilisateur), `role` et `exp` (expiration). Il est **signé mais pas chiffré** : on n'y met aucune donnée sensible. Comme le rôle et l'état du compte sont relus en base, **un compte désactivé est refusé immédiatement**, même avec un token encore valide.

Les mots de passe sont hashés avec **bcrypt** (8 à 72 octets). L'email est normalisé en minuscules, et le login renvoie le même message d'erreur pour un email inconnu et un mauvais mot de passe.

Dans Swagger (`/docs`), le bouton **Authorize** permet de se connecter avec email et mot de passe.

### Rôles

| Rôle | Description | Comment l'obtenir |
|---|---|---|
| `GESTIONNAIRE` | Accès complet | Script `create_gestionnaire`, ou `POST /auth/users` par un gestionnaire |
| `LIVREUR` | Ses colis assignés et leurs statuts | `POST /auth/users` par un gestionnaire, rattaché à un profil livreur existant |
| `CLIENT_EXPEDITEUR` | Création et consultation de **ses** colis | `POST /auth/register` (inscription libre) |
| Destinataire | Suivi public, sans compte | Aucun compte |

### Codes d'erreur d'accès

| Code | Signification |
|---|---|
| **401** | Non authentifié : token absent, invalide ou expiré, compte introuvable ou désactivé |
| **403** | Authentifié, mais le **rôle** ne permet pas l'opération |
| **404** | Ressource inexistante **ou appartenant à un autre utilisateur** |

Pour la propriété, le choix est un **404** (et non un 403) : répondre 403 confirmerait l'existence d'un colis d'autrui, et avec des identifiants séquentiels, cela permettrait d'énumérer les colis de la société.

### Isolation des données

- Un **client** ne voit que les colis dont il est l'expéditeur.
- Un **livreur** ne voit et ne modifie que les colis qui lui sont assignés.
- Pour les listes, le filtre est **imposé côté serveur** : changer `?livreur_id=` n'ouvre aucun accès supplémentaire.
- Un client ne choisit jamais l'expéditeur : il vient de son compte. Il ne peut pas référencer un destinataire existant (il fournit les coordonnées du destinataire dans la requête).

---

## 8. Règles métier

1. **Historique automatique** : chaque création de colis, chaque affectation et chaque changement de statut génèrent une ligne dans `historique_livraisons`, enregistrée **dans la même transaction** que le changement.
2. **Preuve de livraison** : passer à `livre` exige `preuve_livraison`. Sans elle, le statut ne change pas.
3. **Affectation par zone** : le livreur affecté doit appartenir à la zone du colis.
4. **Machine à états** : un colis suit un chemin à sens unique.

   ```
   cree  →  collecte  →  en_stock  →  en_transit  →  livre
   ```

   Tout saut ou retour en arrière est refusé (400) avec la liste des statuts autorisés.
5. **Livreur requis** : un colis doit être affecté à un livreur avant tout changement de statut.
6. **Colis livré figé** : il ne peut plus être modifié, réaffecté ni supprimé.
7. **Suppression d'un colis** : possible uniquement au statut `cree` (les autres doivent rester tracés). Son historique est supprimé avec lui.
8. **Suppressions protégées (409)** : une zone, un livreur, un client ou un destinataire ne peut pas être supprimé s'il est lié à des colis (ou, pour une zone, à des livreurs ; pour un livreur ou un client, à un compte utilisateur : désactiver le compte à la place).
9. **Email unique** pour les clients et les comptes utilisateurs, insensible à la casse.
10. **Inscription** : `POST /auth/register` crée le profil client et le compte en une seule transaction. Si l'email correspond à un client déjà créé par un gestionnaire, l'inscription est refusée (409) pour qu'on ne puisse pas s'approprier les colis d'un autre.

---

## 9. Référence de l'API

La référence interactive et à jour est sur **`/docs`** (Swagger) et **`/redoc`**. Le schéma brut est sur `/openapi.json`.

### Général et authentification

| Méthode | Endpoint | Accès | Description |
|---|---|---|---|
| GET | `/` | public | Message de bienvenue |
| GET | `/health` | public | État de l'API et de la base |
| POST | `/auth/register` | public | Inscription d'un client expéditeur |
| POST | `/auth/login` | public | Connexion, renvoie le token |
| GET | `/auth/me` | connecté | Profil de l'utilisateur connecté |
| POST | `/auth/users` | gestionnaire | Créer un compte livreur ou gestionnaire |
| PATCH | `/auth/users/{id}/actif` | gestionnaire | Activer ou désactiver un compte |

### Zones, livreurs, clients, destinataires

| Méthode | Endpoint | Accès |
|---|---|---|
| GET | `/zones`, `/zones/{id}` | tout utilisateur connecté |
| POST, PUT, DELETE | `/zones`, `/zones/{id}` | gestionnaire |
| GET, POST, PUT, DELETE | `/livreurs`, `/livreurs/{id}` | gestionnaire |
| GET, POST, PUT, DELETE | `/clients`, `/clients/{id}` | gestionnaire |
| GET, POST, PUT, DELETE | `/destinataires`, `/destinataires/{id}` | gestionnaire |

### Colis et historique

| Méthode | Endpoint | Accès | Description |
|---|---|---|---|
| POST | `/colis` | gestionnaire, client | Créer un colis |
| GET | `/colis` | connecté | Lister (limité au périmètre de l'utilisateur) |
| GET | `/colis/{id}` | connecté | Détail (404 si le colis n'est pas à lui) |
| PUT | `/colis/{id}` | gestionnaire | Modifier description, poids, priorité, ville |
| DELETE | `/colis/{id}` | gestionnaire | Supprimer (statut `cree` uniquement) |
| PATCH | `/colis/{id}/affectation` | gestionnaire | Affecter à un livreur de la même zone |
| PATCH | `/colis/{id}/statut` | gestionnaire, livreur | Changer le statut (livreur : ses colis seulement) |
| GET | `/colis/{id}/historique` | connecté | Historique du colis (même règle de propriété) |
| GET | `/historique` | gestionnaire | Historique de toutes les livraisons |

### Accès public (sans authentification)

| Méthode | Endpoint | Description |
|---|---|---|
| GET | `/suivi/{numero_suivi}` | Statut, ville, date de création et historique. **Aucune donnée personnelle** |
| GET | `/public/colis/{id}/statut` | **Uniquement** : statut, dernière mise à jour, ville de destination |
| POST | `/chatbot/messages` | Assistant de support client |

### Chatbot et pagination

Les listes principales renvoient une **page** :

```json
{ "items": [ ... ], "total": 25, "page": 1, "size": 10, "pages": 3 }
```

| Paramètre | Valeurs |
|---|---|
| `page` | entier ≥ 1 (défaut 1) |
| `size` | 1 à 100 (défaut 10) |
| `sort_by`, `order` | colonne autorisée (liste blanche) et `asc` ou `desc` |
| `q` | recherche par mot-clé (2 à 50 caractères) |

Paramètres par liste :

| Liste | Filtres et recherche | Tris autorisés |
|---|---|---|
| `GET /colis` | `statut`, `priorite`, `zone_id`, `livreur_id`, `ville`, `q` (numéro de suivi, description, ville) | `id`, `date_creation`, `poids`, `ville_destination` |
| `GET /livreurs` | `zone_id`, `q` (nom, prénom, téléphone, véhicule) | `id`, `nom`, `prenom` |
| `GET /clients` | `q` (nom, prénom, email, téléphone) | `id`, `nom`, `prenom` |

Le tri est toujours stable (l'`id` sert de second critère). Un tri demandé sur une colonne non autorisée renvoie **422**.

### Exemple de parcours complet

```bash
# 1. Un client s'inscrit
curl -X POST http://127.0.0.1:8000/auth/register -H "Content-Type: application/json" -d '{
  "email": "sara.benani@example.com", "password": "MotDePasse123",
  "nom": "Benani", "prenom": "Sara", "telephone": "0661234567",
  "adresse": "12 rue Mohammed V, Marrakech"}'

# 2. Il se connecte (le champ "username" contient l'email)
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/auth/login \
  --data-urlencode "username=sara.benani@example.com" \
  --data-urlencode "password=MotDePasse123" \
  | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 3. Il crée un colis (le destinataire est créé avec le colis)
curl -X POST http://127.0.0.1:8000/colis \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{
  "description": "Téléphone portable", "poids": 1.5, "priorite": "haute",
  "ville_destination": "Casablanca", "zone_id": 1,
  "destinataire": {"nom": "Tazi", "prenom": "Omar", "email": "omar.tazi@example.com",
                   "telephone": "0678901234", "adresse": "5 avenue Hassan II, Casablanca"}}'

# 4. Le destinataire suit le colis, sans compte (numéro reçu à l'étape 3)
curl http://127.0.0.1:8000/suivi/SDMS-20260101-A3F9C2
```

Ensuite, un gestionnaire affecte le colis (`PATCH /colis/{id}/affectation`), puis le livreur le fait avancer (`PATCH /colis/{id}/statut`) jusqu'à `livre`, avec une `preuve_livraison`.

---

## 10. Chatbot

`POST /chatbot/messages` (public) répond aux questions sur les services, le suivi et les démarches de livraison.

```json
{ "message": "Où en est mon colis ?", "numero_suivi": "SDMS-20260101-A3F9C2" }
```

- Avec `numero_suivi`, le LLM reçoit **le statut, la ville et l'historique** du colis (données publiques uniquement : ni nom, ni email, ni téléphone, ni description, ni livreur).
- Sans numéro, le chatbot répond de façon générale.
- Un numéro inconnu renvoie **404** sans appeler le LLM.
- Le message de l'utilisateur est envoyé dans un message de rôle `user`, **séparé du prompt système** (première défense contre l'injection de prompt).

### Architecture

```
router → service → LLMClient (httpx) → API REST du LLM
              └──→ repositories (lecture du colis pour le contexte)
```

`client.py` ne fait que l'appel HTTP et la gestion de ses erreurs. Si le LLM change de format, seul ce fichier est modifié. Le client suppose un format **compatible OpenAI** (`choices[0].message.content`).

### Configuration

Exemple avec [Groq](https://console.groq.com) (palier gratuit, API compatible OpenAI) :

```bash
LLM_API_URL=https://api.groq.com/openai/v1/chat/completions
LLM_API_KEY=<votre clé>
LLM_MODEL=openai/gpt-oss-20b
LLM_TIMEOUT_SECONDS=30
```

Les modèles disponibles dépendent du compte : les lister avec `GET https://api.groq.com/openai/v1/models`. Tout serveur compatible OpenAI convient, par exemple un modèle servi par vLLM (`http://<hôte>:<port>/v1/chat/completions`, avec `LLM_MODEL` égal au nom servi).

### Erreurs du chatbot

| Code | Cause |
|---|---|
| 502 | LLM injoignable, réponse invalide ou vide, ou erreur HTTP du LLM |
| 503 | Chatbot non configuré (`LLM_API_URL` vide) |
| 504 | Délai dépassé (`LLM_TIMEOUT_SECONDS`) |

### Données envoyées à un tiers

Le message de l'utilisateur et le contexte du colis sont envoyés au fournisseur du LLM. Le contexte ne contient que des données publiques. Les logs ne contiennent ni la clé, ni le contenu des messages (seulement leur longueur).

### Faux LLM local

```bash
uvicorn tools.fake_llm:app --port 9000
# puis dans .env : LLM_API_URL=http://127.0.0.1:9000/v1/chat/completions
```

Les messages contenant `TEST_ERREUR` ou `TEST_LENT` simulent une panne ou une lenteur. Les tests automatiques n'appellent jamais le vrai LLM.

---

## 11. Tests

### Préparation (une seule fois)

Les tests d'intégration utilisent une **base dédiée** `sdms_test`, jamais la base de développement (un garde-fou l'interdit) :

```bash
docker compose up -d db
docker exec sdms_postgres createdb -U sdms_user sdms_test
```

Si le volume de données est supprimé (`down -v`), recréer cette base.

### Lancer les tests

```bash
pytest                          # tout, avec rapport de couverture
pytest tests/unit --no-cov      # unitaires seuls (sans PostgreSQL)
pytest tests/integration --no-cov
pytest -k "statut" -v           # filtrer par nom
pytest -x                       # arrêt au premier échec
```

### Unitaires et intégration

| | Unitaires (`tests/unit/`) | Intégration (`tests/integration/`) |
|---|---|---|
| Dépendances | repositories **simulés** (`create_autospec`) | **PostgreSQL de test** réel |
| Authentification | utilisateurs construits à la main | vrais JWT et vraies dépendances FastAPI |
| Vérifient | la logique des services | la chaîne HTTP → router → service → SQL |
| Contenu | création et historique, 25 transitions de statut, affectation par zone, isolation, hashage, JWT (valide, expiré, falsifié, `alg: none`), mappers, handlers d'erreurs | register et login, 401/403/404, isolation entre clients et livreurs, cycle de vie complet, pagination, filtres, tri, recherche, accès public, chatbot (faux LLM) |

Les deux sont complémentaires : un test unitaire ne détecte pas une requête SQL fausse (le repository est simulé), tandis qu'un test d'intégration est trop lent pour vérifier chaque transition interdite.

### Couverture

`pytest-cov` mesure les **services** (`app/modules/*/service.py`), avec un seuil de **80 %** : `pytest` échoue en dessous. État actuel : **307 tests**, environ **99 %** de couverture sur les services.

```bash
pytest                          # rapport dans le terminal (lignes manquantes comprises)
xdg-open htmlcov/index.html     # rapport HTML (lignes vertes : testées, rouges : non testées)
```

---

## 12. Sécurité

- **Mots de passe** : hashés avec bcrypt (sel aléatoire), jamais stockés ni loggés.
- **JWT** : signé avec une clé de 32 caractères minimum, algorithme imposé à la vérification (le token ne choisit pas), `exp` et `sub` obligatoires.
- **Rôle relu en base** : un compte désactivé ou un rôle modifié prend effet immédiatement.
- **Anti-énumération** : même message de login pour un email inconnu et un mauvais mot de passe (avec un temps de calcul équivalent) ; 404 identique pour un colis inexistant et un colis d'autrui.
- **Isolation des données** appliquée dans les services et dans les requêtes, pas seulement dans les routers.
- **Tri** limité à une liste blanche de colonnes, requêtes SQL paramétrées (pas d'injection SQL).
- **Erreurs** : les détails internes (SQL, traces) vont dans les logs, jamais dans les réponses ; l'erreur 500 renvoie un message générique.
- **Secrets** : tous dans `.env` (ignoré par Git et par Docker). `LLM_API_KEY` et `JWT_SECRET_KEY` sont des `SecretStr` (jamais affichés par accident).
- **Docker** : l'application tourne avec un utilisateur sans privilèges (uid 10001), l'image ne contient pas le `.env`, et PostgreSQL n'est exposé que sur `127.0.0.1`.
- **Prompt du chatbot** : message utilisateur séparé du prompt système, contexte limité aux données publiques.

Si une clé (Groq, JWT) a pu être exposée, la **révoquer immédiatement** et en générer une nouvelle.

---

## 13. Gestion des erreurs

Toutes les erreurs ont le même format :

```json
{ "detail": "Zone 5 introuvable" }
```

(Les erreurs de validation **422** gardent le format FastAPI : `detail` est une liste d'erreurs champ par champ.)

| Code | Quand |
|---|---|
| 200, 201, 204 | Succès, création, suppression |
| 400 | Règle métier non respectée (transition interdite, preuve manquante, zone différente...) |
| 401 | Non authentifié |
| 403 | Droits insuffisants |
| 404 | Ressource introuvable ou non accessible |
| 409 | Conflit (doublon, suppression d'un élément encore utilisé, contrainte d'intégrité) |
| 422 | Données invalides |
| 500 | Erreur interne (message générique) |
| 502, 504 | Service de chatbot en erreur ou trop lent |
| 503 | Base de données indisponible, ou chatbot non configuré |

Les exceptions personnalisées (`NotFoundException`, `ConflictException`, `BusinessRuleException`, `UnauthorizedException`, `ForbiddenException`...) sont levées dans les services et converties en réponses HTTP par des **handlers globaux** (`app/core/handlers.py`). Les opérations importantes sont journalisées avec le module `logging`.

---

## 14. Limites connues et améliorations

- **Pas de limitation de débit** (*rate limiting*) sur `/auth/login`, `/auth/register` et `/chatbot/messages`. Le chatbot est public et chaque appel consomme le LLM.
- **Pas de HTTPS** : en production, placer l'API derrière un reverse proxy (Nginx, Caddy, Traefik) qui gère TLS.
- **`/docs` est public** : pratique pour la démonstration, à restreindre en production.
- **Identifiants séquentiels** : `/public/colis/{id}/statut` permet de parcourir les colis un par un (seuls statut, ville et date sont exposés). `/suivi/{numero}` est plus sûr, car le numéro est difficile à deviner.
- **Un seul token d'accès** : pas de refresh token ni de révocation avant expiration (la désactivation du compte compense en partie).
- **Doublons de destinataires** : chaque colis créé par un client crée un nouveau destinataire.
- **Le livreur ne voit que la ville** de destination, pas l'adresse complète.
- **Chatbot** : le modèle ne connaît pas les tarifs ni les délais de SmartLogi. Le prompt lui interdit de les inventer, mais un modèle peut se tromper. Ajouter une FAQ ou des informations réelles au prompt système améliorerait les réponses.
- **Session de base ouverte pendant l'appel au LLM** (jusqu'à `LLM_TIMEOUT_SECONDS`) : à surveiller en cas de très forte charge.
- **Un seul processus uvicorn** dans l'image, et `requirements.txt` unique (les outils de test sont dans l'image).
- Pistes : refresh tokens, notifications (email ou SMS), géolocalisation des livreurs, rôle destinataire avec compte, export des données, tableau de bord.

---

## 15. Commandes utiles

```bash
# Docker
docker compose up --build -d      # démarrer (reconstruit l'image)
docker compose ps -a              # état des services
docker compose logs -f api        # suivre les logs de l'API
docker compose restart api        # redémarrer l'API (relit le .env)
docker compose exec api sh        # terminal dans le conteneur
docker compose down               # arrêter, données conservées
docker compose down -v            # arrêter ET supprimer les données

# Base de données
docker exec -it sdms_postgres psql -U sdms_user -d sdms_db

# Développement
uvicorn app.main:app --reload
alembic upgrade head
pytest
```

---

## 16. Équipe et suivi du projet

- **Auteur(s)** : Lakhouil Maryem
- **Dépôt GitHub** : https://github.com/maryemlakhouil/MarocDelivery
- **Tableau Jira** : https://maryem-lakhouil.atlassian.net/jira/software/projects/MAR/boards/137?filter=&groupBy=none&sprint=
- **Version** : 1.0.0

Projet réalisé dans un cadre de formation : architecture modulaire, bonnes pratiques backend, sécurité, tests automatisés et conteneurisation.
