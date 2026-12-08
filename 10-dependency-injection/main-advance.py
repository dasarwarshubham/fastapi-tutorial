from collections.abc import Generator
from typing import Annotated

from fastapi import (
    Depends,
    FastAPI,
    Header,
    HTTPException,
    Query,
    Request,
    status,
)

# ============================================================================
# 1. GLOBAL DEPENDENCIES (App-Level)
# ============================================================================
# Dependencies passed here run for EVERY single route in the application.
# Great for global logging, global rate-limiting, or global API key checks.


def global_request_logger(request: Request):
    print(f"[GLOBAL LOG] Incoming {request.method} request to {request.url.path}")


app = FastAPI(
    title="FastAPI Dependency Injection Masterclass",
    dependencies=[Depends(global_request_logger)],
)


# ============================================================================
# 2. BASIC FUNCTION DEPENDENCIES & REUSABILITY
# ============================================================================
def common_logic():
    return {"message": "Common Logic executed"}


@app.get("/home", tags=["1. Basics"])
def home(data: dict = Depends(common_logic)):
    return data


# ============================================================================
# 3. MODERN TYPE ANNOTATIONS (`Annotated`)
# ============================================================================
# Using `Annotated` is the modern FastAPI standard (Python 3.9+).
# It allows you to reuse the dependency type hint cleanly across multiple routes
# without repeating `= Depends(...)` everywhere.


def get_current_user():
    return {"username": "Mohit", "role": "admin", "active": True}


# Create a reusable type alias
CurrentUser = Annotated[dict, Depends(get_current_user)]


@app.get("/profile", tags=["2. Annotated Types"])
def profile(user: CurrentUser):
    return {"route": "profile", "user": user}


@app.get("/dashboard", tags=["2. Annotated Types"])
def dashboard(user: CurrentUser):
    return {"route": "dashboard", "user": user}


# ============================================================================
# 4. CLASS-BASED DEPENDENCIES (Great for Pagination & Filtering)
# ============================================================================
# Classes are callable in Python! Using a class as a dependency lets you group
# multiple query parameters and helper methods into a clean object.


class PaginationParams:
    def __init__(
        self,
        skip: int = Query(0, ge=0, description="Number of items to skip"),
        limit: int = Query(10, ge=1, le=100, description="Max items to return"),
        search: str | None = Query(None, description="Optional search keyword"),
    ):
        self.skip = skip
        self.limit = limit
        self.search = search

    def paginate(self, items: list) -> list:
        if self.search:
            items = [i for i in items if self.search.lower() in i.lower()]
        return items[self.skip : self.skip + self.limit]


@app.get("/items", tags=["3. Class Dependencies"])
def list_items(pagination: Annotated[PaginationParams, Depends()]):
    # Notice `Depends()` without arguments! Because `PaginationParams` is the
    # type hint, FastAPI automatically knows to instantiate `PaginationParams`.
    mock_db_items = ["Apple", "Banana", "Cherry", "Date", "Elderberry", "Fig"]
    return {
        "skip": pagination.skip,
        "limit": pagination.limit,
        "results": pagination.paginate(mock_db_items),
    }


# ============================================================================
# 5. CALLABLE CLASS INSTANCES (Configurable Dependencies)
# ============================================================================
# If you want to pass configuration arguments (like required roles) to a
# dependency, implement the `__call__` method on a class.


class RoleChecker:
    def __init__(self, allowed_roles: list[str]):
        self.allowed_roles = allowed_roles

    def __call__(self, user: CurrentUser):
        if user["role"] not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user['role']}' is not permitted. Required: {self.allowed_roles}",
            )
        return user


# Instantiate with specific configurations
allow_admin_only = RoleChecker(["admin"])
allow_staff = RoleChecker(["admin", "moderator"])


@app.get("/admin-panel", tags=["4. Configurable Classes"])
def admin_panel(user: Annotated[dict, Depends(allow_admin_only)]):
    return {"message": "Welcome to the Admin Panel", "user": user}


