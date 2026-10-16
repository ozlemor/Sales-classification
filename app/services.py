"""Logique de prédiction, testable sans serveur HTTP."""

import logging
from typing import Protocol

import numpy as np
import pandas as pd

from app.schemas import PredictionRequest, PredictionResponse

logger = logging.getLogger(__name__)

FEATURES = ["quantity", "unit_price", "discount"]
MODEL_VERSION = "1.0.0"


class Classifier(Protocol):
    """Interface minimale attendue d'un classifieur Scikit-learn."""

    classes_: np.ndarray

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        """Retourne la classe prédite pour chaque ligne."""
        ...

    def predict_proba(self, features: pd.DataFrame) -> np.ndarray:
        """Retourne les probabilités de chaque classe pour chaque ligne."""
        ...


def predict_sale(model: Classifier, payload: PredictionRequest) -> PredictionResponse:
    """Prédit si une commande est à forte valeur.

    Args:
        model: Pipeline entraîné exposant ``predict``, ``predict_proba``
            et ``classes_``.
        payload: Caractéristiques validées de la commande.

    Returns:
        La classe prédite, sa probabilité et la version du modèle.
    """
    features = pd.DataFrame([payload.model_dump()], columns=FEATURES)
    label = int(model.predict(features)[0])
    probabilities = model.predict_proba(features)[0]
    class_index = list(model.classes_).index(label)
    probability = float(probabilities[class_index])

    logger.info("Prediction done: label=%s probability=%.3f", label, probability)
    return PredictionResponse(
        label=label, probability=probability, model_version=MODEL_VERSION
    )
