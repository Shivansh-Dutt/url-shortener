# URL Shortener API

A simple RESTful URL Shortener built using **Python, FastAPI, and SQLite**.

Submit a long URL and receive a unique, shortened alphanumeric URL that redirects users to the original destination.

## Overview

This project provides an API for converting long URLs into shorter, easy-to-share URLs.

The generated short codes are stored in an SQLite database, allowing users to access their original URLs through redirection.

## Features

- Generate random 6-character alphanumeric short codes.
- Handle short-code collisions.
- Store URL mappings persistently using SQLite.
- Redirect short URLs to their original destinations.
- Validate submitted URLs using Pydantic.
- Return appropriate HTTP status codes for invalid or missing URLs.
- Automated API and model testing using Pytest.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| FastAPI | REST API framework |
| SQLite | Database |
| Pydantic | Request validation |
| Pytest | Automated testing |
| HTTPX | API testing client |

## Project Structure

```text
url-shortener/
│
├── tests/
│   ├── test_api.py
│   └── test_models.py
│
├── app.py
├── database.py
├── models.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Shivansh-Dutt/url-shortener.git
```

### 2. Navigate to the project directory

```bash
cd url-shortener
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the virtual environment

**Windows:**

```bash
venv\Scripts\activate
```

**Linux/macOS:**

```bash
source venv/bin/activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

## Running the Application

Start the FastAPI development server:

```bash
uvicorn app:app --reload
```

The application will be available at:

```text
http://127.0.0.1:8000
```

### Interactive API Documentation

FastAPI provides interactive API documentation through Swagger UI.

Open:

```text
http://127.0.0.1:8000/docs
```

You can use this interface to test the API endpoints.

## API Endpoints

### 1. Shorten URL

**Endpoint:** `POST /shorten`

Accepts a long URL and generates a unique short code.

**Request Body:**

```json
{
  "original_url": "https://www.google.com"
}
```

**Successful Response: `201 Created`**

```json
{
  "short_code": "a8Kp92",
  "short_url": "http://127.0.0.1:8000/a8Kp92",
  "original_url": "https://www.google.com/"
}
```

**Possible Error Responses:**

| Status Code | Description |
|---|---|
| 422 | Invalid URL or missing request field |
| 503 | Unable to generate a unique short code |

### 2. Redirect to Original URL

**Endpoint:** `GET /{code}`

Accepts a short code and redirects the user to its original URL.

**Example:**

```text
GET http://127.0.0.1:8000/a8Kp92
```

**Successful Response: `302 Found`**

The browser redirects to:

```text
https://www.google.com/
```

**Error Response: `404 Not Found`**

```json
{
  "detail": "URL not found"
}
```

## Running Tests

This project includes automated tests for model functions and API endpoints.

Run all tests using:

```bash
pytest -v
```

The tests cover:

- Short code generation.
- URL insertion into the database.
- Generating codes for multiple URLs.
- Retrieving original URLs using short codes.
- URL shortening API.
- Redirect functionality.
- Invalid short codes.
- Invalid URL validation.
- Missing URL validation.

API tests use a separate temporary SQLite database to avoid modifying the development database.

## Database

SQLite is used to store URL mappings.

The `urls` table contains:

| Column | Description |
|---|---|
| `id` | Unique record identifier |
| `short_code` | Unique generated short code |
| `original_url` | Original destination URL |
| `created_at` | Record creation timestamp |

## Future Improvements

- User authentication and personal URL management.
- URL click analytics.
- Redis caching for faster redirects.
- Custom short codes.
- URL expiration.
- Rate limiting.

## Author

**Shivansh Dutt**

GitHub: [Shivansh-Dutt](https://github.com/Shivansh-Dutt)

---

If you find this project useful, consider giving the repository a ⭐.