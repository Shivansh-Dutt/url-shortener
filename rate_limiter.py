
import time
import threading

from fastapi import HTTPException


# key -> (window_start, request_count)
request_store = {}

lock = threading.Lock()


def cleanup_expired_entries(current_time, window_seconds):
    expired_keys = [
        key
        for key, (window_start, _) in request_store.items()
        if current_time - window_start >= window_seconds
    ]

    for key in expired_keys:
        del request_store[key]



def check_rate_limit(
    key: str,
    limit: int,
    window_seconds: int = 60
):
    current_time = time.monotonic()

    with lock:
        cleanup_expired_entries(current_time, window_seconds)

        bucket = request_store.get(key)

        if (
            bucket is None
            or current_time - bucket[0] >= window_seconds
        ):
            request_store[key] = (current_time, 1)
            window_start = current_time
            request_count = 1

        else:
            window_start, request_count = bucket

            if request_count >= limit:
                retry_after = max(
                    1,
                    int(window_seconds - (current_time - window_start))
                )

                raise HTTPException(
                    status_code=429,
                    detail="Rate limit exceeded. Try again later.",
                    headers={
                        "Retry-After": str(retry_after),
                        "X-RateLimit-Limit": str(limit),
                        "X-RateLimit-Remaining": "0"
                    }
                )

            request_count += 1

            request_store[key] = (
                window_start,
                request_count
            )

        remaining = max(0, limit - request_count)

        return {
            "limit": limit,
            "remaining": remaining,
            "reset_after": max(
                0,
                int(window_seconds - (current_time - window_start))
            )
        }

def get_rate_limit_key(request, current_user=None):
    if current_user:
        return f"user:{current_user['id']}"

    client_ip = request.client.host if request.client else "unknown"

    return f"guest:{client_ip}"
