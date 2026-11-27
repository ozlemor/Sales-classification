"""Tests de la route POST /predict et du service de prédiction."""

from typing import Any, cast

import pytest
from fastapi.testclient import TestClient
from sklearn.linear_model import LogisticRegression

from app.schemas import PredictionRequest
from app.services import MODEL_VERSION, predict_sale
from scripts.train_model import build_pipeline, generate_orders, train_and_evaluate


def test_predict_returns_model_prediction(
    client: TestClient,
    valid_payload: dict[str, float],
    valid_headers: dict[str, str],
) -> None:
    """Elle retourne la classe et la probabilité calculées par le modèle."""
    response = client.post("/predict", json=valid_payload, headers=valid_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["label"] == 1
    assert body["probability"] == pytest.approx(0.8)
    assert body["model_version"] == MODEL_VERSION


def test_predict_response_has_expected_structure(
    client: TestClient,
    valid_payload: dict[str, float],
    valid_headers: dict[str, str],
) -> None:
    """Elle retourne exactement les champs label, probability et model_version."""
    response = client.post("/predict", json=valid_payload, headers=valid_headers)

    body = response.json()
    assert set(body) == {"label", "probability", "model_version"}
    assert body["label"] in (0, 1)
    assert 0.0 <= body["probability"] <= 1.0
    assert isinstance(body["model_version"], str)


def test_predict_returns_503_without_model(
    client_without_model: TestClient,
    valid_payload: dict[str, float],
    valid_headers: dict[str, str],
) -> None:
    """Elle retourne 503 lorsque le modèle est indisponible."""
    response = client_without_model.post(
        "/predict", json=valid_payload, headers=valid_headers
    )

    assert response.status_code == 503


def test_predict_hides_internal_error_details(
    client_with_broken_model: TestClient,
    valid_payload: dict[str, float],
    valid_headers: dict[str, str],
) -> None:
    """Elle retourne 500 sans exposer la trace technique de l'erreur."""
    response = client_with_broken_model.post(
        "/predict", json=valid_payload, headers=valid_headers
    )

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal prediction error"}


def test_predict_sale_with_real_trained_pipeline() -> None:
    """Le vrai pipeline classe correctement deux commandes évidentes."""
    pipeline, _ = train_and_evaluate(generate_orders())
    large_order = PredictionRequest(quantity=10, unit_price=80.0, discount=0.0)
    small_order = PredictionRequest(quantity=1, unit_price=5.0, discount=0.0)

    assert predict_sale(pipeline, large_order).label == 1
    assert predict_sale(cast(Any, pipeline), small_order).label == 0


def test_build_pipeline_ends_with_logistic_regression() -> None:
    """Le pipeline se termine par une régression logistique."""
    pipeline = build_pipeline()
    assert isinstance(pipeline[-1], LogisticRegression)
