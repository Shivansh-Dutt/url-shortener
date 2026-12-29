
import logging
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient

import pytest
from freezegun import freeze_time

from app import app
from database import get_connection

logger = logging.getLogger(__name__)

@pytest.fixture(autouse=True)
def clear_client_cookies(client):
    client.cookies.clear()
    yield


def test_shorten_url(client):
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


def test_redirect_url(client):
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


def test_invalid_short_code(client):
    response = client.get(
        "/2jjda",
        follow_redirects=False
    )

    assert response.status_code == 404


def test_invalid_url(client):
    response = client.post(
        "/shorten",
        json={
            "original_url": "hello"
        }
    )

    assert response.status_code == 422


def test_missing_url(client):
    response = client.post(
        "/shorten",
        json={}
    )

    assert response.status_code == 422



def test_click_count_increments_on_redirect(client):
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



def test_invalid_code_does_not_increment_click_count(client):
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



def test_get_url_analytics(client):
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


def test_analytics_invalid_code(client):
    response = client.get("/analytics/wrong123")

    assert response.status_code == 404
    assert response.json()["detail"] == "URL not found"


def test_register_user(client):
    response = client.post(
        "/register",
        json={
            "name": "Test User",
            "email": "test@example.com",
            "password": "StrongPass123"
        }
    )
    
    logger.debug(f"Reponse: {response}")
    
    assert response.status_code == 201
    data = response.json()

    assert data["name"] == "Test User"
    assert data["email"] == "test@example.com"
    assert "password" not in data
    assert "password_hash" not in data


