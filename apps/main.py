from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from core.config import get_settings
from core.error_handlers import register_error_handlers
from database.session import get_engine
from routes import auth, health, prompts
from services.ai.factory import create_optimizer


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.optimizer = create_optimizer(get_settings())
    yield
    await app.state.optimizer.close()
    await get_engine().dispose()


app = FastAPI(title="AI Prompt Optimizer API", version="1.0.0", lifespan=lifespan)

register_error_handlers(app)
app.include_router(health.router)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(prompts.router, prefix="/api/v1")


@app.get("/", tags=["health"])
async def home() -> dict[str, str]:
    return {"message": "AI Prompt Optimizer API running"}
