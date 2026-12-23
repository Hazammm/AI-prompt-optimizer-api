import sys
from types import SimpleNamespace
from typing import Any

import pytest

from core.errors import AIUnavailableError
from schemas.prompt import OptimizationGoal
from services.ai.local import LocalOptimizer
from tests.fakes import RESULT


async def test_loads_the_model_once_and_parses_its_output(monkeypatch: pytest.MonkeyPatch) -> None:
    loaded_models: list[str] = []

    def pipeline(task: str, model: str) -> Any:
        loaded_models.append(model)
        return lambda messages, **options: [{"generated_text": RESULT.model_dump_json()}]

    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(pipeline=pipeline))
    optimizer = LocalOptimizer("org/model", max_tokens=100)

    for _ in range(2):
        assert await optimizer.optimize("hi", OptimizationGoal.CLARITY) == RESULT
    await optimizer.close()

    assert loaded_models == ["org/model"]


async def test_missing_packages_are_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "transformers", None)

    with pytest.raises(AIUnavailableError, match="requirements-local-ai.txt"):
        await LocalOptimizer("org/model", max_tokens=100).optimize("hi", OptimizationGoal.CLARITY)


async def test_download_failures_are_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    def pipeline(task: str, model: str) -> Any:
        raise OSError("no such model")

    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(pipeline=pipeline))

    with pytest.raises(AIUnavailableError, match="could not be loaded"):
        await LocalOptimizer("org/model", max_tokens=100).optimize("hi", OptimizationGoal.CLARITY)
