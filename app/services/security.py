import time
from collections import defaultdict, deque
from functools import wraps
from flask import abort, current_app, request

# Simple in-memory rate limiter (per-process). Good enough for local/single-instance use.
_requests = defaultdict(deque)


def is_owner_admin(user):
    """True only for the configured site owner account (never for normal sign-ups)."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    owner_email = (current_app.config.get("OWNER_EMAIL") or "").strip().lower()
    return bool(
        owner_email
        and getattr(user, "is_admin", False)
        and (getattr(user, "email", "") or "").strip().lower() == owner_email
    )


def clear_rate_limits():
    """Helper mainly for tests."""
    _requests.clear()


def rate_limit(limit: int, window_seconds: int):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            key = f"{request.remote_addr}:{fn.__name__}"
            now = time.time()
            q = _requests[key]
            while q and now - q[0] > window_seconds:
                q.popleft()
            if len(q) >= limit:
                abort(429)
            q.append(now)
            return fn(*args, **kwargs)
        return wrapper
    return decorator
