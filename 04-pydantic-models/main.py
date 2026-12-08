from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class Address(BaseModel):
    city: str
    country: str
    pincode: str

class User(BaseModel):
    name : str
    age : int
    email : str
    address: Address


@app.post("/create-user")
def create_user(data:User):
    return {
        "message": "User created successfully",
        "user": data
    }