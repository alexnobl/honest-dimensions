
from fastapi.testclient import TestClient

from app.core.security import verify_password
from app.database.session import get_db
from app.main import app
from app.modules.users.models import User


def test_register_user_successfully(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "alex@example.com",
                "password": "MySecurePassword123!",
            },
        )

        assert response.status_code == 201

        data = response.json()

        assert data["email"] == "alex@example.com"
        assert data["is_active"] is True
        assert "id" in data
        assert "password" not in data
        assert "password_hash" not in data

        user = db_session.query(User).filter_by(
            email="alex@example.com"
        ).first()

        assert user is not None
        assert verify_password(
            "MySecurePassword123!",
            user.password_hash,
        )

    finally:
        app.dependency_overrides.pop(get_db, None)


def test_register_user_rejects_duplicate_email(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        payload = {
            "email": "alex@example.com",
            "password": "MySecurePassword123!",
        }

        first_response = client.post(
            "/api/v1/auth/register",
            json=payload,
        )

        second_response = client.post(
            "/api/v1/auth/register",
            json=payload,
        )

        assert first_response.status_code == 201
        assert second_response.status_code == 409

    finally:
        app.dependency_overrides.pop(get_db, None)


def test_register_user_rejects_invalid_email(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "invalid-email",
                "password": "MySecurePassword123!",
            },
        )

        assert response.status_code == 422

    finally:
        app.dependency_overrides.pop(get_db, None)


def test_register_user_rejects_short_password(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "alex@example.com",
                "password": "short",
            },
        )

        assert response.status_code == 422

    finally:
        app.dependency_overrides.pop(get_db, None)
