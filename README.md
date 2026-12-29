

# Multi-User URL Shortening Platform

A backend-focused URL shortening platform built with **Python, FastAPI, and PostgreSQL**. It supports URL shortening, click analytics, JWT-based authentication, guest sessions, custom short URLs, URL expiration, rate limiting, pagination, search, and filtering.

The application is deployed using **Render** with **Neon PostgreSQL**.

> **Project status:** V1, V2, V3, and V4 features have been implemented and tested. Production deployment and ongoing improvements are part of the project lifecycle.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Key Engineering Details](#key-engineering-details)
- [API Reference](#api-reference)
- [Database Model](#database-model)
- [Local Setup](#local-setup)
- [Environment Variables](#environment-variables)
- [Running the Application](#running-the-application)
- [Running Tests](#running-tests)
- [Deployment](#deployment)
- [Limitations](#limitations)
- [Roadmap](#roadmap)
- [Author](#author)

---

## Overview

The project started as a basic URL shortener and evolved into a multi-user backend application.

Users can shorten URLs without creating an account. Guest sessions allow URLs to remain associated with the same browser. If a guest later registers or logs in from that browser, their existing URLs can be migrated to their registered account.

Registered users can manage their own URLs, access private analytics, create custom short URLs, and filter their URL collections.

The application also includes rate limiting, URL expiration, structured request logging, and centralized exception handling.

---

## Features

### V1 — Core URL Shortening

- Convert long URLs into short URLs.
- Generate random 6-character alphanumeric short codes.
- Handle short-code collisions.
- Persist URL mappings in PostgreSQL.
- Redirect short URLs to their original destinations.
- Enforce unique short codes through database constraints.
- Automated API and model tests.

### V2 — Click Analytics

- Track successful redirects using a click counter.
- Retrieve click counts through an analytics endpoint.
- Store analytics data alongside URL records.
- Prevent click counts from increasing for expired URLs.
- Test analytics behavior.

### V3 — Authentication and User Management

- User registration and login.
- Argon2 password hashing.
- JWT access-token authentication.
- Authenticated user profile endpoint.
- Guest sessions managed through HTTP-only cookies.
- Guest session tokens stored as SHA-256 hashes in PostgreSQL.
- Automatic migration of guest-created URLs after registration or login.
- User-specific URL listing and ownership-based deletion.
- Access-controlled analytics for registered users.
- Ownership isolation between different users.

### V4 — Production and Backend Improvements

#### 1. Rate Limiting

- In-memory rate limiting using Python dictionaries.
- Thread-safe request tracking using `threading.Lock`.
- Separate request limits for guests and authenticated users.
- Guests: 5 requests per 120 seconds.
- Authenticated users: 20 requests per 120 seconds.
- HTTP `429 Too Many Requests` when limits are exceeded.
- Rate-limit response headers:
  - `X-RateLimit-Limit`
  - `X-RateLimit-Remaining`
  - `X-RateLimit-Reset`
  - `Retry-After`

#### 2. Custom Short URLs

- Allow users to provide their own short codes.
- Custom codes must be between 3 and 20 characters.
- Allow alphanumeric characters, underscores, and hyphens.
- Reject duplicate custom codes.
- Automatically generate a random short code when a custom code is not provided.

#### 3. URL Expiration

- Support optional URL expiration timestamps.
- URLs without expiration remain valid indefinitely.
- Validate that expiration timestamps include timezone information.
- Reject expiration timestamps in the past.
- Return HTTP `410 Gone` for expired URLs.
- Do not increment click counts for expired URLs.

#### 4. Pagination

- Paginated URL listing for authenticated users.
- Support `skip` and `limit` query parameters.
- Default page size of 10 URLs.
- Maximum page size of 100 URLs.
- Return total matching URL count alongside paginated results.

#### 5. Search and Filtering

- Search URLs using short codes.
- Search using original URLs.
- Case-insensitive search through PostgreSQL `ILIKE`.
- Filter URLs using minimum click counts.
- Combine search, filtering, and pagination.
- Maintain user ownership restrictions across all queries.

#### 6. Logging and Error Handling

- Centralized exception handling for unexpected application errors.
- Generic HTTP 500 responses without exposing internal exception details.
- HTTP request logging.
- Request processing duration tracking.
- Database connection and query failure logging.
- Authentication event logging.
- Transaction rollback when database operations fail.
- Avoid logging passwords, JWTs, guest tokens, and database credentials.

---

## Tech Stack

| Category | Technology |
|---|---|
| Language | Python |
| API Framework | FastAPI |
| Database | PostgreSQL |
| Database Hosting | Neon |
| Database Driver | Psycopg |
| Authentication | JWT |
| Password Hashing | Argon2 |
| Input Validation | Pydantic |
| Rate Limiting | Python, threading |
| Testing | Pytest, HTTPX |
| Application Hosting | Render |
| Version Control | Git, GitHub |

---

## Architecture

The application follows a modular structure that separates API routes, database operations, authentication, middleware, and error handling.

### Project Structure

```text
url-shortener/
│
├── app.py
├── database.py
├── auth.py
├── users.py
├── rate_limiter.py
├── middleware.py
├── exceptions.py
│
├── routes/
│   ├── __init__.py
│   ├── auth_routes.py
│   ├── url_routes.py
│   └── analytics_routes.py
│
├── models/
│   ├── __init__.py
│   ├── url.py
│   ├── analytics.py
│   └── guest_session.py
│
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   ├── test_models.py
│   ├── test_rate_limiter.py
│   └── test_database.py
│
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

### Request Flow

```text
Client
  |
  v
FastAPI Application
  |
  v
Request Logging Middleware
  |
  v
API Routers
  |
  +---- Authentication and Authorization
  |
  +---- Rate Limiting
  |
  +---- URL Shortening and Redirect Logic
  |
  +---- Guest Session Management
  |
  +---- Analytics
  |
  v
Models and Database Operations
  |
  v
PostgreSQL (Neon)
```

The application uses separate modules for different responsibilities:

- `app.py`: Application initialization and router registration.
- `routes/`: API endpoint definitions.
- `models/`: Database operations and application data access.
- `database.py`: Database connection and table initialization.
- `auth.py`: JWT creation and authentication dependencies.
- `users.py`: User creation, retrieval, and password operations.
- `rate_limiter.py`: Request rate limiting.
- `middleware.py`: HTTP request logging.
- `exceptions.py`: Global exception handling.

---

## Key Engineering Details

### 1. Short-Code Generation and Collision Handling

- Generates random 6-character alphanumeric codes.
- Checks for existing codes before insertion.
- Uses a database uniqueness constraint as the final safeguard against duplicate codes.
- Retries code generation when collisions occur.
- Supports user-defined custom codes.

### 2. Password Security and Authentication

- Passwords are hashed using Argon2 before storage.
- Successful login generates a JWT access token.
- Protected endpoints validate access tokens.
- Missing, invalid, and expired tokens are handled by the authentication layer.
- User-specific resources are protected through ownership checks.

### 3. Guest Sessions

Guests can create and use shortened URLs without registering.

The guest-session flow:

1. A guest sends a URL-shortening request.
2. The application creates a guest session if one does not already exist.
3. The raw session token is sent to the browser through an HTTP-only cookie.
4. A SHA-256 hash of the token is stored in PostgreSQL.
5. URLs created during the session are associated with that guest session.

Guest sessions have a **30-day validity period**.

### 4. Automatic Guest-to-User Migration

When a guest registers or logs in from the same browser, the application can associate existing guest URLs with their registered account.

The migration process:

1. Identifies the guest session using its token hash.
2. Uses PostgreSQL `SELECT ... FOR UPDATE` to lock the relevant session row.
3. Updates guest URLs with the registered user's ID.
4. Clears the guest-session association from those URLs.
5. Records the migration timestamp.
6. Commits the transaction.
7. Clears the guest-session cookie.

The database transaction helps maintain consistent ownership during migration.

### 5. Ownership and Analytics Access Control

Registered users can list and delete only URLs they own.

Analytics access follows these rules:

| URL Type / Request | Expected Access |
|---|---|
| Guest URL | Public analytics |
| Registered URL, owner authenticated | Allowed |
| Registered URL, unauthenticated | `401 Unauthorized` |
| Registered URL, authenticated as another user | `404 Not Found` |

### 6. Rate Limiting

The application uses an in-memory fixed-window rate limiter.

| User Type | Request Limit | Time Window |
|---|---:|---:|
| Guest | 5 | 120 seconds |
| Authenticated | 20 | 120 seconds |

Implementation details:

- Uses `time.monotonic()` for reliable time measurement.
- Uses a thread lock to protect shared in-memory state.
- Cleans up expired rate-limit entries.
- Returns HTTP 429 when the request limit is exceeded.

**Current limitation:** Rate-limit data is stored in application memory. It is not shared across multiple application instances or worker processes, and it resets when the application restarts.

### 7. URL Expiration

Each URL can optionally have an expiration timestamp.

- Expiration is stored using PostgreSQL `TIMESTAMPTZ`.
- Timezone-aware timestamps are required.
- Expired URLs return HTTP 410.
- Expired URLs do not increment click counts.
- URLs without an expiration timestamp remain valid.

### 8. Pagination, Search, and Filtering

The authenticated URL listing endpoint supports:

- Offset-based pagination.
- Case-insensitive short-code search.
- Original URL search.
- Minimum click-count filtering.
- Combined filtering and pagination.

All queries are scoped to the authenticated user's ID to preserve ownership isolation.

### 9. Logging and Error Handling

The application uses Python's standard logging module.

Request logs include:

- HTTP method.
- Request path.
- Response status code.
- Processing duration.

Database errors and unexpected application exceptions are logged with traceback information.

The global exception handler returns a generic response:

```json
{
  "detail": "Internal server error"
}
```

Sensitive information such as passwords, access tokens, guest tokens, and database credentials should never be included in logs.

---

## API Reference

The following table summarizes the main API operations.

For exact request and response schemas, use the interactive FastAPI documentation at `/docs`.

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| `POST` | `/shorten` | Create a shortened URL | Guest or authenticated |
| `GET` | `/{code}` | Redirect to original URL | Public |
| `GET` | `/analytics/{code}` | Retrieve click analytics | Depends on ownership |
| `POST` | `/register` | Register a user | Public |
| `POST` | `/login` | Authenticate a user | Public |
| `GET` | `/me` | Retrieve current user information | Authenticated |
| `GET` | `/urls` | List the current user's URLs | Authenticated |
| `DELETE` | `/urls/{code}` | Delete an owned URL | Authenticated |
| `GET` | `/health` | Check application health | Public |

### 1. Create a Short URL

**Endpoint:** `POST /shorten`

Example request:

```json
{
  "original_url": "https://www.example.com",
  "custom_code": "my-link",
  "expires_at": "2027-01-01T12:00:00+05:30"
}
```

Both `custom_code` and `expires_at` are optional.

Without a custom code, the application generates a random short code.

### 2. Redirect

**Endpoint:** `GET /{code}`

Redirects the user to the original URL.

Possible responses:

- `302 Found` — Successful redirect.
- `404 Not Found` — Short code does not exist.
- `410 Gone` — URL has expired.

### 3. Retrieve Analytics

**Endpoint:** `GET /analytics/{code}`

Returns click analytics according to the URL ownership rules.

### 4. Register

**Endpoint:** `POST /register`

Creates a new registered user.

### 5. Login

**Endpoint:** `POST /login`

Authenticates a user and returns a JWT access token.

### 6. Retrieve Current User

**Endpoint:** `GET /me`

Requires a valid bearer token.

### 7. List User URLs

**Endpoint:** `GET /urls`

Supports the following query parameters:

| Parameter | Default | Validation | Description |
|---|---:|---|---|
| `skip` | `0` | Minimum 0 | Number of records to skip |
| `limit` | `10` | 1–100 | Maximum records to return |
| `search` | None | Maximum 200 characters | Search short code or original URL |
| `min_clicks` | None | Minimum 0 | Filter by minimum click count |

Example:

```http
GET /urls?skip=0&limit=10&search=google&min_clicks=5
```

Example response structure:

```json
{
  "urls": [],
  "total": 25,
  "skip": 0,
  "limit": 10
}
```

The `total` field represents the total number of records matching the applied filters, before pagination.

### 8. Delete a URL

**Endpoint:** `DELETE /urls/{code}`

Deletes a URL belonging to the authenticated user.

Users cannot delete URLs owned by other users.

---

## Database Model

The application uses PostgreSQL to persist users, URL mappings, and guest-session information.

### Main Entities

**Users**

- User ID.
- Name.
- Email.
- Hashed password.
- Account creation timestamp.

**URLs**

- URL ID.
- Short code.
- Original URL.
- Creation timestamp.
- Click count.
- Optional expiration timestamp.
- Optional registered user association.
- Optional guest session association.

**Guest Sessions**

- Session ID.
- SHA-256 hashed token.
- Creation timestamp.
- Expiration timestamp.

A URL can be associated with either a registered user or a guest session. During guest-to-user migration, ownership is transferred to the registered user and the guest association is cleared.

---

## Local Setup

### Prerequisites

- Python 3.10 or later.
- PostgreSQL database or Neon PostgreSQL.
- Git.

### 1. Clone the Repository

```bash
git clone https://github.com/Shivansh-Dutt/url-shortener.git

cd url-shortener
```

### 2. Create a Virtual Environment

Using Python:

```bash
python -m venv .venv
```

Windows Git Bash:

```bash
source .venv/Scripts/activate
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root.

Example:

```env
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DATABASE

JWT_SECRET_KEY=your_secure_random_secret

APP_ENV=development
```

For running tests, configure a separate test database:

```env
TEST_DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/TEST_DATABASE
```

The application uses `TEST_DATABASE_URL` when `APP_ENV=test`.

Never commit real database credentials, JWT secrets, or other sensitive values.

---

## Running the Application

Start the FastAPI application:

```bash
uvicorn app:app --reload
```

The application will be available at:

- API base: `http://127.0.0.1:8000`
- Interactive API documentation: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

---

## Running Tests

The project uses Pytest and HTTPX for automated testing.

Run the complete test suite:

```bash
pytest -q
```

Run tests with verbose output:

```bash
pytest -v
```

Run individual test modules:

```bash
pytest tests/test_api.py -q

pytest tests/test_models.py -q

pytest tests/test_rate_limiter.py -q

pytest tests/test_database.py -q
```

### Testing Coverage

The test suite covers:

- URL creation and redirects.
- Random short-code generation and collision handling.
- Custom short URL creation and duplicate rejection.
- URL expiration and expired URL behavior.
- Click analytics.
- User registration and authentication.
- JWT validation.
- Guest sessions and cookie security.
- Guest-to-user URL migration.
- URL ownership and access control.
- Rate limiting.
- Pagination.
- Search and filtering.
- Database failure handling and logging.
- Request logging and exception responses.

**Important:** Tests must use a dedicated test database. Never run destructive tests against production data.

---

## Deployment

The application is deployed using:

- **Render** — FastAPI application hosting.
- **Neon** — Managed PostgreSQL database.

### Render Configuration

Build command:

```bash
pip install -r requirements.txt
```

Start command:

```bash
uvicorn app:app --host 0.0.0.0 --port $PORT
```

### Required Environment Variables

Configure the following in Render:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Production PostgreSQL connection |
| `JWT_SECRET_KEY` | JWT signing secret |
| `APP_ENV` | Application environment |

### Deployment Verification

After deployment, verify:

1. `/health` returns a healthy response.
2. `/docs` loads successfully.
3. Guest URL shortening and redirects work.
4. Registration and login work.
5. Authenticated users can manage their own URLs.
6. Rate limiting works.
7. Custom short codes work.
8. URL expiration returns the expected response.
9. Pagination, search, and filtering work.
10. Ownership restrictions remain enforced.

Never expose production secrets in the repository or README.

---

## Limitations

The current implementation has some known architectural limitations:

- Rate limiting uses in-memory storage and is not distributed across multiple instances.
- Rate-limit state resets when the application restarts.
- Advanced monitoring and centralized log aggregation are not implemented.
- The application does not yet have a frontend dashboard.

These are potential areas for future development rather than blockers for the current feature set.

---

## Roadmap

### Advanced Backend Engineering

- Redis-backed distributed rate limiting.
- Redis caching.
- Background workers and task queues.
- Advanced API usage metrics.
- Centralized monitoring and alerting.
- Database connection pooling improvements.
- Load testing and performance optimization.

### Infrastructure and DevOps

- Docker containerization.
- GitHub Actions CI/CD.
- Automated deployment pipelines.
- Improved observability.
- Production performance monitoring.

### Frontend

- React or Next.js dashboard.
- Registration and login interface.
- URL creation and management.
- Click analytics visualizations.
- User account management.

---

## Author

**Shivansh Dutt**

- GitHub: [Shivansh-Dutt](https://github.com/Shivansh-Dutt)
- Repository: [URL Shortener](https://github.com/Shivansh-Dutt/url-shortener)
- LinkedIn: [LinkedIn Profile](https://www.linkedin.com/)

---

If you find this project interesting, feel free to explore the code and share feedback.

