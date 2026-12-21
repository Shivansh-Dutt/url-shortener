import os
import psycopg
from dotenv import load_dotenv

def get_database_url():
    app_env = os.getenv("APP_ENV", "production")

    if app_env == "test":
        url = os.getenv("TEST_DATABASE_URL")

        if not url:
            raise RuntimeError(
                "TEST_DATABASE_URL missing. Production fallback blocked!"
            )
        print("CONNECTED TO TEST DATABASE")

    else:
        url = os.getenv("DATABASE_URL")
        print("CONNECTED TO PRODUCTION DATABASE")

    if not url:
        raise RuntimeError("Database URL is not configured")

    return url

# def get_database_url():
#     print("DATABASE.PY APP_ENV:", repr(os.getenv("APP_ENV")))

#     if os.getenv("APP_ENV") == "test":
#         url = os.getenv("TEST_DATABASE_URL")

#         if not url:
#             raise RuntimeError("TEST_DATABASE_URL missing")

#         print("SELECTED: TEST DATABASE")
#     else:
#         raise RuntimeError(
#             "Testing blocked: APP_ENV is not test. Refusing production connection."
#         )

#     return url

def get_connection():
    connection = psycopg.connect(get_database_url())
    cursor = connection.cursor()
    return connection, cursor

def create_table():
    connection, cursor = get_connection()

    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS urls (
                id BIGSERIAL PRIMARY KEY,
                short_code VARCHAR(6) UNIQUE NOT NULL,
                original_url TEXT NOT NULL,
                created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.commit()

    finally:
        connection.close()


if __name__ == "__main__":
    create_table()
    print("PostgreSQL table created successfully!")
