"""Entraîne le classifieur pédagogique ``high_value`` et le sauvegarde.

Usage :
    python -m scripts.train_model
"""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.services import FEATURES

TARGET = "high_value"
HIGH_VALUE_THRESHOLD = 100.0
N_SAMPLES = 500
TEST_SIZE = 0.2
RANDOM_STATE = 42
MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "classifier.joblib"


def generate_orders(
    n_samples: int = N_SAMPLES, random_state: int = RANDOM_STATE
) -> pd.DataFrame:
    """Génère des commandes synthétiques reproductibles avec leur cible binaire.

    Args:
        n_samples: Nombre de commandes à générer.
        random_state: Graine aléatoire garantissant la reproductibilité.

    Returns:
        Les commandes avec les colonnes ``FEATURES`` et la cible ``high_value``.
    """
    rng = np.random.default_rng(random_state)
    orders = pd.DataFrame(
        {
            "quantity": rng.integers(1, 11, size=n_samples),
            "unit_price": rng.uniform(5.0, 80.0, size=n_samples).round(2),
            "discount": rng.uniform(0.0, 0.5, size=n_samples).round(2),
        }
    )
    revenue = orders["quantity"] * orders["unit_price"] * (1 - orders["discount"])
    orders[TARGET] = (revenue >= HIGH_VALUE_THRESHOLD).astype(int)
    return orders


def build_pipeline() -> Pipeline:
    """Construit le pipeline : standardisation puis régression logistique.

    Returns:
        Un pipeline Scikit-learn non entraîné.
    """
    return Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(max_iter=1000)),
        ]
    )


def train_and_evaluate(orders: pd.DataFrame) -> tuple[Pipeline, float]:
    """Entraîne le pipeline et l'évalue sur un jeu de test séparé.

    Args:
        orders: Commandes synthétiques contenant ``FEATURES`` et la cible.

    Returns:
        Le pipeline entraîné et son exactitude (accuracy) sur le jeu de test.

    Raises:
        ValueError: Si la cible ne contient pas exactement deux classes.
    """
    if orders[TARGET].nunique() != 2:
        raise ValueError("the target must contain both classes 0 and 1")

    features = orders[FEATURES]
    target = orders[TARGET]
    features_train, features_test, target_train, target_test = train_test_split(
        features,
        target,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=target,
    )

    pipeline = build_pipeline()
    pipeline.fit(features_train, target_train)
    predictions = pipeline.predict(features_test)

    print(classification_report(target_test, predictions))
    return pipeline, float(accuracy_score(target_test, predictions))


def main() -> None:
    """Génère les données, entraîne, évalue puis sauvegarde le pipeline."""
    orders = generate_orders()
    print("Répartition des classes :")
    print(orders[TARGET].value_counts().sort_index().to_string())

    pipeline, accuracy = train_and_evaluate(orders)
    print(f"Accuracy sur le jeu de test : {accuracy:.3f}")

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)
    print(f"Modèle sauvegardé dans {MODEL_PATH}")


if __name__ == "__main__":
    main()
