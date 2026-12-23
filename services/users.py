from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from core.errors import ConflictError, UnauthorizedError
from core.security import hash_password, verify_password
from models import User
from schemas.auth import UserCreate
from schemas.text import remove_null_characters


async def register_user(session: AsyncSession, payload: UserCreate) -> User:
    hashed_password = await run_in_threadpool(hash_password, payload.password)
    user = User(email=payload.email, hashed_password=hashed_password)
    session.add(user)
    try:
        await session.commit()
    except IntegrityError as exc:
        raise ConflictError("An account with this email already exists") from exc
    await session.refresh(user)
    return user


async def authenticate_user(session: AsyncSession, email: str, password: str) -> User:
    normalized_email = remove_null_characters(email).strip().lower()
    user = await session.scalar(select(User).where(User.email == normalized_email))
    hashed_password = user.hashed_password if user else None
    if not await run_in_threadpool(verify_password, password, hashed_password) or user is None:
        raise UnauthorizedError("Incorrect email or password")
    return user
