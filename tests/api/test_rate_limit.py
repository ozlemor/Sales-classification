"""Tests du quota d'appels sur POST /predict."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.security import RateLimiter


def test_quota(valid_headers: dict[str, str], valid_payload: dict[str, float]) -> None:
    """Cinq appels valides sont acceptés, le sixième est refusé (429)."""
    with TestClient(app) as client:
        for _ in range(5):
            response = client.post(
                "/predict", json=valid_payload, headers=valid_headers
            )
            assert response.status_code == 200
        response = client.post("/predict", json=valid_payload, headers=valid_headers)

    assert response.status_code == 429
    assert response.json()["detail"] == "Too many requests"


def test_quota_expires(
    monkeypatch: pytest.MonkeyPatch,
    valid_headers: dict[str, str],
    valid_payload: dict[str, float],
) -> None:
    """Après 61 secondes simulées, la fenêtre est libérée (200)."""
    clock = [100.0]
    monkeypatch.setattr("app.security.monotonic", lambda: clock[0])
    with TestClient(app) as client:
        for _ in range(5):
            r = client.post("/predict", json=valid_payload, headers=valid_headers)
            assert r.status_code == 200
        r = client.post("/predict", json=valid_payload, headers=valid_headers)
        assert r.status_code == 429
        clock[0] += 61
        r = client.post("/predict", json=valid_payload, headers=valid_headers)
        assert r.status_code == 200


def test_invalid_authenticated_calls_consume_quota(
    valid_headers: dict[str, str], valid_payload: dict[str, float]
) -> None:
    """Un appel authentifié mais invalide (422) consomme une place du quota."""
    invalid = {**valid_payload, "quantity": 0}
    with TestClient(app) as client:
        for _ in range(5):
            r = client.post("/predict", json=invalid, headers=valid_headers)
            assert r.status_code == 422
        r = client.post("/predict", json=valid_payload, headers=valid_headers)

    assert r.status_code == 429


def test_rejected_key_does_not_consume_quota(
    valid_headers: dict[str, str], valid_payload: dict[str, float]
) -> None:
    """Les refus 401 n'entament pas le quota du client légitime."""
    with TestClient(app) as client:
        for _ in range(10):
            r = client.post(
                "/predict", json=valid_payload, headers={"X-API-Key": "bad"}
            )
            assert r.status_code == 401
        r = client.post("/predict", json=valid_payload, headers=valid_headers)

    assert r.status_code == 200


def test_health_is_not_rate_limited() -> None:
    """La route publique /health n'est pas soumise au quota."""
    with TestClient(app) as client:
        statuses = {client.get("/health").status_code for _ in range(10)}

    assert statuses == {200}


def test_rate_limiter_sliding_window(monkeypatch: pytest.MonkeyPatch) -> None:
    """Unité : seuls les appels sortis de la fenêtre libèrent une place."""
    clock = [0.0]
    monkeypatch.setattr("app.security.monotonic", lambda: clock[0])
    limiter = RateLimiter()

    assert limiter.allow(limit=2, window=10)
    clock[0] = 5.0
    assert limiter.allow(limit=2, window=10)
    assert not limiter.allow(limit=2, window=10)
    clock[0] = 10.0  # le premier appel (t=0) sort de la fenêtre
    assert limiter.allow(limit=2, window=10)
    assert not limiter.allow(limit=2, window=10)
