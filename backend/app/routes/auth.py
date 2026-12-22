from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.services.limits import eval_limiter
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_session
from app.models.tables import User
from app.schemas.auth import EvalProfile, Login, Profile, ProfileUpdate, Signup, Token
from app.services import auth

router = APIRouter(prefix="/api")
Database = Annotated[Session, Depends(get_session)]
Bearer = Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())]


def current_user(db: Database, credentials: Bearer) -> User:
    return auth.authenticate(db, credentials.credentials)


CurrentUser = Annotated[User, Depends(current_user)]


@router.post("/auth/signup", status_code=201)
def signup(db: Database, data: Signup) -> Token:
    return auth.signup(db, data)


@router.post("/auth/login")
def login(db: Database, data: Login) -> Token:
    return auth.login(db, data)


def check_rate(request: Request):
    peer = request.client.host if request.client else "unknown"
    eval_limiter.check(request.headers.get("x-forwarded-for", ""), peer)


@router.post("/eval/token", dependencies=[Depends(check_rate)])
def eval_token(db: Database, data: EvalProfile) -> Token:
    return auth.create_eval_user(db, data)


@router.get("/profile", response_model=Profile)
def profile(user: CurrentUser):
    return user


@router.patch("/profile", response_model=Profile)
def update_profile(db: Database, user: CurrentUser, patch: ProfileUpdate):
    return auth.update_profile(db, user, patch)
