import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.accounts import Challenge, User
from app.schemas.accounts import Address, Credentials, Profile, Registration
from app.services import verification
from app.services.sessions import (
    COOKIE, PATH, HASHER, DUMMY, check_write, matches, now, owner,
    revoke, start_session, throttle,
)

router = APIRouter(prefix="/auth", tags=["Accounts"], dependencies=[Depends(check_write)])


@router.post("/register", status_code=202)
def register(data: Address, request: Request, db: Session = Depends(get_db)):
    throttle(db, request, "register", data.email, 3)
    db.execute(delete(Challenge).where(Challenge.expires_at <= now()))
    code = f"{secrets.randbelow(1000000):06d}"
    values = dict(code_hash=HASHER.hash(code), expires_at=now() + timedelta(minutes=10))
    if not db.scalar(select(User.id).where(User.email == data.email)):
        db.execute(insert(Challenge).values(email=data.email, **values)
                   .on_conflict_do_update(index_elements=[Challenge.email], set_=values))
        try:
            verification.send_code(data.email, code)
        except (OSError, KeyError):
            db.rollback()
            raise HTTPException(503, "mail_unavailable") from None
    db.commit()
    return {"status": "check_email"}


@router.post("/verify", response_model=Profile, status_code=201)
def verify(data: Registration, request: Request, response: Response, db: Session = Depends(get_db)):
    throttle(db, request, "verify", data.email, 5)
    challenge = db.scalar(select(Challenge).where(Challenge.email == data.email).with_for_update())
    valid = matches(challenge.code_hash if challenge else DUMMY, data.code)
    if not challenge or challenge.expires_at <= now() or not valid:
        raise HTTPException(400, "invalid_code")
    user = User(email=data.email, password_hash=HASHER.hash(data.password.get_secret_value()))
    db.delete(challenge)
    db.add(user)
    try:
        db.flush()
        return start_session(db, user, request, response)
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, "invalid_code") from None


@router.post("/login", response_model=Profile)
def login(data: Credentials, request: Request, response: Response, db: Session = Depends(get_db)):
    throttle(db, request, "login", data.email, 10)
    user = db.scalar(select(User).where(User.email == data.email))
    valid = matches(user.password_hash if user else DUMMY, data.password.get_secret_value())
    if not user or not valid:
        raise HTTPException(401, "invalid_credentials")
    return start_session(db, user, request, response)


@router.get("/me", response_model=Profile)
def me(user: User = Depends(owner)):
    return user


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    revoke(db, request)
    db.commit()
    response.delete_cookie(COOKIE, path=PATH, httponly=True)
    return {"status": "signed_out"}
