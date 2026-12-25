
import pytest
from fastapi import HTTPException

from rate_limiter import (
    check_rate_limit,
    request_store,
)


@pytest.fixture(autouse=True)
def clear_rate_limit_store():
    request_store.clear()
    yield
    request_store.clear()


def test_guest_rate_limit():
    key = "guest:test-ip"

    for _ in range(5):
        check_rate_limit(key, limit=5)

    with pytest.raises(HTTPException) as exc:
        check_rate_limit(key, limit=5)

    assert exc.value.status_code == 429


def test_authenticated_user_rate_limit():
    key = "user:1"

    for _ in range(20):
        check_rate_limit(key, limit=20)

    with pytest.raises(HTTPException) as exc:
        check_rate_limit(key, limit=20)

    assert exc.value.status_code == 429


def test_different_users_have_separate_limits():
    check_rate_limit("user:1", limit=1)

    check_rate_limit("user:2", limit=1)

    with pytest.raises(HTTPException):
        check_rate_limit("user:1", limit=1)


def test_rate_limit_resets_after_window(monkeypatch):
    import rate_limiter

    fake_time = [100.0]

    monkeypatch.setattr(
        rate_limiter.time,
        "monotonic",
        lambda: fake_time[0]
    )

    check_rate_limit("guest:test", limit=1, window_seconds=60)

    fake_time[0] += 61

    # New window: request allowed
    check_rate_limit("guest:test", limit=1, window_seconds=60)


def test_expired_entries_are_cleaned():
    request_store["guest:old"] = (0.0, 5)

    check_rate_limit(
        "guest:new",
        limit=5,
        window_seconds=60
    )

    assert "guest:old" not in request_store
    assert "guest:new" in request_store
