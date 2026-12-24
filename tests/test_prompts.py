import asyncio
import uuid

import pytest
from httpx import AsyncClient

from core.errors import AIUnavailableError
from schemas.prompt import OptimizationGoal
from tests.conftest import Headers, LoginAs
from tests.fakes import RESULT, FakeOptimizer

URL = "/api/v1/prompts"
DAILY_LIMIT = 3


@pytest.fixture
async def headers(login_as: LoginAs) -> Headers:
    return await login_as("ada@example.com")


async def optimize(client: AsyncClient, headers: Headers, prompt: str = "write about cats"):
    return await client.post(f"{URL}/optimize", json={"prompt": prompt}, headers=headers)


async def test_optimize_returns_and_stores_the_result(
    client: AsyncClient, headers: Headers, optimizer: FakeOptimizer
) -> None:
    response = await client.post(
        f"{URL}/optimize",
        json={"prompt": " write about cats ", "goal": "creative"},
        headers=headers,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["original_prompt"] == "write about cats"
    assert body["model"] == "fake-model"
    assert RESULT.model_dump().items() <= body.items()
    assert optimizer.requests == [("write about cats", OptimizationGoal.CREATIVE)]
    stored = await client.get(f"{URL}/{body['id']}", headers=headers)
    assert stored.json() == body


@pytest.mark.parametrize(
    "payload",
    [{}, {"prompt": "   "}, {"prompt": "x" * 4001}, {"prompt": "hi", "goal": "unknown"}],
)
async def test_optimize_rejects_invalid_input(
    client: AsyncClient, headers: Headers, payload: dict[str, str]
) -> None:
    response = await client.post(f"{URL}/optimize", json=payload, headers=headers)

    assert response.status_code == 422


async def test_history_is_paginated_newest_first(client: AsyncClient, headers: Headers) -> None:
    for prompt in ("first", "second", "third"):
        await optimize(client, headers, prompt)

    response = await client.get(URL, params={"limit": 2, "offset": 0}, headers=headers)

    body = response.json()
    assert [item["original_prompt"] for item in body["items"]] == ["third", "second"]
    assert (body["total"], body["limit"], body["offset"]) == (3, 2, 0)


async def test_delete_removes_the_optimization(client: AsyncClient, headers: Headers) -> None:
    url = f"{URL}/{(await optimize(client, headers)).json()['id']}"

    assert (await client.delete(url, headers=headers)).status_code == 204
    assert (await client.get(url, headers=headers)).status_code == 404
    assert (await client.delete(url, headers=headers)).status_code == 404


async def test_users_cannot_reach_each_others_history(
    client: AsyncClient, headers: Headers, login_as: LoginAs
) -> None:
    url = f"{URL}/{(await optimize(client, headers)).json()['id']}"
    other = await login_as("grace@example.com")

    assert (await client.get(url, headers=other)).status_code == 404
    assert (await client.delete(url, headers=other)).status_code == 404
    assert (await client.get(URL, headers=other)).json()["total"] == 0
    assert (await client.get(url, headers=headers)).status_code == 200


async def test_daily_limit_survives_deleting_history(client: AsyncClient, headers: Headers) -> None:
    for _ in range(DAILY_LIMIT):
        created = await optimize(client, headers)
        await client.delete(f"{URL}/{created.json()['id']}", headers=headers)

    response = await optimize(client, headers)

    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0


async def test_daily_limit_holds_under_concurrent_requests(
    client: AsyncClient, headers: Headers
) -> None:
    responses = await asyncio.gather(*(optimize(client, headers) for _ in range(DAILY_LIMIT * 2)))

    statuses = sorted(response.status_code for response in responses)
    assert statuses == [201] * DAILY_LIMIT + [429] * DAILY_LIMIT


async def test_ai_failures_do_not_use_up_the_daily_limit(
    client: AsyncClient, headers: Headers, optimizer: FakeOptimizer
) -> None:
    optimizer.error = AIUnavailableError()
    for _ in range(DAILY_LIMIT + 1):
        response = await optimize(client, headers)
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "ai_unavailable"

    optimizer.error = None
    assert (await optimize(client, headers)).status_code == 201


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", f"{URL}/optimize"),
        ("GET", URL),
        ("GET", f"{URL}/{uuid.uuid4()}"),
        ("DELETE", f"{URL}/{uuid.uuid4()}"),
    ],
)
async def test_prompt_routes_require_login(client: AsyncClient, method: str, path: str) -> None:
    assert (await client.request(method, path)).status_code == 401
