from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy import text
from app.core.config import settings
from app.core.database import Base, engine, SessionLocal, get_db
from app.core.models import EngineRecord, UserRecord
from app.core.registry import get_engines
from app.core.security import hash_password, current_user, require_admin
from app.core.auth import router as auth_router
from app.api.routes import router as api_router, seed_dashboard_demo

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        for definition in get_engines():
            if db.query(EngineRecord).filter_by(engine_code=definition["code"]).first() is None:
                db.add(EngineRecord(engine_code=definition["code"], engine_name=definition["name"], purpose=definition["purpose"], status="registered"))
        if settings.BOOTSTRAP_ADMIN_USERNAME and settings.BOOTSTRAP_ADMIN_PASSWORD:
            admin = db.query(UserRecord).filter_by(username=settings.BOOTSTRAP_ADMIN_USERNAME).first()
            if admin is None:
                db.add(UserRecord(username=settings.BOOTSTRAP_ADMIN_USERNAME, password_hash=hash_password(settings.BOOTSTRAP_ADMIN_PASSWORD), role="admin", is_active=True))
        if settings.BOOTSTRAP_USER_USERNAME and settings.BOOTSTRAP_USER_PASSWORD:
            standard_user = db.query(UserRecord).filter_by(username=settings.BOOTSTRAP_USER_USERNAME).first()
            if standard_user is None:
                db.add(UserRecord(username=settings.BOOTSTRAP_USER_USERNAME, password_hash=hash_password(settings.BOOTSTRAP_USER_PASSWORD), role="user", is_active=True))
        db.commit()
        seed_dashboard_demo(db)
    finally:
        db.close()
    yield

app = FastAPI(title=settings.APP_NAME, version=settings.VERSION, description="ARTEX CORE V4", lifespan=lifespan)
app.include_router(auth_router, prefix=settings.API_PREFIX + "/auth")
app.include_router(api_router, prefix=settings.API_PREFIX)
static = Path(__file__).parent / "static"

@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/login")

@app.get("/login", include_in_schema=True)
def login_page():
    return FileResponse(static / "login.html", media_type="text/html")

@app.get("/app", include_in_schema=True)
def user_app(request: Request, db=Depends(get_db)):
    try:
        user = current_user(request, db)
    except HTTPException:
        return RedirectResponse("/login", status_code=303)
    if user.role != "user":
        raise HTTPException(status_code=403, detail="واجهة المستخدم العادي فقط")
    return FileResponse(static / "app.html", media_type="text/html")

@app.get("/admin", include_in_schema=True)
def admin_app(request: Request, db=Depends(get_db)):
    try:
        user = current_user(request, db)
        require_admin(user)
    except HTTPException as exc:
        if exc.status_code == 401:
            return RedirectResponse("/login", status_code=303)
        raise
    return FileResponse(static / "admin.html", media_type="text/html")

@app.get("/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        database_status = "connected"
    except Exception:
        database_status = "disconnected"
    return {"system": settings.APP_NAME, "status": "healthy" if database_status == "connected" else "degraded", "database": database_status, "version": settings.VERSION}
