"""Fixtures partagées pour la suite de tests de sales_processing."""

import pandas as pd
import pytest


@pytest.fixture
def sales_data() -> pd.DataFrame:
    """Retourne un petit DataFrame de ventes valide."""
    return pd.DataFrame(
        {
            "order_id": [1, 2, 3],
            "order_date": ["2024-01-01", "2024-01-02", "2024-01-03"],
            "product_category": ["Electronics", "Books", "Electronics"],
            "quantity": [2, 1, 3],
            "unit_price": [50.0, 20.0, 10.0],
            "discount": [0.10, 0.00, 0.20],
            "customer_country": ["FR", "US", "FR"],
            "is_priority": ["True", "False", "False"],
        }
    )


@pytest.fixture
def dirty_sales_data() -> pd.DataFrame:
    """Retourne un DataFrame de ventes contenant plusieurs anomalies."""
    return pd.DataFrame(
        {
            "order_id": [1, 1, 2, 3, 4],
            "order_date": [
                "2024-01-01",
                "2024-01-01",
                "2024-01-02",
                "2024-01-03",
                "2024-01-04",
            ],
            "product_category": [
                "Electronics",
                "Electronics",
                "Books",
                "Books",
                "Electronics",
            ],
            "quantity": [2, 2, -1, 3, 1],
            "unit_price": [50.0, 50.0, 20.0, -5.0, 15.0],
            "discount": [0.10, 0.10, 0.00, 0.20, 0.15],
            "customer_country": ["FR", "FR", None, "US", None],
            "is_priority": ["True", "True", "False", "False", "False"],
        }
    )
