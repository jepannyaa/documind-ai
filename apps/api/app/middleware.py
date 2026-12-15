"""In-memory sliding-window rate limiting middleware (per-IP, per bucket)."""

from __future__ import annotations

import time
from collections import defaultdict, deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.config import settings

# Buckets: path prefix -> setting key
AUTH_PATHS = ("/api/auth/login", "/api/auth/register")
UPLOAD_PATHS = "/api/workspaces"


class RateLimitMiddleware(BaseHTTPMiddleware):
    _instance: RateLimitMiddleware | None = None

    def __init__(self, app) -> None:
        super().__init__(app)
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        RateLimitMiddleware._instance = self

    def reset(self) -> None:
        self._hits.clear()

    def _allow(self, key: str, limit: int, window: float) -> bool:
        now = time.monotonic()
        dq = self._hits[key]
        while dq and now - dq[0] > window:
            dq.popleft()
        if len(dq) >= limit:
            return False
        dq.append(now)
        return True

    async def dispatch(self, request: Request, call_next):
        ip = request.client.host if request.client else "unknown"
        path = request.url.path
        window = float(settings.rate_limit_window_seconds)
        if path in AUTH_PATHS:
            ok = self._allow(f"auth:{ip}", settings.rate_limit_auth_max, window)
        elif request.method == "POST" and path.startswith(UPLOAD_PATHS) and path.endswith("/documents"):
            ok = self._allow(f"upload:{ip}", settings.rate_limit_upload_max, window)
        else:
            ok = True
        if not ok:
            return JSONResponse({"detail": "Rate limit exceeded"}, status_code=429)
        return await call_next(request)
