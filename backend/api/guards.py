"""This file holds request guards for running the API as a public demo.
It enforces daily usage limits on AI-heavy endpoints and keeps the seeded demo
course and lectures from being changed or deleted by visitors."""


from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime, timezone
from threading import Lock

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from ..core.auth import decode_access_token
from ..core.config import (
    AI_DAILY_LIMIT_GLOBAL,
    AI_DAILY_LIMIT_PER_USER,
    REGISTER_DAILY_LIMIT_PER_IP,
    UPLOAD_DAILY_LIMIT_PER_USER,
)

# POST endpoints that call the LLM or embeddings.
AI_PATHS = [
    re.compile(r"^/api/lectures/\d+/query$"),
    re.compile(r"^/api/courses/\d+/query$"),
    re.compile(r"^/api/lectures/\d+/(summarize|key-points)$"),
    re.compile(r"^/api/lectures/\d+/flashcards(/generate|/regenerate)?$"),
]

# POST endpoints that store files or run ingestion (docling, Whisper, embeddings).
UPLOAD_PATHS = [
    re.compile(r"^/api/lectures/upload$"),
    re.compile(r"^/api/lectures/\d+/(replace|transcribe)$"),
    re.compile(r"^/api/courses/\d+/lectures$"),
    re.compile(r"^/api/courses/\d+/upload-requests(/\d+/approve)?$"),
]

COURSE_PATH = re.compile(r"^/api/courses/(\d+)(/.*)?$")
LECTURE_PATH = re.compile(r"^/api/lectures/(\d+)(/.*)?$")
# Writes still allowed on demo content: asking questions and generating study materials.
DEMO_ALLOWED_WRITES = [re.compile(r"^/(query|summarize|key-points|flashcards(/generate|/regenerate)?)$")]

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

# Filled in by the demo seeder.
protected_course_ids: set[int] = set()
protected_lecture_ids: set[int] = set()


class DailyCounter:
    """In-memory counters that reset at midnight UTC."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._day = None
        self._counts: dict[str, int] = defaultdict(int)

    def hit(self, key: str, limit: int) -> bool:
        """Count one use of `key`. Returns False when the limit is already reached."""
        if limit <= 0:
            return True
        with self._lock:
            today = datetime.now(timezone.utc).date()
            if today != self._day:
                self._day = today
                self._counts.clear()
            if self._counts[key] >= limit:
                return False
            self._counts[key] += 1
            return True


counter = DailyCounter()


def _matches(path: str, patterns) -> bool:
    return any(p.match(path) for p in patterns)


def _user_id(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        return None
    payload = decode_access_token(header[7:].strip())
    return str(payload.get("sub")) if payload and payload.get("sub") else None


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _too_many(detail: str) -> JSONResponse:
    return JSONResponse(status_code=429, content={"detail": detail})


def _is_protected_write(method: str, path: str) -> bool:
    if method not in WRITE_METHODS:
        return False
    for pattern, protected in ((COURSE_PATH, protected_course_ids), (LECTURE_PATH, protected_lecture_ids)):
        match = pattern.match(path)
        if match and int(match.group(1)) in protected:
            rest = match.group(2) or "/"
            return not (method == "POST" and _matches(rest, DEMO_ALLOWED_WRITES))
    return False


class DemoGuardMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        method = request.method.upper()
        path = request.url.path.rstrip("/") or "/"

        if _is_protected_write(method, path):
            return JSONResponse(
                status_code=403,
                content={"detail": "The demo course is read-only. Create your own course to try this."},
            )

        if method == "POST":
            if path == "/api/auth/register":
                if not counter.hit(f"register:{_client_ip(request)}", REGISTER_DAILY_LIMIT_PER_IP):
                    return _too_many("Too many sign-ups from this network today. Try a demo account instead.")
            elif _matches(path, AI_PATHS):
                user = _user_id(request)
                if user:
                    if not counter.hit(f"ai:{user}", AI_DAILY_LIMIT_PER_USER):
                        return _too_many("Daily AI limit for this demo account reached. Please come back tomorrow.")
                    if not counter.hit("ai:global", AI_DAILY_LIMIT_GLOBAL):
                        return _too_many("The demo has reached today's AI limit. Please come back tomorrow.")
            elif _matches(path, UPLOAD_PATHS):
                user = _user_id(request)
                if user and not counter.hit(f"upload:{user}", UPLOAD_DAILY_LIMIT_PER_USER):
                    return _too_many("Daily upload limit for this demo account reached. Please come back tomorrow.")

        return await call_next(request)
