"""
Example 6: Built-in FastAPI/Starlette Middlewares (CORS, GZip, TrustedHost)
===========================================================================
How to run in Windows CMD:
    uvicorn 06_builtin_middlewares:app --reload
    (or simply: python 06_builtin_middlewares:app)

How to test in another CMD window:
    # 1. Test CORS preflight / Origin header:
    curl -i -H "Origin: http://localhost:3000" http://127.0.0.1:8000/records

    # 2. Test GZip compression (response > 500 bytes gets compressed):
    curl -i --compressed -H "Accept-Encoding: gzip" http://127.0.0.1:8000/records

What you will learn:
- Configuring `CORSMiddleware` so frontend apps (React, Next.js, Vue) can call your API safely.
- Configuring `GZipMiddleware` to automatically compress large JSON payloads over the network.
- Configuring `TrustedHostMiddleware` to prevent HTTP Host Header attacks.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

app = FastAPI(title="06 - Built-in Middlewares")

# 1. TrustedHostMiddleware: Reject requests whose Host header isn't in allowed_hosts
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["127.0.0.1", "localhost", "*.example.com"],
)

# 2. GZipMiddleware: Compress responses larger than 500 bytes when client supports gzip
app.add_middleware(GZipMiddleware, minimum_size=500)

# 3. CORSMiddleware: Allow browser requests from your frontend origin(s)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)


@app.get("/records")
async def get_large_records():
    # Returns > 500 bytes so GZipMiddleware automatically compresses it
    return {
        "count": 25,
        "records": [
            {
                "id": i,
                "name": f"Record Item #{i}",
                "description": "Sample payload to trigger GZip compression.",
            }
            for i in range(1, 26)
        ],
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("06_builtin_middlewares:app", host="127.0.0.1", port=8000, reload=True)
