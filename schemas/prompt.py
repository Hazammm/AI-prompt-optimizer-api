import uuid
from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from schemas.text import Score, StoredText


class OptimizationGoal(StrEnum):
    CLARITY = "clarity"
    CONCISE = "concise"
    DETAILED = "detailed"
    CODING = "coding"
    CREATIVE = "creative"


class PromptChange(BaseModel):
    change: StoredText
    reason: StoredText


class OptimizationResult(BaseModel):
    optimized_prompt: StoredText
    changes: list[PromptChange]
    original_score: Score
    optimized_score: Score


class OptimizationCreate(BaseModel):
    prompt: Annotated[StoredText, Field(max_length=4000)]
    goal: OptimizationGoal = OptimizationGoal.CLARITY


class OptimizationRead(OptimizationResult):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    goal: OptimizationGoal
    original_prompt: str
    model: str
    created_at: datetime


class OptimizationPage(BaseModel):
    items: list[OptimizationRead]
    total: int
    limit: int
    offset: int
