
import hashlib

from database import create_table, get_connection
from models import (
    code_exists,
    create_short_url,
    generate_claim_token,
    generate_short_code,
    get_click_count,
    get_original_url,
    increment_click_count,
    save_guest_claim_token,
    get_guest_claim_by_token,
    claim_guest_url,
    generate_guest_session_token,
    get_guest_session_by_token,
    create_guest_session,
    migrate_guest_urls
)
from datetime import datetime, timedelta, timezone


# def test_generate_short_code():
#     code = generate_short_code()

#     assert len(code) == 6
#     assert code.isalnum()


# def test_create_short_url():
#     create_table()

#     connection, cursor = get_connection()

#     try:
#         code, user_id = create_short_url(
#             "https://www.amazon.in",
#             cursor,
#             connection
#         )

#         assert len(code) == 6
#         assert code_exists(code, cursor)

#         cursor.execute(
#             "SELECT original_url FROM urls WHERE short_code = %s",
#             (code,)
#         )

#         result = cursor.fetchone()

#         assert result[0] == "https://www.amazon.in"

#     finally:
#         connection.close()


# def test_multiple_urls():
#     create_table()

#     connection, cursor = get_connection()

#     try:
#         code1, user_id = create_short_url(
#             "https://google.com",
#             cursor,
#             connection
#         )

#         code2, user_id = create_short_url(
#             "https://github.com",
#             cursor,
#             connection
#         )

#         assert code1 != code2

#     finally:
#         connection.close()


# def test_get_original_url():
#     create_table()

#     connection, cursor = get_connection()

#     try:
#         code, user_id = create_short_url(
#             "https://google.com",
#             cursor,
#             connection
#         )

#         # Existing code
#         original_url = get_original_url(code, cursor)
#         assert original_url == "https://google.com"

#         # Non-existing code
#         original_url = get_original_url("wrong123", cursor)
#         assert original_url is None

#     finally:
#         connection.close()

# def test_increment_click_count():
#     create_table()

#     connection, cursor = get_connection()

#     try:
#         code, user_id = create_short_url(
#             "https://google.com",
#             cursor,
#             connection
#         )

#         # Initial click count should be 0
#         cursor.execute(
#             "SELECT click_count FROM urls WHERE short_code = %s",
#             (code,)
#         )
#         assert cursor.fetchone()[0] == 0

#         # Increment click count
#         increment_click_count(code, cursor, connection)

#         cursor.execute(
#             "SELECT click_count FROM urls WHERE short_code = %s",
#             (code,)
#         )
#         assert cursor.fetchone()[0] == 1

#     finally:
#         connection.close()
        

# def test_get_click_count():
#     create_table()

#     connection, cursor = get_connection()

#     try:
#         code = create_short_url(
#             "https://google.com",
#             cursor,
#             connection
#         )

#         # Initially click count should be zero
#         analytics = get_click_count(code, cursor)

#         assert analytics is not None
#         assert analytics["short_code"] == code
#         assert analytics["original_url"] == "https://google.com"
#         assert analytics["click_count"] == 0

#         # Non-existing code
#         analytics = get_click_count("wrong123", cursor)
#         assert analytics is None

#     finally:
#         connection.close()
        
# def test_generate_claim_token():
#     token, token_hash = generate_claim_token()

#     # Raw token and hash should be different
#     assert token != token_hash

#     # Hash should be SHA-256 hexadecimal output
#     assert len(token_hash) == 64

#     expected_hash = hashlib.sha256(
#         token.encode()
#     ).hexdigest()

#     assert token_hash == expected_hash


# def test_claim_tokens_are_unique():
#     token1, hash1 = generate_claim_token()
#     token2, hash2 = generate_claim_token()

#     assert token1 != token2
#     assert hash1 != hash2
    
# def test_save_guest_claim_token():
#     connection, cursor = get_connection()

#     try:
#         code, user_id = create_short_url(
#             "https://example.com",
#             cursor,
#             connection
#         )

#         cursor.execute(
#             "SELECT id FROM urls WHERE short_code = %s",
#             (code,)
#         )
#         url_id = cursor.fetchone()[0]

#         token, token_hash = generate_claim_token()

#         save_guest_claim_token(
#             url_id,
#             token_hash,
#             cursor,
#             connection
#         )

#         cursor.execute(
#             """
#             SELECT url_id, token_hash, expires_at
#             FROM guest_url_claims
#             WHERE url_id = %s
#             """,
#             (url_id,)
#         )

#         claim = cursor.fetchone()

#         assert claim is not None
#         assert claim[0] == url_id
#         assert claim[1] == token_hash
#         assert claim[2] is not None

#     finally:
#         connection.close()
        
# def test_get_guest_claim_by_token():
#     connection, cursor = get_connection()

#     try:
#         code, url_id = create_short_url(
#             "https://example.com",
#             cursor,
#             connection
#         )

#         token, token_hash = generate_claim_token()

#         save_guest_claim_token(
#             url_id,
#             token_hash,
#             cursor,
#             connection
#         )

#         # Valid token hash
#         claim = get_guest_claim_by_token(token_hash, cursor)

#         assert claim is not None
#         assert claim[1] == url_id
#         assert claim[2] is not None
#         assert claim[3] is None
#         assert claim[4] is None

#         # Invalid token hash
#         invalid_claim = get_guest_claim_by_token(
#             "invalid_hash",
#             cursor
#         )

#         assert invalid_claim is None

#     finally:
#         connection.close()
        
# def test_claim_guest_url_success():
#     connection, cursor = get_connection()

#     try:
#         code, url_id = create_short_url(
#             "https://example.com",
#             cursor,
#             connection
#         )

