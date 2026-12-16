from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.core.database import Base, engine, SessionLocal
from app.core.models import EngineRecord
from app.core.registry import get_engines
from app.api.routes import router as api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        for definition in get_engines():
            existing = db.query(EngineRecord).filter_by(
                engine_code=definition["code"]
            ).first()
            if existing is None:
                db.add(EngineRecord(
                    engine_code=definition["code"],
                    engine_name=definition["name"],
                    purpose=definition["purpose"],
                    status="registered",
                ))
        db.commit()
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="Central platform for ARTEX V4 and its four subordinate engines.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(api_router, prefix=settings.API_PREFIX)


@app.get("/")
def root():
    return {
        "system": settings.APP_NAME,
        "version": settings.VERSION,
        "status": "online",
        "architecture": "Core-first modular platform",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        database_status = "connected"
    except Exception:
        database_status = "disconnected"

    return {
        "system": settings.APP_NAME,
        "status": "healthy" if database_status == "connected" else "degraded",
        "database": database_status,
        "version": settings.VERSION,
    }
