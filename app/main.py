from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI, Request
import uvicorn as uvicorn
from core.redis import close_redis_client
from core.config import SETTINGS
from core.database import engine, async_engine
from core.log_config import LOG_CONFIG
from fastapi.templating import Jinja2Templates
from starlette.responses import HTMLResponse
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from ai_language_tutor.domain.admin import setup_admin
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from api.router import router as api_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    await close_redis_client()
    engine.dispose()
    await async_engine.dispose()


app = FastAPI(
    title="ai-language-tutor",
    version=SETTINGS.VERSION,
    docs_url="/docs" if SETTINGS.DEBUG else None,
    openapi_url="/docs.json" if SETTINGS.DEBUG else None,
    lifespan=lifespan,
    middleware=[
        Middleware(
            CORSMiddleware,
            allow_origins=SETTINGS.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        ),
        Middleware(
            ProxyHeadersMiddleware,
            trusted_hosts=["*"],
        ),
    ],
)

templates = Jinja2Templates(directory="templates")


@app.get("/")
async def homepage(request: Request) -> HTMLResponse:
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(api_router)

setup_admin(app)


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        log_config=LOG_CONFIG,
        host=SETTINGS.HOSTNAME,
        port=SETTINGS.PORT,
        proxy_headers=True,
        workers=SETTINGS.WORKERS,
        timeout_graceful_shutdown=SETTINGS.GRACEFUL_SHUTDOWN_TIMEOUT,
    )