# ============================================================================
# 6. SUB-DEPENDENCIES (Dependency Chains / Nested Dependencies)
# ============================================================================
# Dependencies can depend on other dependencies, forming a Directed Acyclic Graph (DAG).
# Flow: extract_token -> verify_token -> get_active_authorized_user -> route


def extract_token(authorization: str | None = Header(None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Bearer token format",
        )
    return authorization.split(" ")[1]


def verify_token(token: Annotated[str, Depends(extract_token)]) -> dict:
    if token != "mysecrettoken":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    return {"user_id": 101, "username": "Mohit", "is_banned": False}


def get_active_authorized_user(
    user_payload: Annotated[dict, Depends(verify_token)],
) -> dict:
    if user_payload["is_banned"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is suspended",
        )
    return user_payload


@app.get("/secure-data", tags=["5. Sub-Dependencies"])
def secure_data(user: Annotated[dict, Depends(get_active_authorized_user)]):
    return {"message": "Secure data accessed via multi-step chain", "user": user}


# ============================================================================
# 7. DEPENDENCIES WITH `yield` (Setup & Teardown / Lifecycle Management)
# ============================================================================
# Anything BEFORE `yield` runs before the route handler (Setup).
# Anything AFTER `yield` runs after the response is sent (Teardown), even if
# an exception occurred in the route! Ideal for Database sessions & file locks.


class FakeDBSession:
    def __init__(self):
        self.connected = True
        print("  [DB] Opening database connection...")

    def query(self, sql: str):
        return f"Executed: {sql}"

    def close(self):
        self.connected = False
        print("  [DB] Closing database connection safely...")


def get_db() -> Generator[FakeDBSession, None, None]:
    db = FakeDBSession()
    try:
        yield db  # Route executes right here!
    finally:
        db.close()  # Guaranteed cleanup after route finishes


@app.get("/users-db", tags=["6. Yield & Lifecycle"])
def get_users_from_db(db: Annotated[FakeDBSession, Depends(get_db)]):
    result = db.query("SELECT * FROM users")
    return {"db_status": "connected" if db.connected else "closed", "data": result}


# ============================================================================
# 8. PATH OPERATION DECORATOR DEPENDENCIES (No Return Value Needed)
# ============================================================================
# Sometimes you just want a dependency to validate something (like a rate limit
# or custom header) without passing any data into your route function arguments.


def verify_custom_client_header(x_client_version: str = Header(...)):
    if x_client_version != "v2":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Client version 'v2' is required in X-Client-Version header",
        )


@app.get(
    "/v2-feature",
    tags=["7. Decorator Dependencies"],
    dependencies=[Depends(verify_custom_client_header)],
)
def v2_feature():
    return {"message": "You passed the X-Client-Version: v2 check!"}


# ============================================================================
# 9. DEPENDENCY CACHING (`use_cache=True` vs `use_cache=False`)
# ============================================================================
# By default, if the same dependency is called multiple times within a SINGLE
# HTTP request (e.g., via sub-dependencies), FastAPI caches its result and only
# runs it ONCE. You can disable this with `use_cache=False`.

call_counter = 0


def count_calls():
    global call_counter
    call_counter += 1
    return call_counter


def sub_dep_cached(count: Annotated[int, Depends(count_calls)]):
    return count


def sub_dep_uncached(count: Annotated[int, Depends(count_calls, use_cache=False)]):
    return count


@app.get("/cache-demo", tags=["8. Caching Behavior"])
def cache_demo(
    first: Annotated[int, Depends(count_calls)],
    second_cached: Annotated[int, Depends(sub_dep_cached)],
    third_uncached: Annotated[int, Depends(sub_dep_uncached)],
):
    return {
        "first_call": first,
        "second_cached (same as first)": second_cached,
        "third_uncached (incremented!)": third_uncached,
    }


# ============================================================================
# 10. DEPENDENCY OVERRIDES (Testing & Mocking Pattern)
# ============================================================================
# In your test suite (e.g., pytest), you can swap out real dependencies (like
# production databases or external payment APIs) without changing route code:
#
#   def override_get_db():
#       yield MockTestDB()
#
#   app.dependency_overrides[get_db] = override_get_db
# ============================================================================
