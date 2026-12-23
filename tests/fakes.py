from schemas.prompt import OptimizationGoal, OptimizationResult, PromptChange

RESULT = OptimizationResult(
    optimized_prompt="Write a 200 word blog post about cats for new owners.",
    changes=[PromptChange(change="Added a length", reason="Sets a clear target")],
    original_score=35,
    optimized_score=88,
)


class FakeOptimizer:
    model = "fake-model"

    def __init__(self) -> None:
        self.error: Exception | None = None
        self.requests: list[tuple[str, OptimizationGoal]] = []

    async def optimize(self, prompt: str, goal: OptimizationGoal) -> OptimizationResult:
        self.requests.append((prompt, goal))
        if self.error:
            raise self.error
        return RESULT

    async def close(self) -> None:
        pass
