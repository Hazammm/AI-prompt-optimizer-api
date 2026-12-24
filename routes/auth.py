from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from core.security import create_access_token
from models import User
from routes.dependencies import CurrentUser, SessionDep
from schemas.auth import AccessToken, UserCreate, UserRead
from services.users import authenticate_user, register_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, session: SessionDep) -> User:
    return await register_user(session, payload)


@router.post("/login")
async def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], session: SessionDep
) -> AccessToken:
    user = await authenticate_user(session, form.username, form.password)
    return AccessToken(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserRead)
async def read_current_user(user: CurrentUser) -> User:
    return user
