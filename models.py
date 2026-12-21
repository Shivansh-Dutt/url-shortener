import secrets
import string
import psycopg

characters = string.ascii_letters + string.digits


def generate_short_code():
    return "".join(secrets.choice(characters) for _ in range(6))


def code_exists(code, cursor):
    cursor.execute("SELECT 1 FROM urls WHERE short_code = %s", (code,))
    return cursor.fetchone() is not None


def create_short_url(original_url, cursor, connection,user_id=None):

    for _ in range(5):
        code = generate_short_code()

        if code_exists(code, cursor):
            continue

        try:
            cursor.execute(
                """
                INSERT INTO urls (short_code, original_url,user_id)
                VALUES (%s, %s, %s)
                """,
                (code, original_url,user_id),
            )

            connection.commit()
            return code

        except psycopg.errors.UniqueViolation:
            connection.rollback()
            continue

    raise RuntimeError("Unable to generate a unique short code after 5 attempts.")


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

