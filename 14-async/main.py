import asyncio
import time

from fastapi import FastAPI

# def task():
#     time.sleep(3)
#     return "Done"

# async def task():
#     return "Done"
#     await asyncio.sleep(3)
# result = asyncio.run(task())
# print(result)


app = FastAPI()


@app.get("/")
async def home():
    await asyncio.sleep(3)
    return {"message": "Hello world from Fast API"}
