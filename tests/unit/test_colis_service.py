import re
from datetime import timedelta
from types import SimpleNamespace

import pytest

from app.common.pagination import PaginationParams
from app.core.exceptions import BusinessRuleException, ForbiddenException, NotFoundException
from app.modules.colis.models import PrioriteColis, StatutColis
from app.modules.colis.schemas import (ColisCreate,ColisFilters,ColisUpdate,StatutPublicResponse,StatutRequest,)
from app.modules.colis.service import TRANSITIONS
from app.modules.destinataires.schemas import DestinataireCreate
from app.modules.historique.models import HistoriqueLivraison
from tests.unit.builders import MAINTENANT, faire_colis, un_client, un_gestionnaire, un_livreur


def _destinataire() -> DestinataireCreate:
    return DestinataireCreate(
        nom="Tazi", prenom="Omar", email="omar.tazi@example.com",
        telephone="0678901234", adresse="5 avenue Hassan II, Casablanca",
    )


def _colis_create(**champs) -> ColisCreate:
    valeurs = dict(description="Téléphone portable", poids=1.5, ville_destination="Rabat", zone_id=1)
    valeurs.update(champs)
    return ColisCreate(**valeurs)


def _filtres(**champs) -> ColisFilters:
    # ColisFilters a des valeurs par défaut de type Query() : on passe tout explicitement
    valeurs = dict(statut=None, priorite=None, zone_id=None, livreur_id=None, ville=None, q=None)
    valeurs.update(champs)
    return ColisFilters(**valeurs)


def _page() -> PaginationParams:
    return PaginationParams(page=1, size=10)


def _derniere_ligne_historique(service) -> HistoriqueLivraison:
    return service.historique_repository.add.call_args.args[0]


# =================== CRÉATION + HISTORIQUE ===================

def test_creation_par_un_client_genere_historique_et_numero_de_suivi(colis_service):
    colis_service.destinataire_repository.get_by_email.return_value = None
    colis_service.destinataire_repository.add.return_value = SimpleNamespace(id=7)
    reponse = colis_service.create_colis(_colis_create(destinataire=_destinataire()), un_client(10))

    assert reponse.statut == StatutColis.CREE
    assert reponse.client_expediteur_id == 10     
    assert reponse.destinataire_id == 7           
    assert re.fullmatch(r"SDMS-\d{8}-[0-9A-F]{6}", reponse.numero_suivi)

    # Règle métier : une ligne d'historique à la création
    colis_service.historique_repository.add.assert_called_once()
    ligne = _derniere_ligne_historique(colis_service)
    assert ligne.statut == StatutColis.CREE
    assert ligne.commentaire == "Colis créé"
    # Une seule transaction : un seul commit
    colis_service.repository.save.assert_called_once()


def test_un_client_ne_peut_pas_choisir_l_expediteur_ni_un_destinataire_existant(colis_service):
    data = _colis_create(client_expediteur_id=99, destinataire_id=3)
    with pytest.raises(ForbiddenException):
        colis_service.create_colis(data, un_client(10))
    colis_service.repository.add.assert_not_called()
    colis_service.destinataire_repository.add.assert_not_called()


def test_creation_avec_zone_inexistante(colis_service):
    colis_service.zone_repository.get_by_id.return_value = None
    with pytest.raises(NotFoundException, match="Zone"):
        colis_service.create_colis(_colis_create(destinataire=_destinataire()), un_client(10))
    colis_service.repository.add.assert_not_called()


def test_gestionnaire_cree_un_colis_pour_un_client_existant(colis_service):
    data = _colis_create(client_expediteur_id=10, destinataire_id=3)
    reponse = colis_service.create_colis(data, un_gestionnaire())
    assert (reponse.client_expediteur_id, reponse.destinataire_id) == (10, 3)
    colis_service.destinataire_repository.add.assert_not_called()  # pas de nouveau destinataire


def test_gestionnaire_doit_preciser_le_client(colis_service):
    with pytest.raises(BusinessRuleException, match="client_expediteur_id"):
        colis_service.create_colis(_colis_create(destinataire=_destinataire()), un_gestionnaire())


