import os
import pytest
from dotenv import load_dotenv

from fastapi.testclient import TestClient
from app import app

load_dotenv(override=True)
os.environ["APP_ENV"] = "test"

@pytest.fixture(scope="session")
def client():
    return TestClient(
        app,
        raise_server_exceptions=True
    )

@pytest.fixture(scope="session")
def db_cleanup_connection():
    from database import create_table, get_connection

    create_table()
    connection, cursor = get_connection()
    try:
        yield connection, cursor
    finally:
        connection.close()


@pytest.fixture(autouse=True)
def clean_test_state(db_cleanup_connection):
    from rate_limiter import lock, request_store

    with lock:
        request_store.clear()

    connection, cursor = db_cleanup_connection
    cursor.execute(
        "DELETE FROM urls; DELETE FROM guest_sessions; DELETE FROM users;"
    )
    connection.commit()
    yield


# import os
# import pytest
# from dotenv import load_dotenv

# load_dotenv(override=True)
# os.environ["APP_ENV"] = "test"


# @pytest.fixture(autouse=True)
# def clean_test_state():
#     from database import get_connection
#     from rate_limiter import lock, request_store

#     with lock:
#         request_store.clear()

#     connection, cursor = get_connection()

#     try:
#         cursor.execute(
#             "TRUNCATE TABLE guest_sessions, urls, users RESTART IDENTITY CASCADE"
#         )
#         connection.commit()
#         yield
#     finally:
#         connection.close()
