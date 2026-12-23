import uuid
from collections.abc import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.errors import NotFoundError
from models import Optimization
from schemas.prompt import OptimizationCreate
from services.ai.base import PromptOptimizer
from services.daily_usage import release_usage, reserve_usage


async def create_optimization(
    session: AsyncSession,
    optimizer: PromptOptimizer,
    user_id: uuid.UUID,
    payload: OptimizationCreate,
    daily_limit: int,
) -> Optimization:
    day = await reserve_usage(session, user_id, daily_limit)
    try:
        result = await optimizer.optimize(payload.prompt, payload.goal)
    except Exception:
        await release_usage(session, user_id, day)
        raise
    optimization = Optimization(
        user_id=user_id,
        goal=payload.goal,
        original_prompt=payload.prompt,
        model=optimizer.model,
        **result.model_dump(),
    )
    session.add(optimization)
    await session.commit()
    await session.refresh(optimization)
    return optimization


async def list_optimizations(
    session: AsyncSession, user_id: uuid.UUID, limit: int, offset: int
) -> tuple[Sequence[Optimization], int]:
    owned = Optimization.user_id == user_id
    total = await session.scalar(select(func.count()).select_from(Optimization).where(owned))
    items = await session.scalars(
        select(Optimization)
        .where(owned)
        .order_by(Optimization.created_at.desc(), Optimization.id)
        .limit(limit)
        .offset(offset)
    )
    return items.all(), total or 0


async def get_optimization(
    session: AsyncSession, user_id: uuid.UUID, optimization_id: uuid.UUID
) -> Optimization:
    optimization = await session.scalar(
        select(Optimization).where(
            Optimization.id == optimization_id, Optimization.user_id == user_id
        )
    )
    if optimization is None:
        raise NotFoundError("Optimization not found")
    return optimization


async def delete_optimization(
    session: AsyncSession, user_id: uuid.UUID, optimization_id: uuid.UUID
) -> None:
    deleted_id = await session.scalar(
        delete(Optimization)
        .where(Optimization.id == optimization_id, Optimization.user_id == user_id)
        .returning(Optimization.id)
    )
    await session.commit()
    if deleted_id is None:
        raise NotFoundError("Optimization not found")
