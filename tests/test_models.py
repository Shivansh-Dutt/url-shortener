
from database import create_table, get_connection
from models import code_exists, create_short_url, generate_short_code , get_original_url

def test_generate_short_code():
    code = generate_short_code()

    assert len(code) == 6
    assert code.isalnum()

    print("Test 1 passed: Short code generation")


def test_create_short_url():
    create_table()

    connection, cursor = get_connection()

    code = create_short_url(
        "https://www.amazon.in",
        cursor,
        connection
    )

    assert len(code) == 6
    assert code_exists(code, cursor)

    cursor.execute(
        "SELECT original_url FROM urls WHERE short_code = ?",
        (code,)
    )

    result = cursor.fetchone()

    assert result[0] == "https://www.amazon.in"

    connection.close()

    print("Test 2 passed: URL saved successfully")


def test_multiple_urls():
    create_table()

    connection, cursor = get_connection()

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

    connection.close()

    print("Test 3 passed: Multiple URLs saved")


def test_get_original_url():
    create_table()

    connection, cursor = get_connection()

    # Create a URL mapping
    code = create_short_url(
        "https://google.com",
        cursor,
        connection
    )

    # Test 1: Existing code
    original_url = get_original_url(code, cursor)
    assert original_url == "https://google.com"

    # Test 2: Non-existing code
    original_url = get_original_url("wrong123", cursor)
    assert original_url is None

    connection.close()

    print("Test 4 passed: Original URL retrieval")


if __name__ == "__main__":
    test_generate_short_code()
    test_create_short_url()
    test_multiple_urls()
    test_get_original_url()

    print("\nAll tests passed!")
