import hashlib
import logging

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from auth import create_access_token, get_current_user
from database import get_connection
from models import migrate_guest_urls
from users import (
    authenticate_user,
    create_user,
    get_user_by_email,
    hash_password,
)

logger = logging.getLogger(__name__)

router = APIRouter()


class UserRegister(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: str
    password: str


@router.get("/me")
def get_my_profile(current_user: dict = Depends(get_current_user)):  # noqa: B008
    return current_user


@router.post("/register", status_code=201)
def register_user(data: UserRegister, request: Request, response: Response):
    connection, cursor = get_connection()

    try:
        existing_user = get_user_by_email(data.email, cursor)

        if existing_user:
            logger.warning("Registration failed: email already registered")

            raise HTTPException(status_code=409, detail="Email already registered")

        hashed_password = hash_password(data.password)

        user = create_user(data.name, data.email, hashed_password, cursor, connection)

        if user is None:
            logger.warning("Registration failed: email already registered")
            raise HTTPException(status_code=409, detail="Email already registered")

        guest_token = request.cookies.get("guest_session")
        migrated_count = 0

        if guest_token:
            token_hash = hashlib.sha256(guest_token.encode()).hexdigest()

            migrated_count = migrate_guest_urls(token_hash, user[0], cursor, connection)

            response.delete_cookie(key="guest_session", path="/")

        logger.info(
            "User registered successfully: user_id=%s, migrated_urls=%s",
            user[0],
            migrated_count,
        )

        return {
            "id": user[0],
            "name": user[1],
            "email": user[2],
            "created_at": user[3],
            "migrated_urls": migrated_count,
        }

    finally:
        connection.close()


@router.post("/login")
def login_user(data: UserLogin, request: Request, response: Response):
    connection, cursor = get_connection()

    try:
        user = authenticate_user(data.email, data.password, cursor)

        if user is None:
            logger.warning("Login failed: invalid credentials")
            
            raise HTTPException(status_code=401, detail="Invalid email or password")

        guest_token = request.cookies.get("guest_session")
        migrated_count = 0

        if guest_token:
            token_hash = hashlib.sha256(guest_token.encode()).hexdigest()

            migrated_count = migrate_guest_urls(token_hash, user[0], cursor, connection)

            response.delete_cookie(key="guest_session", path="/")

        access_token = create_access_token(user[0])

        logger.info(
            "User logged in successfully: user_id=%s, migrated_urls=%s",
            user[0],
            migrated_count
        )

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "migrated_urls": migrated_count,
        }

    finally:
        connection.close()
