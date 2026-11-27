"""Tests de la traçabilité : identifiants de requête et journaux JSON."""

import json

import pytest
from fastapi.testclient import TestClient

from app.main import app

TRACE_FIELDS = {"event", "request_id", "method", "path", "status", "duration_ms"}


def _request_logs(output: str) -> list[dict[str, object]]:
    """Extrait les journaux JSON ``request_completed`` d'une sortie console."""
    logs = []
    for line in output.splitlines():
        if line.startswith("{"):
            entry = json.loads(line)
            if entry.get("event") == "request_completed":
                logs.append(entry)
    return logs


def test_request_ids_are_unique(
    valid_headers: dict[str, str], valid_payload: dict[str, float]
) -> None:
    """Deux réponses, dont un refus 401, portent des identifiants différents."""
    with TestClient(app) as client:
        refused = client.post("/predict", json=valid_payload)
        accepted = client.post("/predict", json=valid_payload, headers=valid_headers)

    assert refused.status_code == 401
    assert accepted.status_code == 200
    assert refused.headers["X-Request-ID"] != accepted.headers["X-Request-ID"]


def test_logs_are_json_with_status_duration_and_id(
    capsys: pytest.CaptureFixture[str],
    valid_headers: dict[str, str],
    valid_payload: dict[str, float],
) -> None:
    """Chaque réponse produit une ligne JSON avec statut, durée et identifiant."""
    with TestClient(app) as client:
        response = client.post("/predict", json=valid_payload, headers=valid_headers)

    logs = _request_logs(capsys.readouterr().out)
    assert len(logs) == 1
    entry = logs[0]
    assert set(entry) >= TRACE_FIELDS
    assert entry["request_id"] == response.headers["X-Request-ID"]
    assert entry["status"] == 200
    assert entry["method"] == "POST"
    assert isinstance(entry["duration_ms"], float)


def test_logs_contain_no_secret_nor_body(
    capsys: pytest.CaptureFixture[str],
    valid_headers: dict[str, str],
) -> None:
    """Ni la clé (valide ou non) ni le corps de la requête ne sont journalisés."""
    body = {"quantity": 7, "unit_price": 12.34, "discount": 0.25}
    with TestClient(app) as client:
        client.post("/predict", json=body, headers=valid_headers)
        client.post("/predict", json=body, headers={"X-API-Key": "leaked-guess"})

    output = capsys.readouterr().out
    statuses = [entry["status"] for entry in _request_logs(output)]
    assert statuses == [200, 401]
    for forbidden in (valid_headers["X-API-Key"], "leaked-guess"):
        assert forbidden not in output
    for field in body:
        assert f'"{field}"' not in output


def test_internal_error_is_generic_and_traced(
    client_with_broken_model: TestClient,
    valid_payload: dict[str, float],
    valid_headers: dict[str, str],
) -> None:
    """Une panne interne reste générique pour le client mais garde un identifiant."""
    response = client_with_broken_model.post(
        "/predict", json=valid_payload, headers=valid_headers
    )

    assert response.status_code == 500
    assert "technical details" not in response.text
    assert response.headers["X-Request-ID"]


def test_middleware_failure_returns_generic_500(
    monkeypatch: pytest.MonkeyPatch,
    valid_headers: dict[str, str],
    valid_payload: dict[str, float],
) -> None:
    """Une erreur inattendue dans le middleware donne un 500 générique tracé."""

    def explode(request: object) -> None:
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr("app.main._check_access", explode)
    with TestClient(app) as client:
        response = client.post("/predict", json=valid_payload, headers=valid_headers)

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
    assert response.headers["X-Request-ID"]
