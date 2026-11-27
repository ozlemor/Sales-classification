"""Tests pour SalesReport, load_sales_data, export_summary et has_priority."""

from pathlib import Path

import pandas as pd

from src.sales_processing import (
    SalesReport,
    export_summary,
    has_priority,
    load_sales_data,
)


def test_sales_report_get_total_returns_sum_of_revenue() -> None:
    """Elle retourne la somme de la colonne revenue."""
    df = pd.DataFrame({"revenue": [10.0, 20.0, 30.0]})
    report = SalesReport(df)
    assert report.get_total() == 60.0


def test_sales_report_has_data_returns_true_when_not_empty() -> None:
    """Elle retourne True lorsque le DataFrame contient des lignes."""
    df = pd.DataFrame({"revenue": [10.0]})
    report = SalesReport(df)
    assert report.has_data() is True


def test_sales_report_has_data_returns_false_when_empty() -> None:
    """Elle retourne False lorsque le DataFrame est vide."""
    df = pd.DataFrame({"revenue": []})
    report = SalesReport(df)
    assert report.has_data() is False


def test_load_sales_data_reads_csv(tmp_path: Path) -> None:
    """Elle charge correctement un fichier CSV en DataFrame."""
    csv_path = tmp_path / "sample.csv"
    csv_path.write_text("order_id,quantity\n1,2\n2,3\n")

    result = load_sales_data(csv_path)

    assert len(result) == 2
    assert list(result.columns) == ["order_id", "quantity"]


def test_export_summary_writes_csv_file(tmp_path: Path) -> None:
    """Elle écrit le DataFrame dans le fichier CSV indiqué."""
    df = pd.DataFrame({"product_category": ["A"], "total_revenue": [100.0]})
    output_path = tmp_path / "output" / "summary.csv"

    export_summary(df, output_path)

    assert output_path.exists()


def test_export_summary_does_nothing_when_path_is_none() -> None:
    """Elle ne fait rien lorsque le chemin est None."""
    df = pd.DataFrame({"product_category": ["A"]})
    # Ne doit lever aucune exception
    export_summary(df, None)


def test_has_priority_returns_true_when_priority_order_exists() -> None:
    """Elle retourne True lorsqu'au moins une commande est prioritaire."""
    df = pd.DataFrame({"is_priority": ["True", "False"]})
    assert has_priority(df) is True


def test_has_priority_returns_false_when_no_priority_order() -> None:
    """Elle retourne False lorsqu'aucune commande n'est prioritaire."""
    df = pd.DataFrame({"is_priority": ["False", "False"]})
    assert has_priority(df) is False
