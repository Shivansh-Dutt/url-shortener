from auth import create_access_token, get_user_id_from_token
from database import get_connection
from users import (
    authenticate_user,
    create_user,
    get_user_by_id,
    hash_password,
    verify_password,
)


def test_password_hashing():
    password = "StrongPass123"

    hashed_password = hash_password(password)

    # Original password should not be stored
    assert hashed_password != password

    # Correct password should verify
    assert verify_password(password, hashed_password)

    # Incorrect password should fail
    assert not verify_password("WrongPassword123", hashed_password)


def test_password_hashes_are_unique():
    password = "StrongPass123"

    hash1 = hash_password(password)
    hash2 = hash_password(password)

    # Argon2 generates different salted hashes
    assert hash1 != hash2

    # Both hashes should verify the same password
    assert verify_password(password, hash1)
    assert verify_password(password, hash2)

def test_authenticate_user():
    connection, cursor = get_connection()

    try:
        password = "StrongPass123"
        hashed_password = hash_password(password)

        create_user(
            "Test User",
            "auth@example.com",
            hashed_password,
            cursor,
            connection
        )

        # Correct credentials
        user = authenticate_user("auth@example.com", password, cursor)
        assert user is not None
        assert user[2] == "auth@example.com"

        # Wrong password
        user = authenticate_user("auth@example.com", "WrongPass123", cursor)
        assert user is None

        # Unknown email
        user = authenticate_user("unknown@example.com", password, cursor)
        assert user is None

    finally:
        connection.close()
        
def test_jwt_token_generation_and_verification():
    user_id = 123

    token = create_access_token(user_id)

    assert isinstance(token, str)

    decoded_user_id = get_user_id_from_token(token)

    assert decoded_user_id == user_id


def test_invalid_jwt_token():
    decoded_user_id = get_user_id_from_token("invalid.token.value")

    assert decoded_user_id is None
    
def test_get_user_by_id():
    connection, cursor = get_connection()

    try:
        hashed_password = hash_password("StrongPass123")

        user = create_user(
            "Test User",
            "userid@example.com",
            hashed_password,
            cursor,
            connection
        )

        user_id = user[0]

        fetched_user = get_user_by_id(user_id, cursor)

        assert fetched_user is not None
        assert fetched_user[0] == user_id
        assert fetched_user[1] == "Test User"
        assert fetched_user[2] == "userid@example.com"

        # Non-existent user
        assert get_user_by_id(999999, cursor) is None

    finally:
        connection.close()