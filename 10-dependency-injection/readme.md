# Real-World Use Cases for FastAPI Dependency Injection

Dependency Injection (DI) is FastAPI’s most powerful architectural feature. Instead of cluttering your API route handlers with repetitive boilerplate code (like opening database connections, decoding JWTs, or parsing pagination parameters), DI lets you declare _what_ a route needs and lets FastAPI handle _how_ to provide and clean it up.

Below are the most common real-world production scenarios where FastAPI's Dependency Injection shines.

---

## 1. Database Session Lifecycle Management

**The Problem:** Every database query needs an active connection/session. If you forget to close a session—or if an unhandled error crashes the route mid-request—you will quickly exhaust your database connection pool.

**The DI Solution:** Use a generator dependency with `yield` and a `try...finally` block.

- **Setup (before `yield`):** Opens a SQLAlchemy or AsyncSession database connection.
- **Execution (`yield`):** Passes the active session into your route handler.
- **Teardown (after `yield`):** Automatically commits/rolls back and closes the session once the HTTP response is sent, even if an exception occurred.

```python
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

---

## 2. Authentication & Role-Based Access Control (RBAC)

**The Problem:** In real applications, verifying a user requires multiple steps: extracting a Bearer token from headers, decoding a JWT, fetching the user from the database, verifying the account isn't banned, and checking if the user has the required role (e.g., `admin`, `editor`).

**The DI Solution:** Chain multiple dependencies together (Sub-Dependencies) and use callable classes for role enforcement.

- `get_token` $\rightarrow$ extracts raw token string.
- `get_current_user(token)` $\rightarrow$ decodes JWT and queries the user record.
- `require_role(["admin"])` $\rightarrow$ verifies permissions before the route ever executes.
- **Bonus:** Because FastAPI caches dependency results per request by default, if both a sub-dependency and your route handler request `get_current_user`, the database is only queried **once**.

---

## 3. Multi-Tenant SaaS Isolation

**The Problem:** In B2B SaaS applications, multiple organizations share the same API, and every database query must be strictly scoped to the requesting organization (`tenant_id`) to prevent data leaks.

**The DI Solution:** Create a `get_current_tenant` dependency that inspects a custom header (e.g., `X-Tenant-ID`) or subdomain, validates that the authenticated user belongs to that organization, and returns a pre-filtered database repository or tenant context object. Routes can then safely query data without manually checking tenant ownership on every endpoint.

---

## 4. Standardized Pagination, Filtering, and Sorting

**The Problem:** Across dozens of `GET /items`, `GET /users`, and `GET /orders` endpoints, repeating `skip: int = 0, limit: int = 20, sort_by: str = "created_at"` creates massive code duplication and inconsistent API behavior.

**The DI Solution:** Encapsulate query parameters inside a reusable Python class (`CommonQueryParams`). Injecting this class into any list endpoint automatically documents all query parameters in Swagger UI (`/docs`) and standardizes validation rules (e.g., `limit <= 100`) across your entire API.

---

## 5. Rate Limiting & API Key Validation

**The Problem:** Public or partner-facing endpoints need to enforce rate limits (e.g., 100 requests per minute via Redis) or validate third-party API keys without polluting the business logic inside the route function.

**The DI Solution:** Attach the dependency directly to the route decorator (`@app.get("/data", dependencies=[Depends(RateLimiter(times=100, seconds=60))])`) or globally on an `APIRouter`. Because the route doesn't need a return value from the rate limiter, decorator-level dependencies keep your function signatures clean.

---

## 6. External SDKs & Cloud Service Clients

**The Problem:** Modern backends interact with external services like AWS S3, Stripe, Twilio, or Redis. Instantiating clients manually inside routes makes error handling messy and tightly couples your routes to external infrastructure.

**The DI Solution:** Wrap client initialization in dependencies (e.g., `get_s3_client`, `get_redis_pool`). During local development or automated CI/CD testing, you can easily swap out live cloud clients for local mocks.

---

## 7. Effortless Automated Testing (`dependency_overrides`)

**The Problem:** Testing endpoints that rely on live payment gateways, third-party OAuth providers, or production databases is slow, expensive, and flaky.

**The DI Solution:** FastAPI provides `app.dependency_overrides`, allowing your `pytest` suite to replace any dependency at runtime without altering a single line of application code:

```python
# In test_main.py
app.dependency_overrides[get_db] = get_mock_test_db
app.dependency_overrides[get_current_user] = lambda: {"username": "test_admin", "role": "admin"}
```

---

## Quick Running Guide (Windows CMD)

1. **Create & activate a virtual environment:**
   ```cmd
   python -m venv venv
   venv\Scripts\activate
   ```
2. **Install FastAPI:**
   ```cmd
   pip install "fastapi[standard]"
   ```
3. **Run the masterclass server:**
   ```cmd
   fastapi dev main.py
   ```
4. **Explore interactively:** Open `http://127.0.0.1:8000/docs` in your browser to test all 9 dependency injection patterns live!
