from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Callable

try:
    from fastapi import HTTPException, Request, status
    from fastapi.responses import JSONResponse
    from starlette.middleware.base import BaseHTTPMiddleware
    _FASTAPI_AVAILABLE = True
except ModuleNotFoundError:
    _FASTAPI_AVAILABLE = False
    HTTPException = type('HTTPException', (Exception,), {})
    Request = type('Request', (), {})
    status = type('status', (), {'HTTP_401_UNAUTHORIZED': 401, 'HTTP_403_FORBIDDEN': 403})
    JSONResponse = type('JSONResponse', (), {})
    BaseHTTPMiddleware = type('BaseHTTPMiddleware', (), {})


def _generate_secret() -> str:
    return base64.urlsafe_b64encode(os.urandom(32)).decode()


class JWTError(Exception):
    pass


class JWT:
    def __init__(self, secret: str | None = None, expiry_hours: int = 24):
        self._secret = secret or _generate_secret()
        self._expiry = timedelta(hours=expiry_hours)

    def encode(self, payload: dict[str, Any]) -> str:
        header = base64.urlsafe_b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()).rstrip(b"=").decode()
        payload = {**payload, "iat": int(time.time()), "exp": int(time.time() + self._expiry.total_seconds())}
        payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b"=").decode()
        sig = hmac.new(self._secret.encode(), f"{header}.{payload_b64}".encode(), hashlib.sha256).digest()
        sig_b64 = base64.urlsafe_b64encode(sig).rstrip(b"=").decode()
        return f"{header}.{payload_b64}.{sig_b64}"

    def decode(self, token: str) -> dict[str, Any]:
        parts = token.split(".")
        if len(parts) != 3:
            raise JWTError("Malformed token")
        header_b64, payload_b64, sig_b64 = parts
        expected = base64.urlsafe_b64encode(
            hmac.new(self._secret.encode(), f"{header_b64}.{payload_b64}".encode(), hashlib.sha256).digest()
        ).rstrip(b"=").decode()
        if not hmac.compare_digest(sig_b64, expected):
            raise JWTError("Invalid signature")
        payload = json.loads(base64.urlsafe_b64decode(payload_b64 + "=="))
        if payload.get("exp", 0) < time.time():
            raise JWTError("Token expired")
        return payload


ROLES = {
    "admin": {"priority": 100, "permissions": ["*"]},
    "operator": {"priority": 50, "permissions": [
        "workflow:run", "workflow:read", "workflow:list",
        "results:read", "results:list",
        "data:ingest", "data:read",
    ]},
    "analyst": {"priority": 30, "permissions": [
        "workflow:read", "workflow:list",
        "results:read", "results:list",
    ]},
    "viewer": {"priority": 10, "permissions": [
        "workflow:list",
        "results:read",
    ]},
}

API_KEYS: dict[str, dict[str, Any]] = {}
_api_lock = threading.Lock()


def create_api_key(tenant_id: str, role: str = "viewer", label: str = "") -> str:
    key = f"hf_{_generate_secret()}"
    with _api_lock:
        API_KEYS[key] = {
            "tenant_id": tenant_id,
            "role": role,
            "label": label or f"key-{datetime.utcnow().isoformat()}",
            "created_at": datetime.utcnow().isoformat(),
            "active": True,
        }
    return key


def revoke_api_key(key: str) -> None:
    with _api_lock:
        if key in API_KEYS:
            API_KEYS[key]["active"] = False


def validate_api_key(key: str) -> dict[str, Any] | None:
    info = API_KEYS.get(key)
    if info and info.get("active", False):
        return info
    return None


def check_permission(role: str, permission: str) -> bool:
    perms = ROLES.get(role, {}).get("permissions", [])
    if "*" in perms:
        return True
    return permission in perms


class AuthMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, jwt_secret: str | None = None):
        super().__init__(app)
        self.jwt = JWT(secret=jwt_secret)
        self._public_paths: list[re.Pattern] = [
            re.compile(r"^/$"),
            re.compile(r"^/api/workflows$"),
            re.compile(r"^/api/auth/login$"),
            re.compile(r"^/api/auth/register$"),
            re.compile(r"^/api/finllm"),
            re.compile(r"^/api/quant"),
            re.compile(r"^/api/optimization"),
            re.compile(r"^/api/backtest"),
            re.compile(r"^/api/data-pipeline"),
            re.compile(r"^/api/ml$"),
            re.compile(r"^/api/ml/models$"),
            re.compile(r"^/api/ml/predict$"),
            re.compile(r"^/static/"),
            re.compile(r"^/docs$"),
            re.compile(r"^/openapi.json$"),
            re.compile(r"^/redoc$"),
        ]

    async def dispatch(self, request: Request, call_next: Callable) -> JSONResponse:
        if not _FASTAPI_AVAILABLE:
            return await call_next(request)
        path = request.url.path
        if any(p.match(path) for p in self._public_paths):
            return await call_next(request)

        auth_header = request.headers.get("Authorization", "")
        api_key = request.headers.get("X-API-Key", "")

        user_info: dict[str, Any] | None = None

        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
            try:
                payload = self.jwt.decode(token)
                user_info = {
                    "tenant_id": payload.get("tenant_id", "default"),
                    "role": payload.get("role", "viewer"),
                    "sub": payload.get("sub", ""),
                }
            except JWTError:
                pass

        if not user_info and api_key:
            key_info = validate_api_key(api_key)
            if key_info:
                user_info = {
                    "tenant_id": key_info["tenant_id"],
                    "role": key_info["role"],
                    "auth_method": "api_key",
                }

        if not user_info:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"error": "Missing or invalid authentication"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        method_permission_map = {
            "GET": "workflow:list" if "workflows" in path or "results" in path else "results:read",
            "POST": "workflow:run",
            "PUT": "workflow:run",
            "DELETE": "workflow:run",
        }
        required_perm = method_permission_map.get(request.method, "workflow:read")

        if not check_permission(user_info["role"], required_perm):
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"error": f"Role '{user_info['role']}' lacks permission '{required_perm}'"},
            )

        request.state.user = user_info
        return await call_next(request)


async def get_current_user(request: Request) -> dict[str, Any]:
    if not hasattr(request.state, "user"):
        raise HTTPException(status_code=401, detail="Not authenticated")
    return request.state.user


def require_role(required_role: str):
    async def role_checker(request: Request) -> dict[str, Any]:
        user = await get_current_user(request)
        user_priority = ROLES.get(user["role"], {}).get("priority", 0)
        required_priority = ROLES.get(required_role, {}).get("priority", 0)
        if user_priority < required_priority:
            raise HTTPException(
                status_code=403,
                detail=f"Requires role >= '{required_role}' (user has '{user['role']}')",
            )
        return user
    return role_checker
