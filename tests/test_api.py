from fastapi.testclient import TestClient

from app import app

import pytest
import database

@pytest.fixture(autouse=True)
def use_test_database(tmp_path, monkeypatch):
    test_db = tmp_path / "test.db"
    
    monkeypatch.setattr(
        database,
        "DB_NAME",
        str(test_db)
    )

    database.create_table()

client = TestClient(app)

def test_shorten_url():
    response = client.post(
        '/shorten',
        json={
            "original_url": "https://google.com"
        }
    )
    assert response.status_code == 201
    assert "short_code" in response.json()
    assert response.json()["original_url"] == "https://google.com/"
    
    
    data = response.json()
    assert len(data["short_code"]) == 6
    assert data["short_code"].isalnum()
    assert data['short_url'].endswith(f"/{data['short_code']}")
    

def test_redirect_url():
    response = client.post(
        "/shorten",
        json={
            "original_url": "https://google.com"
        }
    )

    data = response.json()
    code = data["short_code"]

    response = client.get(
        f"/{code}",
        follow_redirects=False
    )

    assert response.status_code == 302
    assert response.headers["location"] == "https://google.com/"

def test_invalid_short_code():
    response = client.get(
        "/2jjda",
        follow_redirects=False
    )
    assert response.status_code == 404

def test_invalid_url():
    response = client.post(
        "/shorten",
        json={
            "original_url": "hello"
        }
    )

    assert response.status_code == 422
    
def test_missing_url():
    response = client.post(
        "/shorten",
        json={}
    )

    assert response.status_code == 422