def test_register_duplicate_email(client):
    payload = {
        "name": "Test User",
        "email": "test@example.com",
        "password": "StrongPass123"
    }

    first_response = client.post("/register", json=payload)
    second_response = client.post("/register", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_register_short_password(client):
    response = client.post(
        "/register",
        json={
            "name": "Test User",
            "email": "test@example.com",
            "password": "short"
        }
    )

    assert response.status_code == 422
    
def test_me_with_valid_token(client):
    payload = {
        "name": "Test User",
        "email": "me@example.com",
        "password": "StrongPass123"
    }

    client.post("/register", json=payload)

    login_response = client.post(
        "/login",
        json={
            "email": payload["email"],
            "password": payload["password"]
        }
    )
    
    logger.debug(f"Login response: {login_response}")

    token = login_response.json()["access_token"]

    response = client.get(
        "/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["email"] == payload["email"]


def test_me_without_token(client):
    response = client.get("/me")

    assert response.status_code == 401
    
def test_optional_auth_without_token(client):
    response = client.post(
        "/shorten",
        json={"original_url": "https://example.com"}
    )

    assert response.status_code == 201


def test_optional_auth_with_valid_token(client):
    payload = {
        "name": "Test User",
        "email": "optional@example.com",
        "password": "StrongPass123"
    }

    client.post("/register", json=payload)

    login_response = client.post(
        "/login",
        json={
            "email": payload["email"],
            "password": payload["password"]
        }
    )

    token = login_response.json()["access_token"]

    response = client.post(
        "/shorten",
        json={"original_url": "https://example.com"},
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 201


def test_optional_auth_with_invalid_token(client):
    response = client.post(
        "/shorten",
        json={"original_url": "https://example.com"},
        headers={"Authorization": "Bearer invalid.token"}
    )

    assert response.status_code == 401
    
def test_guest_url_receives_guest_session_cookie(client):
    response = client.post(
        "/shorten",
        json={"original_url": "https://example.com"}
    )

    assert response.status_code == 201

    # Guest session cookie should exist
    assert "guest_session" in response.cookies

    # Cookie must be HTTP-only
    cookie_header = response.headers.get("set-cookie", "")
    assert "httponly" in cookie_header.lower()

    # Old claim token must not be exposed
    assert "claim_token" not in response.json()
    
def test_registered_user_does_not_receive_guest_session_cookie(client):
    payload = {
        "name": "Test User",
        "email": "registered@example.com",
        "password": "StrongPass123"
    }

    client.post("/register", json=payload)

    login_response = client.post(
        "/login",
        json={
            "email": payload["email"],
            "password": payload["password"]
        }
    )

    token = login_response.json()["access_token"]

    response = client.post(
        "/shorten",
        json={"original_url": "https://example.com"},
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 201
    assert "claim_token" not in response.json()
    assert "guest_session" not in response.headers.get("set-cookie", "")    
    
def test_guest_urls_share_same_session(client):
    first_response = client.post(
        "/shorten",
        json={"original_url": "https://example.com"}
    )

    assert first_response.status_code == 201

    first_cookie = client.cookies.get("guest_session")
    assert first_cookie is not None
    
    logger.info("First response status: %s", first_response.status_code)
    logger.info("First cookie exists: %s", first_cookie is not None)

    second_response = client.post(
        "/shorten",
        json={"original_url": "https://google.com"}
    )

    assert second_response.status_code == 201

    second_cookie = client.cookies.get("guest_session")

    logger.info("Second response status: %s", second_response.status_code)
    logger.info("Second cookie exists: %s", second_cookie is not None)

    logger.info("Cookies match: %s", first_cookie == second_cookie)


    assert first_cookie == second_cookie

    connection, cursor = get_connection()

    try:
        cursor.execute(
            """
            SELECT user_id, guest_session_id
            FROM urls
            ORDER BY id DESC
            LIMIT 2
            """
        )

        rows = cursor.fetchall()

        assert len(rows) == 2
        assert all(row[0] is None for row in rows)
        assert rows[0][1] == rows[1][1]
        assert rows[0][1] is not None

    finally:
        connection.close()
        
def test_guest_urls_automatically_migrate_after_login(client):
    # 1. Guest creates two URLs
    response1 = client.post(
        "/shorten",
        json={"original_url": "https://example.com"}
    )

    response2 = client.post(
        "/shorten",
        json={"original_url": "https://google.com"}
    )

    assert response1.status_code == 201
    assert response2.status_code == 201

    code1 = response1.json()["short_code"]
    code2 = response2.json()["short_code"]

    # 2. Register an account
    register_response = client.post(
        "/register",
        json={
            "name": "Migration User",
            "email": "migration_api@example.com",
            "password": "password123"
        }
    )

    assert register_response.status_code == 201
    print(register_response.json())

    # 3. Login using the same browser/client
    login_response = client.post(
        "/login",
        json={
            "email": "migration_api@example.com",
            "password": "password123"
        }
    )
    
    print(login_response.json())
    
    assert login_response.status_code == 200
    assert login_response.json()["migrated_urls"] == 0

    # 4. Verify database ownership
    connection, cursor = get_connection()

    try:
        cursor.execute(
            """
            SELECT user_id, guest_session_id
            FROM urls
            WHERE short_code IN (%s, %s)
            """,
            (code1, code2)
        )

        rows = cursor.fetchall()

        assert len(rows) == 2

        user_ids = {row[0] for row in rows}

        assert len(user_ids) == 1
        assert None not in user_ids
        assert all(row[1] is None for row in rows)

    finally:
        connection.close()

def test_guest_urls_migrate_after_registration(client):
    # Guest creates two URLs
    response1 = client.post(
        "/shorten",
        json={"original_url": "https://example.com"}
    )
    response2 = client.post(
        "/shorten",
        json={"original_url": "https://google.com"}
    )

    assert response1.status_code == 201
    assert response2.status_code == 201

    # Register using the same client (same guest cookie)
    register_response = client.post(
        "/register",
        json={
            "name": "Test User",
            "email": "testuser@example.com",
            "password": "testpassword123"
        }
    )

    assert register_response.status_code == 201
    assert register_response.json()["migrated_urls"] == 2
    
def test_guest_urls_migrate_on_login(client):
    # 1. Pre-existing user registers (no guest URLs yet)
    reg_res = client.post(
        "/register",
        json={"name": "Existing User", "email": "existing@example.com", "password": "password123"}
    )
    assert reg_res.status_code == 201
    user_id = reg_res.json()["id"]

    # 2. Guest creates 2 URLs
    res1 = client.post("/shorten", json={"original_url": "https://example.com"})
    res2 = client.post("/shorten", json={"original_url": "https://google.com"})
    code1, code2 = res1.json()["short_code"], res2.json()["short_code"]

    # 3. Login migrates the 2 guest URLs
    login_res = client.post(
        "/login",
        json={"email": "existing@example.com", "password": "password123"}
    )
    assert login_res.status_code == 200
    assert login_res.json()["migrated_urls"] == 2

    
def test_user_can_only_see_own_urls(client):
    # Register User A
    client.post("/register", json={
        "name": "User A",
        "email": "usera@example.com",
        "password": "password123"
    })

    # Login User A
    login_a = client.post("/login", json={
        "email": "usera@example.com",
        "password": "password123"
    })
    token_a = login_a.json()["access_token"]

    # User A creates URL
    client.post(
        "/shorten",
        json={"original_url": "https://example.com"},
        headers={"Authorization": f"Bearer {token_a}"}
    )

    # Register and login User B
    client.post("/register", json={
        "name": "User B",
        "email": "userb@example.com",
        "password": "password123"
    })

    login_b = client.post("/login", json={
        "email": "userb@example.com",
        "password": "password123"
    })
    token_b = login_b.json()["access_token"]

    logger.info(token_b)

    # User B should not see User A's URL
    response = client.get(
        "/urls",
        headers={"Authorization": f"Bearer {token_b}"}
    )

    assert response.status_code == 200
    logger.info(response.json())
    assert response.json()['urls'] == []
    
def test_user_can_delete_own_url(client):
    client.post("/register", json={
        "name": "Test User",
        "email": "delete@example.com",
        "password": "password123"
    })

    login = client.post("/login", json={
        "email": "delete@example.com",
        "password": "password123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    created = client.post(
        "/shorten",
        json={"original_url": "https://example.com"},
        headers=headers
    )

    code = created.json()["short_code"]

    response = client.delete(
        f"/urls/{code}",
        headers=headers
    )

    assert response.status_code == 200

    response = client.get("/urls", headers=headers)
    logger.info(response.json())
    assert response.json()['urls'] == []
        
def test_user_cannot_delete_others_url(client):
    # User A
    client.post("/register", json={
        "name": "User A",
        "email": "owner@example.com",
        "password": "password123"
    })

    login_a = client.post("/login", json={
        "email": "owner@example.com",
        "password": "password123"
    })

    token_a = login_a.json()["access_token"]

    created = client.post(
        "/shorten",
        json={"original_url": "https://example.com"},
        headers={"Authorization": f"Bearer {token_a}"}
    )

    code = created.json()["short_code"]

    # User B
    client.post("/register", json={
        "name": "User B",
        "email": "other@example.com",
        "password": "password123"
    })

    login_b = client.post("/login", json={
        "email": "other@example.com",
        "password": "password123"
    })

    token_b = login_b.json()["access_token"]

    response = client.delete(
        f"/urls/{code}",
        headers={"Authorization": f"Bearer {token_b}"}
    )

    assert response.status_code == 404

    # Verify URL still exists for owner
    response = client.get(
        "/urls",
        headers={"Authorization": f"Bearer {token_a}"}
    )
    logger.info(response.json())
    
    owner_urls = response.json()['urls']

    assert len(owner_urls) == 1
    
    
def test_guest_url_analytics_public(client):
    created = client.post(
        "/shorten",
        json={"original_url": "https://example.com"}
    )

    code = created.json()["short_code"]

    response = client.get(f"/analytics/{code}")

    assert response.status_code == 200
    assert "user_id" not in response.json()
    
def test_registered_url_analytics_requires_login(client):
    client.post("/register", json={
        "name": "Test User",
        "email": "analytics@example.com",
        "password": "password123"
    })

    login = client.post("/login", json={
        "email": "analytics@example.com",
        "password": "password123"
    })

    token = login.json()["access_token"]

    created = client.post(
        "/shorten",
        json={"original_url": "https://example.com"},
        headers={"Authorization": f"Bearer {token}"}
    )

    code = created.json()["short_code"]

    response = client.get(f"/analytics/{code}")

    assert response.status_code == 401

def test_user_cannot_view_others_analytics(client):
    # User A
    client.post("/register", json={
        "name": "User A",
        "email": "owner_analytics@example.com",
        "password": "password123"
    })

    login_a = client.post("/login", json={
        "email": "owner_analytics@example.com",
        "password": "password123"
    })

    token_a = login_a.json()["access_token"]

    created = client.post(
        "/shorten",
        json={"original_url": "https://example.com"},
        headers={"Authorization": f"Bearer {token_a}"}
    )

    code = created.json()["short_code"]

    # User B
    client.post("/register", json={
        "name": "User B",
        "email": "other_analytics@example.com",
        "password": "password123"
    })

    login_b = client.post("/login", json={
        "email": "other_analytics@example.com",
        "password": "password123"
    })

    token_b = login_b.json()["access_token"]

    response = client.get(
        f"/analytics/{code}",
        headers={"Authorization": f"Bearer {token_b}"}
    )

    assert response.status_code == 404
    
def test_owner_can_view_own_analytics(client):
    client.post("/register", json={
        "name": "Test Owner",
        "email": "owner@example.com",
        "password": "password123"
    })

    login = client.post("/login", json={
        "email": "owner@example.com",
        "password": "password123"
    })

    token = login.json()["access_token"]

    created = client.post(
        "/shorten",
        json={"original_url": "https://example.com"},
        headers={"Authorization": f"Bearer {token}"}
    )

    code = created.json()["short_code"]

    response = client.get(
        f"/analytics/{code}",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["short_code"] == code
    assert "user_id" not in response.json()
    
def test_protected_endpoints_require_authentication(client):
    # Profile
    profile = client.get("/me")
    assert profile.status_code == 401

    # User URLs
    urls = client.get("/urls")
    assert urls.status_code == 401

    # URL deletion
    deletion = client.delete("/urls/abc123")
    assert deletion.status_code == 401
    

def test_guest_rate_limit_api(client):
    for _ in range(5):
        response = client.post(
            "/shorten",
            json={"original_url": "https://example.com"}
        )
        assert response.status_code == 201

    response = client.post(
        "/shorten",
        json={"original_url": "https://example.com"}
    )

    assert response.status_code == 429


def test_authenticated_rate_limit_api(client):
    # Register user
    payload = {
        "name": "Rate Limit User",
        "email": "rate_limit@example.com",
        "password": "StrongPass123"
    }

    client.post("/register", json=payload)

    login_response = client.post(
        "/login",
        json={
            "email": payload["email"],
            "password": payload["password"]
        }
    )

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    for _ in range(20):
        response = client.post(
            "/shorten",
            json={"original_url": "https://example.com"},
            headers=headers
        )

        assert response.status_code == 201

    response = client.post(
        "/shorten",
        json={"original_url": "https://example.com"},
        headers=headers
    )

    assert response.status_code == 429


def test_shorten_url_with_custom_code(client):
    response = client.post(
        "/shorten",
        json={
            "original_url": "https://google.com",
            "custom_code": "my-ggl"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["short_code"] == "my-ggl"
    assert data["short_url"].endswith("/my-ggl")
    
def test_duplicate_custom_code_returns_409(client):
    payload = {
        "original_url": "https://google.com",
        "custom_code": "duptst"
    }

    first_response = client.post("/shorten", json=payload)

    assert first_response.status_code == 201

    second_response = client.post(
        "/shorten",
        json={
            "original_url": "https://github.com",
            "custom_code": "duptst"
        }
    )

    assert second_response.status_code == 409
    

def test_invalid_custom_code_returns_422(client):
    response = client.post(
        "/shorten",
        json={
            "original_url": "https://google.com",
            "custom_code": "ab@123"
        }
    )

    assert response.status_code == 422
    
def test_shorten_url_without_custom_code(client):
    response = client.post(
        "/shorten",
        json={
            "original_url": "https://google.com"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert len(data["short_code"]) == 6
    assert data["short_code"].isalnum()


def test_expired_url_returns_410(client):
    start_time = datetime(2026, 12, 26, 12, 0, tzinfo=timezone.utc)  # noqa: UP017

    with freeze_time(start_time) as frozen_time:
        payload = {
            "original_url": "https://example.com",
            "expires_at": (start_time + timedelta(hours=1)).isoformat(),
        }
        create_response = client.post("/shorten", json=payload)
        assert create_response.status_code == 201
        code = create_response.json()["short_code"]

        # Fast-forward 2 hours so the URL is now expired
        frozen_time.tick(delta=timedelta(hours=2))

        redirect_response = client.get(f"/{code}", follow_redirects=False)
        assert redirect_response.status_code == 410
        assert redirect_response.json()["detail"] == "This short URL has expired"

def test_user_urls_default_pagination(client):
    # Register user
    client.post("/register", json={
        "name": "Pagination User",
        "email": "pagination@example.com",
        "password": "password123"
    })

    # Login
    login = client.post("/login", json={
        "email": "pagination@example.com",
        "password": "password123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create 12 URLs
    for i in range(12):
        response = client.post(
            "/shorten",
            json={"original_url": f"https://example{i}.com"},
            headers=headers
        )
        assert response.status_code == 201

    # Fetch first page
    response = client.get("/urls", headers=headers)

    assert response.status_code == 200

    data = response.json()

    assert len(data["urls"]) == 10
    assert data["total"] == 12
    assert data["skip"] == 0
    assert data["limit"] == 10
    
def test_user_urls_next_page(client):
    # Register user
    client.post("/register", json={
        "name": "Next Page User",
        "email": "nextpage@example.com",
        "password": "password123"
    })

    login = client.post("/login", json={
        "email": "nextpage@example.com",
        "password": "password123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create 5 URLs
    for i in range(5):
        client.post(
            "/shorten",
            json={"original_url": f"https://example{i}.com"},
            headers=headers
        )

    response = client.get(
        "/urls?skip=2&limit=2",
        headers=headers
    )

    data = response.json()

    assert response.status_code == 200
    assert len(data["urls"]) == 2
    assert data["total"] == 5
    assert data["skip"] == 2
    assert data["limit"] == 2
    
def test_user_urls_invalid_pagination(client):
    # Register and login
    client.post("/register", json={
        "name": "Invalid Pagination",
        "email": "invalidpagination@example.com",
        "password": "password123"
    })

    login = client.post("/login", json={
        "email": "invalidpagination@example.com",
        "password": "password123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Negative skip
    response = client.get("/urls?skip=-1", headers=headers)
    assert response.status_code == 422

    # Limit greater than 100
    response = client.get("/urls?limit=101", headers=headers)
    assert response.status_code == 422

    # Limit zero
    response = client.get("/urls?limit=0", headers=headers)
    assert response.status_code == 422

def test_user_can_search_urls(client):
    client.post("/register", json={
        "name": "Search User",
        "email": "search@example.com",
        "password": "password123"
    })

    login = client.post("/login", json={
        "email": "search@example.com",
        "password": "password123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    client.post("/shorten", json={
        "original_url": "https://github.com/example"
    }, headers=headers)

    client.post("/shorten", json={
        "original_url": "https://google.com"
    }, headers=headers)

    response = client.get(
        "/urls?search=github",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert len(response.json()["urls"]) == 1
    assert "github" in response.json()["urls"][0]["original_url"]


def test_user_can_filter_urls_by_min_clicks(client):
    client.post("/register", json={
        "name": "Click Filter User",
        "email": "clickfilter@example.com",
        "password": "password123"
    })

    login = client.post("/login", json={
        "email": "clickfilter@example.com",
        "password": "password123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    response1 = client.post("/shorten", json={
        "original_url": "https://example1.com"
    }, headers=headers)

    response2 = client.post("/shorten", json={
        "original_url": "https://example2.com"
    }, headers=headers)

    code1 = response1.json()["short_code"]
    code2 = response2.json()["short_code"]

    connection, cursor = get_connection()

    try:
        cursor.execute(
            "UPDATE urls SET click_count = 5 WHERE short_code = %s",
            (code1,)
        )

        cursor.execute(
            "UPDATE urls SET click_count = 10 WHERE short_code = %s",
            (code2,)
        )

        connection.commit()

    finally:
        connection.close()

    response = client.get(
        "/urls?min_clicks=6",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert len(response.json()["urls"]) == 1
    assert response.json()["urls"][0]["short_code"] == code2
    assert response.json()["urls"][0]["click_count"] == 10
    
def test_url_search_is_case_insensitive(client):
    client.post("/register", json={
        "name": "Case Search User",
        "email": "casesearch@example.com",
        "password": "password123"
    })

    login = client.post("/login", json={
        "email": "casesearch@example.com",
        "password": "password123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    client.post("/shorten", json={
        "original_url": "https://github.com/example"
    }, headers=headers)

    response = client.get(
        "/urls?search=GITHUB",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert len(response.json()["urls"]) == 1
    
def test_url_search_works_with_pagination(client):
    client.post("/register", json={
        "name": "Pagination Search User",
        "email": "paginationsearch@example.com",
        "password": "password123"
    })

    login = client.post("/login", json={
        "email": "paginationsearch@example.com",
        "password": "password123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    for i in range(5):
        client.post("/shorten", json={
            "original_url": f"https://github.com/project{i}"
        }, headers=headers)

    response = client.get(
        "/urls?search=github&skip=1&limit=2",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()["urls"]) == 2
    assert response.json()["total"] == 5
    assert response.json()["skip"] == 1
    assert response.json()["limit"] == 2
    
def test_url_search_returns_empty_results(client):
    client.post("/register", json={
        "name": "Empty Search User",
        "email": "emptysearch@example.com",
        "password": "password123"
    })

    login = client.post("/login", json={
        "email": "emptysearch@example.com",
        "password": "password123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get(
        "/urls?search=nonexistentdomain123",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["urls"] == []
    assert response.json()["total"] == 0
    
def test_min_clicks_zero_returns_all_urls(client):
    client.post("/register", json={
        "name": "Zero Click User",
        "email": "zeroclick@example.com",
        "password": "password123"
    })

    login = client.post("/login", json={
        "email": "zeroclick@example.com",
        "password": "password123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    for i in range(2):
        client.post("/shorten", json={
            "original_url": f"https://example{i}.com"
        }, headers=headers)

    response = client.get(
        "/urls?min_clicks=0",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert len(response.json()["urls"]) == 2
    
def test_negative_min_clicks_rejected(client):
    client.post("/register", json={
        "name": "Negative Click User",
        "email": "negativeclick@example.com",
        "password": "password123"
    })

    login = client.post("/login", json={
        "email": "negativeclick@example.com",
        "password": "password123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get(
        "/urls?min_clicks=-1",
        headers=headers
    )

    assert response.status_code == 422
    
def test_user_can_search_by_short_code(client):
    client.post("/register", json={
        "name": "Code Search User",
        "email": "codesearch@example.com",
        "password": "password123"
    })

    login = client.post("/login", json={
        "email": "codesearch@example.com",
        "password": "password123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    created = client.post("/shorten", json={
        "original_url": "https://example.com"
    }, headers=headers)

    code = created.json()["short_code"]

    response = client.get(
        f"/urls?search={code}",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["urls"][0]["short_code"] == code

def test_empty_search_returns_all_urls(client):
    client.post("/register", json={
        "name": "Empty Query User",
        "email": "emptyquery@example.com",
        "password": "password123"
    })

    login = client.post("/login", json={
        "email": "emptyquery@example.com",
        "password": "password123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    for i in range(2):
        client.post("/shorten", json={
            "original_url": f"https://example{i}.com"
        }, headers=headers)

    response = client.get(
        "/urls?search=",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert len(response.json()["urls"]) == 2
    
def test_user_cannot_search_other_users_urls(client):
    # Register User A
    client.post("/register", json={
        "name": "User A",
        "email": "searchusera@example.com",
        "password": "password123"
    })

    login_a = client.post("/login", json={
        "email": "searchusera@example.com",
        "password": "password123"
    })

    token_a = login_a.json()["access_token"]

    headers_a = {"Authorization": f"Bearer {token_a}"}

    client.post("/shorten", json={
        "original_url": "https://github.com/private-project"
    }, headers=headers_a)

    # Register User B
    client.post("/register", json={
        "name": "User B",
        "email": "searchuserb@example.com",
        "password": "password123"
    })

    login_b = client.post("/login", json={
        "email": "searchuserb@example.com",
        "password": "password123"
    })

    token_b = login_b.json()["access_token"]

    headers_b = {"Authorization": f"Bearer {token_b}"}

    response = client.get(
        "/urls?search=github",
        headers=headers_b
    )

    assert response.status_code == 200
    assert response.json()["urls"] == []
    assert response.json()["total"] == 0


def test_unhandled_exception_returns_generic_500(client):
    test_client = TestClient(
        app,
        raise_server_exceptions=False
    )
    
    response = test_client.get("/test-error")
    
    assert response.status_code == 500
    assert response.json() == {
        "detail": "Internal server error"
    }
    
def test_request_logging_middleware(caplog,client):
    import logging

    with caplog.at_level(logging.INFO, logger="middleware"):
        response = client.get("/health")

    assert response.status_code == 200

    assert any(
        "GET /health" in record.message
        and "Status: 200" in record.message
        and "Duration:" in record.message
        for record in caplog.records
    )