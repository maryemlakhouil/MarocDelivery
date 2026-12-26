import logging
import uuid
from datetime import datetime

from transformers import data

from app.common.pagination import PaginationParams, build_page
from app.core.exceptions import BusinessRuleException, ForbiddenException, NotFoundException
from app.modules.auth.models import Role, Utilisateur
from app.modules.clients.repository import ClientRepository
from app.modules.colis import mapper
from app.modules.colis.access import peut_acceder
from app.modules.colis.models import Colis, StatutColis
from app.modules.colis.repository import ColisRepository
from app.modules.colis.schemas import (ColisCreate,ColisFilters,ColisResponse,ColisUpdate,StatutPublicResponse,StatutRequest,SuiviResponse,)
from app.modules.destinataires import mapper as destinataire_mapper
from app.modules.destinataires.repository import DestinataireRepository
from app.modules.historique.models import HistoriqueLivraison
from app.modules.historique.repository import HistoriqueRepository
from app.modules.livreurs.repository import LivreurRepository
from app.modules.zones.repository import ZoneRepository

logger = logging.getLogger(__name__)

# Pour chaque statut : les statuts autorisés ensuite
TRANSITIONS: dict[StatutColis, list[StatutColis]] = {
    StatutColis.CREE: [StatutColis.COLLECTE],
    StatutColis.COLLECTE: [StatutColis.EN_STOCK],
    StatutColis.EN_STOCK: [StatutColis.EN_TRANSIT],
    StatutColis.EN_TRANSIT: [StatutColis.LIVRE],
    StatutColis.LIVRE: [], 
}


