"""Tests d'intégration de la persistance du résumé dans SQLite."""

import sqlite3
from collections.abc import Iterator

import pandas as pd
import pytest


@pytest.fixture
def database() -> Iterator[sqlite3.Connection]:
    """Fournit une base SQLite en mémoire, fermée après chaque test."""
    connection = sqlite3.connect(":memory:")
    yield connection
    connection.close()


def test_summary_can_be_written_and_read_from_sqlite(
    database: sqlite3.Connection,
) -> None:
    """Un résumé écrit dans SQLite peut être relu à l'identique."""
    summary = pd.DataFrame(
        {
            "product_category": ["Books"],
            "total_revenue": [25.0],
            "order_count": [2],
            "total_quantity": [3],
        }
    )

    summary.to_sql("summary", database, if_exists="replace", index=False)

    rows = database.execute(
        "SELECT product_category, total_revenue FROM summary"
    ).fetchall()
    assert rows == [("Books", 25.0)]


def test_sqlite_stores_all_categories_and_columns(
    database: sqlite3.Connection,
) -> None:
    """Toutes les catégories et toutes les colonnes sont bien enregistrées."""
    summary = pd.DataFrame(
        {
            "product_category": ["Books", "Office"],
            "total_revenue": [25.0, 30.0],
            "order_count": [2, 1],
            "total_quantity": [3, 4],
        }
    )

    summary.to_sql("summary", database, if_exists="replace", index=False)

    row_count = database.execute("SELECT COUNT(*) FROM summary").fetchone()[0]
    columns = [row[1] for row in database.execute("PRAGMA table_info(summary)")]
    assert row_count == 2
    assert columns == list(summary.columns)
