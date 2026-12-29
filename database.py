import logging
import os

import psycopg

logger = logging.getLogger(__name__)

def get_database_url():
    app_env = os.getenv("APP_ENV", "production")

    if app_env == "test":
        url = os.getenv("TEST_DATABASE_URL")

        if not url:
            raise RuntimeError(
                "TEST_DATABASE_URL missing. Production fallback blocked!"
            )
        logger.info("Using test database configuration.")

    else:
        url = os.getenv("DATABASE_URL")
        logger.info("Using production database configuration.")

    if not url:
        raise RuntimeError("Database URL is not configured")

    return url

def get_connection():
    try:
        connection = psycopg.connect(get_database_url())
        cursor = connection.cursor()

        logger.info("Database connection established")

        return connection, cursor
    except psycopg.Error:
        logger.exception("Database connection failed")
        raise
    

def create_table():
    connection, cursor = get_connection()

    try:
        # Create table for fresh databases
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS urls (
                id BIGSERIAL PRIMARY KEY,
                short_code VARCHAR(20) UNIQUE NOT NULL,
                original_url TEXT NOT NULL,
                created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMPTZ DEFAULT NULL
            )
        """)

        # Migrate existing databases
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
        logger.exception("Database table creation or migration failed")
        raise

    finally:
        connection.close()

if __name__ == "__main__":
    create_table()
    print("PostgreSQL table created successfully!")
