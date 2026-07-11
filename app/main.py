"""FastAPI application entry point for the voting system."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth import auth_router
from app.routes import router
from app.routes.admin import router as admin_router
from app.routes.bulletin import router as bulletin_router
from app.routes.voter import router as voter_router
from app.routes.status import router as status_router
from app.utils.logger import configure_logging

configure_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Record service lifecycle events; schema changes use Alembic migrations."""
    logger.info("application_started")
    yield
    logger.info("application_stopped")


app = FastAPI(
    title="Voting Without Self-Voting",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[],
    allow_credentials=False,
    allow_methods=[],
    allow_headers=[],
)
app.include_router(router)
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(voter_router)
app.include_router(bulletin_router)
app.include_router(status_router)


@app.get("/")
def health_check() -> dict[str, str]:
    """Return the service health state for deployment probes."""
    return {"status": "ok"}
