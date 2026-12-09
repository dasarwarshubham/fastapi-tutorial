from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, Header, HTTPException, status
from jose import jwt

# jose = javascript object signature encryption

app = FastAPI()
SECRET_KEY = "ev^jqy(ve%61)wl6#cm3w-+v)7^w^c^7(@2f78)8hd%x=&8g5l"
ALGORITHM = "HS256"  # or HS512


def create_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=30)
    to_encode.update({"exp": expire})

    token = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

    return token


def verify_token(token: str = Header(None)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )


@app.post("/login")
def login(username: str, password: str):
    if username != "admin" or password != "12345":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username and password",
        )
    token = create_token({"sub": username})

    return {"access_token": token}


@app.get("/secure-route")
def secure_route(user=Depends(verify_token)):
    return {"message": "Secure data accessed", "user": user}
