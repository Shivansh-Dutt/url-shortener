
import secrets
import string

import psycopg

characters = string.ascii_letters + string.digits


def generate_short_code():
    return "".join(secrets.choice(characters) for _ in range(6))


def code_exists(code, cursor):
    cursor.execute(
        "SELECT 1 FROM urls WHERE short_code = %s",
        (code,)
    )
    return cursor.fetchone() is not None


def create_short_url(
    original_url,
    cursor,
    connection,
    user_id=None,
    guest_session_id=None,
    custom_code=None,
    expires_at=None
):
    # Custom code supplied by user
    if custom_code:
        if code_exists(custom_code, cursor):
            raise ValueError("Custom short code already exists.")

        try:
            cursor.execute(
                """
                INSERT INTO urls (
                    short_code,
                    original_url,
                    user_id,
                    guest_session_id,
                    expires_at
                )
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    custom_code,
                    original_url,
                    user_id,
                    guest_session_id,
                    expires_at
                ),
            )

            url_id = cursor.fetchone()[0]
            connection.commit()

            return custom_code, url_id

        except psycopg.errors.UniqueViolation:
            connection.rollback()
            raise ValueError("Custom short code already exists.")

    # Existing random code generation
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
                    guest_session_id,
                    expires_at
                )
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    code,
                    original_url,
                    user_id,
                    guest_session_id,
                    expires_at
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
    cursor.execute(
        "SELECT original_url, expires_at FROM urls WHERE short_code = %s",
        (code,)
    )

    result = cursor.fetchone()

    if result:
        return result[0], result[1]

    return None


def get_user_urls(
    user_id,
    cursor,
    skip=0,
    limit=10,
    search=None,
    min_clicks=None
):
    query = """
        SELECT short_code, original_url, created_at, click_count
        FROM urls
        WHERE user_id = %s
    """

    params = [user_id]

    if search:
        query += """
            AND (
                short_code ILIKE %s
                OR original_url ILIKE %s
            )
        """
        search_pattern = f"%{search}%"
        params.extend([search_pattern, search_pattern])

    if min_clicks is not None:
        query += " AND click_count >= %s"
        params.append(min_clicks)

    query += """
        ORDER BY created_at DESC, id DESC
        LIMIT %s OFFSET %s
    """

    params.extend([limit, skip])

    cursor.execute(query, tuple(params))
    urls = cursor.fetchall()

    count_query = """
        SELECT COUNT(*)
        FROM urls
        WHERE user_id = %s
    """

    count_params = [user_id]

    if search:
        count_query += """
            AND (
                short_code ILIKE %s
                OR original_url ILIKE %s
            )
        """
        search_pattern = f"%{search}%"
        count_params.extend([search_pattern, search_pattern])

    if min_clicks is not None:
        count_query += " AND click_count >= %s"
        count_params.append(min_clicks)

    cursor.execute(count_query, tuple(count_params))
    total = cursor.fetchone()[0]

    return urls, total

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
