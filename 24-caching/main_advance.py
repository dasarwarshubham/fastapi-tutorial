"""
================================================================================
COMPLETE PYTHON & FASTAPI CACHING MASTERCLASS (main.py)
================================================================================
Run in CMD / Terminal:
    pip install "fastapi[standard]" requests beautifulsoup4
    uvicorn main:app --reload

Open Interactive Swagger UI:
    http://127.0.0.1:8000/docs
================================================================================
"""

import asyncio
import hashlib
import time
from collections import OrderedDict
from functools import lru_cache
from typing import Any

import requests
from bs4 import BeautifulSoup
from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Response, status
from pydantic import BaseModel

app = FastAPI(title="FastAPI Caching Masterclass", version="1.0.0")


# ==============================================================================
# HELPER: SIMULATED EXPENSIVE OPERATION & SCRAPER
# ==============================================================================
def fetch_hacker_news_headlines(limit: int = 10) -> list[str]:
    """Fetches top headlines from Hacker News (takes ~0.5s - 1.5s over network)."""
    url = "https://news.ycombinator.com/"
    headers = {"User-Agent": "Mozilla/5.0 (FastAPI-Cache-Tutorial)"}
    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    return [
        item.get_text(strip=True)
        for item in soup.find_all("span", class_="titleline")[:limit]
    ]


def slow_math_computation(n: int) -> int:
    """Simulates a heavy CPU/DB query taking 1.5 seconds."""
    time.sleep(1.5)
    return sum(i * i for i in range(n))


# ==============================================================================
# LEVEL 1: BASIC MANUAL TTL CACHE (Upgraded version of your original code)
# ==============================================================================
# Improvements over basic global variables:
# 1. Uses `time.monotonic()` instead of `time.time()` (immune to system clock jumps).
# 2. Wraps network calls in try/except so stale data can still be served if HN is down.

basic_cache: dict[str, Any] = {
    "data": [],
    "expires_at": 0.0,
}
BASIC_TTL_SECONDS = 30


@app.get("/1-basic-news", tags=["Level 1: Basic TTL Cache"])
def get_basic_news():
    start = time.perf_counter()
    now = time.monotonic()

    if now >= basic_cache["expires_at"] or not basic_cache["data"]:
        source = "ORIGIN (Fresh Fetch)"
        try:
            basic_cache["data"] = fetch_hacker_news_headlines(limit=10)
            basic_cache["expires_at"] = now + BASIC_TTL_SECONDS
        except requests.RequestException as exc:
            if not basic_cache["data"]:
                raise HTTPException(status_code=502, detail=f"Scraper failed: {exc}")
            source = "STALE_FALLBACK (Origin Down)"
    else:
        source = "CACHE HIT"

    elapsed = round(time.perf_counter() - start, 5)
    ttl_remaining = max(0.0, round(basic_cache["expires_at"] - time.monotonic(), 2))

    return {
        "source": source,
        "time_taken_sec": elapsed,
        "ttl_remaining_sec": ttl_remaining,
        "count": len(basic_cache["data"]),
        "data": basic_cache["data"],
    }


# ==============================================================================
# LEVEL 2: BUILT-IN MEMOIZATION (`@functools.lru_cache`)
# ==============================================================================
# Best for pure deterministic functions where identical arguments always return
# the exact same output. Note: `lru_cache` has NO built-in time expiration (TTL).


@lru_cache(maxsize=64)
def cached_heavy_computation(n: int) -> int:
    return slow_math_computation(n)


@app.get("/2-lru-compute/{n}", tags=["Level 2: functools.lru_cache"])
def run_lru_compute(n: int):
    if n < 1 or n > 10_000_000:
        raise HTTPException(
            status_code=400, detail="n must be between 1 and 10,000,000"
        )

    start = time.perf_counter()
    result = cached_heavy_computation(n)
    elapsed = round(time.perf_counter() - start, 5)

    info = cached_heavy_computation.cache_info()
    return {
        "n": n,
        "result": result,
        "time_taken_sec": elapsed,
        "cache_stats": {
            "hits": info.hits,
            "misses": info.misses,
            "maxsize": info.maxsize,
            "currsize": info.currsize,
        },
    }


