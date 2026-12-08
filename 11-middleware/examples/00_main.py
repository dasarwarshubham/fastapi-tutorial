import logging
import time
import uuid
from collections import defaultdict

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

# Configure standard logging to observe middleware execution order clearly
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("MiddlewareMasterclass")

app = FastAPI(title="FastAPI Middleware Masterclass")

# ==============================================================================
# UNDERSTANDING EXECUTION ORDER (THE "ONION" MODEL)
# ==============================================================================
# In FastAPI/Starlette, middlewares wrap around the application like layers of an onion.
# The LAST middleware added runs FIRST on the incoming request, and LAST on the outgoing response!
#
# Execution Flow for a Request:
# [Client] -> GZip -> CORS -> RateLimit -> Auth -> RequestContext/Timing -> [Route Endpoint]
#
# Execution Flow for a Response:
# [Route Endpoint] -> RequestContext/Timing -> Auth -> RateLimit -> CORS -> GZip -> [Client]
# ==============================================================================


# ------------------------------------------------------------------------------
# 1. FUNCTION-BASED MIDDLEWARE: Request ID, State Injection & Process Timing
# ------------------------------------------------------------------------------
# Added FIRST, so it is the INNERMOST custom middleware (closest to the route).
@app.middleware("http")
async def context_and_timing_middleware(request: Request, call_next):
    # 1. BEFORE ROUTE: Generate a unique Correlation ID for tracing logs across services
    request_id = str(uuid.uuid4())

    # 2. STATE INJECTION: Attach data to `request.state` so route endpoints can access it
    request.state.request_id = request_id
    request.state.start_time = time.perf_counter()

    logger.info(
        f"[Inner - Request] ID: {request_id} | {request.method} {request.url.path}"
    )

    # Pass control to the next layer (the actual route endpoint)
    response = await call_next(request)

    # 3. AFTER ROUTE: Calculate execution time and inject custom response headers
    process_time = time.perf_counter() - request.state.start_time
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Sec"] = f"{process_time:.6f}"

    logger.info(
        f"[Inner - Response] ID: {request_id} | Status: {response.status_code} | Time: {process_time:.4f}s"
    )
    return response


# ------------------------------------------------------------------------------
# 2. SHORT-CIRCUITING MIDDLEWARE: Custom API Key Guard & Exception Handling
# ------------------------------------------------------------------------------
# Demonstrates how a middleware can block a request BEFORE it ever reaches a route.
@app.middleware("http")
async def api_key_guard_middleware(request: Request, call_next):
    # Skip authentication for public routes and API docs
    public_paths = ["/", "/docs", "/openapi.json", "/health"]
    if request.url.path in public_paths:
        return await call_next(request)

    logger.info("[Middle - Auth] Checking X-API-Key header...")
    api_key = request.headers.get("X-API-Key")

    if api_key != "secret-master-key":
        logger.warning(
            f"[Middle - Auth] Blocked unauthorized access to {request.url.path}"
        )
        # SHORT-CIRCUIT: Return a JSONResponse immediately without calling `call_next(request)`
        # Note: Raising HTTPException inside @app.middleware("http") can sometimes bypass
        # standard exception handlers; returning JSONResponse directly is safer and cleaner.
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={
                "error": "Unauthorized",
                "detail": "Missing or invalid 'X-API-Key' header. Use 'secret-master-key'.",
            },
        )

    # Inject user role into state for downstream routes
    request.state.user_role = "admin"
    return await call_next(request)


# ------------------------------------------------------------------------------
# 3. CLASS-BASED MIDDLEWARE (BaseHTTPMiddleware): In-Memory Rate Limiter
# ------------------------------------------------------------------------------
# Class-based middlewares are ideal when you need configuration parameters (`__init__`)
# or need to maintain state across requests.
class SimpleRateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_requests: int = 5, window_seconds: int = 10):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        # Store timestamps of requests per client IP
        self.request_history = defaultdict(list)

    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host if request.client else "unknown"
        now = time.time()

        # Filter out timestamps older than the time window
        valid_timestamps = [
            ts
            for ts in self.request_history[client_ip]
            if now - ts < self.window_seconds
        ]
        self.request_history[client_ip] = valid_timestamps

        logger.info(
            f"[Outer - RateLimit] IP: {client_ip} | Requests in window: {len(valid_timestamps)}/{self.max_requests}"
        )

        if len(valid_timestamps) >= self.max_requests:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "Too Many Requests",
                    "detail": f"Rate limit exceeded ({self.max_requests} reqs per {self.window_seconds}s).",
                },
                headers={"Retry-After": str(self.window_seconds)},
            )

        # Record current request
        self.request_history[client_ip].append(now)

        response = await call_next(request)
        response.headers["X-RateLimit-Remaining"] = str(
            self.max_requests - len(self.request_history[client_ip])
        )
        return response


# Register the class-based middleware (Runs BEFORE Auth and Timing)
app.add_middleware(SimpleRateLimitMiddleware, max_requests=5, window_seconds=15)


# ------------------------------------------------------------------------------
# 4. PURE ASGI MIDDLEWARE (High Performance / Zero Overhead)
# ------------------------------------------------------------------------------
# BaseHTTPMiddleware has minor performance overhead and limitations with streaming responses.
# Writing a pure ASGI middleware is the fastest, production-grade way in FastAPI.
class PureASGISecurityHeadersMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        # Only intercept HTTP requests (ignore WebSockets or lifespan events)
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_wrapper(message):
            # Intercept the response start message to inject security headers
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.append((b"x-content-type-options", b"nosniff"))
                headers.append((b"x-frame-options", b"DENY"))
                message["headers"] = headers
            await send(message)

        await self.app(scope, receive, send_wrapper)


app.add_middleware(PureASGISecurityHeadersMiddleware)


# ------------------------------------------------------------------------------
# 5. BUILT-IN FASTAPI / STARLETTE MIDDLEWARES
# ------------------------------------------------------------------------------
# CORS Middleware: Essential when your frontend (React/Vue) runs on a different domain/port
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with ["https://yourdomain.com"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# GZip Middleware: Automatically compresses responses larger than 1000 bytes
app.add_middleware(GZipMiddleware, minimum_size=1000)


# ==============================================================================
# ROUTES TO TEST ALL MIDDLEWARE FEATURES
# ==============================================================================


@app.get("/")
async def public_home(request: Request):
    """Public endpoint: Bypasses API Key check, still gets Rate Limited, Timed, and Security Headers."""
    return {
        "message": "Welcome to the FastAPI Middleware Masterclass!",
        "request_id": request.state.request_id,
        "tip": "Check the Response Headers in DevTools or curl -i to see injected headers!",
    }


@app.get("/protected-data")
async def protected_endpoint(request: Request):
    """Protected endpoint: Requires header 'X-API-Key: secret-master-key'."""
    # Simulate a slight processing delay to see X-Process-Time-Sec in action
    time.sleep(0.1)
    return {
        "status": "Access Granted",
        "injected_user_role": request.state.user_role,
        "request_id": request.state.request_id,
        "data": ["Item 1", "Item 2", "Item 3"],
    }


@app.get("/large-payload")
async def test_gzip_compression(request: Request):
    """Returns > 1000 bytes to trigger GZipMiddleware compression."""
    return {
        "request_id": request.state.request_id,
        "large_data": "FastAPI Middleware is awesome! " * 100,
    }
