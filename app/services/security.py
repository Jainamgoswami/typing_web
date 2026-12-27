import time
from collections import defaultdict, deque
from functools import wraps
from flask import request, abort

# Simple in-memory rate limiter (per-process). Good enough for local/single-instance use.
_requests = defaultdict(deque)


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
