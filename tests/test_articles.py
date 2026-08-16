from .conftest import client


def test_get_articles():
    response = client.get("/articles")

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data, list)


def test_articles_max_limit():
    response = client.get("/articles")

    assert response.status_code == 200

    data = response.json()

    assert len(data) <= 20


def test_article_fields():
    response = client.get("/articles")

    assert response.status_code == 200

    data = response.json()

    if len(data) > 0:
        article = data[0]

        assert "id" in article
        assert "title" in article
        assert "summary" in article
        assert "link" in article
        assert "source" in article