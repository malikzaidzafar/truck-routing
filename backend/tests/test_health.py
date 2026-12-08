from unittest.mock import patch

from django.test import Client


def test_health_reports_ok_with_working_cache(client: Client) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "cache": "ok"}


def test_health_stays_up_when_cache_fails(client: Client) -> None:
    with patch("services.infra.health.cache.set", side_effect=ConnectionError):
        response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "cache": "unavailable"}


def test_openapi_schema_is_served(client: Client) -> None:
    response = client.get("/api/schema", HTTP_ACCEPT="application/vnd.oai.openapi+json")
    assert response.status_code == 200
    assert "/api/health" in response.json()["paths"]
