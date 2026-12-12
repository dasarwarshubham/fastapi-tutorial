# Caching in Python & FastAPI — Complete Study Guide

This guide accompanies **`main.py`**, walking you step-by-step from a basic global TTL variable up to production caching architectures used in high-traffic APIs.

---

## 1. Quick Start (CMD / Terminal)

1. **Install dependencies:**

   ```cmd
   pip install "fastapi[standard]" requests beautifulsoup4
   ```

2. **Start the FastAPI server:**

   ```cmd
   uvicorn main:app --reload
   ```

3. **Open Swagger UI to test each caching level interactively:**
   Visit **`http://127.0.0.1:8000/docs`** and call any endpoint twice in a row—watch `time_taken_sec` drop from ~1.0s to **~0.0001s** on the second request!

---

## 2. What Is Caching & Why Does It Matter?

**Caching** stores the result of an expensive operation (external HTTP scrape, slow SQL query, heavy CPU math) in fast temporary storage (RAM or Redis) so future requests can reuse it instead of recomputing it.

- **Cache Hit:** Requested data is found in the cache and is still valid (`time_taken` is microseconds).
- **Cache Miss:** Data is missing or expired; the app fetches from the origin (DB/API) and saves a copy in the cache.
- **Hit Ratio:** $\text{Hit Ratio} = \frac{\text{Hits}}{\text{Hits} + \text{Misses}} \times 100\%$. Higher hit ratios mean lower latency and lower server costs.
- **TTL (Time-To-Live):** How many seconds a cached entry remains valid before expiring.

---

## 3. Step-by-Step Tour of `main.py`

| Level | Endpoint                                 | Pattern / Tool                         | Best Use Case                                                                                                         |
| :---- | :--------------------------------------- | :------------------------------------- | :-------------------------------------------------------------------------------------------------------------------- |
| **1** | `GET /1-basic-news`                      | Manual Dict + `time.monotonic()` + TTL | Single global feed (e.g., homepage headlines) with stale fallback if the origin site goes down.                       |
| **2** | `GET /2-lru-compute/{n}`                 | `@functools.lru_cache(maxsize=64)`     | Pure Python functions where identical inputs always produce identical outputs (no time expiration).                   |
| **3** | `GET /3-ttl-lru/weather/{city}`          | Custom `TTLLRUCache` (`OrderedDict`)   | Per-key dynamic caching that bounds RAM usage (LRU eviction) **and** expires old entries (TTL).                       |
| **4** | `GET` & `PUT /4-products/{id}`           | **Cache-Aside + Write Invalidation**   | Database records that users can edit; `PUT` deletes the stale cache key immediately upon saving.                      |
| **5** | `GET /5-stampede-safe-news`              | **Single-Flight (`asyncio.Lock`)**     | High-traffic endpoints where 100 concurrent users hitting an expired cache key must only trigger **1** origin scrape. |
| **6** | `GET /6-swr-news`                        | **Stale-While-Revalidate (SWR)**       | Zero-latency UX: serves slightly stale data immediately while refreshing in a FastAPI `BackgroundTask`.               |
| **7** | `GET /7-http-cache/config`               | `Cache-Control` & `ETag` (`304`)       | Offloading caching directly to the user's browser or CDN so zero JSON bytes are re-downloaded.                        |
| **8** | `GET /cache/stats` & `POST /cache/clear` | Observability & Admin Flush            | Monitoring hit/miss ratios and manually purging caches during deployments or emergencies.                             |

---

## 4. Core Caching Strategies

### A. Cache-Aside (Lazy Loading) — _Used in Levels 1, 3, & 4_

Your application code manages both the cache and the database:

1. Check cache for `key`.
2. If **Hit**, return cached value.
3. If **Miss**, query the database/API, write the result into the cache with a TTL, and return it.

- **Pros:** Only requested data gets cached; if the cache crashes, the app still works from the DB.
- **Cons:** First request after expiration always suffers a cache miss latency penalty.

### B. Stale-While-Revalidate (SWR) — _Used in Level 6_

Separates freshness into two timers:

- **Soft TTL (e.g., 15s):** Data is completely fresh.
- **Hard TTL (e.g., 60s):** Between 15s and 60s, return the cached value immediately to the user while kicking off an asynchronous background task to refresh the cache.

### C. Write-Through & Write-Behind

- **Write-Through:** Every database write simultaneously updates the cache key so the cache is never stale.
- **Write-Behind (Write-Back):** Writes go to the cache first and are flushed to the database asynchronously in batches (ultra-fast writes, risk of data loss if RAM fails before flush).

---

## 5. Cache Eviction Policies (When Memory Fills Up)

Because RAM is finite, caches must evict old items when `maxsize` is reached:

- **LRU (Least Recently Used):** Evicts the item that hasn't been accessed for the longest time (`OrderedDict.move_to_end()`).
- **LFU (Least Frequently Used):** Evicts the item with the fewest total accesses.
- **FIFO (First-In, First-Out):** Evicts the oldest inserted item regardless of how often it is read.
- **TTL Expiration:** Evicts items whose deadline has passed.

---

## 6. Three Classic Caching Pitfalls & How to Solve Them

1. **Cache Stampede (Thundering Herd):**
   - _Problem:_ A popular key expires and 500 concurrent requests miss the cache at once, crashing your scraper or database.
   - _Fix:_ Use double-checked locking (`asyncio.Lock` in **Level 5**) or **SWR** (**Level 6**).
2. **Stale Data After Updates:**
   - _Problem:_ A user updates a product price (`PUT /4-products/1`), but `GET /4-products/1` still returns the old price until TTL expires.
   - _Fix:_ Explicitly delete (`app_cache.delete(key)`) or overwrite the cache entry inside every `PUT`/`PATCH`/`DELETE` handler (**Level 4**).
3. **Cache Penetration:**
   - _Problem:_ Attackers repeatedly request non-existent IDs (`/products/999999`), bypassing the cache every time and hitting the DB.
   - _Fix:_ Cache `"NOT_FOUND"` sentinel values with a short TTL (e.g., 10 seconds).

---

## 7. In-Memory Cache vs. Redis (When to Upgrade)

| Feature                         | Python In-Memory (`dict` / `lru_cache`)                 | Distributed Cache (**Redis** / Memcached)                    |
| :------------------------------ | :------------------------------------------------------ | :----------------------------------------------------------- |
| **Speed**                       | Fastest (~nanoseconds, zero network hop)                | Very fast (~0.5ms over local network)                        |
| **Multi-Worker / Multi-Server** | Separate copy per Uvicorn worker process                | Shared across all workers & servers                          |
| **Survives Server Restart**     | No (wiped when Python restarts)                         | Yes (optional disk persistence)                              |
| **Best For**                    | Single-process apps, static configs, pure CPU functions | Multi-worker production APIs, rate limiting, shared sessions |
