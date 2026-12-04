
import pytest
from pydantic import ValidationError

from app.modules.users.schemas import (
    UserRegistrationRequest,
    UserResponse,
)


def test_valid_registration_request():
    request = UserRegistrationRequest(
        email="alex@example.com",
        password="MySecurePassword123!",
    )

    assert request.email == "alex@example.com"


def test_invalid_email_is_rejected():
    with pytest.raises(ValidationError):
        UserRegistrationRequest(
            email="invalid-email",
            password="MySecurePassword123!",
        )


def test_short_password_is_rejected():
    with pytest.raises(ValidationError):
        UserRegistrationRequest(
            email="alex@example.com",
            password="short",
        )


def test_user_response_excludes_password():
    response = UserResponse(
        id="123e4567-e89b-12d3-a456-426614174000",
        email="alex@example.com",
        is_active=True,
    )

    assert "password_hash" not in response.model_dump()
    assert "password" not in response.model_dump()
