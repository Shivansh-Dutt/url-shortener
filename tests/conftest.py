import os
import pytest
from dotenv import load_dotenv

load_dotenv(override=True)
os.environ["APP_ENV"] = "test"


@pytest.fixture(autouse=True)
def clean_test_database():
    from database import get_connection

    connection, cursor = get_connection()

    try:
        cursor.execute(
            "TRUNCATE TABLE guest_url_claims, urls, users RESTART IDENTITY CASCADE"
        )
        connection.commit()
        yield
    finally:
        connection.close()