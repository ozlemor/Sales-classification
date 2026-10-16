"""Dépendances FastAPI partagées par les routes."""

from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from app.services import Classifier


def get_model(request: Request) -> Classifier:
    """Retourne le modèle chargé au démarrage de l'application.

    Args:
        request: Requête HTTP courante, donnant accès à ``app.state``.

    Returns:
        Le pipeline de classification chargé.

    Raises:
        HTTPException: 503 si aucun modèle n'est disponible.
    """
    model = getattr(request.app.state, "model", None)
    if model is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model unavailable",
        )
    return model


ModelDependency = Annotated[Classifier, Depends(get_model)]
