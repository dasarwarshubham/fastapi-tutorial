"""
================================================================================
COMPLETE PYTEST MASTERCLASS (test_main.py)
================================================================================
Run all tests:
    pytest -v

Run tests matching a keyword:
    pytest -k "parametrize" -v

Run tests with a specific marker:
    pytest -m "slow" -v
================================================================================
"""

from unittest.mock import MagicMock

import httpx
import pytest
from fastapi.testclient import TestClient
from main import (
    add_numbers,
    app,
    calculate_discount,
    divide_numbers,
    get_db,
)

# ==============================================================================
# LESSON 1: BASIC ASSERTIONS & FASTAPI TESTCLIENT
# ==============================================================================
# Pytest uses plain Python `assert` statements and inspects variables on failure.
# Test functions MUST start with `test_`.


def test_pure_function_add():
    assert add_numbers(2, 3) == 5
    assert add_numbers(-1, 1) == 0


def test_home_endpoint():
    client = TestClient(app)
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Home page"}


def test_add_endpoint():
    client = TestClient(app)
    response = client.get("/add", params={"a": 5, "b": 4})

    assert response.status_code == 200
    assert response.json() == {"result": 9}


# ==============================================================================
# LESSON 2: TESTING EXCEPTIONS (`pytest.raises`)
# ==============================================================================
# Use `with pytest.raises(ExpectedException):` to verify that invalid inputs
# raise the exact exception and error message you expect.


def test_divide_by_zero_raises_value_error():
    with pytest.raises(ValueError, match="Cannot divide by zero"):
        divide_numbers(10, 0)


def test_divide_endpoint_handles_zero_gracefully():
    client = TestClient(app)
    response = client.get("/divide", params={"a": 10, "b": 0})

    assert response.status_code == 400
    assert response.json()["detail"] == "Cannot divide by zero"


# ==============================================================================
# LESSON 3: PARAMETRIZED TESTS (`@pytest.mark.parametrize`)
# ==============================================================================
# Run the exact same test logic across dozens of input/output combinations
# without duplicating test functions. Each tuple becomes its own test case!


@pytest.mark.parametrize(
    "price, discount, expected",
    [
        (100.0, 0, 100.0),  # No discount
        (100.0, 20, 80.0),  # Standard 20% off
        (49.99, 50, 25.0),  # Half off with rounding
        (200.0, 100, 0.0),  # 100% free
    ],
)
def test_calculate_discount_valid_cases(price, discount, expected):
    assert calculate_discount(price, discount) == expected


@pytest.mark.parametrize("bad_price, bad_discount", [(-10, 10), (100, -5), (100, 150)])
def test_calculate_discount_invalid_inputs(bad_price, bad_discount):
    with pytest.raises(ValueError):
        calculate_discount(bad_price, bad_discount)


@pytest.mark.parametrize(
    "a, b, expected_status",
    [
        (10, 20, 200),
        ("not_an_int", 20, 422),  # FastAPI Pydantic validation error -> 422
    ],
)
def test_add_endpoint_validation(a, b, expected_status):
    client = TestClient(app)
    response = client.get("/add", params={"a": a, "b": b})
    assert response.status_code == expected_status


# ==============================================================================
# LESSON 4: FIXTURES (Reusable Setup & Teardown with `yield`)
# ==============================================================================
# Fixtures inject clean, reusable dependencies into test functions by parameter name.
# Code BEFORE `yield` runs before the test (Setup).
# Code AFTER `yield` runs after the test finishes (Teardown), even if it fails!


@pytest.fixture
def sample_items_db() -> dict[int, dict]:
    """Provides a fresh, isolated dictionary database for every single test."""
    return {
        10: {"id": 10, "name": "Test Laptop", "price": 1000.0, "in_stock": True},
        20: {"id": 20, "name": "Test Monitor", "price": 300.0, "in_stock": False},
    }


@pytest.fixture
def client(sample_items_db):
    """
    FastAPI Dependency Override Fixture:
    Swaps out the real `get_db` dependency with `sample_items_db` before the test,
    and cleans up `app.dependency_overrides` automatically after the test!
    """
    app.dependency_overrides[get_db] = lambda: sample_items_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers() -> dict[str, str]:
    return {"X-API-Key": "secret-test-key"}


# ==============================================================================
# LESSON 5: CRUD TESTING USING FIXTURES & DEPENDENCY OVERRIDES
# ==============================================================================
# Notice how `client` and `auth_headers` are automatically injected by pytest!


def test_list_items_uses_isolated_test_db(client):
    response = client.get("/items")
    assert response.status_code == 200
    items = response.json()
    assert len(items) == 2
    assert items[0]["name"] == "Test Laptop"


def test_get_single_item_found_and_not_found(client):
    ok_res = client.get("/items/10")
    assert ok_res.status_code == 200
    assert ok_res.json()["price"] == 1000.0

    missing_res = client.get("/items/999")
    assert missing_res.status_code == 404
    assert missing_res.json()["detail"] == "Item not found"


