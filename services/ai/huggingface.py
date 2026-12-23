import asyncio
import logging
from typing import Any

import httpx

from core.errors import AIResponseError, AIUnavailableError
from schemas.prompt import OptimizationGoal, OptimizationResult
from services.ai.instructions import build_messages, parse_result

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 0.5
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class HuggingFaceOptimizer:
    def __init__(self, client: httpx.AsyncClient, model: str, token: str, max_tokens: int) -> None:
        self.model = model
        self._client = client
        self._token = token
        self._max_tokens = max_tokens

    async def optimize(self, prompt: str, goal: OptimizationGoal) -> OptimizationResult:
        if not self._token:
            raise AIUnavailableError("HF_TOKEN is not configured")
        response = await self._send(
            {
                "model": self.model,
                "messages": build_messages(prompt, goal),
                "max_tokens": self._max_tokens,
                "reasoning_effort": "none",
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {
                        "name": "optimization_result",
                        "schema": OptimizationResult.model_json_schema(),
                    },
                },
            }
        )
        try:
            content = response.json()["choices"][0]["message"]["content"]
        except (ValueError, LookupError, TypeError) as exc:
            raise AIResponseError from exc
        if not isinstance(content, str):
            raise AIResponseError
        return parse_result(content)

    async def close(self) -> None:
        await self._client.aclose()

    async def _send(self, payload: dict[str, Any]) -> httpx.Response:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                response = await self._client.post(
                    "chat/completions",
                    json=payload,
                    headers={"Authorization": f"Bearer {self._token}"},
                )
            except httpx.TimeoutException as exc:
                raise AIUnavailableError("The AI model took too long to respond") from exc
            except httpx.TransportError as exc:
                logger.warning("Hugging Face request failed on attempt %d: %r", attempt, exc)
            else:
                if response.is_success:
                    return response
                logger.warning(
                    "Hugging Face returned %d on attempt %d: %.500s",
                    response.status_code,
                    attempt,
                    response.text,
                )
                if response.status_code not in RETRYABLE_STATUS_CODES:
                    break
            if attempt < MAX_ATTEMPTS:
                await asyncio.sleep(RETRY_DELAY_SECONDS * 2 ** (attempt - 1))
        raise AIUnavailableError
