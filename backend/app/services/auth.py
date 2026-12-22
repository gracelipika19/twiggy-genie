from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings
from app.models.tables import User
from app.schemas.auth import EvalProfile, Login, ProfileFields, ProfileUpdate, Signup, Token

CENTROIDS = {
    "Bengaluru": (12.9716, 77.5946),
    "Chennai": (13.0827, 80.2707),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Mumbai": (19.0760, 72.8777),
    "Pune": (18.5204, 73.8567),
}
hasher = PasswordHasher()


class Unauthorized(Exception):
    pass


class EmailTaken(Exception):
    pass


def signing_key() -> str:
    key = Settings().jwt_secret.get_secret_value()
    if len(key.encode()) < 32:
        raise RuntimeError("JWT_SECRET must be at least 32 bytes")
    return key


def issue_token(user: User, lifetime: timedelta = timedelta(hours=24)) -> Token:
    now = datetime.now(timezone.utc)
    claims = {"sub": user.id, "iat": now, "exp": now + lifetime, "iss": "twiggy-genie"}
    claims["kind"] = "eval" if user.password_hash is None else "user"
    return Token(token=jwt.encode(claims, signing_key(), algorithm="HS256"))


def authenticate(db: Session, token: str) -> User:
    try:
        claims = jwt.decode(
            token, signing_key(), algorithms=["HS256"], issuer="twiggy-genie",
            options={"require": ["sub", "iat", "exp"]},
        )
    except jwt.InvalidTokenError:
        raise Unauthorized from None
    user = db.get(User, claims["sub"], populate_existing=True)
    if user is None:
        raise Unauthorized
    return user


def new_user(profile: ProfileFields) -> User:
    values = profile.model_dump(include=set(ProfileFields.model_fields))
    if profile.lat is None:
        values["lat"], values["lng"] = CENTROIDS[profile.city]
    return User(**values)


def signup(db: Session, data: Signup) -> Token:
    user = new_user(data)
    user.email = data.email.casefold()
    user.password_hash = hasher.hash(data.password.get_secret_value())
    db.add(user)
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        if getattr(error.orig, "sqlstate", None) == "23505":
            raise EmailTaken from None
        raise
    token = issue_token(user)
    db.commit()
    return token


def login(db: Session, data: Login) -> Token:
    user = db.scalar(select(User).where(User.email == data.email.casefold()))
    if not user or not user.password_hash:
        raise Unauthorized
    try:
        hasher.verify(user.password_hash, data.password.get_secret_value())
    except VerificationError:
        raise Unauthorized from None
    return issue_token(user)


def create_eval_user(db: Session, data: EvalProfile) -> Token:
    profile = ProfileFields(city=data.city, diet=data.diet, allergens=data.allergens,
                            default_budget=data.budget)
    user = new_user(profile)
    db.add(user)
    db.flush()
    token = issue_token(user, timedelta(days=14))
    db.commit()
    return token


def update_profile(db: Session, user: User, patch: ProfileUpdate) -> User:
    db.refresh(user, with_for_update=True)
    if patch.city and patch.city != user.city:
        user.lat, user.lng = CENTROIDS[patch.city]
        user.address = None
    for field, value in patch.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    if db.is_modified(user):
        user.profile_version += 1
    db.commit()
    return user
