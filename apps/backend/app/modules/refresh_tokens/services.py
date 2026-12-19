
import uuid
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

import jwt

from app.core.tokens import decode_token, create_access_token, create_refresh_token
from app.modules.users.models import User
from app.modules.refresh_tokens.models import RefreshToken


class InvalidRefreshTokenError(Exception):
    """Raised when a refresh token is invalid or inactive."""


class RefreshTokenReuseError(Exception):
    """Raised when a revoked refresh token is reused."""


def store_refresh_token(
    db: Session,
    user_id: uuid.UUID,
    token: str,
    family_id: uuid.UUID | None = None,
) -> RefreshToken:
    """
    Store refresh-token metadata without storing the raw JWT.

    A new family is created for a new login session.
    During rotation, the existing family_id is reused.
    """

    payload = decode_token(token)

    if payload.get("type") != "refresh":
        raise ValueError("Only refresh tokens can be stored.")

    if payload.get("sub") != str(user_id):
        raise ValueError("Token user does not match the supplied user.")

    token_record = RefreshToken(
        user_id=user_id,
        jti=payload["jti"],
        family_id=family_id or uuid.uuid4(),
        expires_at=datetime.fromtimestamp(
            payload["exp"],
            tz=timezone.utc,
        ),
    )

    db.add(token_record)
    db.flush()

    return token_record



def rotate_refresh_token(db: Session, token: str) -> tuple[str, str]:
    """
    Validate and rotate a refresh token.

    Returns:
        (new_access_token, new_refresh_token)
    """

    try:
        payload = decode_token(token)
    except jwt.PyJWTError:
        raise InvalidRefreshTokenError("Invalid refresh token.")

    if payload.get("type") != "refresh":
        raise InvalidRefreshTokenError("Invalid refresh token.")

    try:
        user_id = uuid.UUID(payload["sub"])
    except (ValueError, TypeError, KeyError):
        raise InvalidRefreshTokenError("Invalid refresh token.")

    try:
        # Lock this token record so concurrent refresh requests
        # cannot both successfully rotate it.
        token_record = db.scalar(
            select(RefreshToken)
            .where(RefreshToken.jti == payload["jti"])
            .with_for_update()
        )

        if token_record is None:
            raise InvalidRefreshTokenError("Invalid refresh token.")

        if token_record.user_id != user_id:
            raise InvalidRefreshTokenError("Invalid refresh token.")

        if token_record.revoked_at is not None:
            # A previously revoked token was reused.
            # Revoke every still-active token in its family.
            now = datetime.now(timezone.utc)

            db.execute(
                update(RefreshToken)
                .where(
                    RefreshToken.family_id == token_record.family_id,
                    RefreshToken.revoked_at.is_(None),
                )
                .values(revoked_at=now)
            )

            db.commit()
            raise RefreshTokenReuseError(
                "Refresh token reuse detected. Session revoked."
            )

        if token_record.expires_at <= datetime.now(timezone.utc):
            raise InvalidRefreshTokenError("Invalid refresh token.")

        user = db.scalar(
            select(User).where(User.id == user_id)
        )

        if user is None or not user.is_active:
            raise InvalidRefreshTokenError("Invalid refresh token.")

        now = datetime.now(timezone.utc)

        # Revoke the old token.
        token_record.revoked_at = now

        # Generate replacement tokens.
        new_access_token = create_access_token(user_id)
        new_refresh_token = create_refresh_token(user_id)

        # Preserve the existing session family.
        store_refresh_token(
            db=db,
            user_id=user_id,
            token=new_refresh_token,
            family_id=token_record.family_id,
        )

        # Revoke old + insert new atomically.
        db.commit()

        return new_access_token, new_refresh_token

    except RefreshTokenReuseError:
        raise

    except InvalidRefreshTokenError:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise



def revoke_refresh_token(db: Session, token: str) -> None:
    """Revoke a refresh token during logout."""

    try:
        payload = decode_token(token)
    except jwt.PyJWTError:
        raise InvalidRefreshTokenError("Invalid refresh token.")

    if payload.get("type") != "refresh":
        raise InvalidRefreshTokenError("Invalid refresh token.")

    try:
        user_id = uuid.UUID(payload["sub"])
    except (ValueError, TypeError, KeyError):
        raise InvalidRefreshTokenError("Invalid refresh token.")

    token_record = db.scalar(
        select(RefreshToken)
        .where(RefreshToken.jti == payload["jti"])
        .with_for_update()
    )

    if (
        token_record is None
        or token_record.user_id != user_id
        or token_record.revoked_at is not None
        or token_record.expires_at <= datetime.now(timezone.utc)
    ):
        raise InvalidRefreshTokenError("Invalid refresh token.")

    token_record.revoked_at = datetime.now(timezone.utc)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
