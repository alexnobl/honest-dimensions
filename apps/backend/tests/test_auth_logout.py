
from fastapi.testclient import TestClient

from app.core.tokens import decode_token
from app.database.session import get_db
from app.main import app
from app.modules.refresh_tokens.models import RefreshToken
from app.modules.users.services import register_user


def test_logout_revokes_refresh_token(db_session):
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

        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "alex@example.com",
                "password": "MySecurePassword123!",
            },
        )

        assert login_response.status_code == 200

        refresh_token = login_response.json()["refresh_token"]
        payload = decode_token(refresh_token)

        logout_response = client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": refresh_token},
        )

        assert logout_response.status_code == 204

        token_record = db_session.query(RefreshToken).filter_by(
            jti=payload["jti"]
        ).one()

        assert token_record.revoked_at is not None

    finally:
        app.dependency_overrides.pop(get_db, None)


def test_logout_prevents_future_refresh(db_session):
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

        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "alex@example.com",
                "password": "MySecurePassword123!",
            },
        )

        refresh_token = login_response.json()["refresh_token"]

        logout_response = client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": refresh_token},
        )

        assert logout_response.status_code == 204

        refresh_response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )

        assert refresh_response.status_code == 401

    finally:
        app.dependency_overrides.pop(get_db, None)


def test_logout_rejects_invalid_token(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        response = client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": "invalid-token"},
        )

        assert response.status_code == 401

    finally:
        app.dependency_overrides.pop(get_db, None)


def test_logout_rejects_access_token(db_session):
    from app.core.tokens import create_access_token
    from app.modules.users.services import register_user

    user = register_user(
        db=db_session,
        email="alex@example.com",
        password="MySecurePassword123!",
    )

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        access_token = create_access_token(user.id)

        response = client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": access_token},
        )

        assert response.status_code == 401

    finally:
        app.dependency_overrides.pop(get_db, None)
