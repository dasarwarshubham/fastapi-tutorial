from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse

app = FastAPI()


class UserNotFoundException(Exception):
    def __init__(self, name: str):
        self.name = name


@app.exception_handler(UserNotFoundException)
def user_not_found_handler(request: Request, exc: UserNotFoundException):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "status": "error",
            "message": f"User {exc.name} not found"
        }
    )

@app.get("/user/{name}")
def get_user(name: str):
    if name != "Shubham":
        raise UserNotFoundException(name)
    return {"name": name}


@app.get("/user/{user_id}")
def get_user_id(user_id: int):
    if user_id != 1:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    return {
        "status": "Success",
        "message": "user Fetched",
        "data": {"name": "Shubham", "age": 29},
    }
