"""Fixtures des tests de l'API : configuration isolée, modèles factices et clients."""

from collections.abc import Iterator

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app, limiter

TEST_API_KEY = "test-key"


class FakeModel:
    """Modèle factice qui prédit toujours la classe 1 avec 80 %."""

    classes_ = np.array([0, 1])

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        """Retourne la classe 1 pour chaque ligne."""
        return np.ones(len(features), dtype=int)

    def predict_proba(self, features: pd.DataFrame) -> np.ndarray:
        """Retourne 20 % pour la classe 0 et 80 % pour la classe 1."""
        return np.tile([0.2, 0.8], (len(features), 1))


class BrokenModel(FakeModel):
    """Modèle factice qui échoue pendant la prédiction."""

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        """Simule une panne interne du modèle."""
        raise RuntimeError("internal failure with technical details")


@pytest.fixture(autouse=True)
def isolated_api(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Fixe une clé fictive et un quota connus, puis remet le compteur à zéro.

    Les variables d'environnement sont prioritaires sur le fichier ``.env``
    local : les tests ne dépendent donc pas de la clé du développeur.
    """
    monkeypatch.setenv("SOENFO_API_KEY", TEST_API_KEY)
    monkeypatch.setenv("SOENFO_MODEL_PATH", "models/classifier.joblib")
    monkeypatch.setenv("SOENFO_RATE_LIMIT", "5")
    monkeypatch.setenv("SOENFO_WINDOW_SECONDS", "60")
    get_settings.cache_clear()
    limiter.calls.clear()
    yield
    limiter.calls.clear()
    get_settings.cache_clear()


@pytest.fixture
def valid_headers() -> dict[str, str]:
    """Retourne l'en-tête contenant la clé API valide des tests."""
    return {"X-API-Key": TEST_API_KEY}


@pytest.fixture
def valid_payload() -> dict[str, float]:
    """Retourne un corps de requête valide."""
    return {"quantity": 3, "unit_price": 50.0, "discount": 0.10}


@pytest.fixture
def anyio_backend() -> str:
    """Limite les tests asynchrones au backend asyncio (Trio non installé)."""
    return "asyncio"


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Client HTTP dont l'application utilise le modèle factice."""
    with TestClient(app) as test_client:
        app.state.model = FakeModel()
        yield test_client


@pytest.fixture
def real_client() -> Iterator[TestClient]:
    """Client HTTP dont l'application utilise le vrai modèle joblib."""
    with TestClient(app) as test_client:
        if app.state.model is None:
            pytest.fail("Run `python -m scripts.train_model` before the tests.")
        yield test_client


@pytest.fixture
def client_without_model() -> Iterator[TestClient]:
    """Client HTTP dont l'application n'a aucun modèle chargé."""
    with TestClient(app) as test_client:
        app.state.model = None
        yield test_client


@pytest.fixture
def client_with_broken_model() -> Iterator[TestClient]:
    """Client HTTP dont le modèle lève une erreur interne."""
    with TestClient(app, raise_server_exceptions=False) as test_client:
        app.state.model = BrokenModel()
        yield test_client
