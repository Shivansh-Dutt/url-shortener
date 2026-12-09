
from database import create_table, get_connection
from models import (
    code_exists,
    create_short_url,
    generate_short_code,
    get_original_url
)


def test_generate_short_code():
    code = generate_short_code()

    assert len(code) == 6
    assert code.isalnum()


def test_create_short_url():
    create_table()

    connection, cursor = get_connection()

    try:
        code = create_short_url(
            "https://www.amazon.in",
            cursor,
            connection
        )

        assert len(code) == 6
        assert code_exists(code, cursor)

        cursor.execute(
            "SELECT original_url FROM urls WHERE short_code = %s",
            (code,)
        )

        result = cursor.fetchone()

        assert result[0] == "https://www.amazon.in"

    finally:
        connection.close()


def test_multiple_urls():
    create_table()

    connection, cursor = get_connection()

    try:
        code1 = create_short_url(
            "https://google.com",
            cursor,
            connection
        )

        code2 = create_short_url(
            "https://github.com",
            cursor,
            connection
        )

        assert code1 != code2

    finally:
        connection.close()


def test_get_original_url():
    create_table()

    connection, cursor = get_connection()

    try:
        code = create_short_url(
            "https://google.com",
            cursor,
            connection
        )

        # Existing code
        original_url = get_original_url(code, cursor)
        assert original_url == "https://google.com"

        # Non-existing code
        original_url = get_original_url("wrong123", cursor)
        assert original_url is None

    finally:
        connection.close()
