import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from models import Optimization
from routes.dependencies import CurrentUser, OptimizerDep, SessionDep, SettingsDep
from schemas.prompt import OptimizationCreate, OptimizationPage, OptimizationRead
from services import optimizations

router = APIRouter(prefix="/prompts", tags=["prompts"])


@router.post("/optimize", response_model=OptimizationRead, status_code=status.HTTP_201_CREATED)
async def optimize_prompt(
    payload: OptimizationCreate,
    user: CurrentUser,
    session: SessionDep,
    optimizer: OptimizerDep,
    settings: SettingsDep,
) -> Optimization:
    return await optimizations.create_optimization(
        session, optimizer, user.id, payload, settings.daily_optimization_limit
    )


@router.get("")
async def list_optimizations(
    user: CurrentUser,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> OptimizationPage:
    items, total = await optimizations.list_optimizations(session, user.id, limit, offset)
    return OptimizationPage(
        items=[OptimizationRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{optimization_id}", response_model=OptimizationRead)
async def read_optimization(
    optimization_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> Optimization:
    return await optimizations.get_optimization(session, user.id, optimization_id)


@router.delete("/{optimization_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_optimization(
    optimization_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> None:
    await optimizations.delete_optimization(session, user.id, optimization_id)
