"""Tests for the health check endpoint (GET /health).

These tests verify that the health endpoint returns the expected status code
and response body. The ``client`` fixture is injected automatically from
``conftest.py`` — it provides a ``TestClient`` wrapping a fresh app instance.
"""


def test_health_returns_ok(client):
    """GET /health should return 200 with {"status": "ok"}.

    This is the baseline availability check. If this test fails, the server
    cannot start or route requests correctly.
    """
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
