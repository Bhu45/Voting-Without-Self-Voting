"""Centralized, privacy-safe application logging configuration."""

from __future__ import annotations

import logging


def configure_logging() -> None:
    """Configure consistent console logging at SDD-defined levels."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
