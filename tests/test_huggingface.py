import json
from collections.abc import Callable

import httpx
import pytest

from core.errors import AIResponseError, AIUnavailableError
from schemas.prompt import OptimizationGoal
from services.ai import huggingface
from services.ai.huggingface import MAX_ATTEMPTS, HuggingFaceOptimizer
from tests.fakes import RESULT

SUCCESS = {"choices": [{"message": {"content": RESULT.model_dump_json()}}]}


@pytest.fixture(autouse=True)
def no_retry_delay(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(huggingface, "RETRY_DELAY_SECONDS", 0)


def make_optimizer(
    handler: Callable[[httpx.Request], httpx.Response], token: str = "test-token"
) -> HuggingFaceOptimizer:
    client = httpx.AsyncClient(
        base_url="https://ai.test/v1", transport=httpx.MockTransport(handler)
    )
    return HuggingFaceOptimizer(client, model="org/model", token=token, max_tokens=100)


async def test_sends_an_authenticated_structured_request() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=SUCCESS)

    result = await make_optimizer(handler).optimize("hi", OptimizationGoal.CLARITY)

    assert result == RESULT
    assert str(requests[0].url) == "https://ai.test/v1/chat/completions"
    assert requests[0].headers["Authorization"] == "Bearer test-token"
    body = json.loads(requests[0].content)
    assert body["model"] == "org/model"
    assert body["response_format"]["type"] == "json_schema"


async def test_missing_token_fails_before_any_request() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("No request should be sent")

    with pytest.raises(AIUnavailableError, match="HF_TOKEN"):
        await make_optimizer(handler, token="").optimize("hi", OptimizationGoal.CLARITY)


async def test_retries_temporary_failures() -> None:
    responses = [httpx.Response(503), httpx.Response(429), httpx.Response(200, json=SUCCESS)]

    optimizer = make_optimizer(lambda request: responses.pop(0))

    assert await optimizer.optimize("hi", OptimizationGoal.CLARITY) == RESULT


@pytest.mark.parametrize(("status_code", "expected_calls"), [(503, MAX_ATTEMPTS), (401, 1)])
async def test_gives_up_with_a_clear_error(status_code: int, expected_calls: int) -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(status_code)

    with pytest.raises(AIUnavailableError):
        await make_optimizer(handler).optimize("hi", OptimizationGoal.CLARITY)
    assert calls == expected_calls


async def test_timeouts_are_not_retried() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ReadTimeout("slow", request=request)

    with pytest.raises(AIUnavailableError, match="too long"):
        await make_optimizer(handler).optimize("hi", OptimizationGoal.CLARITY)
    assert calls == 1


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, text="not json"),
        httpx.Response(200, json={"choices": []}),
        httpx.Response(200, json={"choices": [{"message": {"content": None}}]}),
        httpx.Response(200, json={"choices": [{"message": {"content": [{"text": "{}"}]}}]}),
    ],
)
async def test_unusable_responses_are_reported(response: httpx.Response) -> None:
    with pytest.raises(AIResponseError):
        await make_optimizer(lambda request: response).optimize("hi", OptimizationGoal.CLARITY)
