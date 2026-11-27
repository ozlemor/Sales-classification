"""Tests pour load_exchange_rate, en isolant la dépendance réseau."""

from unittest.mock import MagicMock, patch

import pytest
import requests

from src.sales_processing import load_exchange_rate


@patch("src.sales_processing.requests.get")
def test_load_exchange_rate_returns_rate_on_success(mock_get: MagicMock) -> None:
    """Elle retourne le taux fourni par l'API externe (simulée)."""
    # Arrange : préparer la réponse simulée de l'API
    mock_get.return_value.json.return_value = {"rate": 1.08}
    mock_get.return_value.raise_for_status.return_value = None

    # Act : exécuter la vraie fonction à tester
    rate = load_exchange_rate("EUR", "USD")

    # Assert : vérifier le résultat et l'appel
    assert rate == 1.08
    mock_get.assert_called_once()


@patch("src.sales_processing.requests.get")
def test_load_exchange_rate_raises_on_http_error(mock_get: MagicMock) -> None:
    """Elle propage une erreur lorsque l'appel à l'API externe échoue."""
    mock_get.return_value.raise_for_status.side_effect = requests.HTTPError(
        "service unavailable"
    )

    with pytest.raises(requests.HTTPError):
        load_exchange_rate("EUR", "USD")
