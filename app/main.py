from fastapi import FastAPI
from sqlalchemy import text

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.exceptions import AppError, app_error_handler
from app.core.logging import setup_logging

setup_logging()

app = FastAPI(title=settings.APP_NAME, version="1.0.0")
app.add_exception_handler(AppError, app_error_handler)


@app.get("/health", tags=["Health"])
def health() -> dict:
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    return {"status": "ok"}