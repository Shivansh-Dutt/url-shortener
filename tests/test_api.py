
from fastapi.testclient import TestClient

from app import app


client = TestClient(app)


def test_shorten_url():
    response = client.post(
        "/shorten",
        json={
            "original_url": "https://google.com"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert "short_code" in data
    assert data["original_url"] == "https://google.com/"
    assert len(data["short_code"]) == 6
    assert data["short_code"].isalnum()
    assert data["short_url"].endswith(f"/{data['short_code']}")


def test_redirect_url():
    response = client.post(
        "/shorten",
        json={
            "original_url": "https://google.com"
        }
    )

    assert response.status_code == 201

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
