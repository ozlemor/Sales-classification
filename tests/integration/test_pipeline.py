"""Tests d'intégration du pipeline complet : CSV source -> résumé CSV."""

from pathlib import Path

import pandas as pd
import pytest

from src.sales_processing import run_pipeline

HEADER = (
    "order_id,order_date,product_category,quantity,unit_price,"
    "discount,customer_country,is_priority\n"
)


def _write_csv(path: Path, rows: str) -> None:
    """Écrit un petit CSV de ventes avec l'en-tête attendu."""
    path.write_text(HEADER + rows, encoding="utf-8")


def test_source_csv_can_be_created(tmp_path: Path) -> None:
    """Un vrai fichier CSV peut être créé dans le dossier temporaire."""
    source = tmp_path / "sales.csv"

    _write_csv(source, "1,2026-01-05,Books,2,10.0,0.0,France,False\n")

    assert source.exists()


def test_pipeline_exports_expected_summary(tmp_path: Path) -> None:
    """Le pipeline produit un résumé relisible avec les bonnes valeurs."""
    source = tmp_path / "sales.csv"
    target = tmp_path / "summary.csv"
    _write_csv(
        source,
        "1,2026-01-05,Books,2,10.0,0.0,France,False\n"
        "2,2026-01-06,Books,1,5.0,0.0,France,False\n",
    )

    run_pipeline(source, target)

    assert target.exists()
    result = pd.read_csv(target)
    assert list(result.columns) == [
        "product_category",
        "total_revenue",
        "order_count",
        "total_quantity",
    ]
    books = result[result["product_category"] == "Books"].iloc[0]
    assert books["total_revenue"] == pytest.approx(25.0)
    assert books["order_count"] == 2
    assert books["total_quantity"] == 3


def test_pipeline_respects_invariants_with_two_categories(tmp_path: Path) -> None:
    """Le résumé respecte les invariants métier avec deux catégories."""
    source = tmp_path / "sales.csv"
    target = tmp_path / "summary.csv"
    _write_csv(
        source,
        "1,2026-01-05,Books,2,10.0,0.0,France,False\n"
        "2,2026-01-06,Office,4,5.0,0.5,Spain,True\n",
    )

    run_pipeline(source, target)
    result = pd.read_csv(target)

    assert (result["total_revenue"] >= 0).all()
    assert result["product_category"].notna().all()
    assert result["product_category"].nunique() == 2
    # 2 * 10 * 1 + 4 * 5 * 0.5 = 20 + 10 = 30
    assert result["total_revenue"].sum() == pytest.approx(30.0)


def test_pipeline_rejects_missing_required_column(tmp_path: Path) -> None:
    """Le pipeline refuse un CSV sans la colonne obligatoire quantity."""
    source = tmp_path / "invalid.csv"
    target = tmp_path / "summary.csv"
    source.write_text(
        "order_id,order_date,product_category,unit_price,"
        "discount,customer_country,is_priority\n"
        "1,2026-01-05,Books,10.0,0.0,France,False\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="missing columns"):
        run_pipeline(source, target)

    assert not target.exists()


def test_pipeline_rejects_empty_csv(tmp_path: Path) -> None:
    """Le pipeline refuse un fichier vide sans produire de résumé."""
    source = tmp_path / "empty.csv"
    target = tmp_path / "summary.csv"
    source.write_text("", encoding="utf-8")

    with pytest.raises(pd.errors.EmptyDataError):
        run_pipeline(source, target)

    assert not target.exists()


def test_pipeline_can_be_run_twice(tmp_path: Path) -> None:
    """Deux exécutions successives produisent exactement le même résumé."""
    source = tmp_path / "sales.csv"
    target = tmp_path / "summary.csv"
    _write_csv(
        source,
        "1,2026-01-05,Books,2,10.0,0.0,France,False\n"
        "2,2026-01-06,Office,1,8.0,0.0,Spain,False\n",
    )

    run_pipeline(source, target)
    first_result = pd.read_csv(target)
    run_pipeline(source, target)
    second_result = pd.read_csv(target)

    pd.testing.assert_frame_equal(first_result, second_result)
    assert len(second_result) == 2
