"""Application FastAPI exposant le classifieur de commandes."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import joblib
from fastapi import FastAPI, HTTPException, status

from app.dependencies import ModelDependency
from app.schemas import PredictionRequest, PredictionResponse
from app.services import MODEL_VERSION, Classifier, predict_sale

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "classifier.joblib"
UNAVAILABLE_RESPONSE: dict[int | str, dict[str, Any]] = {
    503: {"description": "Modèle indisponible"}
}


def load_model(model_path: Path) -> Classifier | None:
    """Charge le pipeline sauvegardé s'il existe.

    Args:
        model_path: Chemin du fichier joblib (source de confiance uniquement).

    Returns:
        Le pipeline chargé, ou ``None`` si le fichier est absent.
    """
    if not model_path.exists():
        logger.warning("Model file not found: %s", model_path)
        return None
    model = joblib.load(model_path)
    logger.info("Model loaded from %s", model_path)
    return model


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Charge le modèle une seule fois au démarrage et le libère à l'arrêt."""
    app.state.model = load_model(MODEL_PATH)
    yield
    app.state.model = None
    logger.info("Model released")


app = FastAPI(
    title="Sales Classification API",
    description="Classe une commande comme à forte valeur (revenu >= 100) ou non.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get(
    "/health",
    tags=["monitoring"],
    summary="Vérifier l'état du service",
    description="Retourne `ready` uniquement si le modèle est chargé.",
    responses=UNAVAILABLE_RESPONSE,
)
def health(model: ModelDependency) -> dict[str, str]:
    """Indique que le service et son modèle sont prêts."""
    return {"status": "ready", "model_version": MODEL_VERSION}


@app.post(
    "/predict",
    response_model=PredictionResponse,
    tags=["prediction"],
    summary="Classer une commande",
    description=(
        "Prédit si une commande est à forte valeur à partir de sa quantité, "
        "de son prix unitaire et de sa remise. Modèle pédagogique uniquement."
    ),
    responses=UNAVAILABLE_RESPONSE,
)
def predict(payload: PredictionRequest, model: ModelDependency) -> PredictionResponse:
    """Délègue la prédiction au service et masque les erreurs internes."""
    try:
        return predict_sale(model, payload)
    except Exception:
        logger.exception("Prediction failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal prediction error",
        ) from None
