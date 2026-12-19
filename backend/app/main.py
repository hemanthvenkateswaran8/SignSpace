"""SignSpace FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.routes import health_router, sessions_router, tts_router, users_router
from .core.config import get_settings
from .core.errors import SignSpaceError
from .core.logging import get_logger
from .services.database import close_database
from .services.registry import Services
from .websocket import router as websocket_router

logger = get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s %s (%s)", settings.project_name, settings.version, settings.environment)
    app.state.services = Services.build(settings)
    yield
    close_database()


app = FastAPI(
    title=settings.project_name,
    description="Real-time ASL + ISL sign language translation backend",
    version=settings.version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(SignSpaceError)
async def signspace_error_handler(request: Request, exc: SignSpaceError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.code,
            "message": exc.message,
            "retryable": exc.retryable,
            "details": exc.details,
        },
    )


@app.get("/", tags=["system"])
def root() -> dict:
    return {
        "name": settings.project_name,
        "tagline": "Breaking Communication Barriers",
        "version": settings.version,
        "docs": "/docs",
        "api": settings.api_prefix,
    }


app.include_router(health_router, prefix=settings.api_prefix)
app.include_router(sessions_router, prefix=settings.api_prefix)
app.include_router(users_router, prefix=settings.api_prefix)
app.include_router(tts_router, prefix=settings.api_prefix)
app.include_router(websocket_router)
