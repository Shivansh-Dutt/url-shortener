import logging
import time

from fastapi import Request

logger = logging.getLogger(__name__)


async def request_logging_middleware(
    request: Request,
    call_next
):
    start_time = time.perf_counter()

    try:
        response = await call_next(request)

        process_time = time.perf_counter() - start_time

        logger.info(
            "%s %s - Status: %s - Duration: %.4fs",
            request.method,
            request.url.path,
            response.status_code,
            process_time
        )

        return response

    except Exception:
        process_time = time.perf_counter() - start_time

        logger.exception(
            "%s %s - Failed after %.4fs",
            request.method,
            request.url.path,
            process_time
        )

        raise