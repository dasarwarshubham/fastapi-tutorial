"""
Example 3: Short-Circuiting Requests (API Key Authentication Gatekeeper)
========================================================================
How to run in Windows CMD:
    uvicorn 03_auth_short_circuit:app --reload
    (or simply: python 03_auth_short_circuit.py)

How to test in another CMD window:
    curl -i http://127.0.0.1:8000/public
    curl -i http://127.0.0.1:8000/secret
    curl -i -H "X-API-Key: super-secret-key" http://127.0.0.1:8000/secret

What you will learn:
- How middleware can block unauthorized requests BEFORE they ever reach a route handler
  by returning a JSONResponse directly without calling `await call_next(request)`.
- Whitelisting public paths (like /public, /docs, /openapi.json).
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI(title="03 - Auth Short-Circuit Middleware")

VALID_API_KEY = "super-secret-key"
PUBLIC_PATHS = {"/", "/public", "/docs", "/redoc", "/openapi.json"}


@app.middleware("http")
async def api_key_gatekeeper(request: Request, call_next):
    # Allow public endpoints and Swagger docs without authentication
    if request.url.path in PUBLIC_PATHS:
        return await call_next(request)

    api_key = request.headers.get("X-API-Key")

    # Short-circuit: return 401 immediately without invoking the route handler
    if api_key != VALID_API_KEY:
        return JSONResponse(
            status_code=401,
            content={
                "error": "Unauthorized",
                "detail": "Missing or invalid X-API-Key header.",
            },
        )

    # Valid key -> proceed normally
    return await call_next(request)


@app.get("/public")
async def public_endpoint():
    return {"message": "Anyone can access this endpoint without an API key."}


@app.get("/secret")
async def secret_endpoint():
    return {"message": "Welcome! You passed the middleware API key check."}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("03_auth_short_circuit:app", host="127.0.0.1", port=8000, reload=True)
