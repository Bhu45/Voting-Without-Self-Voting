"""JWT authentication and predefined MVP administrator verification."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings
from app.schemas import LoginRequest, TokenResponse

auth_router = APIRouter()
_bearer_scheme = HTTPBearer(auto_error=False)
_ADMIN_USERNAME = "admin"
_ADMIN_ROLE = "admin"
_ADMIN_PASSWORD_HASH = b"$2b$12$fq1pNyNWqHDnTCebMUygE.B.yVKXynRsqkkk8uy2iCaLbqg6vOgr."
_TOKEN_LIFETIME = timedelta(hours=1)

def _signing_key() -> str:
    """Return the SDD-defined key used exclusively for JWT signing."""
    if settings.admin_private_key is None:
        raise RuntimeError("ADMIN_PRIVATE_KEY must be configured for JWT signing")
    return settings.admin_private_key


def authenticate_user(username: str, password: str) -> bool:
    if username != _ADMIN_USERNAME:
        return False
    return bcrypt.checkpw(password.encode("utf-8"), _ADMIN_PASSWORD_HASH)


def issue_token(username: str, role: str) -> str:
    """Issue a signed JWT containing the authenticated account role and expiry."""
    now = datetime.now(timezone.utc)
    payload = {"sub": username, "role": role, "iat": now, "exp": now + _TOKEN_LIFETIME}
    return jwt.encode(payload, _signing_key(), algorithm="HS256")


def verify_token(token: str) -> dict[str, Any]:
    """Verify and decode a JWT signed by the configured administrator key."""
    try:
        return jwt.decode(token, _signing_key(), algorithms=["HS256"])
    except jwt.PyJWTError as error:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token") from error


def require_admin(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme)) -> dict[str, Any]:
    """Require a valid bearer JWT carrying the administrator role."""
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    payload = verify_token(credentials.credentials)
    if payload.get("role") != _ADMIN_ROLE:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator role required")
    return payload


def require_authenticated(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme)) -> dict[str, Any]:
    """Require a valid bearer JWT for endpoints available to authenticated users."""
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return verify_token(credentials.credentials)


@auth_router.post("/login", response_model=TokenResponse)
def login(credentials: LoginRequest) -> TokenResponse:
    """Authenticate the predefined administrator and return a bearer token."""
    if not authenticate_user(credentials.username, credentials.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return TokenResponse(token=issue_token(_ADMIN_USERNAME, _ADMIN_ROLE))
