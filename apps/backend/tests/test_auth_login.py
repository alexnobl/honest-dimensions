
from fastapi.testclient import TestClient

from app.database.session import get_db
from app.main import app
from app.modules.refresh_tokens.models import RefreshToken
from app.modules.users.services import register_user


def test_login_successfully(db_session):
    register_user(
        db=db_session,
        email="alex@example.com",
        password="MySecurePassword123!",
    )

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "alex@example.com",
                "password": "MySecurePassword123!",
            },
        )

        assert response.status_code == 200

        data = response.json()

        assert data["token_type"] == "bearer"
        assert data["expires_in"] == 900
        assert data["access_token"]
        assert data["refresh_token"]

        token_record = db_session.query(RefreshToken).first()

        assert token_record is not None
        assert token_record.user_id is not None
        assert token_record.jti is not None
        assert token_record.revoked_at is None

    finally:
        app.dependency_overrides.pop(get_db, None)


def test_login_rejects_wrong_password(db_session):
    register_user(
        db=db_session,
        email="alex@example.com",
        password="MySecurePassword123!",
    )

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "alex@example.com",
                "password": "WrongPassword123!",
            },
        )

        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid email or password."

    finally:
        app.dependency_overrides.pop(get_db, None)


def test_login_rejects_unknown_email(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "unknown@example.com",
                "password": "MySecurePassword123!",
            },
        )

        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid email or password."

    finally:
        app.dependency_overrides.pop(get_db, None)


def test_login_rejects_inactive_user(db_session):
    user = register_user(
        db=db_session,
        email="alex@example.com",
        password="MySecurePassword123!",
    )

    user.is_active = False
    db_session.flush()

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "alex@example.com",
                "password": "MySecurePassword123!",
            },
        )

        assert response.status_code == 401

    finally:
        app.dependency_overrides.pop(get_db, None)
