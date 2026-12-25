import base64
import json
import time
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import settings
from app.core.exceptions import UnauthorizedException
from app.core.security import (create_access_token,decode_access_token,hash_password,verify_password,)

CLE = settings.JWT_SECRET_KEY.get_secret_value()
ALGO = settings.JWT_ALGORITHM


def _signer(payload: dict, cle: str = CLE) -> str:
    return jwt.encode(payload, cle, algorithm=ALGO)


def _dans_le_futur() -> datetime:
    return datetime.now(timezone.utc) + timedelta(minutes=5)


# ---------- Mots de passe ----------

def test_le_hash_n_est_pas_le_mot_de_passe():
    hashe = hash_password("MotDePasse123")
    assert hashe != "MotDePasse123"
    assert hashe.startswith("$2b$")


def test_deux_hash_du_meme_mot_de_passe_different():
    assert hash_password("MotDePasse123") != hash_password("MotDePasse123")


def test_verification_du_bon_mot_de_passe():
    assert verify_password("MotDePasse123", hash_password("MotDePasse123")) is True


def test_verification_du_mauvais_mot_de_passe():
    assert verify_password("autre-chose", hash_password("MotDePasse123")) is False


def test_hash_illisible_renvoie_false_sans_planter():
    assert verify_password("MotDePasse123", "ceci-n-est-pas-un-hash") is False


# ---------- JWT ----------

def test_token_valide_contient_sub_role_exp():
    payload = decode_access_token(create_access_token(42, "LIVREUR"))
    assert payload["sub"] == "42"  # texte, comme l'exige le standard JWT
    assert payload["role"] == "LIVREUR"
    attendu = time.time() + settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    assert abs(payload["exp"] - attendu) < 5


def test_token_expire_est_refuse():
    token = _signer({"sub": "1", "role": "LIVREUR", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)})
    with pytest.raises(UnauthorizedException, match="expiré"):
        decode_access_token(token)


def test_token_signe_avec_une_autre_cle_est_refuse():
    token = _signer({"sub": "1", "exp": _dans_le_futur()}, cle="une-autre-cle-secrete-de-quarante-caracteres")
    with pytest.raises(UnauthorizedException, match="invalide"):
        decode_access_token(token)


def test_token_dont_le_role_a_ete_modifie_est_refuse():
    entete, payload, signature = create_access_token(2, "CLIENT_EXPEDITEUR").split(".")
    donnees = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    donnees["role"] = "GESTIONNAIRE"
    faux_payload = base64.urlsafe_b64encode(json.dumps(donnees).encode()).rstrip(b"=").decode()

    with pytest.raises(UnauthorizedException, match="invalide"):
        decode_access_token(f"{entete}.{faux_payload}.{signature}")


def test_token_sans_signature_alg_none_est_refuse():
    token = jwt.encode({"sub": "1", "exp": _dans_le_futur()}, "", algorithm="none")
    with pytest.raises(UnauthorizedException, match="invalide"):
        decode_access_token(token)


@pytest.mark.parametrize("manquant", ["exp", "sub"])
def test_token_sans_claim_obligatoire_est_refuse(manquant):
    payload = {"sub": "1", "exp": _dans_le_futur()}
    del payload[manquant]
    with pytest.raises(UnauthorizedException, match="invalide"):
        decode_access_token(_signer(payload))


def test_chaine_quelconque_n_est_pas_un_token():
    with pytest.raises(UnauthorizedException):
        decode_access_token("n-importe-quoi")