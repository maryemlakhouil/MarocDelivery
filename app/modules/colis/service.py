import logging
import uuid
from datetime import datetime

from app.core.exceptions import BusinessRuleException, NotFoundException
from app.modules.clients.repository import ClientRepository
from app.modules.colis import mapper
from app.modules.colis.models import Colis, StatutColis
from app.modules.colis.repository import ColisRepository
from app.modules.colis.schemas import (
    ColisCreate,
    ColisResponse,
    ColisUpdate,
    StatutRequest,
    SuiviResponse,
)
from app.modules.destinataires.repository import DestinataireRepository
from app.modules.historique.models import HistoriqueLivraison
from app.modules.historique.repository import HistoriqueRepository
from app.modules.livreurs.repository import LivreurRepository
from app.modules.zones.repository import ZoneRepository
from app.common.pagination import PaginationParams, build_page
from app.modules.colis.schemas import ColisFilters

logger = logging.getLogger(__name__)

TRANSITIONS: dict[StatutColis, list[StatutColis]] = {
    StatutColis.CREE: [StatutColis.COLLECTE],
    StatutColis.COLLECTE: [StatutColis.EN_STOCK],
    StatutColis.EN_STOCK: [StatutColis.EN_TRANSIT],
    StatutColis.EN_TRANSIT: [StatutColis.LIVRE],
    StatutColis.LIVRE: [], 
}

class ColisService:
    def __init__(
        self,
        repository: ColisRepository,
        historique_repository: HistoriqueRepository,
        zone_repository: ZoneRepository,
        client_repository: ClientRepository,
        destinataire_repository: DestinataireRepository,
        livreur_repository: LivreurRepository,
    ):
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
    #  SDMS-20261219-A3F9C2 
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

    def _verifier_references(self, data: ColisCreate) -> None:
        if self.zone_repository.get_by_id(data.zone_id) is None:
            raise NotFoundException(f"Zone {data.zone_id} introuvable")
        if self.client_repository.get_by_id(data.client_expediteur_id) is None:
            raise NotFoundException(f"Client {data.client_expediteur_id} introuvable")
        if self.destinataire_repository.get_by_id(data.destinataire_id) is None:
            raise NotFoundException(f"Destinataire {data.destinataire_id} introuvable")

    # ---------- opérations publiques ----------

    def create_colis(self, data: ColisCreate) -> ColisResponse:
        self._verifier_references(data)

        colis = self.repository.add(mapper.create_to_model(data, self._generer_numero_suivi()))
        self._ajouter_historique(colis, "Colis créé")
        colis = self.repository.save(colis)
        logger.info("Colis créé : id=%s suivi=%s", colis.id, colis.numero_suivi)
        return mapper.model_to_response(colis)

    def list_colis(self,filters: ColisFilters,sort_by: str,order: str,params: PaginationParams, ) -> dict:
        colis, total = self.repository.search(filters, sort_by, order, params)
        items = [mapper.model_to_response(c) for c in colis]
        return build_page(items, total, params)

    def get_colis(self, colis_id: int) -> ColisResponse:
        return mapper.model_to_response(self._get_or_404(colis_id))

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

        # le livreur doit appartenir à la zone du colis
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

    def changer_statut(self, colis_id: int, data: StatutRequest) -> ColisResponse:
        colis = self._get_or_404(colis_id)
        ancien = colis.statut
        nouveau = data.statut

        # 1 : la transition doit être autorisée
        if nouveau not in TRANSITIONS[ancien]:
            autorises = ", ".join(s.value for s in TRANSITIONS[ancien]) or "aucun"
            raise BusinessRuleException(
                f"Transition interdite : '{ancien.value}' -> '{nouveau.value}'. "
                f"Statut(s) autorisé(s) : {autorises}"
            )

        # 2 : le colis doit avoir un livreur
        if colis.livreur_id is None:
            raise BusinessRuleException(
                "Le colis doit d'abord être affecté à un livreur"
            )

        # 3 : un colis livré exige une preuve de livraison
        if nouveau == StatutColis.LIVRE:
            if not data.preuve_livraison:
                raise BusinessRuleException(
                    "Une preuve de livraison est obligatoire pour passer à 'livre'"
                )
            colis.preuve_livraison = data.preuve_livraison

        colis.statut = nouveau

        # 4 : chaque changement de statut génère une entrée d'historique
        commentaire = data.commentaire or f"Statut : {ancien.value} -> {nouveau.value}"
        self._ajouter_historique(colis, commentaire)

        colis = self.repository.save(colis)  
        logger.info("Colis %s : %s -> %s", colis.id, ancien.value, nouveau.value)
        return mapper.model_to_response(colis)

    def suivre_colis(self, numero_suivi: str) -> SuiviResponse:
        colis = self.repository.get_by_numero_suivi(numero_suivi.strip().upper())
        if colis is None:
            raise NotFoundException(f"Aucun colis avec le numéro de suivi '{numero_suivi}'")
        historiques = self.historique_repository.get_by_colis(colis.id)
        return mapper.to_suivi_response(colis, historiques)