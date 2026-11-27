"""Paramètres de l'application lus depuis l'environnement ou le fichier ``.env``."""

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Paramètres validés de l'API.

    Chaque champ peut être fourni par une variable d'environnement préfixée
    par ``SOENFO_`` (par exemple ``SOENFO_API_KEY``) ou par le fichier ``.env``.

    Attributes:
        api_key: Clé partagée attendue dans l'en-tête ``X-API-Key``.
        model_path: Chemin du modèle joblib, relatif à la racine du projet.
        rate_limit: Nombre maximal d'appels autorisés par fenêtre.
        window_seconds: Durée de la fenêtre glissante, en secondes.
    """

    model_config = SettingsConfigDict(
        env_file=".env", env_prefix="SOENFO_", extra="ignore"
    )

    api_key: SecretStr = Field(min_length=1)
    model_path: str = "models/classifier.joblib"
    rate_limit: int = Field(default=5, gt=0)
    window_seconds: int = Field(default=60, gt=0)


@lru_cache
def get_settings() -> Settings:
    """Retourne les paramètres de l'application, lus une seule fois.

    Returns:
        L'instance de ``Settings`` mise en cache.
    """
    return Settings()
