

from database import create_table, get_connection
from models import (
    code_exists,
    create_guest_session,
    create_short_url,
    generate_guest_session_token,
    generate_short_code,
    get_click_count,
    get_guest_session_by_token,
    get_original_url,
    increment_click_count,
    migrate_guest_urls,
    get_user_urls
)
import pytest

import logging

logger = logging.getLogger(__name__)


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
#         result = get_original_url(code, cursor)
#         assert result is not None

#         original_url, expires_at = result
        
#         assert original_url == "https://google.com"

#         # Non-existing code
#         result = get_original_url("wrong123", cursor)
#         assert result is None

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
#         code, url_id  = create_short_url(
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
        
# def test_migrate_guest_urls():
#     connection, cursor = get_connection()

#     try:
#         # Create guest session
#         token, token_hash = generate_guest_session_token()

#         session_id = create_guest_session(
#             token_hash,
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
#             ("Test User", "migration@example.com", "dummy_hash")
#         )

#         user_id = cursor.fetchone()[0]
#         connection.commit()

#         # Create two guest URLs under the same session
#         code1, url_id1 = create_short_url(
#             "https://example.com",
#             cursor,
#             connection,
#             guest_session_id=session_id
#         )

#         code2, url_id2 = create_short_url(
#             "https://google.com",
#             cursor,
#             connection,
#             guest_session_id=session_id
#         )

#         # Migrate guest URLs
#         migrated_count = migrate_guest_urls(
#             token_hash,
#             user_id,
#             cursor,
#             connection
#         )

#         assert migrated_count == 2

#         # Verify ownership
#         cursor.execute(
#             """
#             SELECT user_id, guest_session_id
#             FROM urls
#             WHERE id IN (%s, %s)
#             """,
#             (url_id1, url_id2)
#         )

#         rows = cursor.fetchall()

#         assert len(rows) == 2

#         for row in rows:
#             assert row[0] == user_id
#             assert row[1] is None

#     finally:
#         connection.close()
        
# def test_expired_guest_session_cannot_migrate_urls():
#     connection, cursor = get_connection()

#     try:
#         token, token_hash = generate_guest_session_token()

#         session_id = create_guest_session(
#             token_hash,
#             cursor,
#             connection
#         )

#         # Expire the guest session manually
#         cursor.execute(
#             """
#             UPDATE guest_sessions
#             SET expires_at = CURRENT_TIMESTAMP - INTERVAL '1 day'
#             WHERE id = %s
#             """,
#             (session_id,)
#         )
#         connection.commit()

#         # Create a user
#         cursor.execute(
#             """
#             INSERT INTO users (name, email, password_hash)
#             VALUES (%s, %s, %s)
#             RETURNING id
#             """,
#             ("Expired Test User", "expired@example.com", "dummy_hash")
#         )

#         user_id = cursor.fetchone()[0]
#         connection.commit()

#         # Attempt migration
#         migrated_count = migrate_guest_urls(
#             token_hash,
#             user_id,
#             cursor,
#             connection
#         )

#         assert migrated_count == 0

#     finally:
#         connection.close()
        

# def test_create_short_url_with_custom_code():
#     create_table()

#     connection, cursor = get_connection()

#     try:
#         code, url_id = create_short_url(
#             "https://www.amazon.in",
#             cursor,
#             connection,
#             custom_code="my-amz"
#         )

#         assert code == "my-amz"
#         assert code_exists(code, cursor)

#         cursor.execute(
#             "SELECT original_url FROM urls WHERE short_code = %s",
#             (code,)
#         )

#         result = cursor.fetchone()

#         assert result[0] == "https://www.amazon.in"

#     finally:
#         connection.close()


# def test_duplicate_custom_code_rejected():
#     create_table()

#     connection, cursor = get_connection()

#     try:
#         create_short_url(
#             "https://www.amazon.in",
#             cursor,
#             connection,
#             custom_code="my-amz"
#         )

#         with pytest.raises(ValueError):
#             create_short_url(
#                 "https://www.google.com",
#                 cursor,
#                 connection,
#                 custom_code="my-amz"
#             )

#     finally:
#         connection.close()

# def test_create_short_url_with_expiration():
#     from datetime import datetime, timezone, timedelta

#     connection, cursor = get_connection()

#     try:
#         expires_at = datetime.now(timezone.utc) + timedelta(days=7)

#         code, url_id = create_short_url(
#             "https://example.com",
#             cursor,
#             connection,
#             expires_at=expires_at
#         )

#         result = get_original_url(code, cursor)

#         assert result is not None

#         original_url, stored_expiration = result

#         assert original_url == "https://example.com"
#         assert stored_expiration is not None

#         # PostgreSQL may preserve microseconds, so compare timestamps.
#         assert abs(
#             (stored_expiration - expires_at).total_seconds()
#         ) < 1

#     finally:
#         connection.close()
        
# def test_create_short_url_without_expiration():
#     connection, cursor = get_connection()

#     try:
#         code, url_id = create_short_url(
#             "https://example.com",
#             cursor,
#             connection
#         )

#         result = get_original_url(code, cursor)

#         assert result is not None

#         original_url, expires_at = result

#         assert original_url == "https://example.com"
#         assert expires_at is None

#     finally:
#         connection.close()

def test_get_user_urls_pagination():
    connection, cursor = get_connection()

    try:
        # Create test user
        cursor.execute(
            """
            INSERT INTO users (name, email, password_hash)
            VALUES (%s, %s, %s)
            RETURNING id
            """,
            ("Pagination User", "pagination@example.com", "dummy_hash")
        )

        user_id = cursor.fetchone()[0]
        connection.commit()

        # Create 5 URLs for this user
        for i in range(5):
            create_short_url(
                f"https://example{i}.com",
                cursor,
                connection,
                user_id=user_id
            )

        # Fetch first page
        urls, total = get_user_urls(
            user_id,
            cursor,
            skip=0,
            limit=2
        )

        assert len(urls) == 2
        assert total == 5

        # Fetch second page
        urls_page_2, total_page_2 = get_user_urls(
            user_id,
            cursor,
            skip=2,
            limit=2
        )

        assert len(urls_page_2) == 2
        assert total_page_2 == 5

        # Ensure pages contain different URLs
        assert urls[0][0] != urls_page_2[0][0]
        
        urls, total = get_user_urls(
            user_id,
            cursor,
            skip=4,
            limit=2
        )

        assert len(urls) == 1
        assert total == 5
        
        urls, total = get_user_urls(
            user_id,
            cursor,
            skip=10,
            limit=2
        )

        assert len(urls) == 0
        assert total == 5

    finally:
        connection.close()