
import hashlib
import logging
from datetime import UTC, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl , Field, field_validator
from typing import Optional

from auth import get_current_user, get_optional_current_user
from database import get_connection
from models import (
    create_guest_session,
    create_short_url,
    delete_user_url,
    generate_guest_session_token,
    get_guest_session_by_token,
    get_original_url,
    get_user_urls,
    increment_click_count,
)
from rate_limiter import check_rate_limit, get_rate_limit_key
from auth import get_optional_current_user

from fastapi import Query

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

router = APIRouter()


class URLRequest(BaseModel):
    original_url: HttpUrl
    custom_code: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=20,
        pattern=r"^[a-zA-Z0-9_-]+$"
    )
    expires_at: Optional[datetime] = Field(
        default=None
    )
    
    @field_validator("expires_at")
    @classmethod
    def validate(cls, value):
        if value is None:
            return value

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("expires_at must include a timezone.")
        
        if value<=datetime.now(UTC):
            raise ValueError("expires_at must be in the future.")
    
        return value

@router.post("/shorten", status_code=201)
def shorten_url(
    data: URLRequest,
    request: Request,
    response: Response,
    current_user: dict | None = Depends(get_optional_current_user)
):
    logger.info(data)
    key = get_rate_limit_key(request, current_user)

    limit = 20 if current_user else 5

    rate_limit_info = check_rate_limit(
        key=key,
        limit=limit,
        window_seconds=120
    )
    
    response.headers["X-RateLimit-Limit"] = str(
        rate_limit_info["limit"]
    )
    
    response.headers["X-RateLimit-Remaining"] = str(
        rate_limit_info["remaining"]
    )
    
    response.headers["X-RateLimit-Reset"] = str(
        rate_limit_info["reset_after"]
    )

    original_url = str(data.original_url)

    connection, cursor = get_connection()

    try:
        user_id = current_user["id"] if current_user else None
        guest_session_id = None
        guest_token = None

        # Guest session handling
        if current_user is None:
            guest_token = request.cookies.get("guest_session")

            logger.debug("Recieved guest cookie: %s", bool(guest_token))

            if guest_token:
                token_hash = hashlib.sha256(
                    guest_token.encode()
                ).hexdigest()

                session = get_guest_session_by_token(
                    token_hash,
                    cursor
                )

                logger.debug(
                    "Guest session lookup result: %s",
                    session is not None
                )

                if (
                    session is not None
                    and session[1] > datetime.now(UTC)
                    and session[2] is None
                ):
                    guest_session_id = session[0]
                    logger.info(
                        "Reusing guest session ID: %s",
                        guest_session_id
                    )
                else:
                    logger.warning("Guest session invalid or expired")
                    guest_token = None

            # Create a new guest session if required
            if guest_session_id is None:
                guest_token, token_hash = generate_guest_session_token()

                guest_session_id = create_guest_session(
                    token_hash,
                    cursor,
                    connection
                )

                logger.info(
                    "Created new guest session ID: %s",
                    guest_session_id
                )

        try:
        # Create the short URL
            code, url_id = create_short_url(
                original_url,
                cursor,
                connection,
                user_id=user_id,
                guest_session_id=guest_session_id,
                custom_code= data.custom_code,
                expires_at=data.expires_at
            )
        except ValueError as error:
            raise HTTPException(
                status_code=409,
                detail=str(error)
            )
    
        # Set cookie for guest users
        if current_user is None:
            response.set_cookie(
                key="guest_session",
                value=guest_token,
                httponly=True,
                secure=request.url.scheme == "https",
                samesite="lax",
                max_age=30 * 24 * 60 * 60,
                path="/"
            )

        return {
            "short_code": code,
            "short_url": str(request.base_url).rstrip("/") + f"/{code}",
            "original_url": original_url
        }

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    finally:
        connection.close()


@router.get("/urls")
def get_my_urls(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    search: Optional[str] = Query(default=None, max_length=200),
    min_clicks: Optional[int] = Query(default=None, ge=0),
    current_user: dict = Depends(get_current_user)
):
    connection, cursor = get_connection()

    try:
        urls, total = get_user_urls(
            current_user["id"],
            cursor,
            skip=skip,
            limit=limit,
            search=search,
            min_clicks=min_clicks
        )

        return {
            "urls": [
                {
                    "short_code": url[0],
                    "original_url": url[1],
                    "created_at": url[2],
                    "click_count": url[3]
                }
                for url in urls
            ],
            "total": total,
            "skip": skip,
            "limit": limit
        }

    finally:
        connection.close()
        

@router.delete("/urls/{code}")
def delete_my_url(
    code: str,
    current_user: dict = Depends(get_current_user)
):
    connection, cursor = get_connection()

    try:
        deleted = delete_user_url(
            code,
            current_user["id"],
            cursor,
            connection
        )

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail="URL not found"
            )

        return {"message": "URL deleted successfully"}

    finally:
        connection.close()

@router.get("/{code}")
def redirect_url(code: str):
    connection, cursor = get_connection()

    try:
        result = get_original_url(code, cursor)

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="URL not found"
            )
            
        original_url , expires_at = result

        # Check URL expiration
        if (
            expires_at is not None
            and expires_at <= datetime.now(timezone.utc)
        ):
            raise HTTPException(
                status_code=410,
                detail="This short URL has expired"
            )

        increment_click_count(code, cursor, connection)

        return RedirectResponse(
            url=original_url,
            status_code=302
        )

    finally:
        connection.close()
