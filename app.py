
import logging

from fastapi import FastAPI

from database import create_table
from routes.analytics_routes import router as analytics_router
from routes.auth_routes import router as auth_router
from routes.url_routes import router as url_router

from exceptions import global_exception_handler

from middleware import request_logging_middleware


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

app = FastAPI(title="URL Shortener API")

app.middleware("http")(request_logging_middleware)

app.add_exception_handler(
    Exception,
    global_exception_handler
)

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "url-shortener"
    }
# Register routers
app.include_router(auth_router)
app.include_router(analytics_router)
app.include_router(url_router)

# Initialize database
create_table()


