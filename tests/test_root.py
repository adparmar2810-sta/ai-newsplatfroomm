from .conftest import client


def test_root():
    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "running"
    assert data["project"] == "AI News Platform"
    assert data["version"] == "0.2.0"