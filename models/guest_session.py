
import hashlib
import secrets
from datetime import UTC, datetime, timedelta


def generate_guest_session_token():
    token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()

    return token, token_hash


def create_guest_session(token_hash, cursor, connection):
    expires_at = datetime.now(UTC) + timedelta(days=30)

    cursor.execute(
        """
        INSERT INTO guest_sessions (token_hash, expires_at)
        VALUES (%s, %s)
        RETURNING id
        """,
        (token_hash, expires_at)
    )

    session_id = cursor.fetchone()[0]
    connection.commit()

    return session_id


def get_guest_session_by_token(token_hash, cursor):
    cursor.execute(
        """
        SELECT id, expires_at, claimed_at
        FROM guest_sessions
        WHERE token_hash = %s
        """,
        (token_hash,)
    )

    return cursor.fetchone()


def migrate_guest_urls(token_hash, user_id, cursor, connection):
    try:
        cursor.execute(
            """
            SELECT id, expires_at, claimed_at
            FROM guest_sessions
            WHERE token_hash = %s
            FOR UPDATE
            """,
            (token_hash,)
        )

        session = cursor.fetchone()

        if session is None:
            connection.rollback()
            return 0

        session_id, expires_at, claimed_at = session

        if (
            expires_at <= datetime.now(UTC)
            or claimed_at is not None
        ):
            connection.rollback()
            return 0

        cursor.execute(
            """
            UPDATE urls
            SET user_id = %s,
                guest_session_id = NULL
            WHERE guest_session_id = %s
              AND user_id IS NULL
            """,
            (user_id, session_id)
        )

        migrated_count = cursor.rowcount

        cursor.execute(
            """
            UPDATE guest_sessions
            SET claimed_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """,
            (session_id,)
        )

        connection.commit()

        return migrated_count

    except Exception:
        connection.rollback()
        raise
