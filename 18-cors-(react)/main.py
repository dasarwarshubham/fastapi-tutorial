from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# Allowed Origins for (front-end url)
origin = ["http://localhost:3000"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origin,  # allowed FE
    allow_credentials=True,
    allow_methods=["*"],  # allow GET, PUT, POST, DELETE, PATCH, etc
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Cors enabled api"}
