from fastapi import APIRouter, Depends, HTTPException

from auth import get_optional_current_user
from database import get_connection
from models import get_click_count

router = APIRouter()


@router.get("/analytics/{code}")
def get_url_analytics(
    code: str,
    current_user: dict | None = Depends(get_optional_current_user)
):
    connection, cursor = get_connection()

    try:
        analytics = get_click_count(code, cursor)

        if analytics is None:
            raise HTTPException(
                status_code=404,
                detail="URL not found"
            )

        owner_id = analytics["user_id"]

        # Registered URL: only owner can access analytics
        if owner_id is not None:
            if current_user is None:
                raise HTTPException(
                    status_code=401,
                    detail="Authentication required"
                )

            if current_user["id"] != owner_id:
                raise HTTPException(
                    status_code=404,
                    detail="URL not found"
                )

        # Guest URL: analytics remain public
        analytics.pop("user_id")

        return analytics

    finally:
        connection.close()

