"""Schémas Pydantic des requêtes et réponses de l'API."""

from pydantic import BaseModel, ConfigDict, Field


class PredictionRequest(BaseModel):
    """Caractéristiques d'une commande à classer."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [{"quantity": 3, "unit_price": 50.0, "discount": 0.10}]
        },
    )

    quantity: int = Field(strict=True, gt=0, description="Quantité commandée (> 0).")
    unit_price: float = Field(gt=0, description="Prix unitaire en euros (> 0).")
    discount: float = Field(
        ge=0, lt=1, description="Remise, entre 0 inclus et 1 exclu."
    )


class PredictionResponse(BaseModel):
    """Résultat d'une prédiction du classifieur."""

    model_config = ConfigDict(protected_namespaces=())

    label: int = Field(ge=0, le=1, description="1 si commande à forte valeur, sinon 0.")
    probability: float = Field(
        ge=0, le=1, description="Probabilité associée à la classe prédite."
    )
    model_version: str = Field(description="Version du modèle utilisé.")
