"""
Example 1: The "Onion" Execution Order in FastAPI Middleware
============================================================
How to run in Windows CMD:
    uvicorn 01_onion_execution_order:app --reload
    (or simply: python 01_onion_execution_order.py)

How to test in another CMD window:
    curl http://127.0.0.1:8000/hello

What you will learn:
- Middlewares wrap your route handler like concentric layers of an onion.
- The middleware registered LAST runs FIRST on the incoming request,
  and LAST on the outgoing response (LIFO / stack order).
"""

from fastapi import FastAPI, Request

app = FastAPI(title="01 - Onion Execution Order")


# Registered FIRST -> Inner Layer (closer to the route handler)
@app.middleware("http")
async def inner_middleware(request: Request, call_next):
    print("  [2] Inner Middleware: Before route handler")
    response = await call_next(request)
    print("  [4] Inner Middleware: After route handler")
    response.headers["X-Layer-Inner"] = "processed"
    return response


# Registered SECOND -> Outer Layer (first to touch request, last to touch response)
@app.middleware("http")
async def outer_middleware(request: Request, call_next):
    print("[1] Outer Middleware: Request arrived")
    response = await call_next(request)
    print("[5] Outer Middleware: Response leaving")
    response.headers["X-Layer-Outer"] = "processed"
    return response


@app.get("/hello")
async def hello():
    print("    [3] Route Handler: Executing business logic")
    return {"message": "Check your CMD terminal to see the [1] -> [5] execution order!"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "01_onion_execution_order:app", host="127.0.0.1", port=8000, reload=True
    )
