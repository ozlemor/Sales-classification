"""Tests pour la fonction validate_required_columns."""

import pandas as pd
import pytest

from src.sales_processing import validate_required_columns


def test_validate_required_columns_accepts_valid_dataframe(
    sales_data: pd.DataFrame,
) -> None:
    """Elle retourne True lorsque toutes les colonnes requises sont présentes."""
    assert validate_required_columns(sales_data) is True


def test_validate_required_columns_raises_when_quantity_missing() -> None:
    """Elle lève une ValueError lorsque la colonne quantity est absente."""
    df = pd.DataFrame(
        {
            "order_id": [1],
            "order_date": ["2024-01-01"],
            "product_category": ["Electronics"],
            "unit_price": [10.0],
            "discount": [0.0],
            "customer_country": ["FR"],
            "is_priority": ["True"],
        }
    )
    with pytest.raises(ValueError, match="missing columns"):
        validate_required_columns(df)


def test_validate_required_columns_raises_on_empty_dataframe() -> None:
    """Elle lève une ValueError lorsque le DataFrame est vide (sans colonnes)."""
    df = pd.DataFrame()
    with pytest.raises(ValueError):
        validate_required_columns(df)
