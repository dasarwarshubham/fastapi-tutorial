import requests
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import RedirectResponse

app = FastAPI()


@app.get("/")
def home():
    return RedirectResponse(url="/posts")


@app.get("/posts")
def posts():
    response = requests.get("https://jsonplaceholder.typicode.com/posts")
    data = response.json()
    return {"data": data}


@app.get("/posts/{post_id}")
def add(post_id: str):
    response = requests.get(f"https://jsonplaceholder.typicode.com/posts/{post_id}")
    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Page not found"
        )
    data = response.json()
    return {"data": data}
