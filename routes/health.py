from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from core.errors import DatabaseUnavailableError
from routes.dependencies import SessionDep

router = APIRouter(tags=["health"])


@router.get("/health")
async def check_health(session: SessionDep) -> dict[str, str]:
    try:
        await session.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError) as exc:
        raise DatabaseUnavailableError from exc
    return {"status": "ok", "database": "ok"}