def test_create_item_requires_auth_header(client):
    payload = {"name": "USB Microphone", "price": 89.99, "in_stock": True}

    # 1. Without header -> 401 Unauthorized
    unauth_res = client.post("/items", json=payload)
    assert unauth_res.status_code == 401

    # 2. With valid header -> 201 Created
    auth_res = client.post(
        "/items", json=payload, headers={"X-API-Key": "secret-test-key"}
    )
    assert auth_res.status_code == 201
    created = auth_res.json()
    assert created["id"] == 21
    assert created["name"] == "USB Microphone"


def test_delete_item_does_not_leak_between_tests(client, auth_headers):
    # Delete item 10 from our fixture DB
    del_res = client.delete("/items/10", headers=auth_headers)
    assert del_res.status_code == 200
    assert del_res.json() == {"deleted": "Test Laptop"}

    # Confirm it's gone in THIS test
    assert client.get("/items/10").status_code == 404


# ==============================================================================
# LESSON 6: FIXTURE SCOPES & FACTORY FIXTURES
# ==============================================================================
# Scopes: "function" (default), "class", "module", "package", "session".
# Use "session" or "module" for expensive setup (e.g., spinning up a DB schema once).


@pytest.fixture(scope="module")
def expensive_config():
    print("\n[SETUP] Loading heavy config once for the entire module...")
    yield {"env": "testing", "version": "1.0"}
    print("\n[TEARDOWN] Cleaning up module config...")


@pytest.fixture
def item_payload_factory():
    """Factory fixture: returns a helper function so tests can build custom payloads."""

    def _make_item(
        name: str = "Default Gadget", price: float = 50.0, in_stock: bool = True
    ):
        return {"name": name, "price": price, "in_stock": in_stock}

    return _make_item


def test_with_factory_and_module_scope(
    client, auth_headers, expensive_config, item_payload_factory
):
    assert expensive_config["env"] == "testing"
    custom_item = item_payload_factory(name="Gaming Chair", price=250.0)
    res = client.post("/items", json=custom_item, headers=auth_headers)
    assert res.status_code == 201
    assert res.json()["name"] == "Gaming Chair"


# ==============================================================================
# LESSON 7: MONKEYPATCHING & MOCKING EXTERNAL SERVICES
# ==============================================================================
# Never hit real external APIs (Stripe, Forex, AWS) in unit tests.
# `monkeypatch` temporarily replaces functions, attributes, or env vars for one test.


def test_currency_conversion_with_monkeypatch(client, monkeypatch):
    def fake_exchange_rate(currency: str) -> float:
        assert currency == "INR"
        return 84.0

    # Replace `fetch_external_exchange_rate` inside `main` module
    monkeypatch.setattr("main.fetch_external_exchange_rate", fake_exchange_rate)

    response = client.get("/items/10/price-in/inr")
    assert response.status_code == 200
    assert response.json() == {
        "item": "Test Laptop",
        "currency": "INR",
        "price": 84000.0,
    }


def test_currency_conversion_with_magic_mock(client, monkeypatch):
    mock_rate = MagicMock(return_value=0.92)
    monkeypatch.setattr("main.fetch_external_exchange_rate", mock_rate)

    response = client.get("/items/10/price-in/eur")
    assert response.status_code == 200
    assert response.json()["price"] == 920.0
    # MagicMock lets us assert HOW the function was called!
    mock_rate.assert_called_once_with("EUR")


# ==============================================================================
# LESSON 8: BUILT-IN PYTEST FIXTURES (`tmp_path`, `capsys`, `monkeypatch.setenv`)
# ==============================================================================
def test_builtin_tmp_path(tmp_path):
    """`tmp_path` gives you a unique, auto-cleaned pathlib.Path directory."""
    test_file = tmp_path / "export.txt"
    test_file.write_text("item_1,120.0\n", encoding="utf-8")

    assert test_file.exists()
    assert "item_1" in test_file.read_text(encoding="utf-8")


def test_builtin_capsys(capsys):
    """`capsys` captures stdout and stderr printed during a test."""
    print("Audit log: user logged in")
    captured = capsys.readouterr()
    assert "Audit log: user logged in" in captured.out


def test_builtin_env_vars(monkeypatch):
    """Safely set environment variables without polluting other tests."""
    import os

    monkeypatch.setenv("APP_MODE", "CI_TEST")
    assert os.getenv("APP_MODE") == "CI_TEST"


# ==============================================================================
# LESSON 9: MARKERS (`skip`, `skipif`, `xfail`, and custom markers)
# ==============================================================================
@pytest.mark.skip(reason="Feature not implemented yet")
def test_future_feature():
    assert False


@pytest.mark.xfail(reason="Known floating point quirk under investigation")
def test_known_bug():
    assert 0.1 + 0.2 == 0.3


@pytest.mark.slow
def test_marked_as_slow(client):
    """Run only slow tests with: `pytest -m slow` or skip them with `pytest -m "not slow"`."""
    assert client.get("/").status_code == 200


# ==============================================================================
# LESSON 10: TESTING ASYNC ENDPOINTS (`httpx.AsyncClient` + `anyio`)
# ==============================================================================
# Note: `anyio` is already installed with `fastapi[standard]`!
# Using `httpx.AsyncClient` with `ASGITransport` tests `async def` routes natively.


@pytest.mark.anyio
async def test_async_endpoint():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://test"
    ) as async_client:
        response = await async_client.get("/async-ping")

    assert response.status_code == 200
    assert response.json() == {"status": "pong", "mode": "async"}
