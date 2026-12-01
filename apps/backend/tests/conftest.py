import pytest

from sqlalchemy.orm import sessionmaker

from app.database.session import engine

# Register all SQLAlchemy models before tests configure ORM relationships.
import app.database.models


@pytest.fixture
def db_session():
    connection = engine.connect()
    transaction = connection.begin()

    TestingSessionLocal = sessionmaker(
        bind=connection,
        autoflush=False,
        autocommit=False,
        join_transaction_mode="create_savepoint",
    )

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()