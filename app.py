
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, HttpUrl

from database import get_connection, create_table
from models import create_short_url, get_original_url, increment_click_count, get_click_count

from fastapi.responses import RedirectResponse

from pydantic import BaseModel, Field
from users import get_user_by_email, hash_password, create_user

from auth import create_access_token
from users import authenticate_user

from fastapi import Depends
from auth import get_current_user , get_optional_current_user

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

@app.post("/shorten", status_code=201)
def shorten_url(data: URLRequest,request: Request,current_user: dict | None = Depends(get_optional_current_user)):
    original_url = str(data.original_url)

    connection, cursor = get_connection()

    try:
        
        user_id = current_user["id"] if current_user else None
        code = create_short_url(
            original_url,
            cursor,
            connection,
            user_id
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

@app.get("/me")
def get_my_profile(current_user: dict = Depends(get_current_user)):
    return current_user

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



@app.post("/register", status_code=201)
def register_user(data: UserRegister):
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

        return {
            "id": user[0],
            "name": user[1],
            "email": user[2],
            "created_at": user[3]
        }

    finally:
        connection.close()

@app.post("/login")
def login_user(data: UserLogin):
    connection, cursor = get_connection()

    try:
        user = authenticate_user(data.email, data.password, cursor)

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        access_token = create_access_token(user[0])

        return {
            "access_token": access_token,
            "token_type": "bearer"
        }

    finally:
        connection.close()
        
