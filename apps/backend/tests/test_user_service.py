
import pytest

from app.core.security import verify_password
from app.modules.users.models import User
from app.modules.users.services import (
    UserAlreadyExistsError,
    register_user,
)


def test_register_user_successfully(db_session):
    user = register_user(
        db=db_session,
        email="alex@example.com",
        password="MySecurePassword123!",
    )

    assert user.id is not None
    assert user.email == "alex@example.com"
    assert user.is_active is True
    assert verify_password(
        "MySecurePassword123!",
        user.password_hash,
    )


def test_register_user_normalizes_email(db_session):
    user = register_user(
        db=db_session,
        email="  ALEX@EXAMPLE.COM  ",
        password="MySecurePassword123!",
    )

    assert user.email == "alex@example.com"


def test_register_user_rejects_duplicate_email(db_session):
    register_user(
        db=db_session,
        email="alex@example.com",
        password="MySecurePassword123!",
    )

    with pytest.raises(UserAlreadyExistsError):
        register_user(
            db=db_session,
            email="ALEX@EXAMPLE.COM",
            password="AnotherSecurePassword123!",
        )


def test_register_user_stores_hash_not_plaintext(db_session):
    password = "MySecurePassword123!"

    user = register_user(
        db=db_session,
        email="alex@example.com",
        password=password,
    )

    assert user.password_hash != password
    assert user.password_hash.startswith("$argon2id$")
