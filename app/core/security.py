import hashlib, hmac, secrets
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.core.models import UserRecord, LoginSession

COOKIE_NAME = "artex_session"

def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310000)
    return salt.hex() + "$" + digest.hex()

def verify_password(password: str, encoded: str) -> bool:
    try:
        salt_hex, digest_hex = encoded.split("$", 1)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 310000)
        return hmac.compare_digest(actual.hex(), digest_hex)
    except (ValueError, TypeError):
        return False

def new_session(db: Session, user: UserRecord) -> str:
    raw = secrets.token_urlsafe(48)
    digest = hashlib.sha256(raw.encode()).hexdigest()
    db.add(LoginSession(user_id=user.id, token_hash=digest,
                        expires_at=datetime.now(timezone.utc) + timedelta(hours=12)))
    db.commit()
    return raw

def current_user(request: Request, db: Session = Depends(get_db)) -> UserRecord:
    raw = request.cookies.get(COOKIE_NAME)
    if not raw:
        raise HTTPException(status_code=401, detail="يرجى تسجيل الدخول")
    digest = hashlib.sha256(raw.encode()).hexdigest()
    session = db.query(LoginSession).filter_by(token_hash=digest).first()
    now = datetime.now(timezone.utc)
    if not session or session.expires_at.replace(tzinfo=timezone.utc) <= now:
        raise HTTPException(status_code=401, detail="انتهت الجلسة، يرجى تسجيل الدخول مجدداً")
    user = db.get(UserRecord, session.user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=403, detail="الحساب غير نشط")
    return user

def require_admin(user: UserRecord = Depends(current_user)) -> UserRecord:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="هذه العملية متاحة للمدير فقط")
    return user

def enforce_same_origin(request: Request):
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        origin = request.headers.get("origin")
        if origin:
            expected = request.url.scheme + "://" + request.headers.get("host", "")
            if origin.rstrip("/") != expected.rstrip("/"):
                raise HTTPException(status_code=403, detail="طلب غير موثوق")
    return True
