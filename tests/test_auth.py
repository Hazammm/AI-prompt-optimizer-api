import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from httpx import AsyncClient

from core.config import get_settings
from core.security import ALGORITHM, ISSUER, create_access_token
from tests.conftest import PASSWORD, LoginAs

CREDENTIALS = {"email": "Ada@Example.com", "password": PASSWORD}


async def test_register_returns_user_without_password(client: AsyncClient) -> None:
    response = await client.post("/api/v1/auth/register", json=CREDENTIALS)

    assert response.status_code == 201
    assert response.json()["email"] == "ada@example.com"
    assert set(response.json()) == {"id", "email", "created_at"}


async def test_register_rejects_duplicate_email_in_any_case(client: AsyncClient) -> None:
    await client.post("/api/v1/auth/register", json=CREDENTIALS)

    response = await client.post(
        "/api/v1/auth/register", json=CREDENTIALS | {"email": "ADA@example.com"}
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


async def test_validation_errors_do_not_echo_the_password(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register", json={"email": "ada@example.com", "password": "short"}
    )

    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "body.password"
    assert '"short"' not in response.text


async def test_login_gives_access_to_current_user(client: AsyncClient, login_as: LoginAs) -> None:
    headers = await login_as("ada@example.com")

    response = await client.get("/api/v1/auth/me", headers=headers)

    assert response.status_code == 200
    assert response.json()["email"] == "ada@example.com"


@pytest.mark.parametrize(
    ("username", "password"),
    [("ada@example.com", "wrong-password"), ("nobody@example.com", PASSWORD), ("\x00", PASSWORD)],
)
async def test_login_rejects_bad_credentials(
    client: AsyncClient, username: str, password: str
) -> None:
    await client.post("/api/v1/auth/register", json=CREDENTIALS)

    response = await client.post(
        "/api/v1/auth/login", data={"username": username, "password": password}
    )

    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Incorrect email or password"


def expired_token() -> str:
    past = datetime.now(UTC) - timedelta(minutes=1)
    claims = {"sub": str(uuid.uuid4()), "iss": ISSUER, "exp": past}
    return jwt.encode(claims, get_settings().jwt_secret_key.get_secret_value(), ALGORITHM)


@pytest.mark.parametrize(
    "make_token", [lambda: "garbage", expired_token, lambda: create_access_token(uuid.uuid4())]
)
async def test_protected_route_rejects_invalid_tokens(client: AsyncClient, make_token) -> None:
    response = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {make_token()}"}
    )

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


async def test_protected_route_requires_a_token(client: AsyncClient) -> None:
    response = await client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"
