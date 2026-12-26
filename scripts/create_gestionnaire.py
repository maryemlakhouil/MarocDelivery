import getpass
import sys

from pydantic import EmailStr, TypeAdapter, ValidationError

import app.core.all_models 
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.modules.auth.models import Role, Utilisateur
from app.modules.auth.repository import UtilisateurRepository


def main() -> None:
    saisie = input("Email du gestionnaire : ").strip().lower()
    try:
        email = TypeAdapter(EmailStr).validate_python(saisie)
    except ValidationError:
        sys.exit("Email invalide.")

    mot_de_passe = getpass.getpass("Mot de passe (8 à 72 caractères) : ")
    if getpass.getpass("Confirmer le mot de passe : ") != mot_de_passe:
        sys.exit("Les mots de passe ne correspondent pas.")
    if len(mot_de_passe) < 8 or len(mot_de_passe.encode("utf-8")) > 72:
        sys.exit("Le mot de passe doit faire 8 caractères minimum et 72 octets maximum.")

    with SessionLocal() as db:
        repository = UtilisateurRepository(db)
        if repository.get_by_email(email):
            sys.exit("Un compte avec cet email existe déjà.")
        user = repository.add(
            Utilisateur(
                email=email,
                mot_de_passe_hash=hash_password(mot_de_passe),
                role=Role.GESTIONNAIRE,
            )
        )
        repository.save(user)

    print(f"Gestionnaire créé (id={user.id}).")


if __name__ == "__main__":
    main()