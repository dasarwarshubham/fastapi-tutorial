# FastAPI + SQLite Todos App & `sqlite3` Reference Guide

This project demonstrates a complete CRUD (Create, Read, Update, Delete) REST API built with **FastAPI** and Python's built-in **`sqlite3`** module.

---

## How to Run in Windows CMD

1. **Activate your virtual environment (if using one):**
   ```cmd
   venv\Scripts\activate
   ```
2. **Install FastAPI (if not already installed):**
   ```cmd
   pip install "fastapi[standard]"
   ```
3. **Run the application:**
   ```cmd
   fastapi dev todos_app.py
   ```
4. **Test the endpoints:** Open `http://127.0.0.1:8000/docs` in your browser to interact with the Swagger UI.

---

## Python `sqlite3` Functions List & Examples

Python includes the `sqlite3` module in its standard library (no `pip install` needed). Below are the essential functions and methods you need when working with SQLite.

### 1. Connection Functions (`sqlite3` & `Connection` object)

| Function / Method     | Description                                                                                                                               | Example                                                      |
| :-------------------- | :---------------------------------------------------------------------------------------------------------------------------------------- | :----------------------------------------------------------- |
| `sqlite3.connect(db)` | Opens a connection to a SQLite database file (creates it if missing). Use `":memory:"` for a temporary RAM database.                      | `conn = sqlite3.connect("test.db", check_same_thread=False)` |
| `conn.cursor()`       | Creates a `Cursor` object used to execute SQL queries.                                                                                    | `cursor = conn.cursor()`                                     |
| `conn.commit()`       | Saves (commits) all changes made since the last commit to the database file. **Required for INSERT, UPDATE, DELETE.**                     | `conn.commit()`                                              |
| `conn.rollback()`     | Undoes any changes made since the last `commit()`. Useful inside `except` blocks when errors happen.                                      | `conn.rollback()`                                            |
| `conn.close()`        | Closes the database connection safely to free resources.                                                                                  | `conn.close()`                                               |
| `conn.row_factory`    | Controls how rows are returned. Setting it to `sqlite3.Row` lets you access columns by name (`row["title"]`) instead of index (`row[1]`). | `conn.row_factory = sqlite3.Row`                             |

---

### 2. Execution Methods (`Cursor` object)

| Method                             | Description                                                                                             | Example                                                                                  |
| :--------------------------------- | :------------------------------------------------------------------------------------------------------ | :--------------------------------------------------------------------------------------- |
| `cursor.execute(sql, params)`      | Executes a single SQL statement. Always use `?` placeholders to prevent SQL injection.                  | `cursor.execute("INSERT INTO todos (title) VALUES (?)", ("Buy milk",))`                  |
| `cursor.executemany(sql, seq)`     | Executes the same SQL statement multiple times against a list of parameter tuples (bulk insert/update). | `cursor.executemany("INSERT INTO todos (title) VALUES (?)", [("Task 1",), ("Task 2",)])` |
| `cursor.executescript(sql_script)` | Executes multiple SQL statements separated by semicolons (`;`) at once.                                 | `cursor.executescript("DROP TABLE IF EXISTS old; CREATE TABLE new(id INT);")`            |

---

### 3. Fetching Data Methods (`Cursor` object)

| Method / Attribute       | Description                                                                                               | Example                           |
| :----------------------- | :-------------------------------------------------------------------------------------------------------- | :-------------------------------- |
| `cursor.fetchone()`      | Fetches the **next single row** of a query result set, returning a tuple/Row or `None` if no rows remain. | `todo = cursor.fetchone()`        |
| `cursor.fetchall()`      | Fetches **all remaining rows** of a query result as a list.                                               | `all_todos = cursor.fetchall()`   |
| `cursor.fetchmany(size)` | Fetches the next `size` number of rows as a list. Good for large datasets.                                | `batch = cursor.fetchmany(10)`    |
| `cursor.lastrowid`       | Attribute containing the auto-generated `id` of the last inserted row.                                    | `new_id = cursor.lastrowid`       |
| `cursor.rowcount`        | Attribute showing how many rows were affected by the last `UPDATE` or `DELETE` query.                     | `deleted_count = cursor.rowcount` |

---

### 4. Complete Standalone Example (Context Manager Pattern)

Using `with conn:` automatically commits changes if no errors occur, or rolls them back if an exception is raised:

```python
import sqlite3

# 1. Connect and configure row factory
conn = sqlite3.connect("example.db")
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# 2. Create table
cursor.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT)")

# 3. Bulk insert using executemany + context manager (auto-commits)
with conn:
    cursor.executemany(
        "INSERT INTO users (name) VALUES (?)",
        [("Alice",), ("Bob",), ("Charlie",)]
    )

# 4. Query single row
cursor.execute("SELECT * FROM users WHERE name = ?", ("Alice",))
user = cursor.fetchone()
print("Single user:", dict(user))  # {'id': 1, 'name': 'Alice'}

# 5. Query all rows
cursor.execute("SELECT * FROM users")
for row in cursor.fetchall():
    print(row["id"], row["name"])

# 6. Close connection
conn.close()
```
