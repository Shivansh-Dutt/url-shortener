
from fastapi.testclient import TestClient

from app import app

from database import get_connection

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



def test_click_count_increments_on_redirect():
    # Create a short URL
    response = client.post(
        "/shorten",
        json={"original_url": "https://google.com"}
    )

    assert response.status_code == 201

    code = response.json()["short_code"]

    # First visit
    response = client.get(
        f"/{code}",
        follow_redirects=False
    )
    assert response.status_code == 302

    # Second visit
    response = client.get(
        f"/{code}",
        follow_redirects=False
    )
    assert response.status_code == 302

    # Verify click count in database
    connection, cursor = get_connection()

    try:
        cursor.execute(
            "SELECT click_count FROM urls WHERE short_code = %s",
            (code,)
        )

        result = cursor.fetchone()
        assert result[0] == 2

    finally:
        connection.close()



def test_invalid_code_does_not_increment_click_count():
    # Create a valid short URL
    response = client.post(
        "/shorten",
        json={"original_url": "https://google.com"}
    )

    assert response.status_code == 201

    code = response.json()["short_code"]

    # Visit an invalid short code
    response = client.get(
        "/2jjda",
        follow_redirects=False
    )

    assert response.status_code == 404

    # Check that valid URL's click count remains zero
    connection, cursor = get_connection()

    try:
        cursor.execute(
            "SELECT click_count FROM urls WHERE short_code = %s",
            (code,)
        )

        result = cursor.fetchone()
        assert result[0] == 0

    finally:
        connection.close()



def test_get_url_analytics():
    # Create a short URL
    response = client.post(
        "/shorten",
        json={"original_url": "https://google.com"}
    )

    assert response.status_code == 201
    code = response.json()["short_code"]

    # Generate two clicks
    client.get(f"/{code}", follow_redirects=False)
    client.get(f"/{code}", follow_redirects=False)

    # Fetch analytics
    response = client.get(f"/analytics/{code}")

    assert response.status_code == 200

    data = response.json()

    assert data["short_code"] == code
    assert data["original_url"] == "https://google.com/"
    assert data["click_count"] == 2


def test_analytics_invalid_code():
    response = client.get("/analytics/wrong123")

    assert response.status_code == 404
    assert response.json()["detail"] == "URL not found"
