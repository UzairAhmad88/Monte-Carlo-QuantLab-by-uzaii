from fastapi.testclient import TestClient
from quantlab.api.main import app
client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_instruments():
    response = client.get("/api/v1/instruments")
    assert response.status_code == 200
    assert any(x["symbol"] == "PSO" for x in response.json())
