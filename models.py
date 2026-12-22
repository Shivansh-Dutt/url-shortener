import secrets
import string
import psycopg
import hashlib
from datetime import datetime, timedelta, timezone

characters = string.ascii_letters + string.digits


def generate_short_code():
    return "".join(secrets.choice(characters) for _ in range(6))


def code_exists(code, cursor):
    cursor.execute("SELECT 1 FROM urls WHERE short_code = %s", (code,))
    return cursor.fetchone() is not None

def create_short_url(
    original_url,
    cursor,
    connection,
    user_id=None,
    guest_session_id=None
):
    for _ in range(5):
        code = generate_short_code()

        if code_exists(code, cursor):
            continue

        try:
            cursor.execute(
                """
                INSERT INTO urls (
                    short_code,
                    original_url,
                    user_id,
                    guest_session_id
                )
                VALUES (%s, %s, %s, %s)
                RETURNING id
                """,
                (
                    code,
                    original_url,
                    user_id,
                    guest_session_id
                ),
            )

            url_id = cursor.fetchone()[0]
            connection.commit()

            return code, url_id

        except psycopg.errors.UniqueViolation:
            connection.rollback()
            continue

    raise RuntimeError(
        "Unable to generate a unique short code after 5 attempts."
    )

def get_original_url(code, cursor):
    cursor.execute("SELECT original_url FROM urls WHERE short_code = %s", (code,))

    result = cursor.fetchone()

    if result:
        return result[0]

    return None


def increment_click_count(code, cursor, connection):
    cursor.execute(
        """
        UPDATE urls
        SET click_count = click_count + 1
        WHERE short_code = %s
        """,
        (code,)
    )

    connection.commit()
    

def get_click_count(code, cursor):
    cursor.execute(
        """
        SELECT short_code, original_url, click_count
        FROM urls
        WHERE short_code = %s
        """,
        (code,)
    )

    result = cursor.fetchone()

    if result:
        return {
            "short_code": result[0],
            "original_url": result[1],
            "click_count": result[2]
        }

    return None

def generate_claim_token():
    token = secrets.token_urlsafe(32)
    
    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()
    
    return token, token_hash

def save_guest_claim_token(url_id, token_hash, cursor, connection):
    expires_at = datetime.now(timezone.utc) + timedelta(days=7)

    cursor.execute(
        """
        INSERT INTO guest_url_claims (url_id, token_hash, expires_at)
        VALUES (%s, %s, %s)
        """,
        (url_id, token_hash, expires_at)
    )

    connection.commit()
    
def get_guest_claim_by_token(token_hash, cursor):
    cursor.execute(
        """
        SELECT
            guest_url_claims.id,
            guest_url_claims.url_id,
            guest_url_claims.expires_at,
            guest_url_claims.claimed_at,
            urls.user_id
        FROM guest_url_claims
        JOIN urls
            ON guest_url_claims.url_id = urls.id
        WHERE guest_url_claims.token_hash = %s
        """,
        (token_hash,)
    )

    return cursor.fetchone()

def claim_guest_url(token_hash, user_id, cursor, connection):
    try:
        cursor.execute(
            """
            SELECT
                guest_url_claims.id,
                guest_url_claims.url_id,
                guest_url_claims.expires_at,
                guest_url_claims.claimed_at,
                urls.user_id
            FROM guest_url_claims
            JOIN urls
                ON guest_url_claims.url_id = urls.id
            WHERE guest_url_claims.token_hash = %s
            FOR UPDATE OF guest_url_claims, urls
            """,
            (token_hash,)
        )

        claim = cursor.fetchone()

        if claim is None:
            connection.rollback()
            return False

        claim_id, url_id, expires_at, claimed_at, existing_user_id = claim

        if (
            expires_at <= datetime.now(timezone.utc)
            or claimed_at is not None
            or existing_user_id is not None
        ):
            connection.rollback()
            return False

        cursor.execute(
            """
            UPDATE urls
            SET user_id = %s
            WHERE id = %s
            """,
            (user_id, url_id)
        )

        cursor.execute(
            """
            UPDATE guest_url_claims
            SET claimed_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """,
            (claim_id,)
        )

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

# changing architecture

def generate_guest_session_token():
    token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()

    return token, token_hash

def create_guest_session(token_hash, cursor, connection):
    expires_at = datetime.now(timezone.utc) + timedelta(days=30)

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


## migrate ka code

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
            expires_at <= datetime.now(timezone.utc)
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
    
def get_user_urls(user_id, cursor):
    cursor.execute(
        """
        SELECT short_code, original_url, created_at, click_count
        FROM urls
        WHERE user_id = %s
        ORDER BY created_at DESC
        """,
        (user_id,)
    )

    return cursor.fetchall()

def delete_user_url(short_code, user_id, cursor, connection):
    cursor.execute(
        """
        DELETE FROM urls
        WHERE short_code = %s
          AND user_id = %s
        RETURNING id
        """,
        (short_code, user_id)
    )

    deleted_url = cursor.fetchone()
    connection.commit()

    return deleted_url is not None