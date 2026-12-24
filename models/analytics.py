
import logging

logger = logging.getLogger(__name__)


def increment_click_count(code, cursor, connection):
    cursor.execute(
        """
        UPDATE urls
        SET click_count = click_count + 1
        WHERE short_code = %s
        """,
        (code,)
    )

    connection.commit()


def get_click_count(code, cursor):
    cursor.execute(
        """
        SELECT short_code, original_url, click_count, user_id
        FROM urls
        WHERE short_code = %s
        """,
        (code,)
    )

    result = cursor.fetchone()

    logger.info("Analytics result %s", result)

    if result:
        return {
            "short_code": result[0],
            "original_url": result[1],
            "click_count": result[2],
            "user_id": result[3]
        }

    return None
