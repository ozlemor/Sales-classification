"""Tests du contrôle de clé API sur POST /predict (vrai modèle)."""

from fastapi.testclient import TestClient

from app.main import app


def test_missing_key(valid_payload: dict[str, float]) -> None:
    """Une commande correcte sans clé est refusée par la sécurité (401)."""
    with TestClient(app) as client:
        response = client.post("/predict", json=valid_payload)

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid API key"
    assert response.headers["X-Request-ID"]


def test_wrong_key(valid_payload: dict[str, float]) -> None:
    """Une clé incorrecte est refusée avec le même message générique (401)."""
    with TestClient(app) as client:
        response = client.post(
            "/predict", json=valid_payload, headers={"X-API-Key": "wrong-key"}
        )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid API key"
    assert response.headers["X-Request-ID"]


def test_valid_key_returns_prediction(
    real_client: TestClient,
    valid_payload: dict[str, float],
    valid_headers: dict[str, str],
) -> None:
    """Avec une clé valide, le vrai modèle répond avec les trois champs (200)."""
    response = real_client.post("/predict", json=valid_payload, headers=valid_headers)

    assert response.status_code == 200
    data = response.json()
    assert set(data) == {"label", "probability", "model_version"}
    assert data["label"] in (0, 1)
    assert 0.0 <= data["probability"] <= 1.0
    assert response.headers["X-Request-ID"]


def test_invalid_payload_without_key_is_401_not_422() -> None:
    """La sécurité passe avant la validation : sans clé, pas de 422."""
    with TestClient(app) as client:
        response = client.post("/predict", json={"quantity": 0})

    assert response.status_code == 401


def test_health_stays_public(real_client: TestClient) -> None:
    """La route de santé ne demande pas de clé."""
    response = real_client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_openapi_declares_api_key_header(real_client: TestClient) -> None:
    """Swagger affiche le bouton Authorize grâce au schéma de sécurité déclaré."""
    schema = real_client.get("/openapi.json").json()

    schemes = schema["components"]["securitySchemes"]
    assert schemes["APIKeyHeader"] == {
        "type": "apiKey",
        "in": "header",
        "name": "X-API-Key",
    }
    assert schema["paths"]["/predict"]["post"]["security"] == [{"APIKeyHeader": []}]
