import httpx

from core.config import Settings
from services.ai.base import PromptOptimizer
from services.ai.huggingface import HuggingFaceOptimizer
from services.ai.local import LocalOptimizer


def create_optimizer(settings: Settings) -> PromptOptimizer:
    if settings.ai_provider == "local":
        return LocalOptimizer(settings.local_model, settings.ai_max_tokens)
    return HuggingFaceOptimizer(
        client=httpx.AsyncClient(
            base_url=settings.hf_base_url, timeout=settings.hf_timeout_seconds
        ),
        model=settings.hf_model,
        token=settings.hf_token.get_secret_value(),
        max_tokens=settings.ai_max_tokens,
    )
