# Pytest & FastAPI Testing Masterclass

This guide accompanies **`main.py`** and **`test_main.py`**, walking you step by step from basic `assert` statements to professional FastAPI testing patterns (fixtures, `dependency_overrides`, `parametrize`, mocking, and async testing).

---

## 1. Setup & Running Tests in CMD / Terminal

1. **Install dependencies** (if you installed `fastapi[standard]`, `pytest` and `httpx` are likely already present):

   ```cmd
   pip install "fastapi[standard]" pytest
   ```

2. **Run all tests with verbose output:**

   ```cmd
   pytest -v
   ```

3. **Useful `pytest` CLI flags you will use every day:**
   | Command | What It Does |
   | :--- | :--- |
   | `pytest` | Discovers and runs all `test_*.py` files in the folder. |
   | `pytest -v` | **Verbose:** Prints every individual test function name and `PASSED`/`FAILED`. |
   | `pytest -s` | **Show stdout:** Displays `print()` output even for passing tests. |
   | `pytest -x` | **Stop on first failure:** Exits immediately as soon as 1 test fails. |
   | `pytest -k "discount"` | **Keyword filter:** Runs only tests whose name contains `"discount"`. |
   | `pytest -m "slow"` | **Marker filter:** Runs only tests decorated with `@pytest.mark.slow`. |
   | `pytest -m "not slow"` | Skips slow tests during rapid local development. |
   | `pytest --tb=short` | Prints shorter, cleaner tracebacks when a test fails. |

---

## 2. How Pytest Discovers Tests Automatically

Pytest follows three strict naming conventions (no boilerplate `unittest.TestCase` classes required):

1. **Files:** Named `test_*.py` or `*_test.py` (e.g., `test_main.py`).
2. **Functions:** Named `test_*` (e.g., `def test_home_endpoint():`).
3. **Classes (optional):** Named `Test*` without an `__init__` method.

---

## 3. Step-by-Step Breakdown of the 10 Lessons in `test_main.py`

### Lesson 1: Plain `assert` Statements & `TestClient`

Unlike Python's built-in `unittest` (which forces you to memorize `assertEqual`, `assertIn`, `assertTrue`), `pytest` uses standard Python **`assert`**. When an assertion fails, `pytest` rewrites the bytecode to show you the exact left-hand and right-hand values.

- **`TestClient(app)`** wraps your FastAPI app so you can send HTTP requests (`client.get`, `client.post`, `client.delete`) in milliseconds without starting Uvicorn.

### Lesson 2: Testing Exceptions with `pytest.raises`

When code is _supposed_ to raise an error (such as dividing by zero), wrap the call in:

```python
with pytest.raises(ValueError, match="Cannot divide by zero"):
    divide_numbers(10, 0)
```

If the exception is **not** raised—or if the message doesn't match—the test fails.

### Lesson 3: Data-Driven Tests with `@pytest.mark.parametrize`

Instead of writing five copy-pasted functions to test edge cases, `@pytest.mark.parametrize` feeds a list of input tuples into a single test function and reports each case separately in `pytest -v`.

### Lesson 4 & 5: Fixtures (`@pytest.fixture`) & FastAPI `dependency_overrides`

Fixtures are pytest's superpower. Whenever a test function includes a parameter name matching a `@pytest.fixture` function (e.g., `def test_list_items(client):`), pytest runs the fixture first and injects its return value.

- **Setup & Teardown (`yield`):** Everything before `yield` runs before the test; everything after `yield` runs after the test finishes (even if an assertion failed).
- **FastAPI `app.dependency_overrides`:** In `test_main.py`, the `client` fixture swaps `get_db` with a fresh `sample_items_db` dictionary for each test and clears the override afterward. Deleting an item in one test never corrupts another test!

### Lesson 6: Fixture Scopes & Factory Fixtures

- **Scopes (`function`, `module`, `session`):** By default, fixtures run once per test function (`scope="function"`). Use `scope="module"` or `scope="session"` when creating expensive resources like database tables.
- **Factory Fixtures:** When a test needs to create 3 different items with custom arguments, return an inner helper function (`_make_item`) from the fixture.

### Lesson 7: `monkeypatch` & `MagicMock`

Unit tests should never make real network calls to payment gateways or third-party APIs.

- `monkeypatch.setattr("main.fetch_external_exchange_rate", fake_fn)` temporarily swaps the function inside `main` for the duration of that single test and automatically restores the original afterward.
- `MagicMock` goes a step further, letting you assert `mock_rate.assert_called_once_with("EUR")`.

### Lesson 8: Built-in Pytest Fixtures

Pytest comes with ready-to-use fixtures out of the box:

- **`tmp_path`**: Creates a temporary `pathlib.Path` folder unique to that test and cleans it up later.
- **`capsys`**: Captures anything written to `stdout` / `stderr` (`print()`).
- **`monkeypatch.setenv()`**: Sets environment variables safely for one test.

### Lesson 9: Markers (`skip`, `xfail`, Custom Markers)

Markers attach metadata to tests:

- `@pytest.mark.skip(...)`: Unconditionally skips a test.
- `@pytest.mark.xfail(...)`: Marks a test that is currently expected to fail due to a known bug.
- `@pytest.mark.slow`: Custom tag allowing you to group and filter tests from the CLI. _(Tip: register custom markers in a `pytest.ini` or `pyproject.toml` file to silence unknown-marker warnings.)_

### Lesson 10: Testing `async` Endpoints (`httpx.AsyncClient`)

While `TestClient` works for most routes, `httpx.AsyncClient` with `ASGITransport(app=app)` lets you test `async def` endpoints and async database sessions natively inside an async event loop using `@pytest.mark.anyio`.

---

## 4. Recommended Project Structure (`conftest.py`)

As your project grows beyond a single test file, move shared fixtures (`client`, `sample_items_db`, `auth_headers`) into a file named **`conftest.py`**:

```text
my_fastapi_project/
├── main.py
├── pytest.ini          # Optional: register custom markers here
└── tests/
    ├── conftest.py     # Shared fixtures auto-discovered by all test files!
    ├── test_items.py
    └── test_math.py
```

Any fixture placed in `conftest.py` is automatically available to every `test_*.py` file in that folder and its subfolders without needing to import it.
