import uuid
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from core.errors import DailyLimitError
from models import DailyUsage


async def reserve_usage(session: AsyncSession, user_id: uuid.UUID, limit: int) -> date:
    now = datetime.now(UTC)
    today = now.date()
    statement = (
        insert(DailyUsage)
        .values(user_id=user_id, day=today, count=1)
        .on_conflict_do_update(
            index_elements=[DailyUsage.user_id, DailyUsage.day],
            set_={"count": DailyUsage.count + 1},
            where=DailyUsage.count < limit,
        )
        .returning(DailyUsage.count)
    )
    count = await session.scalar(statement)
    await session.commit()
    if count is None:
        midnight = datetime.combine(today + timedelta(days=1), time.min, UTC)
        raise DailyLimitError(int((midnight - now).total_seconds()) + 1)
    return today


async def release_usage(session: AsyncSession, user_id: uuid.UUID, day: date) -> None:
    await session.execute(
        update(DailyUsage)
        .where(DailyUsage.user_id == user_id, DailyUsage.day == day)
        .values(count=DailyUsage.count - 1)
    )
    await session.commit()
