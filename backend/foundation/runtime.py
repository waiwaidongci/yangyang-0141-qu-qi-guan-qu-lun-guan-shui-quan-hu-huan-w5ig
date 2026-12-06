import logging
from time import monotonic
from uuid import uuid4

from redis import Redis
from starlette.middleware.base import BaseHTTPMiddleware

from foundation.config import REDIS_URL

redis = Redis.from_url(REDIS_URL, socket_timeout=2)
log = logging.getLogger("workbench")


class RequestAudit(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        started = monotonic()
        request_id = str(uuid4())
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        if request.url.path != "/health":
            log.info("%s %s %s %s %.1fms", request_id, request.method, request.url.path,
                     response.status_code, (monotonic() - started) * 1000)
        return response


class BrowserHeaders(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        return response