#         # Create a user
#         cursor.execute(
#             """
#             INSERT INTO users (name, email, password_hash)
#             VALUES (%s, %s, %s)
#             RETURNING id
#             """,
#             ("Test User", "claimtest@example.com", "dummy_hash")
#         )
#         user_id = cursor.fetchone()[0]
#         connection.commit()

#         # Generate and save claim token
#         token, token_hash = generate_claim_token()
#         save_guest_claim_token(
#             url_id, token_hash, cursor, connection
#         )

#         # Claim the URL
#         result = claim_guest_url(
#             token_hash, user_id, cursor, connection
#         )

#         assert result is True

#         # Verify URL ownership
#         cursor.execute(
#             "SELECT user_id FROM urls WHERE id = %s",
#             (url_id,)
#         )
#         assert cursor.fetchone()[0] == user_id

#         # Verify token is marked as claimed
#         cursor.execute(
#             "SELECT claimed_at FROM guest_url_claims WHERE url_id = %s",
#             (url_id,)
#         )
#         assert cursor.fetchone()[0] is not None

#     finally:
#         connection.close()
        
# def test_claim_guest_url_twice_fails():
#     connection, cursor = get_connection()

#     try:
#         code, url_id = create_short_url(
#             "https://example.com",
#             cursor,
#             connection
#         )

#         cursor.execute(
#             """
#             INSERT INTO users (name, email, password_hash)
#             VALUES (%s, %s, %s)
#             RETURNING id
#             """,
#             ("Test User", "claimtwice@example.com", "dummy_hash")
#         )
#         user_id = cursor.fetchone()[0]
#         connection.commit()

#         token, token_hash = generate_claim_token()
#         save_guest_claim_token(url_id, token_hash, cursor, connection)

#         first_claim = claim_guest_url(
#             token_hash, user_id, cursor, connection
#         )

#         second_claim = claim_guest_url(
#             token_hash, user_id, cursor, connection
#         )

#         assert first_claim is True
#         assert second_claim is False

#     finally:
#         connection.close()
        
# def test_claim_guest_url_invalid_token():
#     connection, cursor = get_connection()

#     try:
#         cursor.execute(
#             """
#             INSERT INTO users (name, email, password_hash)
#             VALUES (%s, %s, %s)
#             RETURNING id
#             """,
#             ("Test User", "invalidclaim@example.com", "dummy_hash")
#         )
#         user_id = cursor.fetchone()[0]
#         connection.commit()

#         result = claim_guest_url(
#             "this_is_an_invalid_hash",
#             user_id,
#             cursor,
#             connection
#         )

#         assert result is False

#     finally:
#         connection.close()
        
# def test_claim_guest_url_expired_token():
#     connection, cursor = get_connection()

#     try:
#         code, url_id = create_short_url(
#             "https://example.com",
#             cursor,
#             connection
#         )

#         cursor.execute(
#             """
#             INSERT INTO users (name, email, password_hash)
#             VALUES (%s, %s, %s)
#             RETURNING id
#             """,
#             ("Test User", "expiredclaim@example.com", "dummy_hash")
#         )
#         user_id = cursor.fetchone()[0]
#         connection.commit()

#         token, token_hash = generate_claim_token()

#         expired_at = datetime.now(timezone.utc) - timedelta(days=1)

#         cursor.execute(
#             """
#             INSERT INTO guest_url_claims
#                 (url_id, token_hash, expires_at)
#             VALUES (%s, %s, %s)
#             """,
#             (url_id, token_hash, expired_at)
#         )
#         connection.commit()

#         result = claim_guest_url(
#             token_hash, user_id, cursor, connection
#         )

#         assert result is False

#         cursor.execute(
#             "SELECT user_id FROM urls WHERE id = %s",
#             (url_id,)
#         )
#         assert cursor.fetchone()[0] is None

#     finally:
#         connection.close()


# def test_get_guest_session_by_token():
#     connection, cursor = get_connection()

#     try:
#         token, token_hash = generate_guest_session_token()

#         session_id = create_guest_session(
#             token_hash,
#             cursor,
#             connection
#         )

#         session = get_guest_session_by_token(
#             token_hash,
#             cursor
#         )

#         assert session is not None
#         assert session[0] == session_id
#         assert session[1] is not None
#         assert session[2] is None

#         invalid_session = get_guest_session_by_token(
#             "invalid_hash",
#             cursor
#         )

#         assert invalid_session is None

#     finally:
#         connection.close()
        
def test_migrate_guest_urls():
    connection, cursor = get_connection()

    try:
        # Create guest session
        token, token_hash = generate_guest_session_token()

        session_id = create_guest_session(
            token_hash,
            cursor,
            connection
        )

        # Create a user
        cursor.execute(
            """
            INSERT INTO users (name, email, password_hash)
            VALUES (%s, %s, %s)
            RETURNING id
            """,
            ("Test User", "migration@example.com", "dummy_hash")
        )

        user_id = cursor.fetchone()[0]
        connection.commit()

        # Create two guest URLs under the same session
        code1, url_id1 = create_short_url(
            "https://example.com",
            cursor,
            connection,
            guest_session_id=session_id
        )

        code2, url_id2 = create_short_url(
            "https://google.com",
            cursor,
            connection,
            guest_session_id=session_id
        )

        # Migrate guest URLs
        migrated_count = migrate_guest_urls(
            token_hash,
            user_id,
            cursor,
            connection
        )

        assert migrated_count == 2

        # Verify ownership
        cursor.execute(
            """
            SELECT user_id, guest_session_id
            FROM urls
            WHERE id IN (%s, %s)
            """,
            (url_id1, url_id2)
        )

        rows = cursor.fetchall()

        assert len(rows) == 2

        for row in rows:
            assert row[0] == user_id
            assert row[1] is None

    finally:
        connection.close()