class ColisService:

    def __init__(self,repository: ColisRepository,historique_repository: HistoriqueRepository,zone_repository: ZoneRepository,client_repository: ClientRepository,destinataire_repository: DestinataireRepository,livreur_repository: LivreurRepository,):

        self.repository = repository
        self.historique_repository = historique_repository
        self.zone_repository = zone_repository
        self.client_repository = client_repository
        self.destinataire_repository = destinataire_repository
        self.livreur_repository = livreur_repository

    # ---------- méthodes internes ----------

    def _get_or_404(self, colis_id: int) -> Colis:
        colis = self.repository.get_by_id(colis_id)
        if colis is None:
            raise NotFoundException(f"Colis {colis_id} introuvable")
        return colis
    
    # Colis existant ET accessible à cet utilisateur, sinon 404
    def _get_accessible(self, colis_id: int, user: Utilisateur) -> Colis:
        colis = self.repository.get_by_id(colis_id)
        if colis is None or not peut_acceder(colis, user):
            raise NotFoundException(f"Colis {colis_id} introuvable")
        return colis
    
    # Exemple : SDMS-20261219-A3F9C2
    def _generer_numero_suivi(self) -> str:
        date = datetime.now().strftime("%Y%m%d")
        suffixe = uuid.uuid4().hex[:6].upper()
        return f"SDMS-{date}-{suffixe}"

    def _ajouter_historique(self, colis: Colis, commentaire: str) -> None:
        self.historique_repository.add(
            HistoriqueLivraison(
                colis_id=colis.id,
                statut=colis.statut,
                commentaire=commentaire,
            )
        )

    # ---------- création ----------
    def create_colis(self,data: ColisCreate,user: Utilisateur) -> ColisResponse:

        if self.zone_repository.get_by_id(data.zone_id) is None:
            raise NotFoundException(f"Zone {data.zone_id} introuvable")

        # 1. Déterminer l'expéditeur
        if user.role == Role.CLIENT_EXPEDITEUR:
            if data.client_expediteur_id is not None or data.destinataire_id is not None:
                raise ForbiddenException(
                    "client_expediteur_id et destinataire_id sont réservés "
                    "au gestionnaire : utilisez le champ 'destinataire'"
                )

            client_id = user.client_expediteur_id

            if client_id is None:
                raise BusinessRuleException(
                    "Aucun profil client associé à cet utilisateur"
                )

        else:
            if data.client_expediteur_id is None:
                raise BusinessRuleException(
                    "client_expediteur_id est obligatoire"
                )

            if self.client_repository.get_by_id(data.client_expediteur_id) is None:
                raise NotFoundException(
                    f"Client {data.client_expediteur_id} introuvable"
                )

            client_id = data.client_expediteur_id

        # 2. Déterminer le destinataire
        destinataire_id = data.destinataire_id

        if data.destinataire is not None:
            destinataire_data = data.destinataire

            destinataire = self.destinataire_repository.get_by_email(
                destinataire_data.email
            )

            if destinataire is None:
                destinataire = self.destinataire_repository.add(
                    destinataire_mapper.create_to_model(destinataire_data)
                )

            destinataire_id = destinataire.id

        elif destinataire_id is None:
            raise BusinessRuleException(
                "Les informations du destinataire sont obligatoires"
            )

        else:
            destinataire = self.destinataire_repository.get_by_id(
                destinataire_id
            )

            if destinataire is None:
                raise NotFoundException(
                    f"Destinataire {destinataire_id} introuvable"
                )

        # 3. Créer le colis
        colis = self.repository.add(
            mapper.create_to_model(
                data=data,
                numero_suivi=self._generer_numero_suivi(),
                client_expediteur_id=client_id,
                destinataire_id=destinataire_id,
            )
        )

        self._ajouter_historique(colis, "Colis créé")
        colis = self.repository.save(colis)

        logger.info(
            "Colis créé : id=%s suivi=%s par utilisateur id=%s",
            colis.id,
            colis.numero_suivi,
            user.id,
        )

        return mapper.model_to_response(colis)

        
    # ---------- lecture ----------

    def list_colis(self,filters: ColisFilters,sort_by: str,order: str,params: PaginationParams,user: Utilisateur,) -> dict:

        client_id = None

        if user.role == Role.CLIENT_EXPEDITEUR:
            client_id = user.client_expediteur_id

            if client_id is None:
                raise ForbiddenException("Aucun profil client associé à cet utilisateur")

        elif user.role == Role.LIVREUR:
            filters.livreur_id = user.livreur_id

        colis, total = self.repository.search(
            filters,
            sort_by,
            order,
            params,
            client_expediteur_id=client_id,
        )

        items = [mapper.model_to_response(c) for c in colis]

        return build_page(items, total, params)
    # ---------- opérations du gestionnaire ----------

    def update_colis(self, colis_id: int, data: ColisUpdate) -> ColisResponse:
        colis = self._get_or_404(colis_id)

        if colis.statut == StatutColis.LIVRE:
            raise BusinessRuleException("Un colis déjà livré ne peut plus être modifié")

        for champ, valeur in data.model_dump(exclude_unset=True).items():
            setattr(colis, champ, valeur)

        colis = self.repository.save(colis)
        logger.info("Colis modifié : id=%s", colis.id)
        return mapper.model_to_response(colis)

    def affecter_livreur(self, colis_id: int, livreur_id: int) -> ColisResponse:
        colis = self._get_or_404(colis_id)

        if colis.statut == StatutColis.LIVRE:
            raise BusinessRuleException("Impossible d'affecter un colis déjà livré")

        livreur = self.livreur_repository.get_by_id(livreur_id)
        if livreur is None:
            raise NotFoundException(f"Livreur {livreur_id} introuvable")

        if livreur.zone_id != colis.zone_id:
            raise BusinessRuleException(
                f"Le livreur {livreur_id} (zone {livreur.zone_id}) "
                f"n'appartient pas à la zone du colis (zone {colis.zone_id})"
            )

        colis.livreur_id = livreur_id
        self._ajouter_historique(colis, f"Colis affecté au livreur n°{livreur_id}")
        colis = self.repository.save(colis)

        logger.info("Colis %s affecté au livreur %s", colis.id, livreur_id)
        return mapper.model_to_response(colis)

    def delete_colis(self, colis_id: int) -> None:
        colis = self._get_or_404(colis_id)

        if colis.statut != StatutColis.CREE:
            raise BusinessRuleException(
                "Seul un colis au statut 'cree' peut être supprimé "
                "(les autres doivent rester tracés)"
            )

        self.historique_repository.delete_by_colis(colis_id)
        self.repository.delete(colis)
        logger.info("Colis supprimé : id=%s", colis_id)

    # un livreur ne touche que SES colis

    def changer_statut(self, colis_id: int, data: StatutRequest, user: Utilisateur) -> ColisResponse:
        colis = self._get_accessible(colis_id, user)  
        ancien = colis.statut
        nouveau = data.statut

        if nouveau not in TRANSITIONS[ancien]:
            autorises = ", ".join(s.value for s in TRANSITIONS[ancien]) or "aucun"
            raise BusinessRuleException(
                f"Transition interdite : '{ancien.value}' -> '{nouveau.value}'. "
                f"Statut(s) autorisé(s) : {autorises}"
            )

        if colis.livreur_id is None:
            raise BusinessRuleException("Le colis doit d'abord être affecté à un livreur")

        # un colis livré exige une preuve de livraison
        if nouveau == StatutColis.LIVRE:
            if not data.preuve_livraison:
                raise BusinessRuleException(
                    "Une preuve de livraison est obligatoire pour passer à 'livre'"
                )
            colis.preuve_livraison = data.preuve_livraison

        colis.statut = nouveau

        #  chaque changement de statut génère une entrée d'historique
        commentaire = data.commentaire or f"Statut : {ancien.value} -> {nouveau.value}"
        self._ajouter_historique(colis, commentaire)

        colis = self.repository.save(colis)
        logger.info(
            "Colis %s : %s -> %s (par utilisateur id=%s)",
            colis.id, ancien.value, nouveau.value, user.id,
        )
        return mapper.model_to_response(colis)

    # ---------- accès public  ----------

    def suivre_colis(self, numero_suivi: str) -> SuiviResponse:
        colis = self.repository.get_by_numero_suivi(numero_suivi.strip().upper())
        if colis is None:
            raise NotFoundException(f"Aucun colis avec le numéro de suivi '{numero_suivi}'")
        historiques = self.historique_repository.get_by_colis(colis.id)
        return mapper.to_suivi_response(colis, historiques)

    def statut_public(self, colis_id: int) -> StatutPublicResponse:
        colis = self._get_or_404(colis_id)
        derniere = self.historique_repository.get_last(colis.id)
        date = derniere.date_changement if derniere else colis.date_creation
        return mapper.to_statut_public(colis, date)

    def get_colis(self, colis_id: int, user: Utilisateur) -> ColisResponse:
        colis = self.repository.get_by_id(colis_id)

        if colis is None:
            raise NotFoundException(f"Colis {colis_id} introuvable")

        # Vérification des droits d'accès
        if user.role == Role.CLIENT_EXPEDITEUR:
            if colis.client_expediteur_id != user.client_expediteur_id:
                raise NotFoundException(f"Colis {colis_id} introuvable")

        elif user.role == Role.LIVREUR:
            if user.livreur_id is None or colis.livreur_id != user.livreur_id:
                raise NotFoundException(f"Colis {colis_id} introuvable")

        return mapper.model_to_response(colis)