def test_destinataire_inexistant_n_ecrit_rien(colis_service):
    """Toutes les vérifications passent AVANT la première écriture."""
    colis_service.destinataire_repository.get_by_id.return_value = None
    data = _colis_create(client_expediteur_id=10, destinataire_id=3)
    with pytest.raises(NotFoundException, match="Destinataire"):
        colis_service.create_colis(data, un_gestionnaire())
    colis_service.repository.add.assert_not_called()
    colis_service.historique_repository.add.assert_not_called()


# =================== TRANSITIONS DE STATUT ===================

TRANSITIONS_VALIDES = [(ancien, suivant) for ancien, suivants in TRANSITIONS.items() for suivant in suivants]
TRANSITIONS_INTERDITES = [
    (ancien, nouveau) for ancien in StatutColis for nouveau in StatutColis if nouveau not in TRANSITIONS[ancien]
]


def test_les_listes_de_transitions_sont_coherentes():
    assert len(TRANSITIONS_VALIDES) == 4
    assert len(TRANSITIONS_INTERDITES) == 21  # 25 combinaisons - 4 valides


@pytest.mark.parametrize(
    "ancien, nouveau",
    [(a, n) for a, n in TRANSITIONS_VALIDES if n != StatutColis.LIVRE],
    ids=lambda s: s.value,
)
def test_transition_valide_ajoute_une_ligne_d_historique(colis_service, ancien, nouveau):
    colis_service.repository.get_by_id.return_value = faire_colis(statut=ancien, livreur_id=5)

    reponse = colis_service.changer_statut(1, StatutRequest(statut=nouveau), un_gestionnaire())

    assert reponse.statut == nouveau
    assert _derniere_ligne_historique(colis_service).statut == nouveau


@pytest.mark.parametrize("ancien, nouveau", TRANSITIONS_INTERDITES, ids=lambda s: s.value)
def test_transition_interdite(colis_service, ancien, nouveau):
    colis_service.repository.get_by_id.return_value = faire_colis(statut=ancien, livreur_id=5)

    with pytest.raises(BusinessRuleException, match="Transition interdite"):
        colis_service.changer_statut(1, StatutRequest(statut=nouveau), un_gestionnaire())

    colis_service.historique_repository.add.assert_not_called()
    colis_service.repository.save.assert_not_called()


def test_statut_refuse_si_aucun_livreur_n_est_affecte(colis_service):
    colis_service.repository.get_by_id.return_value = faire_colis(statut=StatutColis.CREE, livreur_id=None)
    with pytest.raises(BusinessRuleException, match="affecté"):
        colis_service.changer_statut(1, StatutRequest(statut=StatutColis.COLLECTE), un_gestionnaire())


def test_livre_sans_preuve_est_refuse_et_ne_modifie_rien(colis_service):
    colis = faire_colis(statut=StatutColis.EN_TRANSIT, livreur_id=5)
    colis_service.repository.get_by_id.return_value = colis

    with pytest.raises(BusinessRuleException, match="preuve de livraison"):
        colis_service.changer_statut(1, StatutRequest(statut=StatutColis.LIVRE), un_gestionnaire())

    assert colis.statut == StatutColis.EN_TRANSIT
    assert colis.preuve_livraison is None
    colis_service.repository.save.assert_not_called()


def test_livre_avec_preuve(colis_service):
    colis = faire_colis(statut=StatutColis.EN_TRANSIT, livreur_id=5)
    colis_service.repository.get_by_id.return_value = colis
    data = StatutRequest(statut=StatutColis.LIVRE, preuve_livraison="Signature de M. Tazi")

    reponse = colis_service.changer_statut(1, data, un_livreur(5))

    assert reponse.statut == StatutColis.LIVRE
    assert reponse.preuve_livraison == "Signature de M. Tazi"


def test_commentaire_de_l_historique(colis_service):
    colis_service.repository.get_by_id.return_value = faire_colis(statut=StatutColis.CREE, livreur_id=5)
    colis_service.changer_statut(1, StatutRequest(statut=StatutColis.COLLECTE), un_gestionnaire())
    assert "cree -> collecte" in _derniere_ligne_historique(colis_service).commentaire

    colis_service.repository.get_by_id.return_value = faire_colis(statut=StatutColis.CREE, livreur_id=5)
    data = StatutRequest(statut=StatutColis.COLLECTE, commentaire="Récupéré chez l'expéditeur")
    colis_service.changer_statut(1, data, un_gestionnaire())
    assert _derniere_ligne_historique(colis_service).commentaire == "Récupéré chez l'expéditeur"


