"""Tests pour la fonction summarize_revenue_by_category."""

import pandas as pd
import pytest

from src.sales_processing import summarize_revenue_by_category


def test_summarize_revenue_by_category_has_expected_columns() -> None:
    """Elle retourne un DataFrame contenant les colonnes de synthèse attendues."""
    df = pd.DataFrame(
        {
            "product_category": ["A"],
            "order_id": [1],
            "quantity": [1],
            "revenue": [10.0],
        }
    )
    result = summarize_revenue_by_category(df)
    expected_columns = {
        "product_category",
        "total_revenue",
        "order_count",
        "total_quantity",
    }
    assert expected_columns.issubset(result.columns)


def test_summarize_revenue_by_category_computes_expected_values() -> None:
    """Elle agrège correctement le revenu, le nombre de commandes et la quantité."""
    df = pd.DataFrame(
        {
            "product_category": ["A", "A", "B"],
            "order_id": [1, 2, 3],
            "quantity": [2, 3, 5],
            "revenue": [20.0, 30.0, 100.0],
        }
    )
    result = summarize_revenue_by_category(df)

    category_a = result[result["product_category"] == "A"].iloc[0]
    assert category_a["total_revenue"] == pytest.approx(50.0)
    assert category_a["order_count"] == 2
    assert category_a["total_quantity"] == 5

    # Trié par ordre décroissant de total_revenue : B doit être en tête
    assert result.iloc[0]["product_category"] == "B"
