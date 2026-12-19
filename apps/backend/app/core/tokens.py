
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt

from app.core.config import settings


def create_token(
    user_id: uuid.UUID,
    token_type: str,
    expires_delta: timedelta,
) -> str:
    now = datetime.now(timezone.utc)

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
        "jti": str(uuid.uuid4()),
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def create_access_token(user_id: uuid.UUID) -> str:
    expires_delta = timedelta(
        minutes=settings.access_token_expire_minutes
    )

    return create_token(
        user_id=user_id,
        token_type="access",
        expires_delta=expires_delta,
    )


def create_refresh_token(user_id: uuid.UUID) -> str:
    expires_delta = timedelta(
        days=settings.refresh_token_expire_days
    )

    return create_token(
        user_id=user_id,
        token_type="refresh",
        expires_delta=expires_delta,
    )


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "type", "exp", "iat", "jti"]},
    )
