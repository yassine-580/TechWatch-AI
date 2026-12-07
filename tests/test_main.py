from fastapi.testclient import TestClient

from backend import main


def test_health_route_and_application_lifecycle(monkeypatch):
    calls = []
    monkeypatch.setattr(main, "start_scheduler", lambda: calls.append("start"))
    monkeypatch.setattr(main, "stop_scheduler", lambda: calls.append("stop"))

    with TestClient(main.app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    assert calls == ["start", "stop"]
