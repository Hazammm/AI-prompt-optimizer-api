from typing import Protocol

from schemas.prompt import OptimizationGoal, OptimizationResult


class PromptOptimizer(Protocol):
    model: str

    async def optimize(self, prompt: str, goal: OptimizationGoal) -> OptimizationResult: ...

    async def close(self) -> None: ...
