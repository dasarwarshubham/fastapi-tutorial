# FastAPI Hello World Application

A simple, lightweight REST API built with FastAPI that returns a greeting message.

## Prerequisites

Before running this application, ensure you have the following installed on your system:

- **Python 3.8 or higher** (Make sure Python is added to your system PATH during installation).

## Getting Started (Windows CMD)

Follow these steps to set up and run the project using the Windows Command Prompt (`cmd`).

### 1. Save the Application Code

Ensure your Python code is saved in a file named `main.py` inside your project folder:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def home():
    return {"message": "Hello world from Fast API"}
```

### 2. Open Command Prompt and Navigate to Your Project

Press `Win + R`, type `cmd`, and press **Enter**. Navigate to the directory where you saved `main.py`:

```cmd
cd path\to\your\project\folder
```

### 3. Create a Virtual Environment (Recommended)

Creating a virtual environment keeps your project dependencies isolated. Run the following command:

```cmd
python -m venv venv
```

Activate the virtual environment:

```cmd
venv\Scripts\activate
```

_(You should now see `(venv)` at the beginning of your command prompt line)._

### 4. Install Dependencies

Install FastAPI along with the standard production/development server (`uvicorn`):

```cmd
pip install "fastapi uvicorn"
```

### 5. Run the Application

Start the FastAPI server using the FastAPI CLI (or Uvicorn):

```cmd
fastapi dev main.py
```

_(Alternatively, you can run)_

```cmd
uvicorn main:app --reload
```

### 6. Test the API

Once the server is running, you will see output indicating the server is live at `http://127.0.0.1:8000`.

- **View the endpoint:** Open your browser and go to `http://127.0.0.1:8000/` to see the JSON response:
  ```json
  {
    "message": "Hello world from Fast API"
  }
  ```
- **Interactive API Docs:** FastAPI automatically generates interactive documentation. Visit `http://127.0.0.1:8000/docs` to test your endpoint directly in the browser.

## Stopping the Server

To stop the server at any time, go back to your Command Prompt window and press `Ctrl + C`.
