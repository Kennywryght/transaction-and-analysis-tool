from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Request, Response
from pydantic import AfterValidator, BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_session
from app.modules.accounts import repository as repo
from app.modules.accounts import service
from app.modules.accounts.models import User, UserSession

router = APIRouter(prefix="/auth", tags=["accounts"])
Db = Annotated[Session, Depends(get_session)]
Email = Annotated[EmailStr, AfterValidator(str.lower)]
Password = Annotated[str, Field(min_length=12, max_length=128)]


class EmailIn(BaseModel):
    email: Email


class LoginIn(EmailIn):
    password: str = Field(max_length=128)


class RegisterIn(EmailIn):
    name: str = Field(min_length=1, max_length=100)
    password: Password


class TokenIn(BaseModel):
    token: str


class ResetIn(TokenIn):
    password: Password


class Me(BaseModel):
    name: str
    email: str
    language: str
    timezone: str
    is_admin: bool


def current(db: Db, access: Annotated[str, Cookie()] = "") -> UserSession:
    return service.authenticate(db, access)


Current = Annotated[UserSession, Depends(current)]


def set_cookies(response: Response, tokens: tuple[str, str]) -> None:
    for name, value, age in (("access", tokens[0], service.ACCESS),
                             ("refresh", tokens[1], service.REFRESH)):
        response.set_cookie(name, value, max_age=int(age.total_seconds()), httponly=True,
                            samesite="strict", secure=get_settings().secure_cookies)


@router.post("/register", status_code=202)
def register(body: RegisterIn, db: Db) -> None:
    service.register(db, body.email, body.name, body.password)


@router.post("/verify", status_code=204)
def verify(body: TokenIn, db: Db) -> None:
    service.verify(db, body.token)


@router.post("/login", status_code=204)
def login(body: LoginIn, db: Db, response: Response) -> None:
    set_cookies(response, service.login(db, body.email, body.password))


@router.post("/refresh", status_code=204)
def refresh(db: Db, response: Response, refresh: Annotated[str, Cookie()] = "") -> None:
    set_cookies(response, service.refresh(db, refresh))


@router.get("/me")
def me(db: Db, session: Current) -> Me:
    user = db.get_one(User, session.user_id)
    return Me.model_validate(user, from_attributes=True)


@router.post("/logout", status_code=204)
def logout(db: Db, session: Current, response: Response) -> None:
    db.delete(session)
    db.commit()
    response.delete_cookie("access")
    response.delete_cookie("refresh")


@router.post("/sessions/revoke-others", status_code=204)
def revoke_others(db: Db, session: Current) -> None:
    repo.delete_sessions(db, session.user_id, keep=session.id)
    db.commit()


@router.post("/password-reset", status_code=202)
def request_reset(body: EmailIn, db: Db) -> None:
    service.request_reset(db, body.email)


@router.post("/password-reset/confirm", status_code=204)
def confirm_reset(body: ResetIn, db: Db) -> None:
    service.reset_password(db, body.token, body.password)


def current_user(request: Request, db: Db, session: Current) -> User:
    request.state.user_id = session.user_id  # for the audit log
    return db.get_one(User, session.user_id)