def test_un_livreur_ne_peut_changer_que_le_statut_de_ses_colis(colis_service):
    colis_service.repository.get_by_id.return_value = faire_colis(statut=StatutColis.CREE, livreur_id=9)
    with pytest.raises(NotFoundException):
        colis_service.changer_statut(1, StatutRequest(statut=StatutColis.COLLECTE), un_livreur(5))
    colis_service.repository.save.assert_not_called()


# =================== AFFECTATION ===================

def test_affectation_d_un_livreur_de_la_meme_zone(colis_service):
    colis_service.repository.get_by_id.return_value = faire_colis(zone_id=1)
    colis_service.livreur_repository.get_by_id.return_value = SimpleNamespace(id=5, zone_id=1)

    reponse = colis_service.affecter_livreur(1, 5)

    assert reponse.livreur_id == 5
    assert "5" in _derniere_ligne_historique(colis_service).commentaire


def test_affectation_refusee_pour_un_livreur_d_une_autre_zone(colis_service):
    colis_service.repository.get_by_id.return_value = faire_colis(zone_id=1)
    colis_service.livreur_repository.get_by_id.return_value = SimpleNamespace(id=5, zone_id=2)

    with pytest.raises(BusinessRuleException, match="n'appartient pas à la zone"):
        colis_service.affecter_livreur(1, 5)

    colis_service.repository.save.assert_not_called()
    colis_service.historique_repository.add.assert_not_called()


def test_affectation_livreur_inexistant(colis_service):
    colis_service.repository.get_by_id.return_value = faire_colis()
    colis_service.livreur_repository.get_by_id.return_value = None
    with pytest.raises(NotFoundException, match="Livreur"):
        colis_service.affecter_livreur(1, 99)


def test_affectation_colis_inexistant(colis_service):
    colis_service.repository.get_by_id.return_value = None
    with pytest.raises(NotFoundException, match="Colis"):
        colis_service.affecter_livreur(1, 5)


def test_affectation_refusee_pour_un_colis_livre(colis_service):
    colis_service.repository.get_by_id.return_value = faire_colis(statut=StatutColis.LIVRE)
    with pytest.raises(BusinessRuleException, match="déjà livré"):
        colis_service.affecter_livreur(1, 5)


# =================== MODIFICATION ET SUPPRESSION ===================

def test_modification_ne_change_que_les_champs_envoyes(colis_service):
    colis = faire_colis(poids=1.5)
    colis_service.repository.get_by_id.return_value = colis

    reponse = colis_service.update_colis(1, ColisUpdate(priorite=PrioriteColis.HAUTE))

    assert reponse.priorite == PrioriteColis.HAUTE
    assert colis.poids == 1.5


def test_un_colis_livre_ne_peut_plus_etre_modifie(colis_service):
    colis_service.repository.get_by_id.return_value = faire_colis(statut=StatutColis.LIVRE)
    with pytest.raises(BusinessRuleException, match="livré"):
        colis_service.update_colis(1, ColisUpdate(priorite=PrioriteColis.HAUTE))


def test_suppression_d_un_colis_cree_supprime_aussi_son_historique(colis_service):
    colis = faire_colis(statut=StatutColis.CREE)
    colis_service.repository.get_by_id.return_value = colis

    colis_service.delete_colis(1)

    colis_service.historique_repository.delete_by_colis.assert_called_once_with(1)
    colis_service.repository.delete.assert_called_once_with(colis)


@pytest.mark.parametrize(
    "statut", [StatutColis.COLLECTE, StatutColis.EN_STOCK, StatutColis.EN_TRANSIT, StatutColis.LIVRE],
    ids=lambda s: s.value,
)
def test_seul_un_colis_cree_peut_etre_supprime(colis_service, statut):
    colis_service.repository.get_by_id.return_value = faire_colis(statut=statut)
    with pytest.raises(BusinessRuleException):
        colis_service.delete_colis(1)
    colis_service.repository.delete.assert_not_called()


