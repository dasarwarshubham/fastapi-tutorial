from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

users = []

class User(BaseModel):
    name:str
    age:int
    password: str

class UserResponse(BaseModel):
    name: str
    age: int


@app.post("/user", response_model=UserResponse)
def get_user():
    return {
        "name": "Shubham",
        "age": 29,
        "password": "qwerty"
    }
