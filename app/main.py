"""Application FastAPI exposant le classifieur de commandes."""

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from secrets import compare_digest
from time import perf_counter
from typing import Any
from uuid import uuid4

import joblib
import structlog
from fastapi import FastAPI, HTTPException, Request, Security, status
from fastapi.responses import JSONResponse, Response
from fastapi.security import APIKeyHeader

from app import __version__
from app.config import get_settings
from app.dependencies import ModelDependency
from app.schemas import PredictionRequest, PredictionResponse
from app.security import RateLimiter
from app.services import MODEL_VERSION, predict_sale

structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.format_exc_info,
        structlog.processors.JSONRenderer(),
    ]
)
logger = structlog.get_logger()
limiter = RateLimiter()
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROTECTED_PATH = "/predict"
UNAVAILABLE_RESPONSE: dict[int | str, dict[str, Any]] = {
    503: {"description": "Modèle indisponible"}
}
PREDICT_RESPONSES: dict[int | str, dict[str, Any]] = {
    401: {"description": "Clé API absente ou incorrecte"},
    429: {"description": "Quota d'appels dépassé"},
    **UNAVAILABLE_RESPONSE,
}


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Charge le modèle une seule fois au démarrage et le libère à l'arrêt.

    Le chemin configuré est résolu depuis la racine du projet, et non depuis
    le dossier courant du terminal. Si le fichier est absent, le service
    démarre quand même et ``/health`` répond 503.
    """
    path = PROJECT_ROOT / get_settings().model_path
    app.state.model = None
    if path.is_file():
        app.state.model = joblib.load(path)
        logger.info("model_loaded", path=str(path))
    else:
        logger.warning("model_missing", path=str(path))
    try:
        yield
    finally:
        app.state.model = None
        logger.info("model_released")


app = FastAPI(
    title="Sales Classification API",
    description="Classe une commande comme à forte valeur (revenu >= 100) ou non.",
    version=__version__,
    lifespan=lifespan,
)


def _check_access(request: Request) -> JSONResponse | None:
    """Vérifie la clé API puis le quota d'une requête protégée.

    Args:
        request: Requête HTTP adressée à une route protégée.

    Returns:
        Une réponse 401 ou 429 si l'accès est refusé, sinon ``None``.
    """
    settings = get_settings()
    key = request.headers.get("X-API-Key", "")
    expected = settings.api_key.get_secret_value()
    if not compare_digest(key.encode(), expected.encode()):
        return JSONResponse(
            {"detail": "Invalid API key"}, status_code=status.HTTP_401_UNAUTHORIZED
        )
    if not limiter.allow(settings.rate_limit, settings.window_seconds):
        return JSONResponse(
            {"detail": "Too many requests"},
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    return None


@app.middleware("http")
async def guard_and_trace(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Protège la prédiction et trace chaque réponse HTTP en JSON.

    Le corps de la requête et la clé API ne sont jamais journalisés.
    """
    request_id = str(uuid4())
    start = perf_counter()
    try:
        denied = None
        if request.url.path.rstrip("/") == PROTECTED_PATH:
            denied = _check_access(request)
        response = denied or await call_next(request)
    except Exception:
        response = JSONResponse(
            {"detail": "Internal server error"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    response.headers["X-Request-ID"] = request_id
    logger.info(
        "request_completed",
        request_id=request_id,
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        duration_ms=round((perf_counter() - start) * 1000, 2),
    )
    return response


@app.get(
    "/health",
    tags=["monitoring"],
    summary="Vérifier l'état du service",
    description="Route publique. Retourne `ready` uniquement si le modèle est chargé.",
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
        "de son prix unitaire et de sa remise. Nécessite l'en-tête `X-API-Key`. "
        "Modèle pédagogique uniquement."
    ),
    responses=PREDICT_RESPONSES,
    dependencies=[Security(api_key_header)],
)
def predict(payload: PredictionRequest, model: ModelDependency) -> PredictionResponse:
    """Délègue la prédiction au service et masque les erreurs internes."""
    try:
        return predict_sale(model, payload)
    except Exception:
        logger.exception("prediction_failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal prediction error",
        ) from None
