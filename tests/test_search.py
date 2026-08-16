from .conftest import client


def test_search_valid():
    response = client.get("/search?q=India")

    assert response.status_code == 200

    data = response.json()

    assert "query" in data
    assert "count" in data
    assert "results" in data

    assert data["query"] == "India"


def test_search_empty():
    response = client.get("/search?q=")

    assert response.status_code == 200

    data = response.json()

    assert data["count"] == 0
    assert data["results"] == []


def test_search_unknown():
    response = client.get("/search?q=ThisKeywordDoesNotExist123456")

    assert response.status_code == 200

    data = response.json()

    assert data["count"] == 0


def test_search_sql_injection():
    response = client.get("/search?q=' OR 1=1 --")

    assert response.status_code == 200

    data = response.json()

    assert "results" in data


def test_search_long_query():
    query = "India " * 100

    response = client.get(f"/search?q={query}")

    assert response.status_code == 200