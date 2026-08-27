"""Rate limiting (slowapi) with Redis storage and an in-memory fallback.

Redis is the backend so limits are shared across every worker and survive a
restart — in-memory counters are per-process, so with N workers the effective
limit is N times what is configured.

If Redis is unreachable at startup the limiter degrades to in-memory storage
rather than failing the request or blocking the boot: a degraded limit is better
than none, and better than an outage. The fallback is logged loudly, once.

Limits are defined in `config.py` (`RATE_LIMIT_LOGIN`, `RATE_LIMIT_UPLOAD`) so
they can be tuned per environment without touching route code.

@module rate_limit
"""

import logging

from fastapi import Request, status
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import settings

logger = logging.getLogger(__name__)

MEMORY_STORAGE = "memory://"


def _storage_uri() -> str:
    """Return the Redis URI if Redis answers a ping, else in-memory storage."""
    if settings.TESTING or not settings.REDIS_URL:
        return MEMORY_STORAGE
    try:
        import redis

        client = redis.Redis.from_url(
            settings.REDIS_URL, socket_connect_timeout=1, socket_timeout=1
        )
        try:
            client.ping()
        finally:
            client.close()
        logger.info("Rate limiter using Redis storage")
        return settings.REDIS_URL
    except Exception as exc:
        logger.warning(
            "Redis unreachable for rate limiting (%s): %s. Falling back to "
            "in-memory counters — limits are per-process and reset on restart.",
            settings.REDIS_URL,
            exc,
        )
        return MEMORY_STORAGE


# Disabled under TESTING so the suite is deterministic and order-independent;
# the rate-limit tests enable it explicitly.
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=_storage_uri(),
    enabled=settings.RATE_LIMIT_ENABLED and not settings.TESTING,
)


async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """429 — same JSON envelope as the app's other error handlers."""
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={
            "detail": f"Rate limit exceeded: {exc.detail}. Please retry later.",
            "request_id": getattr(request.state, "request_id", "unknown"),
        },
    )
