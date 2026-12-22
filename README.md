# Multi-User URL Shortening Platform

A backend-focused URL shortening platform built with **Python, FastAPI, and PostgreSQL**. It supports URL shortening, click analytics, JWT-based authentication, guest sessions, and automatic migration of guest-created URLs to registered user accounts.

The application is deployed using **Render** with **Neon PostgreSQL**.

> **Project status:** V1 (core URL shortening), V2 (click analytics), and V3 (authentication and user management) are implemented and deployed. Production hardening is ongoing.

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
- [Roadmap](#roadmap)

## Overview

The project began as a basic URL shortener and evolved into a multi-user backend application.

Users can shorten URLs without creating an account. Guest sessions allow their URLs to remain associated with the same browser. If a guest later registers or logs in from that browser, their existing URLs can be migrated to their account.

Registered users can manage their own URLs and access private analytics for URLs they own.

## Features

### V1 — Core URL Shortening

- Convert long URLs into short URLs.
- Generate random 6-character alphanumeric short codes.
- Handle short-code collisions.
- Persist URL mappings in PostgreSQL.
- Redirect short URLs to their original destinations.
- Automated API tests.

### V2 — Click Analytics

- Track successful redirects with a click counter.
- Retrieve click counts through an analytics endpoint.
- Store analytics data alongside URL records.
- Test analytics behavior.

### V3 — Authentication and User Management

- User registration and login.
- Argon2 password hashing; passwords are not stored in plaintext.
- JWT access-token authentication.
- Authenticated user profile endpoint.
- Guest sessions managed through HTTP-only cookies.
- Guest session tokens stored as SHA-256 hashes in the database.
- Automatic migration of guest-created URLs after registration or login.
- User-specific URL listing and ownership-based deletion.
- Access-controlled analytics for registered users.

## Tech Stack

| Category | Technology |
|---|---|
| Language | Python |
| API framework | FastAPI |
| Database | PostgreSQL |
| Database hosting | Neon |
| Authentication | JWT |
| Password hashing | Argon2 |
| Testing | Pytest, HTTPX |
| Application hosting | Render |
| Version control | Git, GitHub |

## Architecture

At a high level, the application follows this request flow:

```text
Client
  |
  v
FastAPI Application
  |
  +--> Authentication and authorization
  |
  +--> URL shortening and redirect logic
  |
  +--> Guest session management
  |
  +--> Analytics
  |
  v
PostgreSQL (Neon)
```

The API handles incoming requests, validates authentication and ownership where required, executes application logic, and persists data in PostgreSQL.

## Key Engineering Details

### 1. Short-code generation and collision handling

- Generates random 6-character alphanumeric codes.
- Checks for existing codes before insertion.
- Relies on a database uniqueness constraint as the final safeguard against duplicate codes.
- Retries code generation when a collision occurs.

### 2. Password security and authentication

- Passwords are hashed with Argon2 before storage.
- Successful login generates a JWT access token.
- Protected endpoints validate the token before returning user-specific data.
- Missing, invalid, and expired tokens are handled by the authentication layer.

### 3. Guest sessions

Guests can create and use shortened URLs without registering.

The guest-session flow:

1. A guest sends a URL-shortening request.
2. The application creates a guest session when one does not already exist.
3. The raw session token is sent to the browser in an HTTP-only cookie.
4. A SHA-256 hash of the token is stored in the database.
5. URLs created during the session are associated with the guest session.

Guest sessions have a **30-day validity period**.

### 4. Automatic guest-to-user migration

When a guest registers or logs in from the same browser, the application can associate their existing guest URLs with their registered account.

The migration process:

1. Identifies the guest session using the token hash.
2. Uses PostgreSQL `SELECT ... FOR UPDATE` to lock the relevant session row during migration.
3. Updates the guest URLs with the registered user's ID.
4. Clears the guest-session association from those URLs.
5. Records the claim timestamp.
6. Commits the transaction.
7. Clears the guest-session cookie.

The transaction helps keep the ownership transfer consistent if an error occurs during migration.

### 5. Ownership and analytics access control

Registered users can list and delete only URLs they own.

Analytics access follows these rules:

| URL type / request | Expected access |
|---|---|
| Guest URL | Public analytics |
| Registered URL, owner authenticated | Allowed |
| Registered URL, unauthenticated | `401 Unauthorized` |
| Registered URL, authenticated as another user | `404 Not Found` |

## API Reference

The following table summarizes the main API operations. For the exact request and response schemas, use the interactive FastAPI documentation at `/docs` on the deployed application or local server.

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| `POST` | `/shorten` | Create a shortened URL | Guest or authenticated |
| `GET` | `/{code}` | Redirect to the original URL | Public |
| `GET` | `/analytics/{code}` | Retrieve click analytics | Depends on URL ownership |
| `POST` | `/register` | Register a user | Public |
| `POST` | `/login` | Authenticate a user | Public |
| `GET` | `/me` | Retrieve current user information | Authenticated |
| `GET` | `/urls` | List the current user's URLs | Authenticated |
| `DELETE` | `/urls/{code}` | Delete an owned URL | Authenticated |

> **Note:** Confirm endpoint paths and methods against the current deployed OpenAPI specification before publishing this README. The table reflects the implemented project interface as currently documented.

## Database Model

The application uses PostgreSQL to persist users, URL mappings, and guest-session information.

The main entities are:

- **Users:** registered account information, including securely hashed passwords.
- **URLs:** original URL, short code, click count, and ownership associations.
- **Guest sessions:** hashed session token and session lifecycle information.

Conceptually, URL records can be associated with either a registered user or a guest session. During guest-to-user migration, ownership is transferred to the registered user and the guest association is cleared.

## Local Setup

### Prerequisites

- Python 3.10 or later
- PostgreSQL database (local PostgreSQL or a Neon database)
- Git

### 1. Clone the repository

```bash
git clone https://github.com/<your-github-username>/<your-repository-name>.git
cd <your-repository-name>
```

### 2. Create and activate a virtual environment

Using `uv`:

```bash
uv venv
```

On Windows Git Bash:

```bash
source .venv/Scripts/activate
```

On macOS/Linux:

```bash
source .venv/bin/activate
```

Alternatively, use Python's built-in `venv` module.

### 3. Install dependencies

If the repository contains `requirements.txt`:

```bash
pip install -r requirements.txt
```

Or with `uv`:

```bash
uv pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root. Use the variable names expected by your application.

Example template:

```env
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DATABASE
JWT_SECRET_KEY=replace_with_a_secure_random_secret
APP_ENV=development
```

> The names above are illustrative. Match them to the configuration used in your code. Never commit real database credentials, JWT secrets, or other sensitive values.

### 5. Start the application

```bash
uvicorn main:app --reload
```

If your FastAPI instance is in a different module, replace `main:app` with the correct import path.

Open:

- API base: `http://127.0.0.1:8000`
- Interactive API documentation: `http://127.0.0.1:8000/docs`

## Running Tests

Run the automated test suite with:

```bash
pytest
```

For verbose output:

```bash
pytest -v
```

The test suite uses Pytest and HTTPX to exercise API behavior, including URL operations, authentication, ownership permissions, and analytics access control.

Use a dedicated test database and test configuration. Avoid running tests against production data.

## Deployment

The application is deployed with:

- **Render** for hosting the FastAPI application.
- **Neon** for managed PostgreSQL.

For deployment:

1. Connect the GitHub repository to Render.
2. Configure the build and start commands for the application.
3. Add the required environment variables in Render.
4. Configure the Neon PostgreSQL connection string.
5. Deploy and verify the application through `/docs` and live API requests.

Do not expose production secrets in the repository or README.

## Roadmap

The following improvements are planned; they should not be considered implemented until completed and tested.

### Production hardening
- Live production smoke tests.
- Guest-session expiry and JWT edge-case tests.
- Concurrent migration tests.
- Improved test isolation.
- Cookie security review.
- Database transaction review.

### Backend improvements
- API rate limiting.
- Pagination for URL listings.
- Custom short URLs.
- URL expiration.
- Search and filtering.
- Structured logging and improved error handling.

### Advanced engineering
- Redis caching.
- Redis-backed rate limiting.
- Background workers and task queues.
- API usage metrics and monitoring.
- Docker containerization.
- GitHub Actions CI/CD.
- Load testing and performance analysis.

### Frontend
- React or Next.js dashboard.
- Registration and login interface.
- URL creation and management.
- Click analytics visualizations.

## Author

**Shivansh Dutt**

- GitHub: [Your GitHub Profile](https://github.com/<your-github-username>)
- LinkedIn: [Your LinkedIn Profile](https://www.linkedin.com/)

---

If you find this project interesting, feel free to explore the code and share feedback.
