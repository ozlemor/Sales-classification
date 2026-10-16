from pathlib import Path

import pandas as pd
import requests

BASE_DIR = Path.cwd()
MAX_DISCOUNT = 1.0
DEFAULT_COUNTRY = "Unknown"
PRIORITY_FLAG = "True"
REQUIRED_COLUMNS = [
    "order_id",
    "order_date",
    "product_category",
    "quantity",
    "unit_price",
    "discount",
    "customer_country",
    "is_priority",
]  # noqa: E501


class SalesReport:
    """Provide aggregate information for processed sales data.

    Attributes:
        data: Processed sales data containing a ``revenue`` column.
    """

    def __init__(self, data: pd.DataFrame) -> None:
        self.data = data

    def get_total(self) -> float:
        """Return the total revenue in the processed sales data."""
        return self.data["revenue"].sum()

    def has_data(self) -> bool:
        """Return whether the processed sales data contains any rows."""
        return len(self.data) > 0


def load_sales_data(p: str | Path) -> pd.DataFrame:
    """Load sales data from a CSV file.

    Args:
        p: Path to the CSV file.

    Returns:
        The data loaded from the CSV file.
    """
    df = pd.read_csv(p)
    return df


def validate_required_columns(df: pd.DataFrame) -> bool:
    """Validate that the data frame contains all required columns."""
    if not set(REQUIRED_COLUMNS).issubset(df.columns):
        raise ValueError("missing columns")
    return True


def clean_sales_data(df: pd.DataFrame) -> pd.DataFrame:
    """Clean raw sales data by removing duplicates and invalid rows.

    Args:
        df: Raw sales data.

    Returns:
        The cleaned sales data, without a revenue column yet.
    """
    cleaned_data = df.copy()
    cleaned_data = cleaned_data.drop_duplicates()
    cleaned_data["order_date"] = pd.to_datetime(
        cleaned_data["order_date"], errors="coerce"
    )
    cleaned_data["quantity"] = pd.to_numeric(cleaned_data["quantity"], errors="coerce")
    cleaned_data["unit_price"] = pd.to_numeric(
        cleaned_data["unit_price"], errors="coerce"
    )
    cleaned_data["discount"] = pd.to_numeric(
        cleaned_data["discount"], errors="coerce"
    ).fillna(0)
    cleaned_data["customer_country"] = cleaned_data["customer_country"].fillna(
        DEFAULT_COUNTRY
    )
    cleaned_data = cleaned_data.dropna(subset=["order_date", "quantity", "unit_price"])
    cleaned_data = cleaned_data[
        (cleaned_data["quantity"] > 0) & (cleaned_data["unit_price"] >= 0)
    ]
    cleaned_data = cleaned_data[
        (cleaned_data["discount"] >= 0) & (cleaned_data["discount"] <= MAX_DISCOUNT)
    ]
    cleaned_data["quantity"] = cleaned_data["quantity"].astype(int)
    return cleaned_data


def calculate_order_revenue(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate revenue for each order.

    Args:
        df: Cleaned sales data.

    Returns:
        The sales data with an added ``revenue`` column.
    """
    result = df.copy()
    result["revenue"] = (
        result["quantity"] * result["unit_price"] * (1 - result["discount"])
    )
    return result


def summarize_revenue_by_category(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize revenue, order count, and quantity by product category.

    Args:
        df: Processed sales data containing revenue and order information.

    Returns:
        A summary data frame sorted by descending total revenue.
    """
    x = df.groupby("product_category", as_index=False).agg(
        total_revenue=("revenue", "sum"),
        order_count=("order_id", "nunique"),
        total_quantity=("quantity", "sum"),
    )
    x = x.sort_values("total_revenue", ascending=False)
    return x


def export_summary(df: pd.DataFrame, p: str | Path | None) -> None:
    """Save a data frame to a CSV file when a path is provided."""
    if p is not None:
        Path(p).parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(p, index=False)


def has_priority(df: pd.DataFrame) -> bool:
    """Return whether the data contains at least one priority sale."""
    return len(df[df["is_priority"] == PRIORITY_FLAG]) > 0


def main() -> pd.DataFrame:
    """Process sales data, save the summary, and return it."""
    input_path = BASE_DIR / "data" / "sales_data.csv"
    output_path = BASE_DIR / "output" / "sales_summary.csv"
    sales_data = load_sales_data(input_path)
    validate_required_columns(sales_data)
    cleaned_data = clean_sales_data(sales_data)
    priced_data = calculate_order_revenue(cleaned_data)
    summary = summarize_revenue_by_category(priced_data)
    export_summary(summary, output_path)
    report = SalesReport(priced_data)
    print("TOTAL", report.get_total())
    print("PRIORITY", has_priority(priced_data))
    return summary


def run_pipeline(source_path: str | Path, target_path: str | Path) -> pd.DataFrame:
    """Exécute le pipeline complet du CSV source au résumé exporté.

    Args:
        source_path: Chemin du fichier CSV source contenant les ventes brutes.
        target_path: Chemin du fichier CSV où écrire le résumé.

    Returns:
        Le résumé des ventes agrégé par catégorie.
    """
    sales_data = load_sales_data(source_path)
    validate_required_columns(sales_data)
    cleaned_data = clean_sales_data(sales_data)
    priced_data = calculate_order_revenue(cleaned_data)
    summary = summarize_revenue_by_category(priced_data)
    export_summary(summary, target_path)
    return summary


def load_exchange_rate(source: str, target: str) -> float:
    """Récupère le taux de change entre deux devises via une API externe.

    Args:
        source: Code de la devise source (ex. "EUR").
        target: Code de la devise cible (ex. "USD").

    Returns:
        Le taux de change sous forme de nombre décimal.
    """
    response = requests.get(f"https://api.exchangerate.example/{source}/{target}")
    response.raise_for_status()
    data = response.json()
    return data["rate"]
