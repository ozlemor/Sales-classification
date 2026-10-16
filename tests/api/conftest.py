"""Fixtures des tests de l'API : modèles factices et clients HTTP."""

from collections.abc import Iterator

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.main import app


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


@pytest.fixture
def valid_payload() -> dict[str, float]:
    """Retourne un corps de requête valide."""
    return {"quantity": 3, "unit_price": 50.0, "discount": 0.10}


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Client HTTP dont l'application utilise le modèle factice."""
    with TestClient(app) as test_client:
        app.state.model = FakeModel()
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
