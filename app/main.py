from fastapi import FastAPI
from sqlalchemy import text

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.exceptions import AppError, app_error_handler
from app.core.logging import setup_logging
from app.modules.chatbot.router import router as chatbot_router
from app.modules.auth.router import router as auth_router
from app.modules.clients.router import router as clients_router
from app.modules.colis.router import public_status_router, router as parcels_router
from app.modules.destinataires.router import router as recipients_router
from app.modules.historique.router import router as history_router
from app.modules.livreurs.router import router as couriers_router
from app.modules.zones.router import router as zones_router

setup_logging()

app = FastAPI(title=settings.APP_NAME, version="1.0.0")
app.add_exception_handler(AppError, app_error_handler)
app.include_router(auth_router)
app.include_router(couriers_router)
app.include_router(clients_router)
app.include_router(recipients_router)
app.include_router(parcels_router)
app.include_router(public_status_router)
app.include_router(history_router)
app.include_router(zones_router)
app.include_router(chatbot_router)


@app.get("/health", tags=["Health"])
def health() -> dict:
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    return {"status": "ok"}