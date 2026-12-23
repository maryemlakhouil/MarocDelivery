import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, OperationalError

from app.core.exceptions import AppException

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        niveau = logging.ERROR if exc.status_code >= 500 else logging.WARNING
        logger.log(niveau, "%s sur %s : %s", type(exc).__name__, request.url.path, exc.message)
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
            headers=headers,
        )
    
    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(request: Request, exc: IntegrityError):
        logger.error("IntegrityError sur %s : %s", request.url.path, exc.orig)
        return JSONResponse(
            status_code=409,
            content={"detail": "Opération impossible : elle viole une contrainte d'intégrité des données"},
        )

    @app.exception_handler(OperationalError)
    async def operational_error_handler(request: Request, exc: OperationalError):
        logger.error("Base de données indisponible sur %s : %s", request.url.path, exc.orig)
        return JSONResponse(
            status_code=503,
            content={"detail": "Base de données indisponible, réessayez plus tard"},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        # logger.exception écrit le message ET la trace complète (traceback) dans les logs
        logger.exception("Erreur non gérée sur %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Erreur interne du serveur"})