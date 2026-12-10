from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_home():
    response = client.get("/")

    # status code check
    assert response.status_code == 200

    # response data check
    assert response.json() == {"message": "Home page"}


def test_add():
    response = client.get("/add?a=5&b=4")

    # status code check
    assert response.status_code == 200

    # response data check
    assert response.json() == {"result": 9}
