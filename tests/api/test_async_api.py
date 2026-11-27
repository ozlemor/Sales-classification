"""Tests asynchrones de l'API avec httpx.AsyncClient."""

import pytest
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient

from app.dependencies import get_model
from app.main import app


class FakeModel:
    """Modèle factice exposant la même interface que le pipeline réel."""

    classes_ = [0, 1]

    def predict(self, features: object) -> list[int]:
        """Retourne toujours la classe 1."""
        return [1]

    def predict_proba(self, features: object) -> list[list[float]]:
        """Retourne 9 % pour la classe 0 et 91 % pour la classe 1."""
        return [[0.09, 0.91]]


@pytest.mark.anyio
async def test_predict_async(
    valid_headers: dict[str, str], valid_payload: dict[str, float]
) -> None:
    """Le vrai modèle, chargé par le lifespan, répond à un client asynchrone."""
    async with LifespanManager(app) as manager:
        transport = ASGITransport(app=manager.app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/predict", json=valid_payload, headers=valid_headers
            )

    assert response.status_code == 200
    data = response.json()
    assert data["label"] in (0, 1)
    assert 0 <= data["probability"] <= 1
    assert "model_version" in data
    assert response.headers["X-Request-ID"]


@pytest.mark.anyio
async def test_fake_model(
    valid_headers: dict[str, str], valid_payload: dict[str, float]
) -> None:
    """Le modèle remplacé est utilisé sans charger le fichier joblib."""
    app.dependency_overrides[get_model] = lambda: FakeModel()
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/predict", json=valid_payload, headers=valid_headers
            )
        assert response.status_code == 200
        assert response.json()["label"] == 1
        assert response.json()["probability"] == pytest.approx(0.91)
    finally:
        app.dependency_overrides.pop(get_model, None)
