
from app.core.security import hash_password, verify_password


def test_hash_password_returns_argon2id_hash():
    password = "MySecretPassword123"

    hashed_password = hash_password(password)

    assert hashed_password.startswith("$argon2id$")


def test_verify_password_with_correct_password():
    password = "MySecretPassword123"
    hashed_password = hash_password(password)

    assert verify_password(password, hashed_password) is True


def test_verify_password_with_incorrect_password():
    hashed_password = hash_password("MySecretPassword123")

    assert verify_password("WrongPassword123", hashed_password) is False


def test_same_password_generates_different_hashes():
    password = "MySecretPassword123"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash


def test_verify_password_with_invalid_hash():
    assert verify_password(
        "MySecretPassword123",
        "this-is-not-a-valid-argon2-hash",
    ) is False
