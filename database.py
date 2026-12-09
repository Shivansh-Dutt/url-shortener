
import sqlite3

DB_NAME = "urls.db"


def get_connection():
    connection = sqlite3.connect(DB_NAME)
    cursor = connection.cursor()
    return connection, cursor


def create_table():
    connection, cursor = get_connection()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            short_code TEXT UNIQUE NOT NULL,
            original_url TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


if __name__ == "__main__":
    create_table()
    print("Database and table created successfully!")
