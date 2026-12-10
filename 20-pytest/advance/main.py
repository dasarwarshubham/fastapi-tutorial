from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI(title="FastAPI Pytest Masterclass App")


# ============================================================================
# 1. PURE HELPER FUNCTIONS (Great for basic unit tests & parametrize)
# ============================================================================
def add_numbers(a: int, b: int) -> int:
    return a + b


def divide_numbers(a: float, b: float) -> float:
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b


def calculate_discount(price: float, discount_percent: float) -> float:
    if price < 0 or not (0 <= discount_percent <= 100):
        raise ValueError("Invalid price or discount percentage")
    return round(price * (1 - discount_percent / 100), 2)


# ============================================================================
# 2. IN-MEMORY DATABASE & MODELS
# ============================================================================
class ItemCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=50)
    price: float = Field(..., gt=0)
    in_stock: bool = True


class ItemOut(ItemCreate):
    id: int


FAKE_ITEMS_DB: dict[int, dict] = {
    1: {"id": 1, "name": "Mechanical Keyboard", "price": 120.0, "in_stock": True},
    2: {"id": 2, "name": "Wireless Mouse", "price": 45.0, "in_stock": True},
}


# ============================================================================
# 3. DEPENDENCIES & EXTERNAL SERVICES (Targets for Mocking & Overrides)
# ============================================================================
def get_db() -> dict[int, dict]:
    """Database dependency that can be overridden in tests."""
    return FAKE_ITEMS_DB


def verify_api_key(x_api_key: str | None = Header(None)) -> str:
    if x_api_key != "secret-test-key":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header",
        )
    return x_api_key


def fetch_external_exchange_rate(currency: str) -> float:
    """
    Simulates a slow third-party HTTP API call (e.g., Stripe or Forex API).
    In tests, we will mock/monkeypatch this so tests stay fast and offline!
    """
    raise RuntimeError("Real external API should not be called during unit tests!")


# ============================================================================
# 4. API ENDPOINTS
# ============================================================================
@app.get("/")
def home():
    return {"message": "Home page"}


@app.get("/add")
def add(a: int, b: int):
    return {"result": add_numbers(a, b)}


@app.get("/divide")
def divide(a: float, b: float):
    try:
        return {"result": divide_numbers(a, b)}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@app.get("/items", response_model=list[ItemOut])
def list_items(db: Annotated[dict[int, dict], Depends(get_db)]):
    return list(db.values())


@app.get("/items/{item_id}", response_model=ItemOut)
def get_item(item_id: int, db: Annotated[dict[int, dict], Depends(get_db)]):
    if item_id not in db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Item not found"
        )
    return db[item_id]


@app.post("/items", response_model=ItemOut, status_code=status.HTTP_201_CREATED)
def create_item(
    item: ItemCreate,
    db: Annotated[dict[int, dict], Depends(get_db)],
    _: Annotated[str, Depends(verify_api_key)],
):
    new_id = max(db.keys(), default=0) + 1
    new_record = {"id": new_id, **item.model_dump()}
    db[new_id] = new_record
    return new_record


@app.delete("/items/{item_id}")
def delete_item(
    item_id: int,
    db: Annotated[dict[int, dict], Depends(get_db)],
    _: Annotated[str, Depends(verify_api_key)],
):
    if item_id not in db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Item not found"
        )
    deleted = db.pop(item_id)
    return {"deleted": deleted["name"]}


@app.get("/items/{item_id}/price-in/{currency}")
def get_converted_price(
    item_id: int,
    currency: str,
    db: Annotated[dict[int, dict], Depends(get_db)],
):
    if item_id not in db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Item not found"
        )
    rate = fetch_external_exchange_rate(currency.upper())
    converted = round(db[item_id]["price"] * rate, 2)
    return {
        "item": db[item_id]["name"],
        "currency": currency.upper(),
        "price": converted,
    }


@app.get("/async-ping")
async def async_ping():
    return {"status": "pong", "mode": "async"}
