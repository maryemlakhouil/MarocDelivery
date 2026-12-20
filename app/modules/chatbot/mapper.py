from app.modules.chatbot.schemas import ChatResponse
from app.modules.colis.models import Colis
from app.modules.historique.models import HistoriqueLivraison


def colis_to_context(colis: Colis, historiques: list[HistoriqueLivraison]) -> str:
    lignes = [
        f"Numéro de suivi : {colis.numero_suivi}",
        f"Statut actuel : {colis.statut.value}",
        f"Ville de destination : {colis.ville_destination}",
        f"Date de création : {colis.date_creation:%d/%m/%Y}",
        "Historique :",
    ]
    for h in historiques:
        commentaire = h.commentaire or ""
        lignes.append(f"- {h.date_changement:%d/%m/%Y %H:%M} | {h.statut.value} | {commentaire}")
    return "\n".join(lignes)


def to_response(reply: str, numero_suivi: str | None, contexte_colis: bool) -> ChatResponse:
    return ChatResponse(reply=reply, numero_suivi=numero_suivi, contexte_colis=contexte_colis)