# ==============================================================================
# LEVEL 3: CUSTOM GENERIC TTL + LRU CACHE ENGINE (Production In-Memory Pattern)
# ==============================================================================
# Combines BOTH:
#   - Max capacity eviction (Least Recently Used via OrderedDict)
#   - Time-To-Live expiration per key (TTL)


class TTLLRUCache:
    def __init__(self, maxsize: int = 128, default_ttl: int = 60):
        self.maxsize = maxsize
        self.default_ttl = default_ttl
        # Stores: key -> (value, expires_at_monotonic)
        self._store: OrderedDict[str, tuple[Any, float]] = OrderedDict()
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Any | None:
        item = self._store.get(key)
        if item is None:
            self.misses += 1
            return None

        value, expires_at = item
        if time.monotonic() >= expires_at:
            # Expired -> remove lazily
            del self._store[key]
            self.misses += 1
            return None

        # Mark as recently used by moving to the end
        self._store.move_to_end(key)
        self.hits += 1
        return value

    def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        expires_at = time.monotonic() + (ttl if ttl is not None else self.default_ttl)
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = (value, expires_at)

        # Evict oldest (Least Recently Used) item if over capacity
        if len(self._store) > self.maxsize:
            self._store.popitem(last=False)

    def delete(self, key: str) -> bool:
        return self._store.pop(key, None) is not None

    def clear(self) -> None:
        self._store.clear()
        self.hits = 0
        self.misses = 0

    def stats(self) -> dict[str, Any]:
        total = self.hits + self.misses
        hit_rate = round((self.hits / total) * 100, 2) if total > 0 else 0.0
        return {
            "entries": len(self._store),
            "maxsize": self.maxsize,
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate_percent": hit_rate,
        }


app_cache = TTLLRUCache(maxsize=50, default_ttl=45)


@app.get("/3-ttl-lru/weather/{city}", tags=["Level 3: Custom TTL + LRU Cache"])
def get_city_weather(city: str):
    normalized_city = city.strip().lower()
    cache_key = f"weather:{normalized_city}"

    start = time.perf_counter()
    cached = app_cache.get(cache_key)
    if cached is not None:
        return {
            "source": "CACHE HIT",
            "time_taken_sec": round(time.perf_counter() - start, 5),
            "weather": cached,
        }

    # Simulate external Weather API latency
    time.sleep(0.8)
    weather_data = {
        "city": normalized_city.title(),
        "temp_c": 24 + (len(normalized_city) % 10),
        "condition": "Partly Cloudy",
        "fetched_at": time.strftime("%H:%M:%S"),
    }
    app_cache.set(cache_key, weather_data, ttl=30)

    return {
        "source": "CACHE MISS (Fetched from API)",
        "time_taken_sec": round(time.perf_counter() - start, 5),
        "weather": weather_data,
    }


# ==============================================================================
# LEVEL 4: CACHE-ASIDE PATTERN WITH WRITE INVALIDATION
# ==============================================================================
# Rule: Reading populates the cache; Updating/Deleting invalidates the cache
# so users never read outdated records after a write.

FAKE_PRODUCTS_DB: dict[int, dict[str, Any]] = {
    1: {"id": 1, "name": "Mechanical Keyboard", "price": 120.0},
    2: {"id": 2, "name": "4K Monitor", "price": 350.0},
}


class ProductUpdate(BaseModel):
    name: str | None = None
    price: float | None = None


