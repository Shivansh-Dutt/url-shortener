
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, HttpUrl

from database import get_connection, create_table
from models import create_short_url, get_original_url, increment_click_count, get_click_count

from fastapi.responses import RedirectResponse

app = FastAPI(title="URL Shortener API")

create_table()


class URLRequest(BaseModel):
    original_url: HttpUrl


@app.post("/shorten", status_code=201)
def shorten_url(data: URLRequest,request: Request):
    original_url = str(data.original_url)

    connection, cursor = get_connection()

    try:
        code = create_short_url(
            original_url,
            cursor,
            connection
        )

        return {
            "short_code": code,
            "short_url" : str(request.base_url).rstrip("/") + f"/{code}",
            "original_url": original_url
        }

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    finally:
        connection.close()


@app.get("/{code}")
def redirect_url(code: str):
    connection, cursor = get_connection()

    try:
        original_url = get_original_url(code, cursor)

        if original_url is None:
            raise HTTPException(
                status_code=404,
                detail="URL not found"
            )
            
        increment_click_count(code, cursor, connection)

        return RedirectResponse(
            url=original_url,
            status_code=302
        )

    finally:
        connection.close()


@app.get("/analytics/{code}")
def get_url_analytics(code: str):
    connection, cursor = get_connection()

    try:
        analytics = get_click_count(code, cursor)

        if analytics is None:
            raise HTTPException(
                status_code=404,
                detail="URL not found"
            )

        return analytics

    finally:
        connection.close()
