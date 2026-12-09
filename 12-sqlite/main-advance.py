import sqlite3

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel

app = FastAPI(title="FastAPI + SQLite Todos App")

# Connect to SQLite database (creates test.db if it doesn't exist)
conn = sqlite3.connect("test.db", check_same_thread=False)
# Set row_factory so query results behave like dictionaries
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# Create the todos table
cursor.execute("""
CREATE TABLE IF NOT EXISTS todos(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    completed TEXT DEFAULT 'false'
)
""")
conn.commit()


# ============================================================================
# PYDANTIC SCHEMAS (Request & Response Validation)
# ============================================================================
class TodoCreate(BaseModel):
    title: str
    completed: str = "false"


class TodoUpdate(BaseModel):
    title: str | None = None
    completed: str | None = None


# ============================================================================
# API ENDPOINTS (CRUD OPERATIONS)
# ============================================================================
@app.get("/")
def home():
    return {"message": "sqlite connected successfully"}


# 1. CREATE a new todo
@app.post("/todos", status_code=status.HTTP_201_CREATED)
def create_todo(todo: TodoCreate):
    cursor.execute(
        "INSERT INTO todos (title, completed) VALUES (?, ?)",
        (todo.title, todo.completed),
    )
    conn.commit()
    new_id = cursor.lastrowid
    return {"id": new_id, "title": todo.title, "completed": todo.completed}


# 2. READ all todos
@app.get("/todos")
def get_all_todos():
    cursor.execute("SELECT * FROM todos")
    rows = cursor.fetchall()
    return [dict(row) for row in rows]


# 3. READ a single todo by ID
@app.get("/todos/{todo_id}")
def get_todo(todo_id: int):
    cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
    row = cursor.fetchone()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found"
        )
    return dict(row)


# 4. UPDATE an existing todo
@app.put("/todos/{todo_id}")
def update_todo(todo_id: int, todo: TodoUpdate):
    cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
    existing = cursor.fetchone()
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found"
        )

    updated_title = todo.title if todo.title is not None else existing["title"]
    updated_completed = (
        todo.completed if todo.completed is not None else existing["completed"]
    )

    cursor.execute(
        "UPDATE todos SET title = ?, completed = ? WHERE id = ?",
        (updated_title, updated_completed, todo_id),
    )
    conn.commit()
    return {
        "id": todo_id,
        "title": updated_title,
        "completed": updated_completed,
    }


# 5. DELETE a todo
@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: int):
    cursor.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    conn.commit()
    if cursor.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found"
        )
    return {"message": f"Todo {todo_id} deleted successfully"}
