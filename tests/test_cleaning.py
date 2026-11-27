"""Tests pour la fonction clean_sales_data."""

import pandas as pd

from src.sales_processing import clean_sales_data


def test_clean_sales_data_removes_duplicates(
    dirty_sales_data: pd.DataFrame,
) -> None:
    """Elle supprime les lignes strictement dupliquées."""
    result = clean_sales_data(dirty_sales_data)
    assert result["order_id"].tolist().count(1) == 1


def test_clean_sales_data_removes_invalid_quantity(
    dirty_sales_data: pd.DataFrame,
) -> None:
    """Elle supprime les lignes dont la quantité n'est pas positive."""
    result = clean_sales_data(dirty_sales_data)
    assert (result["quantity"] > 0).all()


def test_clean_sales_data_removes_invalid_price(
    dirty_sales_data: pd.DataFrame,
) -> None:
    """Elle supprime les lignes dont le prix unitaire est négatif."""
    result = clean_sales_data(dirty_sales_data)
    assert (result["unit_price"] >= 0).all()


def test_clean_sales_data_fills_missing_country(
    dirty_sales_data: pd.DataFrame,
) -> None:
    """Elle remplace un pays manquant par la valeur par défaut."""
    result = clean_sales_data(dirty_sales_data)
    assert "Unknown" in result["customer_country"].to_numpy()


def test_clean_sales_data_keeps_valid_rows_unchanged(
    sales_data: pd.DataFrame,
) -> None:
    """Elle conserve toutes les lignes d'un jeu de données déjà propre."""
    result = clean_sales_data(sales_data)
    assert len(result) == len(sales_data)
