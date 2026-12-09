
from database import create_table, get_connection
from models import (
    code_exists,
    create_short_url,
    generate_short_code,
    get_original_url,
    increment_click_count,
    get_click_count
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

def test_increment_click_count():
    create_table()

    connection, cursor = get_connection()

    try:
        code = create_short_url(
            "https://google.com",
            cursor,
            connection
        )

        # Initial click count should be 0
        cursor.execute(
            "SELECT click_count FROM urls WHERE short_code = %s",
            (code,)
        )
        assert cursor.fetchone()[0] == 0

        # Increment click count
        increment_click_count(code, cursor, connection)

        cursor.execute(
            "SELECT click_count FROM urls WHERE short_code = %s",
            (code,)
        )
        assert cursor.fetchone()[0] == 1

    finally:
        connection.close()
        

def test_get_click_count():
    create_table()

    connection, cursor = get_connection()

    try:
        code = create_short_url(
            "https://google.com",
            cursor,
            connection
        )

        # Initially click count should be zero
        analytics = get_click_count(code, cursor)

        assert analytics is not None
        assert analytics["short_code"] == code
        assert analytics["original_url"] == "https://google.com"
        assert analytics["click_count"] == 0

        # Non-existing code
        analytics = get_click_count("wrong123", cursor)
        assert analytics is None

    finally:
        connection.close()
