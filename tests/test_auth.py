from .conftest import client


def test_register():
    response = client.post(
        "/register",
        json={
            "username": "pytest_user",
            "email": "pytest@example.com",
            "password": "Password123",
        },
    )

    # User may already exist from previous tests
    assert response.status_code in [200, 400]


def test_duplicate_register():
    response = client.post(
        "/register",
        json={
            "username": "pytest_user",
            "email": "pytest@example.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 400


def test_login():
    response = client.post(
        "/login",
        json={
            "username": "pytest_user",
            "password": "Password123",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data


def test_invalid_login():
    response = client.post(
        "/login",
        json={
            "username": "pytest_user",
            "password": "WrongPassword",
        },
    )

    assert response.status_code == 401


def test_me():
    # Login first to get JWT token
    login = client.post(
        "/login",
        json={
            "username": "pytest_user",
            "password": "Password123",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    response = client.get(
        "/me",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["username"] == "pytest_user"
    assert data["email"] == "pytest@example.com"


def test_invalid_token():
    response = client.get(
        "/me",
        headers={
            "Authorization": "Bearer InvalidToken123"
        },
    )

    assert response.status_code == 401


def test_missing_token():
    response = client.get("/me")

    # FastAPI may return 401 or 403 depending on the auth flow
    assert response.status_code in [401, 403]