# =================== ISOLATION DES DONNÉES ===================

def test_un_client_ne_voit_que_ses_colis_dans_les_listes(colis_service):
    colis_service.repository.search.return_value = ([faire_colis()], 1)

    page = colis_service.list_colis(_filtres(), "id", "asc", _page(), un_client(10))

    assert colis_service.repository.search.call_args.kwargs["client_expediteur_id"] == 10
    assert (page["total"], page["pages"], len(page["items"])) == (1, 1, 1)


def test_le_filtre_livreur_d_un_livreur_ne_peut_pas_etre_contourne(colis_service):
    colis_service.repository.search.return_value = ([], 0)
    filtres = _filtres(livreur_id=999)  # le livreur essaie de voir les colis d'un autre

    colis_service.list_colis(filtres, "id", "asc", _page(), un_livreur(5))

    assert filtres.livreur_id == 5


def test_le_gestionnaire_n_a_aucun_filtre_impose(colis_service):
    colis_service.repository.search.return_value = ([], 0)
    filtres = _filtres(livreur_id=42)

    colis_service.list_colis(filtres, "id", "asc", _page(), un_gestionnaire())

    assert colis_service.repository.search.call_args.kwargs["client_expediteur_id"] is None
    assert filtres.livreur_id == 42


def test_acces_a_un_colis_selon_le_proprietaire(colis_service):
    colis_service.repository.get_by_id.return_value = faire_colis(client_expediteur_id=10)
    assert colis_service.get_colis(1, un_client(10)).id == 1
    assert colis_service.get_colis(1, un_gestionnaire()).id == 1
    with pytest.raises(NotFoundException):
        colis_service.get_colis(1, un_client(99))


def test_colis_etranger_et_colis_inexistant_donnent_la_meme_reponse(colis_service):
    """Anti-énumération : on ne révèle pas l'existence d'un colis appartenant à autrui."""
    colis_service.repository.get_by_id.return_value = faire_colis(client_expediteur_id=10)
    with pytest.raises(NotFoundException) as etranger:
        colis_service.get_colis(1, un_client(99))

    colis_service.repository.get_by_id.return_value = None
    with pytest.raises(NotFoundException) as inexistant:
        colis_service.get_colis(1, un_client(99))

    assert etranger.value.message == inexistant.value.message


# =================== ACCÈS PUBLIC ===================

def test_statut_public_expose_uniquement_trois_champs(colis_service):
    colis_service.repository.get_by_id.return_value = faire_colis(statut=StatutColis.EN_STOCK)
    plus_tard = MAINTENANT + timedelta(hours=2)
    colis_service.historique_repository.get_last.return_value = HistoriqueLivraison(
        id=3, colis_id=1, statut=StatutColis.EN_STOCK, date_changement=plus_tard, commentaire="x"
    )

    reponse = colis_service.statut_public(1)

    assert isinstance(reponse, StatutPublicResponse)
    assert set(reponse.model_dump()) == {"statut", "derniere_mise_a_jour", "ville_destination"}
    assert reponse.derniere_mise_a_jour == plus_tard


def test_statut_public_sans_historique_utilise_la_date_de_creation(colis_service):
    colis_service.repository.get_by_id.return_value = faire_colis()
    colis_service.historique_repository.get_last.return_value = None
    assert colis_service.statut_public(1).derniere_mise_a_jour == MAINTENANT


def test_statut_public_colis_inexistant(colis_service):
    colis_service.repository.get_by_id.return_value = None
    with pytest.raises(NotFoundException):
        colis_service.statut_public(1)


def test_suivi_normalise_le_numero_saisi(colis_service):
    colis_service.repository.get_by_numero_suivi.return_value = faire_colis()
    colis_service.historique_repository.get_by_colis.return_value = []

    colis_service.suivre_colis("  sdms-20260115-abc123 ")

    colis_service.repository.get_by_numero_suivi.assert_called_once_with("SDMS-20260115-ABC123")


def test_suivi_numero_inconnu(colis_service):
    colis_service.repository.get_by_numero_suivi.return_value = None
    with pytest.raises(NotFoundException):
        colis_service.suivre_colis("SDMS-00000000-XXXXXX")