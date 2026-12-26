from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.chatbot.client import LLMClient
from app.modules.chatbot.schemas import ChatRequest, ChatResponse
from app.modules.chatbot.service import ChatbotService
from app.modules.colis.repository import ColisRepository
from app.modules.historique.repository import HistoriqueRepository

router = APIRouter(prefix="/chatbot", tags=["Chatbot"])


def get_llm_client() -> LLMClient:
    return LLMClient()


def get_chatbot_service(db: Session = Depends(get_db),llm_client: LLMClient = Depends(get_llm_client),) -> ChatbotService:
    return ChatbotService(ColisRepository(db), HistoriqueRepository(db), llm_client)

@router.post("/messages", response_model=ChatResponse)
def poser_question(data: ChatRequest, service: ChatbotService = Depends(get_chatbot_service)):
    return service.repondre(data)