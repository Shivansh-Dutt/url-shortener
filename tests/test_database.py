import database
import pytest
import logging

def test_database_connection_failure_is_logged(monkeypatch, caplog):
    def mock_connect(url):
        raise database.psycopg.OperationalError(
            "Database unavailable"
        )

    monkeypatch.setattr(
        database.psycopg,
        "connect",
        mock_connect
    )

    with caplog.at_level(logging.ERROR, logger="database"):
        with pytest.raises(database.psycopg.OperationalError):
            database.get_connection()

    assert "Database connection failed" in caplog.text
    
def test_create_table_failure_is_logged(monkeypatch, caplog):
    class MockConnection:
        def __init__(self):
            self.rollback_called = False
            self.closed = False

        def cursor(self):
            return self

        def execute(self, query):
            raise database.psycopg.OperationalError(
                "Query failed"
            )

        def rollback(self):
            self.rollback_called = True

        def close(self):
            self.closed = True

    mock_connection = MockConnection()

    monkeypatch.setattr(
        database,
        "get_connection",
        lambda: (mock_connection, mock_connection)
    )

    with caplog.at_level(logging.ERROR, logger="database"):
        with pytest.raises(database.psycopg.OperationalError):
            database.create_table()

    assert "Database table creation or migration failed" in caplog.text
    assert mock_connection.rollback_called is True
    assert mock_connection.closed is True