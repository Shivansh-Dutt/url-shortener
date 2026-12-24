
import psycopg
from pwdlib import PasswordHash

password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return password_hasher.verify(password, hashed_password)


def get_user_by_email(email: str, cursor):
    cursor.execute(
        """
        SELECT id, name, email, password_hash
        FROM users
        WHERE email = %s
        """,
        (email,)
    )

    return cursor.fetchone()


def create_user(
    name: str,
    email: str,
    password_hash: str,
    cursor,
    connection
):
    try:
        cursor.execute(
            """
            INSERT INTO users (name, email, password_hash)
            VALUES (%s, %s, %s)
            RETURNING id, name, email, created_at
            """,
            (name, email, password_hash)
        )

        user = cursor.fetchone()
        connection.commit()

        return user

    except psycopg.errors.UniqueViolation:
        connection.rollback()
        return None


def authenticate_user(email: str, password: str, cursor):
    user = get_user_by_email(email, cursor)

    if user is None:
        return None

    password_hash = user[3]

    if not verify_password(password, password_hash):
        return None

    return user


def get_user_by_id(user_id: int, cursor):
    cursor.execute(
        """
        SELECT id, name, email
        FROM users
        WHERE id = %s
        """,
        (user_id,)
    )

    return cursor.fetchone()
