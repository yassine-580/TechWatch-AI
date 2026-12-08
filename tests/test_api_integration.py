from backend.main import app


def test_all_application_routes():

    expected_routes = {
        "/health",
        "/api/ingest",
        "/api/articles",
        "/api/ai/status",
        "/api/ai/analyze",
        "/api/ai/search",
        "/api/ai/chat",
        "/api/ai/stats",
    }

    actual_routes = set(app.openapi()["paths"])

    assert expected_routes.issubset(actual_routes)
