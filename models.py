
import secrets
import string
import sqlite3

characters = string.ascii_letters + string.digits


def generate_short_code():
    """Generate a random 6-character alphanumeric code."""
    return ''.join(secrets.choice(characters) for _ in range(6))


def code_exists(code, cursor):
    """Check whether a short code already exists."""
    cursor.execute(
        "SELECT 1 FROM urls WHERE short_code = ?",
        (code,)
    )
    return cursor.fetchone() is not None


def create_short_url(original_url, cursor, connection):
    """Generate a unique code and save its URL mapping."""

    for _ in range(5):
        code = generate_short_code()

        if code_exists(code, cursor):
            continue

        try:
            cursor.execute(
                """
                INSERT INTO urls (short_code, original_url)
                VALUES (?, ?)
                """,
                (code, original_url)
            )

            connection.commit()
            return code

        except sqlite3.IntegrityError:
            connection.rollback()
            continue

    raise RuntimeError(
        "Unable to generate a unique short code after 5 attempts."
    )


def get_original_url(code, cursor):
    cursor.execute(
        "SELECT original_url FROM urls WHERE short_code = ?",
        (code,)
    )

    result = cursor.fetchone()

    if result:
        return result[0]

    return None

    