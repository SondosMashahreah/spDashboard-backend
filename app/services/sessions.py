import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import FRONTEND_URL
from app.db.session import get_db
from app.models.accounts import Attempt, LoginSession, User

HASHER = PasswordHasher(time_cost=3, memory_cost=32768, parallelism=1)
DUMMY = HASHER.hash(secrets.token_hex(24))
COOKIE = "sg_session"
PATH = "/api/v1"
LIFETIME = 12 * 3600


def now():
    return datetime.now(timezone.utc)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def matches(stored, text):
    try:
        return HASHER.verify(stored, text)
    except VerifyMismatchError:
        return False


def check_write(request: Request):
    if request.method != "GET" and (
        request.headers.get("origin") != FRONTEND_URL or
        request.headers.get("x-solarguard") != "1"
    ):
        raise HTTPException(403, "invalid_origin")


def throttle(db, request, action, email, limit):
    # Atomic, database-backed limits shared by API workers. Commit before verification.
    instant = now()
    db.execute(delete(Attempt).where(Attempt.expires_at <= instant))
    for scope, value, maximum in [
        ("ip", request.client.host if request.client else "unknown", limit * 6),
        ("address", email, limit),
    ]:
        stmt = insert(Attempt).values(
            key=digest(f"{action}:{scope}:{value}"), count=1,
            expires_at=instant + timedelta(minutes=10),
        ).on_conflict_do_update(
            index_elements=[Attempt.key], set_={"count": Attempt.count + 1},
        ).returning(Attempt.count)
        if db.scalar(stmt) > maximum:
            db.commit()
            raise HTTPException(429, "rate_limit")
    db.commit()


def revoke(db, request):
    token = request.cookies.get(COOKIE)
    if token:
        db.execute(delete(LoginSession).where(LoginSession.digest == digest(token)))


def start_session(db, user, request, response):
    revoke(db, request)
    db.execute(delete(LoginSession).where(LoginSession.expires_at <= now()))
    token = secrets.token_urlsafe(32)
    db.add(LoginSession(digest=digest(token), user_id=user.id,
                        expires_at=now() + timedelta(seconds=LIFETIME)))
    db.commit()
    response.set_cookie(COOKIE, token, httponly=True, secure=FRONTEND_URL.startswith("https://"),
                        samesite="lax", path=PATH, max_age=LIFETIME)
    return user


def owner(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE)
    user = token and db.scalar(select(User).join(LoginSession).where(
        LoginSession.digest == digest(token), LoginSession.expires_at > now()
    ))
    if not user:
        raise HTTPException(401, "session_required")
    return user
