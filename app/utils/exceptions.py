"""Domain exceptions translated to documented HTTP error responses by routes."""

from __future__ import annotations


class DomainError(Exception):
    """Base class for expected business-rule failures."""


class ConflictError(DomainError):
    """Raised when a requested state change conflicts with current state."""


class NotFoundError(DomainError):
    """Raised when a requested domain record does not exist."""


class StorageError(DomainError):
    """Raised when persistent append-only storage cannot accept an entry."""
