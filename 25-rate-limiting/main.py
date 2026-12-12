import time

import requests
from bs4 import BeautifulSoup
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

app = FastAPI()

# Limiter setup
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter


# Error handler
@app.exception_handler(RateLimitExceeded)
def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={"details": "Too many requests"},
    )


# Rate Limiter API
@app.get("/data")
@limiter.limit("5/minute")
def get_data(request: Request):
    return {"message": "Success"}
