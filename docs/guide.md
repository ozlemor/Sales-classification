# Guide utilisateur

## Présentation

Le service expose un classifieur Scikit-learn (standardisation + régression
logistique) derrière une API FastAPI. La route de prédiction est protégée par
une clé API et limitée en nombre d'appels. Chaque réponse porte un identifiant
`X-Request-ID` et produit une ligne de journal JSON.

## Installation

Prérequis : Python 3.11 ou plus et [Poetry](https://python-poetry.org/docs/#installation).

```bash
poetry install --with dev,docs
```

Poetry installe les versions verrouillées dans `poetry.lock`.
Le fichier `requirements.txt` est historique (TP1 à TP4).

## Configuration (.env)

```bash
cp .env.example .env            # macOS / Linux
Copy-Item .env.example .env     # Windows PowerShell
```

| Variable | Rôle | Défaut |
|---|---|---|
| `SOENFO_API_KEY` | Clé attendue dans l'en-tête `X-API-Key` (obligatoire) | — |
| `SOENFO_MODEL_PATH` | Chemin du modèle, relatif à la racine du projet | `models/classifier.joblib` |
| `SOENFO_RATE_LIMIT` | Appels autorisés par fenêtre | `5` |
| `SOENFO_WINDOW_SECONDS` | Durée de la fenêtre glissante (s) | `60` |

Le fichier `.env` est ignoré par Git. La clé `demo-local-only` est fictive :
ne jamais y écrire de secret réel. Redémarrer le serveur après une modification.

## Entraînement

```bash
poetry run python -m scripts.train_model
```

Le script génère 500 commandes synthétiques reproductibles, entraîne le
pipeline et l'enregistre dans `models/classifier.joblib`. Ne charger que ce
fichier, jamais un fichier joblib téléchargé inconnu.

## Démarrage

```bash
poetry run python -m uvicorn app.main:app --reload
```

## Utilisation de Swagger

1. Ouvrir <http://127.0.0.1:8000/docs>.
2. Cliquer sur **Authorize** et saisir la clé locale (`demo-local-only`).
3. Ouvrir `POST /predict`, cliquer sur **Try it out**, puis **Execute**.

`GET /health` est public et ne demande pas de clé.

## Requête de prédiction

```json
{"quantity": 3, "unit_price": 50.0, "discount": 0.10}
```

Réponse (HTTP 200, la probabilité dépend du modèle entraîné) :

```json
{"label": 1, "probability": 0.65, "model_version": "1.0.0"}
```

## Codes d'erreur

| Code | Signification |
|---|---|
| 401 | Clé absente ou incorrecte. Vérifiée avant la validation. |
| 422 | Données non conformes (valeur hors contraintes, champ manquant ou inconnu). |
| 429 | Quota dépassé : attendre la fin de la fenêtre. |
| 503 | Modèle indisponible : vérifier `models/classifier.joblib`. |
| 500 | Erreur interne, message générique. |

## Limites

- Le modèle est pédagogique et utilise des données synthétiques.
- Le quota est conservé en mémoire dans un seul processus ; plusieurs workers
  nécessiteraient un compteur partagé (par exemple Redis).
- `SecretStr` masque la clé à l'affichage mais ne la chiffre pas.
