"""
Example 2: Request ID Correlation, request.state Injection & Response Timing
============================================================================
How to run in Windows CMD:
    uvicorn 02_request_id_and_timing:app --reload
    (or simply: python 02_request_id_and_timing.py)

How to test in another CMD window:
    curl -i http://127.0.0.1:8000/items/42
    curl -i -H "X-Request-ID: custom-trace-999" http://127.0.0.1:8000/items/42

What you will learn:
- Generating or propagating a unique X-Request-ID for distributed log tracing.
- Passing data from middleware into route handlers via `request.state`.
- Measuring exact endpoint latency with `time.perf_counter()` and returning `X-Process-Time`.
"""

import asyncio
import time
import uuid

from fastapi import FastAPI, Request

app = FastAPI(title="02 - Request ID & Timing")


@app.middleware("http")
async def request_context_and_timing(request: Request, call_next):
    # 1. Reuse incoming X-Request-ID if provided by an API gateway, else generate one
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())

    # 2. Attach to request.state so any downstream route/dependency can access it
    request.state.request_id = request_id

    # 3. High-resolution timer (perf_counter is monotonic and more accurate than time.time)
    start_time = time.perf_counter()

    # 4. Forward request to the route handler
    response = await call_next(request)

    # 5. Compute elapsed time and inject observability headers into response
    elapsed_ms = (time.perf_counter() - start_time) * 1000
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"

    print(
        f"[{request_id}] {request.method} {request.url.path} -> {response.status_code} ({elapsed_ms:.2f} ms)"
    )
    return response


@app.get("/items/{item_id}")
async def get_item(item_id: int, request: Request):
    # Simulate async database work
    await asyncio.sleep(0.15)
    return {
        "item_id": item_id,
        "trace_id_from_state": request.state.request_id,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "02_request_id_and_timing:app", host="127.0.0.1", port=8000, reload=True
    )