@app.get("/4-products/{product_id}", tags=["Level 4: Cache-Aside & Invalidation"])
def get_product(product_id: int):
    cache_key = f"product:{product_id}"
    start = time.perf_counter()

    # 1. Check Cache First
    cached_product = app_cache.get(cache_key)
    if cached_product is not None:
        return {
            "source": "CACHE HIT",
            "time_taken_sec": round(time.perf_counter() - start, 5),
            "product": cached_product,
        }

    # 2. Cache Miss -> Query Slow Database
    time.sleep(0.6)
    product = FAKE_PRODUCTS_DB.get(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # 3. Populate Cache for Next Request
    app_cache.set(cache_key, product.copy(), ttl=120)
    return {
        "source": "DB QUERY (Populated Cache)",
        "time_taken_sec": round(time.perf_counter() - start, 5),
        "product": product,
    }


@app.put("/4-products/{product_id}", tags=["Level 4: Cache-Aside & Invalidation"])
def update_product(product_id: int, payload: ProductUpdate):
    product = FAKE_PRODUCTS_DB.get(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    if payload.name is not None:
        product["name"] = payload.name
    if payload.price is not None:
        product["price"] = payload.price

    # CRITICAL: Invalidate stale cache key immediately on write!
    invalidated = app_cache.delete(f"product:{product_id}")

    return {
        "message": "Product updated in DB and cache invalidated",
        "cache_key_deleted": invalidated,
        "product": product,
    }


# ==============================================================================
# LEVEL 5: CACHE STAMPEDE PROTECTION (Single-Flight / Async Lock)
# ==============================================================================
# Problem: If a popular cache key expires and 50 requests arrive at the same
# millisecond, all 50 see a cache miss and hammer the origin simultaneously!
# Solution: Use an `asyncio.Lock` + double-checked locking so ONLY 1 request
# fetches fresh data while the other 49 wait and reuse that result.

stampede_cache: dict[str, Any] = {"data": None, "expires_at": 0.0}
stampede_lock = asyncio.Lock()


@app.get("/5-stampede-safe-news", tags=["Level 5: Stampede Protection"])
async def get_stampede_safe_news():
    start = time.perf_counter()
    now = time.monotonic()

    # Fast path (no lock needed when cache is valid)
    if stampede_cache["data"] is not None and now < stampede_cache["expires_at"]:
        return {
            "source": "FAST CACHE HIT",
            "time_taken_sec": round(time.perf_counter() - start, 5),
            "headlines": stampede_cache["data"],
        }

    # Slow path: Only ONE coroutine enters the refresh block at a time
    async with stampede_lock:
        # Double-check inside the lock! Another request may have already refreshed it
        # while this request was waiting for the lock.
        if (
            stampede_cache["data"] is not None
            and time.monotonic() < stampede_cache["expires_at"]
        ):
            return {
                "source": "COALESCED HIT (Waited on Lock, Avoided Duplicate Fetch)",
                "time_taken_sec": round(time.perf_counter() - start, 5),
                "headlines": stampede_cache["data"],
            }

        # Run blocking requests/BeautifulSoup off the event loop via `asyncio.to_thread`
        headlines = await asyncio.to_thread(fetch_hacker_news_headlines, 8)
        stampede_cache["data"] = headlines
        stampede_cache["expires_at"] = time.monotonic() + 30

        return {
            "source": "SINGLE-FLIGHT ORIGIN FETCH",
            "time_taken_sec": round(time.perf_counter() - start, 5),
            "headlines": headlines,
        }


# ==============================================================================
# LEVEL 6: STALE-WHILE-REVALIDATE (SWR) PATTERN
# ==============================================================================
# Users NEVER wait for slow refreshes!
# - Fresh window (0 - 15s): Return cached data immediately.
# - Stale window (15s - 60s): Return stale data immediately (<1ms) AND trigger
#   a background refresh so the next user gets fresh data.
# - Expired (> 60s): Block and fetch fresh data synchronously.

swr_state: dict[str, Any] = {
    "data": None,
    "soft_expire": 0.0,  # After this, data is "stale" -> refresh in background
    "hard_expire": 0.0,  # After this, data is "dead" -> must refresh synchronously
    "is_refreshing": False,
}


def background_refresh_swr() -> None:
    try:
        fresh = fetch_hacker_news_headlines(limit=5)
        now = time.monotonic()
        swr_state["data"] = fresh
        swr_state["soft_expire"] = now + 15
        swr_state["hard_expire"] = now + 60
    finally:
        swr_state["is_refreshing"] = False


@app.get("/6-swr-news", tags=["Level 6: Stale-While-Revalidate (SWR)"])
def get_swr_news(background_tasks: BackgroundTasks):
    start = time.perf_counter()
    now = time.monotonic()

    # 1. Completely empty or past hard expiration -> synchronous fetch
    if swr_state["data"] is None or now >= swr_state["hard_expire"]:
        background_refresh_swr()
        return {
            "source": "COLD / HARD-EXPIRED (Sync Fetch)",
            "time_taken_sec": round(time.perf_counter() - start, 5),
            "data": swr_state["data"],
        }

    # 2. Past soft expiration, but still within hard expiration -> SWR magic!
    if now >= swr_state["soft_expire"]:
        if not swr_state["is_refreshing"]:
            swr_state["is_refreshing"] = True
            background_tasks.add_task(background_refresh_swr)
        return {
            "source": "STALE-WHILE-REVALIDATE (Instant Response + Background Refresh)",
            "time_taken_sec": round(time.perf_counter() - start, 5),
            "data": swr_state["data"],
        }

    # 3. Within soft expiration -> 100% fresh cache hit
    return {
        "source": "FRESH CACHE HIT",
        "time_taken_sec": round(time.perf_counter() - start, 5),
        "data": swr_state["data"],
    }


# ==============================================================================
# LEVEL 7: HTTP CLIENT-SIDE CACHING (`Cache-Control` & `ETag` / `304 Not Modified`)
# ==============================================================================
# Saves bandwidth by letting browsers & CDNs cache responses locally or validate
# with `If-None-Match` headers to receive an empty `304 Not Modified`.


@app.get("/7-http-cache/config", tags=["Level 7: HTTP Headers (ETag & Cache-Control)"])
def get_public_config(
    response: Response,
    if_none_match: str | None = Header(default=None),
):
    payload = {
        "app_name": "FastAPI Cache Demo",
        "theme": "dark",
        "supported_currencies": ["USD", "INR", "EUR"],
    }

    # Compute deterministic ETag hash from payload content
    etag = f'"{hashlib.sha256(str(payload).encode()).hexdigest()[:16]}"'

    # Tell browsers/CDNs they can cache this response for 60 seconds
    response.headers["Cache-Control"] = "public, max-age=60"
    response.headers["ETag"] = etag

    # If client already has this exact version, return 304 with zero body bytes!
    if if_none_match == etag:
        return Response(
            status_code=status.HTTP_304_NOT_MODIFIED, headers=dict(response.headers)
        )

    return payload


# ==============================================================================
# LEVEL 8: CACHE OBSERVABILITY & MANAGEMENT ENDPOINTS
# ==============================================================================
@app.get("/cache/stats", tags=["Level 8: Cache Observability"])
def get_all_cache_stats():
    lru_info = cached_heavy_computation.cache_info()
    return {
        "custom_ttl_lru_cache": app_cache.stats(),
        "functools_lru_cache": {
            "hits": lru_info.hits,
            "misses": lru_info.misses,
            "currsize": lru_info.currsize,
            "maxsize": lru_info.maxsize,
        },
        "basic_news_ttl_remaining": max(
            0.0, round(basic_cache["expires_at"] - time.monotonic(), 2)
        ),
    }


@app.post("/cache/clear", tags=["Level 8: Cache Observability"])
def clear_all_caches():
    basic_cache["data"] = []
    basic_cache["expires_at"] = 0.0
    cached_heavy_computation.cache_clear()
    app_cache.clear()
    stampede_cache["data"] = None
    stampede_cache["expires_at"] = 0.0
    swr_state["data"] = None
    return {"message": "All in-memory caches cleared successfully"}
