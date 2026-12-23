import uuid
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from core.config import get_settings
from core.errors import UnauthorizedError

ALGORITHM = "HS256"
ISSUER = "ai-prompt-optimizer-api"

password_hasher = PasswordHash.recommended()
DUMMY_HASH = password_hasher.hash("unused-password")


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, hashed_password: str | None) -> bool:
    matches = password_hasher.verify(password, hashed_password or DUMMY_HASH)
    return matches and hashed_password is not None


def create_access_token(user_id: uuid.UUID) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "iss": ISSUER,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
    }
    return jwt.encode(claims, settings.jwt_secret_key.get_secret_value(), algorithm=ALGORITHM)


def read_access_token(token: str) -> uuid.UUID:
    try:
        claims = jwt.decode(
            token,
            get_settings().jwt_secret_key.get_secret_value(),
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            options={"require": ["sub", "iss", "exp"]},
        )
        return uuid.UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise UnauthorizedError from exc
