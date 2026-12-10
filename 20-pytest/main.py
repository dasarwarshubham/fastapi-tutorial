from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def home():
    return {"message": "Home page"}


@app.get("/add")
def add(a: int, b: int):
    return {"result": a + b}
