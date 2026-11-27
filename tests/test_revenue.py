"""Tests pour la fonction calculate_order_revenue."""

import pandas as pd
import pytest

from src.sales_processing import calculate_order_revenue


@pytest.mark.parametrize(
    "quantity, unit_price, discount, expected",
    [
        (2, 50.0, 0.10, 90.0),  # cas nominal
        (1, 20.0, 0.00, 20.0),  # aucune remise
        (3, 10.0, 0.20, 24.0),  # remise partielle
        (0, 20.0, 0.20, 0.0),  # quantité nulle
    ],
)
def test_calculate_order_revenue(
    quantity: int, unit_price: float, discount: float, expected: float
) -> None:
    """Elle calcule le revenu comme quantity * unit_price * (1 - discount)."""
    # Arrange : préparer les données d'entrée
    df = pd.DataFrame(
        {"quantity": [quantity], "unit_price": [unit_price], "discount": [discount]}
    )

    # Act : exécuter la fonction testée
    result = calculate_order_revenue(df)

    # Assert : vérifier le résultat attendu
    assert result["revenue"].iloc[0] == pytest.approx(expected)


def test_calculate_order_revenue_adds_revenue_column(sales_data: pd.DataFrame) -> None:
    """Elle ajoute une colonne revenue sans valeur manquante."""
    result = calculate_order_revenue(sales_data)
    assert "revenue" in result.columns
    assert result["revenue"].notna().all()
