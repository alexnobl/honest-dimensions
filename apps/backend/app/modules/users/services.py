
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.modules.users.models import User


class UserAlreadyExistsError(Exception):
    """Raised when an account with the email already exists."""


def register_user(
    db: Session,
    email: str,
    password: str,
) -> User:
    """
    Register a new user account.
    """

    normalized_email = email.strip().lower()

    # Check whether the email is already registered.
    existing_user = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    if existing_user:
        raise UserAlreadyExistsError(
            "An account with this email already exists."
        )

    # Hash the password before storing it.
    user = User(
        email=normalized_email,
        password_hash=hash_password(password),
    )

    db.add(user)

    try:
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()

        # Handle a possible concurrent registration attempt.
        existing_user = db.scalar(
            select(User).where(User.email == normalized_email)
        )

        if existing_user:
            raise UserAlreadyExistsError(
                "An account with this email already exists."
            )

        raise

    return user
