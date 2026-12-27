# import os

# import psycopg


# def get_database_url():
#     app_env = os.getenv("APP_ENV", "production")

#     if app_env == "test":
#         url = os.getenv("TEST_DATABASE_URL")

#         if not url:
#             raise RuntimeError(
#                 "TEST_DATABASE_URL missing. Production fallback blocked!"
#             )
#         print("CONNECTED TO TEST DATABASE")

#     else:
#         url = os.getenv("DATABASE_URL")
#         print("CONNECTED TO PRODUCTION DATABASE")

#     if not url:
#         raise RuntimeError("Database URL is not configured")

#     return url

# def get_connection():
#     connection = psycopg.connect(get_database_url())
#     cursor = connection.cursor()
#     return connection, cursor


# def create_table():
#     connection, cursor = get_connection()

#     try:
#         # Create table for fresh databases
#         cursor.execute("""
#             CREATE TABLE IF NOT EXISTS urls (
#                 id BIGSERIAL PRIMARY KEY,
#                 short_code VARCHAR(20) UNIQUE NOT NULL,
#                 original_url TEXT NOT NULL,
#                 created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
#                 expires_at TIMESTAMPTZ DEFAULT NULL
#             )
#         """)

#         # Migrate existing databases
#         cursor.execute("""
#             ALTER TABLE urls
#             ALTER COLUMN short_code TYPE VARCHAR(20)
#         """)

#         cursor.execute("""
#             ALTER TABLE urls
#             ADD COLUMN IF NOT EXISTS expires_at TIMESTAMPTZ DEFAULT NULL
#         """)

#         connection.commit()

#     except Exception:
#         connection.rollback()
#         raise

#     finally:
#         connection.close()

# if __name__ == "__main__":
#     create_table()
#     print("PostgreSQL table created successfully!")


import atexit
import os
from psycopg_pool import ConnectionPool

_pool: ConnectionPool | None = None


def get_database_url():
    app_env = os.getenv("APP_ENV", "production")

    if app_env == "test":
        url = os.getenv("TEST_DATABASE_URL")
        if not url:
            raise RuntimeError(
                "TEST_DATABASE_URL missing. Production fallback blocked!"
            )
    else:
        url = os.getenv("DATABASE_URL")

    if not url:
        raise RuntimeError("Database URL is not configured")

    return url


def _get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            conninfo=get_database_url(),
            min_size=1,
            max_size=5,
            open=True,
        )
        atexit.register(_pool.close)
    return _pool


def get_connection():
    connection = _get_pool().getconn()
    cursor = connection.cursor()
    return connection, cursor


def create_table():
    connection, cursor = get_connection()

    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS urls (
                id BIGSERIAL PRIMARY KEY,
                short_code VARCHAR(20) UNIQUE NOT NULL,
                original_url TEXT NOT NULL,
                created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMPTZ DEFAULT NULL
            )
        """)

        cursor.execute("""
            ALTER TABLE urls
            ALTER COLUMN short_code TYPE VARCHAR(20)
        """)

        cursor.execute("""
            ALTER TABLE urls
            ADD COLUMN IF NOT EXISTS expires_at TIMESTAMPTZ DEFAULT NULL
        """)

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    create_table()
    print("PostgreSQL table created successfully!")
