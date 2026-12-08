"""
Example 5: Pure ASGI Middleware - Zero-Overhead Security Headers
================================================================
How to run in Windows CMD:
    uvicorn 05_pure_asgi_security_headers:app --reload
    (or simply: python 05_pure_asgi_security_headers.py)

How to test in another CMD window:
    curl -i http://127.0.0.1:8000/secure

What you will learn:
- Why Pure ASGI Middleware is preferred in high-throughput production apps over `BaseHTTPMiddleware`:
  `BaseHTTPMiddleware` buffers responses in memory and creates background tasks, whereas pure ASGI
  intercepts the raw `send` callable with virtually zero overhead and full streaming/WebSocket support.
- How `scope`, `receive`, and `send` work under the hood in Starlette/FastAPI.
"""

from fastapi import FastAPI
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class SecurityHeadersASGIMiddleware:
    """Pure ASGI middleware that injects hardened HTTP security headers on every HTTP response."""

    def __init__(self, app: ASGIApp, csp_policy: str = "default-src 'self'"):
        self.app = app
        self.security_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
            "Content-Security-Policy": csp_policy,
        }

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        # Pass through non-HTTP connections (e.g., lifespan, WebSockets) untouched
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_security_headers(message: Message) -> None:
            # `http.response.start` contains the HTTP status code and response headers
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for key, value in self.security_headers.items():
                    headers.append(key, value)
            await send(message)

        await self.app(scope, receive, send_with_security_headers)


app = FastAPI(title="05 - Pure ASGI Security Headers")
app.add_middleware(SecurityHeadersASGIMiddleware, csp_policy="default-src 'self'")


@app.get("/secure")
async def secure_endpoint():
    return {
        "message": "Inspect the response headers to see security headers added at the ASGI level."
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "05_pure_asgi_security_headers:app", host="127.0.0.1", port=8000, reload=True
    )
