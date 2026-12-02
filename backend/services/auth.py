import hmac
import os
import secrets
import time

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

security = HTTPBearer(auto_error=False)
active_tokens: dict[str, float] = {}
TOKEN_LIFETIME_SECONDS = 12 * 60 * 60


def authenticate(username: str, password: str) -> str:
    expected_username = os.getenv("FIN_GUARD_USERNAME", "")
    expected_password = os.getenv("FIN_GUARD_PASSWORD", "")
    if not expected_username or not expected_password:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Login is not configured. Set FIN_GUARD_USERNAME and FIN_GUARD_PASSWORD.",
        )
    if not (
        hmac.compare_digest(username, expected_username)
        and hmac.compare_digest(password, expected_password)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )
    token = secrets.token_urlsafe(32)
    active_tokens[token] = time.time() + TOKEN_LIFETIME_SECONDS
    return token


def require_auth(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> str:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Please log in to continue.",
        )
    expires_at = active_tokens.get(credentials.credentials)
    if expires_at is None or expires_at < time.time():
        active_tokens.pop(credentials.credentials, None)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session is invalid or expired. Please log in again.",
        )
    return credentials.credentials
