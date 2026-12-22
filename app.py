
from fastapi import FastAPI, HTTPException, Request, Response
from datetime import datetime, timezone
from pydantic import BaseModel, HttpUrl

from database import get_connection, create_table
from models import create_short_url,delete_user_url, get_original_url, get_user_urls, increment_click_count, get_click_count , generate_claim_token, save_guest_claim_token, claim_guest_url,generate_guest_session_token,get_guest_session_by_token,create_guest_session,migrate_guest_urls

from fastapi.responses import RedirectResponse

from pydantic import BaseModel, Field
from users import get_user_by_email, hash_password, create_user

from auth import create_access_token
from users import authenticate_user

from fastapi import Depends
from auth import get_current_user , get_optional_current_user
import hashlib

import logging

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

app = FastAPI(title="URL Shortener API")

create_table()
class URLRequest(BaseModel):
    original_url: HttpUrl

class UserRegister(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)

class UserLogin(BaseModel):
    email: str
    password: str
class ClaimURLRequest(BaseModel):
    token: str = Field(min_length=1)


@app.post("/shorten", status_code=201)
def shorten_url(
    data: URLRequest,
    request: Request,
    response: Response,
    current_user: dict | None = Depends(get_optional_current_user)
):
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
                
                logger.debug("Guest session lookup result: %s", session is not None)

                if (
                    session is not None
                    and session[1] > datetime.now(timezone.utc)
                    and session[2] is None
                ):
                    guest_session_id = session[0]
                    logger.info("Reusing guest session ID: %s", guest_session_id)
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
                logger.info("Created new guest session ID: %s", guest_session_id)

        # Create the short URL
        code, url_id = create_short_url(
            original_url,
            cursor,
            connection,
            user_id=user_id,
            guest_session_id=guest_session_id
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


@app.get("/me")
def get_my_profile(current_user: dict = Depends(get_current_user)):
    return current_user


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



@app.post("/register", status_code=201)
def register_user(data: UserRegister, request: Request, response: Response):
    connection, cursor = get_connection()

    try:
        # Check whether email already exists
        existing_user = get_user_by_email(data.email, cursor)

        if existing_user:
            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )

        # Hash password
        hashed_password = hash_password(data.password)

        # Create user
        user = create_user(
            data.name,
            data.email,
            hashed_password,
            cursor,
            connection
        )
        
        if user is None:
            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )
        
        guest_token = request.cookies.get("guest_session")
        migrated_count = 0
        
        if guest_token:
            token_hash = hashlib.sha256(
                guest_token.encode()
            ).hexdigest()
        
            migrated_count = migrate_guest_urls(
                token_hash,
                user[0],
                cursor,
                connection
            )
        
            response.delete_cookie(
                key="guest_session",
                path="/"
            )

        return {
            "id": user[0],
            "name": user[1],
            "email": user[2],
            "created_at": user[3],
            "migrated_urls": migrated_count
        }

    finally:
        connection.close()

@app.post("/login")
def login_user(data: UserLogin,request: Request, response: Response):
    connection, cursor = get_connection()

    try:
        user = authenticate_user(data.email, data.password, cursor)

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )
        
        # Check whether browser has a guest session
        guest_token = request.cookies.get("guest_session")
        migrated_count = 0
        
        if guest_token:
            token_hash = hashlib.sha256(
                guest_token.encode()
            ).hexdigest()
            
            migrated_count = migrate_guest_urls(
                token_hash,
                user[0],
                cursor,
                connection
            )
            
            # clear old guest cookie after login
            response.delete_cookie(
                key="guest_session",
                path="/"
            )

        access_token = create_access_token(user[0])

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "migrated_urls": migrated_count
        }

    finally:
        connection.close()
        
@app.post("/claim")
def claim_url(
    data: ClaimURLRequest,
    current_user: dict = Depends(get_current_user)
):
    token_hash = hashlib.sha256(
        data.token.encode()
    ).hexdigest()

    connection, cursor = get_connection()

    try:
        success = claim_guest_url(
            token_hash,
            current_user["id"],
            cursor,
            connection
        )

        if not success:
            raise HTTPException(
                status_code=400,
                detail="Invalid, expired, or already used claim token"
            )

        return {
            "message": "URL successfully claimed"
        }

    finally:
        connection.close()

@app.get("/urls")
def get_my_urls(
    current_user: dict = Depends(get_current_user)
):
    connection, cursor = get_connection()
    
    try:
        urls = get_user_urls(current_user["id"], cursor)
        
        return [
            {
                "short_code": url[0],
                "original_url": url[1],
                "created_at" : url[2],
                "click_count": url[3]
            }
            for url in urls
        ]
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
        
@app.delete("/urls/{code}")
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