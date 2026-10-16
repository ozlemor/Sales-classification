"""Tests de la route GET /health."""

from fastapi.testclient import TestClient

from app.services import MODEL_VERSION


def test_health_returns_ready(client: TestClient) -> None:
    """Elle retourne 200 et status=ready lorsque le modèle est chargé."""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "model_version": MODEL_VERSION}


def test_health_returns_503_without_model(client_without_model: TestClient) -> None:
    """Elle retourne 503 lorsque le modèle est indisponible."""
    response = client_without_model.get("/health")

    assert response.status_code == 503
    assert response.json() == {"detail": "Model unavailable"}
