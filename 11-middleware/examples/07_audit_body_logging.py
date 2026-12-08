"""
Example 7: Reading & Re-injecting Request Bodies in Middleware (Audit Logging)
==============================================================================
How to run in Windows CMD:
    uvicorn 07_audit_body_logging:app --reload
    (or simply: python 07_audit_body_logging.py)

How to test in another CMD window:
    curl -X POST http://127.0.0.1:8000/orders -H "Content-Type: application/json" -d "{\"item\": \"Laptop\", \"qty\": 2}"

What you will learn:
- The classic Starlette/FastAPI pitfall: `await request.body()` consumes the ASGI receive stream,
  which normally causes route handlers expecting a JSON body to hang or fail.
- How to safely read the request body in middleware for audit logging and restore `request._receive`
  so Pydantic model parsing in the route handler still works seamlessly.
"""

import json

from fastapi import FastAPI, Request
from pydantic import BaseModel

app = FastAPI(title="07 - Request Body Audit Middleware")


class OrderCreate(BaseModel):
    item: str
    qty: int


@app.middleware("http")
async def audit_post_body_middleware(request: Request, call_next):
    if request.method in {"POST", "PUT", "PATCH"}:
        # Read raw bytes from the incoming request stream
        body_bytes = await request.body()

        # Re-inject the body bytes back into `request._receive` so FastAPI's Pydantic parser can read it
        async def receive():
            return {"type": "http.request", "body": body_bytes, "more_body": False}

        request._receive = receive

        # Safely decode and log payload (mask sensitive keys in production!)
        try:
            payload = json.loads(body_bytes.decode("utf-8")) if body_bytes else None
        except json.JSONDecodeError:
            payload = "<non-json-body>"

        print(f"[AUDIT] {request.method} {request.url.path} | Payload: {payload}")

    response = await call_next(request)
    return response


@app.post("/orders")
async def create_order(order: OrderCreate):
    # This Pydantic model still receives the full request body without hanging!
    return {"status": "order_created", "order": order.model_dump()}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("07_audit_body_logging:app", host="127.0.0.1", port=8000, reload=True)
