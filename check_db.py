from database import get_connection
from models import create_short_url, get_original_url

connection, cursor = get_connection()

try:
    code = create_short_url(
        "https://youtube.com",
        cursor,
        connection
    )

    print("Generated code:", code)
    print("Original URL:", get_original_url(code, cursor))

finally:
    connection.close()