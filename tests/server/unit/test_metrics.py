from fastapi.testclient import TestClient

from src.backend.main import app


client = TestClient(app)


def test_metrics_endpoint_exposes_request_and_websocket_metrics() -> None:
    client.get("/api/cv")  # any instrumented request
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert 'http_requests_total{handler="/api/cv"' in resp.text
    assert "site_websocket_connections" in resp.text


def test_health_and_metrics_are_not_instrumented() -> None:
    client.get("/health")
    resp = client.get("/metrics")
    assert 'handler="/health"' not in resp.text
    assert 'handler="/metrics"' not in resp.text
