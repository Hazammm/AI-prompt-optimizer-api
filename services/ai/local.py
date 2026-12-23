import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from core.errors import AIUnavailableError
from schemas.prompt import OptimizationGoal, OptimizationResult
from services.ai.instructions import build_messages, parse_result

logger = logging.getLogger(__name__)


class LocalOptimizer:
    def __init__(self, model: str, max_tokens: int) -> None:
        self.model = model
        self._max_tokens = max_tokens
        self._pipeline: Any = None
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="local-ai")

    async def optimize(self, prompt: str, goal: OptimizationGoal) -> OptimizationResult:
        loop = asyncio.get_running_loop()
        text = await loop.run_in_executor(
            self._executor, self._generate, build_messages(prompt, goal)
        )
        return parse_result(text)

    async def close(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)

    def _generate(self, messages: list[dict[str, str]]) -> str:
        if self._pipeline is None:
            self._pipeline = self._load_pipeline()
        output = self._pipeline(
            messages,
            max_new_tokens=self._max_tokens,
            do_sample=False,
            return_full_text=False,
        )
        return output[0]["generated_text"]

    def _load_pipeline(self) -> Any:
        try:
            from transformers import pipeline

            return pipeline("text-generation", model=self.model)
        except ImportError as exc:
            raise AIUnavailableError(
                "Local AI packages are missing, install requirements-local-ai.txt"
            ) from exc
        except OSError as exc:
            logger.warning("Could not load local model %s: %s", self.model, exc)
            raise AIUnavailableError("The local AI model could not be loaded") from exc
