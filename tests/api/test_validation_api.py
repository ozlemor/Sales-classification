"""Tests de la validation Pydantic des requêtes POST /predict."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.parametrize(
    "payload",
    [
        {"quantity": 0, "unit_price": 50.0, "discount": 0.1},  # quantité nulle
        {"quantity": -2, "unit_price": 50.0, "discount": 0.1},  # quantité négative
        {"quantity": 2.5, "unit_price": 50.0, "discount": 0.1},  # quantité décimale
        {"quantity": 3, "unit_price": -10.0, "discount": 0.1},  # prix négatif
        {"quantity": 3, "unit_price": 0.0, "discount": 0.1},  # prix nul
        {"quantity": 3, "unit_price": 50.0, "discount": 1.0},  # remise égale à 1
        {"quantity": 3, "unit_price": 50.0, "discount": -0.1},  # remise négative
    ],
)
def test_predict_rejects_invalid_values(
    client: TestClient, payload: dict[str, float], valid_headers: dict[str, str]
) -> None:
    """Elle retourne 422 pour une valeur hors des contraintes."""
    response = client.post("/predict", json=payload, headers=valid_headers)

    assert response.status_code == 422


def test_predict_rejects_missing_field(
    client: TestClient, valid_headers: dict[str, str]
) -> None:
    """Elle retourne 422 et désigne le champ manquant."""
    response = client.post(
        "/predict",
        json={"quantity": 3, "unit_price": 50.0},
        headers=valid_headers,
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "discount"]


def test_predict_rejects_unknown_field(
    client: TestClient,
    valid_payload: dict[str, float],
    valid_headers: dict[str, str],
) -> None:
    """Elle retourne 422 lorsqu'un champ inconnu est envoyé."""
    response = client.post(
        "/predict",
        json={**valid_payload, "country": "France"},
        headers=valid_headers,
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["type"] == "extra_forbidden"
