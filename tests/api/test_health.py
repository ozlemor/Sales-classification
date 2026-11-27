"""Tests de la route GET /health."""

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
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


def test_health_ready_with_real_model(real_client: TestClient) -> None:
    """Le vrai modèle chargé par le lifespan rend le service prêt (200)."""
    response = real_client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.headers["X-Request-ID"]


def test_health_503_when_model_removed(
    real_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sans modèle en mémoire (fichier intact sur disque), /health répond 503."""
    monkeypatch.setattr(app.state, "model", None)

    response = real_client.get("/health")

    assert response.status_code == 503


def test_lifespan_without_model_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un chemin de modèle absent laisse le serveur accessible mais non prêt."""
    monkeypatch.setenv("SOENFO_MODEL_PATH", "models/does-not-exist.joblib")
    get_settings.cache_clear()

    with TestClient(app) as client:
        assert app.state.model is None
        response = client.get("/health")

    assert response.status_code == 503
