import pytest
from pydantic import ValidationError

from core.config import Settings

SECRET = "x" * 32


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("postgres://u:p%40ss@host/db", "postgresql+asyncpg://u:p%40ss@host/db"),
        ("postgresql://u:p@host:5432/db", "postgresql+asyncpg://u:p@host:5432/db"),
        (
            "postgresql://u:p@host/db?sslmode=require&channel_binding=require",
            "postgresql+asyncpg://u:p@host/db?ssl=require",
        ),
    ],
)
def test_database_url_is_converted_for_asyncpg(given: str, expected: str) -> None:
    assert Settings(database_url=given, jwt_secret_key=SECRET).database_url == expected


@pytest.mark.parametrize("secret", ["", "too-short"])
def test_weak_jwt_secrets_are_rejected(secret: str) -> None:
    with pytest.raises(ValidationError):
        Settings(database_url="postgresql://u:p@host/db", jwt_secret_key=secret)
