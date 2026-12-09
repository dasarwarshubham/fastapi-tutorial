from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Boolean, Column, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

app = FastAPI()

DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# -- Database Model --
class Todo(Base):
    __tablename__ = "todos"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    completed = Column(Boolean, default=False)


Base.metadata.create_all(bind=engine)


# -- Pydantic Schemas --
class TodoCreate(BaseModel):
    title: str


class TodoUpdate(BaseModel):
    title: str
    completed: bool


class TodoPatch(BaseModel):
    title: Optional[str] = None
    completed: Optional[bool] = None


class TodoResponse(BaseModel):
    id: int
    title: str
    completed: bool

    model_config = ConfigDict(from_attributes=True)


# -- Dependencies --
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_todo_or_404(todo_id: int, db: Session = Depends(get_db)) -> Todo:
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found"
        )
    return todo


# -- Routes --
@app.get("/")
def home():
    return {"message": "DB connected successfully"}


@app.post("/todos", status_code=status.HTTP_201_CREATED)
def create_todo(data: TodoCreate, db: Session = Depends(get_db)):
    todo = Todo(title=data.title)
    db.add(todo)
    db.commit()
    db.refresh(todo)
    return {"message": "Todo Created", "data": TodoResponse.model_validate(todo)}


@app.get("/todos")
def get_todos(db: Session = Depends(get_db)):
    todos = db.query(Todo).all()
    result = [TodoResponse.model_validate(t) for t in todos]
    return {
        "message": "Todos fetched successfully",
        "data": result,
        "total": len(result),
    }


@app.get("/todos/{todo_id}")
def get_todo(todo: Todo = Depends(get_todo_or_404)):
    return {
        "message": "Todo fetched successfully",
        "data": TodoResponse.model_validate(todo),
    }


@app.put("/todos/{todo_id}")
def update_todo(
    data: TodoUpdate,
    todo: Todo = Depends(get_todo_or_404),
    db: Session = Depends(get_db),
):
    todo.title = data.title # type: ignore[assignment]
    todo.completed = data.completed # type: ignore[assignment]
    db.commit()
    db.refresh(todo)
    return {"message": "Todo Updated", "data": TodoResponse.model_validate(todo)}


@app.patch("/todos/{todo_id}")
def partial_update_todo(
    data: TodoPatch,
    todo: Todo = Depends(get_todo_or_404),
    db: Session = Depends(get_db),
):
    if data.title is not None:
        todo.title = data.title # type: ignore[assignment]
    if data.completed is not None:
        todo.completed = data.completed # type: ignore[assignment]

    db.commit()
    db.refresh(todo)
    return {"message": "Todo Updated", "data": TodoResponse.model_validate(todo)}


@app.delete("/todos/{todo_id}")
def delete_todo(todo: Todo = Depends(get_todo_or_404), db: Session = Depends(get_db)):
    db.delete(todo)
    db.commit()
    return {"message": "Todo deleted successfully"}
