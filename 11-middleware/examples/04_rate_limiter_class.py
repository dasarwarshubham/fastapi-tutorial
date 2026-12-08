"""
Example 4: Class-Based Middleware (BaseHTTPMiddleware) - Stateful IP Rate Limiter
===============================================================================
How to run in Windows CMD:
    uvicorn 04_rate_limiter_class:app --reload
    (or simply: python 04_rate_limiter_class.py)

How to test in another CMD window (run 6 times quickly to trigger HTTP 429):
    for /L %i in (1,1,6) do @curl -s -o nul -w "Request %i -> HTTP %{http_code}\n" http://127.0.0.1:8000/data

What you will learn:
- Creating reusable, configurable middleware classes by subclassing `BaseHTTPMiddleware`.
- Passing initialization arguments (`max_requests`, `window_seconds`) via `app.add_middleware()`.
- Managing per-IP sliding window state and returning HTTP 429 Too Many Requests with `Retry-After`.
"""

import time
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


class SlidingWindowRateLimiter(BaseHTTPMiddleware):
    def __init__(self, app, max_requests: int = 5, window_seconds: int = 10):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        # Stores timestamps of recent requests per client IP: {ip: deque([t1, t2, ...])}
        self.request_logs: dict[str, deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window_start = now - self.window_seconds

        timestamps = self.request_logs[client_ip]

        # Evict timestamps older than the current sliding window
        while timestamps and timestamps[0] < window_start:
            timestamps.popleft()

        if len(timestamps) >= self.max_requests:
            retry_after = int(self.window_seconds - (now - timestamps[0])) + 1
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": str(retry_after)},
                content={
                    "error": "Too Many Requests",
                    "detail": f"Limit of {self.max_requests} requests per {self.window_seconds}s exceeded.",
                    "retry_after_seconds": retry_after,
                },
            )

        timestamps.append(now)
        remaining = self.max_requests - len(timestamps)

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.max_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response


app = FastAPI(title="04 - Class-Based Rate Limiter Middleware")

# Register configurable class middleware: max 5 requests per 10 seconds
app.add_middleware(SlidingWindowRateLimiter, max_requests=5, window_seconds=10)


@app.get("/data")
async def get_data():
    return {"status": "ok", "data": [1, 2, 3]}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("04_rate_limiter_class:app", host="127.0.0.1", port=8000, reload=True)
