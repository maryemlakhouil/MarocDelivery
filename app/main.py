import logging

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.logging_config import setup_logging

from app.core.handlers import register_exception_handlers
from app.modules.zones.router import router as zones_router

from app.modules.clients.router import router as clients_router
from app.modules.destinataires.router import router as destinataires_router
from app.modules.livreurs.router import router as livreurs_router
from app.modules.colis.router import router as colis_router
from app.modules.colis.router import router as colis_router
from app.modules.colis.router import suivi_router
from app.modules.historique.router import router as historique_router
from app.modules.chatbot.router import router as chatbot_router
from app.modules.auth.router import router as auth_router
from app.modules.colis.router import public_router, suivi_router

# 1. Configurer le logging 

setup_logging()
logger = logging.getLogger(__name__)

# 2. Créer l'application

app = FastAPI(
    title=settings.APP_NAME,
    description="API de gestion des livraisons de SmartLogi",
    version="0.1.0",
)

register_exception_handlers(app)
app.include_router(zones_router)
app.include_router(livreurs_router)
app.include_router(clients_router)
app.include_router(destinataires_router)
app.include_router(colis_router)
app.include_router(suivi_router)
app.include_router(historique_router)
app.include_router(chatbot_router)
app.include_router(auth_router)
app.include_router(public_router)

@app.get("/", tags=["Général"])
def accueil():
    return {"message": f"Bienvenue sur {settings.APP_NAME}"}


@app.get("/health", tags=["Général"])
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    logger.info("Health check OK")
    return {"status": "ok", "database": "connected"}