from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "HEALTHY"
    assert "model" in data
    assert "rpm_limit" in data


def test_dashboard_served():
    response = client.get("/")
    assert response.status_code == 200


def test_report_served():
    response = client.get("/report")
    assert response.status_code == 200
