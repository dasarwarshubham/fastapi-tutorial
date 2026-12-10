import os
import shutil

from fastapi import FastAPI, File, HTTPException, UploadFile, status
from fastapi.staticfiles import StaticFiles

app = FastAPI()


# step 1: check if upload folder exists
UPLOAD_DIR = "uploads"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)


# step 2: static file setup
# url: http://127.0.0.1:8000/files/<filename>
app.mount("/files", StaticFiles(directory=UPLOAD_DIR), name="files")


# step 3: upload file api
@app.post("/upload")
def upload_file(file: UploadFile = File(...)):
    filename = file.filename or ""
    file_path = os.path.join(UPLOAD_DIR, filename)

    if not filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="File not selected"
        )

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

        return {
            "message": "File uploaded successfully",
            "fileName": filename,
            "file_url": f"http://127.0.0.1:8000/files/{filename}",
        }


# step 4: get file uri api
@app.get("/files/{filename}")
def get_file(filename: str):
    file_path = os.path.join(UPLOAD_DIR, filename)

    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="File not found"
        )

    return {
        "file_url": f"http://127.0.0.1:8000/files/{filename}",
    }


@app.get("/")
def home():
    return {"message": "File upload api running"}
