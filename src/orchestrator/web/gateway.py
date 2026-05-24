from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from collections import defaultdict
from datetime import datetime
from typing import Any, Callable

try:
    from fastapi import HTTPException, Request, Response
    from fastapi.responses import JSONResponse
    from starlette.middleware.base import BaseHTTPMiddleware
    _FASTAPI_AVAILABLE = True
except ModuleNotFoundError:
    _FASTAPI_AVAILABLE = False
    HTTPException = type('HTTPException', (Exception,), {})
    Request = type('Request', (), {})
    Response = type('Response', (), {})
    status = type('status', (), {'HTTP_401_UNAUTHORIZED': 401, 'HTTP_403_FORBIDDEN': 403})
    JSONResponse = type('JSONResponse', (), {})
    BaseHTTPMiddleware = type('BaseHTTPMiddleware', (), {})


class RateLimitExceeded(HTTPException):
    def __init__(self, detail: str = "Rate limit exceeded"):
        super().__init__(status_code=429, detail=detail)


class SlidingWindowRateLimiter:
    def __init__(self, max_requests: int = 60, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window = window_seconds
        self._buckets: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def check(self, key: str) -> tuple[bool, int]:
        now = time.time()
        cutoff = now - self.window
        with self._lock:
            bucket = self._buckets[key]
            bucket[:] = [t for t in bucket if t > cutoff]
            if len(bucket) >= self.max_requests:
                retry_after = int(bucket[0] + self.window - now) if bucket else self.window
                return False, max(1, retry_after)
            bucket.append(now)
            reset_at = int(now + self.window)
            return True, reset_at


class RequestCache:
    def __init__(self, ttl_seconds: int = 60, max_entries: int = 500):
        self.ttl = ttl_seconds
        self.max_entries = max_entries
        self._cache: dict[str, tuple[float, bytes, str]] = {}
        self._lock = threading.Lock()

    def _make_key(self, method: str, path: str, query: str, body: bytes = b"") -> str:
        raw = f"{method}:{path}:{query}:{body}".encode()
        return hashlib.md5(raw).hexdigest()

    def _path_key(self, method: str, path: str, query: str) -> str:
        return f"{method}:{path}:{query}"

    def get(self, method: str, path: str, query: str, body: bytes = b"") -> bytes | None:
        key = self._make_key(method, path, query, body)
        with self._lock:
            entry = self._cache.get(key)
            if entry:
                ts, data, _ = entry
                if time.time() - ts < self.ttl:
                    return data
                del self._cache[key]
            return None

    def set(self, method: str, path: str, query: str, body: bytes, response: bytes) -> None:
        key = self._make_key(method, path, query, body)
        pkey = self._path_key(method, path, query)
        with self._lock:
            if len(self._cache) >= self.max_entries:
                oldest_key = min(self._cache, key=lambda k: self._cache[k][0])
                del self._cache[oldest_key]
            self._cache[key] = (time.time(), response, pkey)

    def invalidate(self, pattern: str) -> int:
        regex = re.compile(pattern)
        count = 0
        with self._lock:
            for key in list(self._cache.keys()):
                _, _, pkey = self._cache[key]
                if regex.search(pkey):
                    del self._cache[key]
                    count += 1
        return count


class RequestValidator:
    def __init__(self):
        self._schemas: dict[str, dict[str, Any]] = {}

    def register_schema(self, path: str, schema: dict[str, Any]) -> None:
        self._schemas[path] = schema

    def validate(self, path: str, body: dict[str, Any]) -> list[str]:
        errors = []
        schema = self._schemas.get(path)
        if not schema:
            return errors
        for field, rules in schema.items():
            required = rules.get("required", False)
            value = body.get(field)
            if required and value is None:
                errors.append(f"'{field}' is required")
                continue
            if value is not None:
                expected_type = rules.get("type")
                if expected_type and not isinstance(value, expected_type):
                    errors.append(f"'{field}' must be {expected_type.__name__}, got {type(value).__name__}")
                min_val = rules.get("min")
                if min_val is not None and isinstance(value, (int, float)) and value < min_val:
                    errors.append(f"'{field}' must be >= {min_val}")
                max_val = rules.get("max")
                if max_val is not None and isinstance(value, (int, float)) and value > max_val:
                    errors.append(f"'{field}' must be <= {max_val}")
                pattern = rules.get("pattern")
                if pattern and isinstance(value, str) and not re.match(pattern, value):
                    errors.append(f"'{field}' does not match pattern '{pattern}'")
        return errors


class APIGatewayMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app,
        rate_limiter: SlidingWindowRateLimiter | None = None,
        request_cache: RequestCache | None = None,
        validator: RequestValidator | None = None,
    ):
        super().__init__(app)
        self.rate_limiter = rate_limiter or SlidingWindowRateLimiter()
        self.request_cache = request_cache or RequestCache()
        self.validator = validator or RequestValidator()
        self._exempt_paths: list[re.Pattern] = [
            re.compile(r"^/static/"),
            re.compile(r"^/docs$"),
            re.compile(r"^/openapi.json$"),
            re.compile(r"^/redoc$"),
        ]

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if not _FASTAPI_AVAILABLE:
            return await call_next(request)
        path = request.url.path
        if any(p.match(path) for p in self._exempt_paths):
            return await call_next(request)

        client_key = request.headers.get("X-API-Key") or request.client.host if request.client else "unknown"
        allowed, reset_at = self.rate_limiter.check(client_key)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"error": "Rate limit exceeded", "retry_after_seconds": reset_at},
                headers={"X-RateLimit-Reset": str(reset_at)},
            )

        query_str = str(sorted(request.query_params.items()))
        path_str = str(request.url.path)

        if request.method in ("GET", "HEAD"):
            cached = self.request_cache.get(request.method, path_str, query_str)
            if cached:
                try:
                    resp = JSONResponse(content=json.loads(cached), status_code=200)
                    resp.headers["X-Cache"] = "HIT"
                    return resp
                except (json.JSONDecodeError, TypeError):
                    pass  # stale cache entry, serve fresh

        if request.method in ("POST", "PUT", "PATCH"):
            try:
                body = await request.json()
                errors = self.validator.validate(path, body)
                if errors:
                    return JSONResponse(
                        status_code=422,
                        content={"error": "Validation failed", "details": errors},
                    )
            except json.JSONDecodeError:
                return JSONResponse(
                    status_code=400,
                    content={"error": "Invalid JSON body"},
                )

        response = await call_next(request)

        if request.method in ("GET", "HEAD") and response.status_code == 200:
            body_bytes = b""
            async for chunk in response.body_iterator:
                body_bytes += chunk
            response = Response(
                content=body_bytes,
                status_code=response.status_code,
                headers=dict(response.headers),
                media_type=response.media_type,
            )
            self.request_cache.set(request.method, path_str, query_str, b"", body_bytes)
            response.headers["X-Cache"] = "MISS"

        return response
