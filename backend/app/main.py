from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from . import models
from .database import get_db
from .routers import trips, places, budgets, chat, auth, ai, telegram


app = FastAPI(
    title="Travel Planner",
    description="Приложение для планирования путешествий",
    version="1.0.0"
)


# Подключение роутеров
app.include_router(trips.router)
app.include_router(places.router)
app.include_router(budgets.router)
app.include_router(chat.router)
app.include_router(auth.router)
app.include_router(ai.router)
app.include_router(telegram.router)


# Статическое Mini App для Telegram
WEBAPP_DIR = Path(__file__).resolve().parents[1] / "webapp"

if WEBAPP_DIR.is_dir():
    app.mount(
        "/webapp",
        StaticFiles(directory=str(WEBAPP_DIR), html=True),
        name="webapp"
    )


# Главная страница
@app.get("/")
def home():
    return {"message": "Travel Planner работает!"}


# Простая проверка работы приложения
@app.get("/health")
def health_check():
    return {"status": "ok"}


# Проверка готовности приложения и базы данных
@app.get("/ready")
def readiness_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))

        return {
            "status": "ready",
            "database": "connected"
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "not ready",
                "database": "unavailable"
            }
        )
