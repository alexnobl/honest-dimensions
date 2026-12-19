
from fastapi.testclient import TestClient

from app.core.tokens import create_access_token, decode_token
from app.database.session import get_db
from app.main import app
from app.modules.refresh_tokens.models import RefreshToken
from app.modules.users.services import register_user


def test_refresh_token_rotates_successfully(db_session):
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

        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "alex@example.com",
                "password": "MySecurePassword123!",
            },
        )

        assert login_response.status_code == 200

        old_refresh_token = login_response.json()["refresh_token"]
        old_payload = decode_token(old_refresh_token)

        refresh_response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": old_refresh_token},
        )

        assert refresh_response.status_code == 200

        data = refresh_response.json()

        assert data["access_token"]
        assert data["refresh_token"]
        assert data["refresh_token"] != old_refresh_token

        new_payload = decode_token(data["refresh_token"])

        old_record = db_session.query(RefreshToken).filter_by(
            jti=old_payload["jti"]
        ).one()

        new_record = db_session.query(RefreshToken).filter_by(
            jti=new_payload["jti"]
        ).one()

        assert old_record.revoked_at is not None
        assert new_record.revoked_at is None
        assert old_record.family_id == new_record.family_id
        assert new_record.user_id == user.id

    finally:
        app.dependency_overrides.pop(get_db, None)


def test_reusing_refresh_token_revokes_entire_family(db_session):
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

        old_refresh_token = login_response.json()["refresh_token"]
        old_payload = decode_token(old_refresh_token)

        first_refresh = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": old_refresh_token},
        )

        assert first_refresh.status_code == 200

        new_refresh_token = first_refresh.json()["refresh_token"]

        second_refresh = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": old_refresh_token},
        )

        assert second_refresh.status_code == 401

        old_record = db_session.query(RefreshToken).filter_by(
            jti=old_payload["jti"]
        ).one()

        family_records = db_session.query(RefreshToken).filter_by(
            family_id=old_record.family_id
        ).all()

        assert len(family_records) == 2
        assert all(
            record.revoked_at is not None
            for record in family_records
        )

        # The replacement token must also be unusable.
        family_reuse_response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": new_refresh_token},
        )

        assert family_reuse_response.status_code == 401

    finally:
        app.dependency_overrides.pop(get_db, None)


def test_refresh_rejects_invalid_token(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "not-a-valid-token"},
        )

        assert response.status_code == 401

    finally:
        app.dependency_overrides.pop(get_db, None)


def test_refresh_rejects_access_token(db_session):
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
            "/api/v1/auth/refresh",
            json={"refresh_token": access_token},
        )

        assert response.status_code == 401

    finally:
        app.dependency_overrides.pop(get_db, None)
