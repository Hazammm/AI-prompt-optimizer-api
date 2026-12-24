from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import Settings, get_settings
from core.errors import UnauthorizedError
from core.security import read_access_token
from database.session import get_session
from models import User
from services.ai.base import PromptOptimizer

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

SessionDep = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_optimizer(request: Request) -> PromptOptimizer:
    return request.app.state.optimizer


async def get_current_user(
    session: SessionDep, token: Annotated[str, Depends(oauth2_scheme)]
) -> User:
    user = await session.get(User, read_access_token(token))
    if user is None:
        raise UnauthorizedError
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
OptimizerDep = Annotated[PromptOptimizer, Depends(get_optimizer)]
