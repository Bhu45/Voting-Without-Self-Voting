"""Application configuration loaded from .env and environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(override=False)
load_dotenv(dotenv_path=ROOT_DIR / ".env.example", override=False)


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime configuration defined by the Software Design Document."""

    db_url: str
    admin_private_key: str | None
    tor_socks_port: int
    tor_control_port: int


def _required(name: str) -> str:
    """Return a required configuration value from .env, .env.example, or the environment."""
    value = os.getenv(name)
    if not value:
        raise ValueError(f"{name} must be configured")
    return value


def get_settings() -> Settings:
    """Build settings using the SDD-defined environment variable names."""
    socks_port = _required("TOR_SOCKS_PORT")
    control_port = _required("TOR_CONTROL_PORT")

    return Settings(
        db_url=_required("DB_URL"),
        admin_private_key=os.getenv("ADMIN_PRIVATE_KEY") or None,
        tor_socks_port=int(socks_port),
        tor_control_port=int(control_port),
    )


settings = get_settings()
