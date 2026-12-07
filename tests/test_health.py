from flask.testing import FlaskClient


def test_health_returns_ok(client: FlaskClient):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
