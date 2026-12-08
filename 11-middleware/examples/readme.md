# FastAPI Middleware Examples Guide

A hands-on, modular collection of **7 standalone FastAPI applications** demonstrating everything from basic execution flow to production-grade Pure ASGI middlewares and request body auditing.

---

## Prerequisites & Setup (Windows CMD)

1. **Ensure Python 3.8+ is installed** and added to your system PATH.
2. **Open Command Prompt (`cmd`)** and navigate to the folder containing these files:
   ```cmd
   cd path\to\your\project\folder
   ```
3. **Create and activate a virtual environment:**
   ```cmd
   python -m venv venv
   venv\Scripts\activate
   ```
4. **Install FastAPI and Uvicorn:**
   ```cmd
   pip install "fastapi[standard]"
   ```

---

## Quick Reference Overview

| File                                   | Concept & Real-World Pattern                                                                                                                                                                               | Run Command in CMD                                   |
| :------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------------------------------------------------- |
| **`01_onion_execution_order.py`**      | **Execution Flow (LIFO Stack):** Demonstrates how multiple `@app.middleware("http")` functions wrap routes like an onion (`[1]` Outer → `[2]` Inner → `[3]` Route → `[4]` Inner → `[5]` Outer).            | `uvicorn 01_onion_execution_order:app --reload`      |
| **`02_request_id_and_timing.py`**      | **Observability & State Injection:** Generates/propagates `X-Request-ID`, passes it to route handlers via `request.state.request_id`, and adds `X-Process-Time-Ms` using `time.perf_counter()`.            | `uvicorn 02_request_id_and_timing:app --reload`      |
| **`03_auth_short_circuit.py`**         | **Early Short-Circuiting:** Blocks requests missing a valid `X-API-Key` header with `JSONResponse(401)` before reaching route handlers, while whitelisting `/public` and `/docs`.                          | `uvicorn 03_auth_short_circuit:app --reload`         |
| **`04_rate_limiter_class.py`**         | **Class-Based Middleware (`BaseHTTPMiddleware`):** Implements a configurable per-IP sliding-window rate limiter (`max_requests=5, window_seconds=10`) returning `429 Too Many Requests` and `Retry-After`. | `uvicorn 04_rate_limiter_class:app --reload`         |
| **`05_pure_asgi_security_headers.py`** | **Pure ASGI Middleware:** Intercepts raw `scope`, `receive`, and `send` callables without `BaseHTTPMiddleware` buffering overhead to inject security headers (`X-Frame-Options`, `CSP`, `nosniff`).        | `uvicorn 05_pure_asgi_security_headers:app --reload` |
| **`06_builtin_middlewares.py`**        | **Built-in Production Middlewares:** Configures `TrustedHostMiddleware`, `GZipMiddleware` (compressing payloads > 500 bytes), and `CORSMiddleware` for frontend origins (`http://localhost:3000`).         | `uvicorn 06_builtin_middlewares:app --reload`        |
| **`07_audit_body_logging.py`**         | **Safe Request Body Inspection:** Reads `await request.body()` for `POST`/`PUT`/`PATCH` audit logging and restores `request._receive` so Pydantic body parsing in routes does not hang.                    | `uvicorn 07_audit_body_logging:app --reload`         |

_(Note: Every file also includes a `if __name__ == "__main__":` block, so you can run any file directly using `python <filename>.py`.)_

---

## Detailed Guide & Testing Commands

### 1. `01_onion_execution_order.py` — The "Onion" Execution Model

- **Concept:** Middlewares execute in Last-In, First-Out (LIFO) order on incoming requests and reverse order on outgoing responses.
- **Run:**
  ```cmd
  uvicorn 01_onion_execution_order:app --reload
  ```
- **Test (CMD):**
  ```cmd
  curl -i http://127.0.0.1:8000/hello
  ```
  _Watch your server console to see `[1]` through `[5]` print in exact onion order._

---

### 2. `02_request_id_and_timing.py` — Distributed Tracing & Latency Timing

- **Concept:** Generates or forwards an `X-Request-ID`, attaches it to `request.state`, and measures endpoint latency with `time.perf_counter()`.
- **Run:**
  ```cmd
  uvicorn 02_request_id_and_timing:app --reload
  ```
- **Test (CMD):**
  ```cmd
  curl -i http://127.0.0.1:8000/items/42
  curl -i -H "X-Request-ID: custom-trace-999" http://127.0.0.1:8000/items/42
  ```

---

### 3. `03_auth_short_circuit.py` — API Key Authentication Gatekeeper

- **Concept:** Intercepts requests early and returns a `401 Unauthorized` `JSONResponse` without calling `call_next(request)`, preventing unauthenticated traffic from hitting your route handlers.
- **Run:**
  ```cmd
  uvicorn 03_auth_short_circuit:app --reload
  ```
- **Test (CMD):**

  ```cmd
  :: Public route (succeeds)
  curl -i http://127.0.0.1:8000/public

  :: Protected route without key (returns 401)
  curl -i http://127.0.0.1:8000/secret

  :: Protected route with valid key (succeeds)
  curl -i -H "X-API-Key: super-secret-key" http://127.0.0.1:8000/secret
  ```

---

### 4. `04_rate_limiter_class.py` — Class-Based Sliding-Window Rate Limiter

- **Concept:** Uses `BaseHTTPMiddleware` to accept configuration parameters (`max_requests=5, window_seconds=10`) and track request timestamps per client IP.
- **Run:**
  ```cmd
  uvicorn 04_rate_limiter_class:app --reload
  ```
- **Test (CMD — sends 6 rapid requests to trigger HTTP 429):**
  ```cmd
  for /L %i in (1,1,6) do @curl -s -o nul -w "Request %i -> HTTP %{http_code}\n" http://127.0.0.1:8000/data
  ```

---

### 5. `05_pure_asgi_security_headers.py` — High-Performance Pure ASGI Middleware

- **Concept:** Implements `__call__(self, scope, receive, send)` directly to inject security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Content-Security-Policy`) without `BaseHTTPMiddleware` memory buffering overhead.
- **Run:**
  ```cmd
  uvicorn 05_pure_asgi_security_headers:app --reload
  ```
- **Test (CMD):**
  ```cmd
  curl -i http://127.0.0.1:8000/secure
  ```

---

### 6. `06_builtin_middlewares.py` — Built-in Production Middlewares

- **Concept:** Combines Starlette/FastAPI's built-in `TrustedHostMiddleware`, `GZipMiddleware`, and `CORSMiddleware`.
- **Run:**
  ```cmd
  uvicorn 06_builtin_middlewares:app --reload
  ```
- **Test (CMD):**

  ```cmd
  :: Test CORS headers
  curl -i -H "Origin: http://localhost:3000" http://127.0.0.1:8000/records

  :: Test GZip compression
  curl -i --compressed -H "Accept-Encoding: gzip" http://127.0.0.1:8000/records
  ```

---

### 7. `07_audit_body_logging.py` — Safe Request Body Inspection

- **Concept:** Reads `await request.body()` for audit logging and restores `request._receive` so downstream Pydantic models can still parse the JSON payload without hanging.
- **Run:**
  ```cmd
  uvicorn 07_audit_body_logging:app --reload
  ```
- **Test (CMD):**
  ```cmd
  curl -X POST http://127.0.0.1:8000/orders -H "Content-Type: application/json" -d "{\"item\": \"Laptop\", \"qty\": 2}"
  ```
