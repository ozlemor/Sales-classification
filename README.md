# Sales Classification

![CI](https://github.com/ozlemor/Sales-classification/actions/workflows/ci.yml/badge.svg)
API pédagogique de classification des ventes (SOENFO). Version logicielle **2.0.0**, version du modèle **1.0.0**.

## Démarrage rapide (TP5, Poetry)
```bash
poetry install --with dev,docs
cp .env.example .env                       # Windows : Copy-Item .env.example .env
poetry run python -m scripts.train_model
poetry run python -m uvicorn app.main:app --reload
```
Swagger : http://127.0.0.1:8000/docs → **Authorize** avec la clé fictive `demo-local-only`.

> `requirements.txt` est **historique** (TP1–TP4) : la référence d'installation est désormais `pyproject.toml` + `poetry.lock`.

## TP1 — Clean Code et PEP 8
- **Diagnostic manuel** de `initial.py` (tableau complet dans le notebook) : imports multiples et inutilisés, indentation à 1 espace, noms non conformes (`salesreport`, `LoadData`), noms vagues (`df`, `tmp`, `x`), `!= None`, `== True`, `type(x) == str`, `lambda` nommée, absence de docstrings et de type hints.
- **Corrections PEP 8 et nommage** : `snake_case`, `CapWords` (`SalesReport`), `UPPER_CASE` (`MAX_DISCOUNT`, `DEFAULT_COUNTRY`, `REQUIRED_COLUMNS`), `is not None`, `isinstance`.
- **Refactoring** en fonctions à responsabilité unique : `load_sales_data`, `validate_required_columns`, `clean_sales_data`, `calculate_order_revenue`, `summarize_revenue_by_category`, `export_summary`.
- **Docstrings Google et type hints** sur toutes les fonctions publiques.
- **Ruff** (`E`, `W`, `F`, `I`, `N`, `D`, `ANN`, `UP`, `B`, `SIM`) et **pre-commit** validés.

## TP2 — Tests unitaires avec pytest
- **25 tests** répartis par comportement : `test_validation.py`, `test_cleaning.py`, `test_revenue.py`, `test_summary.py`, `test_external.py`, `test_report_and_io.py`.
- **Fixtures** dans `conftest.py` : `sales_data` (valide) et `dirty_sales_data` (doublon, quantité et prix invalides, pays manquant).
- **`pytest.raises`** pour les colonnes manquantes, **`@pytest.mark.parametrize`** pour 4 scénarios de revenu, **`pytest.approx`** pour les flottants.

## TP3 — Tests d'intégration et qualité
- `run_pipeline(source_path, target_path)` orchestre les fonctions existantes : CSV → validation → nettoyage → revenu → agrégation → CSV.
- **8 tests d'intégration** : pipeline complet avec `tmp_path` (Books = 25), invariants sur deux catégories, colonne manquante (`ValueError`), fichier vide (`EmptyDataError`), relançabilité, et persistance SQLite `:memory:`.
- **Hook pytest** ajouté à pre-commit : Ruff → formatage → pytest → commit.
- **Smell :** valeur magique `"True"` codée en dur dans `has_priority`.
- **Risque :** valeur peu explicite et dispersée ; un changement du format des données obligerait à chercher toutes ses occurrences.
- **Amélioration :** extraction de la constante métier `PRIORITY_FLAG`, sans changement de comportement (tests toujours au vert).
- **Note :** la couverture se mesure avec `--cov=sales_processing`, car le module est importé via `pythonpath = ["src", "."]`.

## TP4 — Exposer un modèle ML avec FastAPI

### Architecture
| Module | Rôle |
|---|---|
| `src/sales_processing.py` | Pipeline de nettoyage des ventes (TP1–TP3, conservé). |
| `scripts/train_model.py` | Génère 500 commandes synthétiques reproductibles, entraîne le pipeline Scikit-learn et le sauvegarde. |
| `models/classifier.joblib` | Pipeline entraîné, généré par le script d'entraînement. |
| `app/schemas.py` | Schémas Pydantic `PredictionRequest` / `PredictionResponse` et leurs contraintes. |
| `app/services.py` | Logique de prédiction `predict_sale`, testable sans serveur HTTP. |
| `app/dependencies.py` | Dépendance `get_model` : fournit le modèle chargé ou renvoie HTTP 503. |
| `app/main.py` | Application FastAPI, cycle de vie (`lifespan`), routes `/health` et `/predict`, logs. |
| `tests/api/` | Tests HTTP de l'API avec `TestClient` et des modèles factices. |

### Rôle des bibliothèques
- **FastAPI** : framework pour définir les routes REST et générer la documentation Swagger.
- **Uvicorn** : serveur ASGI qui exécute l'application FastAPI.
- **Pydantic** : valide et documente les données d'entrée et de sortie (erreurs HTTP 422).
- **Scikit-learn** : construit et entraîne le pipeline (standardisation + régression logistique).
- **joblib** : sauvegarde et recharge le pipeline entraîné. Ne charger que des fichiers de confiance.
- **httpx** : client HTTP utilisé par `TestClient` pour tester l'API sans serveur réel.

### Installation et entraînement
```bash
pip install -r requirements.txt
python -m scripts.train_model
```

### Lancement et documentation
```bash
python -m uvicorn app.main:app --reload
```
- Swagger : http://127.0.0.1:8000/docs
- ReDoc : http://127.0.0.1:8000/redoc

### Exemple
Requête `POST /predict` :
```json
{"quantity": 3, "unit_price": 50.0, "discount": 0.10}
```
Réponse (HTTP 200) :
```json
{"label": 1, "probability": 0.65, "model_version": "1.0.0"}
```

### Codes HTTP
| Code | Cas |
|---|---|
| 200 | Succès. |
| 422 | Données invalides : quantité ≤ 0 ou non entière, prix ≤ 0, remise hors [0, 1[, champ manquant ou inconnu. |
| 503 | Modèle non chargé. |
| 500 | Erreur interne, sans détail technique dans la réponse. |

### Tests et qualité
```bash
python -m pytest -v
python -m pytest tests/api/ -v
python -m pytest --cov=sales_processing --cov-fail-under=80
ruff check src app scripts tests
ruff format --check src app scripts tests
pre-commit run --all-files
```
Les tests API utilisent un modèle factice en mémoire et s'exécutent en environ une seconde : ils restent donc dans le hook pre-commit sans le ralentir.

### Limites pédagogiques
La cible `high_value` découle d'une règle déterministe (`revenue >= 100`) appliquée à des données synthétiques. Le modèle est exclusivement pédagogique : ses probabilités ne constituent pas une prévision commerciale fiable. `revenue` et `high_value` ne sont jamais utilisés comme entrées du classifieur.


## TP5 — Industrialisation

### Nouveaux fichiers
| Fichier | Rôle |
|---|---|
| `app/config.py` | `Settings` (Pydantic Settings) : clé API (`SecretStr`), chemin du modèle, quota et fenêtre, lus depuis l'environnement ou `.env` (préfixe `SOENFO_`). |
| `app/security.py` | `RateLimiter` : fenêtre glissante (`deque` + `monotonic`). |
| `app/main.py` | Lifespan piloté par `get_settings().model_path` ; middleware `guard_and_trace` (401 → 429 → route), `X-Request-ID`, journaux JSON structlog ; `APIKeyHeader` pour le bouton Authorize. |
| `.env.example` | Modèle de configuration ; `.env` est ignoré par Git. |
| `tests/api/test_security.py`, `test_rate_limit.py`, `test_observability.py`, `test_async_api.py` | Scénarios HTTP par responsabilité. |
| `docs/` | Sphinx + MyST + autodoc/Napoleon (`guide.md`, `reference.rst`). |
| `.github/workflows/ci.yml` | Ruff, tests, couverture, build, documentation, artefact `dist/`. |
| `.readthedocs.yaml` | Construction Read the Docs. |
| `Dockerfile`, `compose.yaml`, `.dockerignore` | Image Python 3.11, modèle monté en lecture seule, utilisateur non root. |
| `Makefile` | Raccourcis `install`, `train`, `test`, `lint`, `build`, `docs`, `serve-docs`… |

### Codes HTTP de `/predict`
| Code | Cas |
|---|---|
| 200 | Prédiction (clé valide, données valides, quota disponible). |
| 401 | Clé absente ou incorrecte — contrôlée **avant** la validation et sans consommer le quota. |
| 422 | Données invalides (clé valide) — l'appel consomme une place du quota. |
| 429 | Plus de `SOENFO_RATE_LIMIT` appels authentifiés dans `SOENFO_WINDOW_SECONDS` secondes. |
| 503 | Modèle absent (`/health` aussi, qui reste public). |
| 500 | Erreur interne, message générique. |

### Matrice de tests HTTP
| # | Scénario | Test |
|---|---|---|
| 1 | Santé prête | `test_health.py::test_health_ready_with_real_model` |
| 2 | Modèle absent → 503 | `test_health.py::test_health_503_when_model_removed` |
| 3 | Prédiction valide | `test_security.py::test_valid_key_returns_prediction` |
| 4–6 | Quantité nulle, prix négatif, remise = 1 → 422 | `test_validation_api.py::test_predict_rejects_invalid_values` |
| 7 | Champ manquant → 422 | `test_validation_api.py::test_predict_rejects_missing_field` |
| 8 | Champ supplémentaire → 422 | `test_validation_api.py::test_predict_rejects_unknown_field` |
| 9 | Clé absente → 401 | `test_security.py::test_missing_key` |
| 10 | Clé incorrecte → 401 | `test_security.py::test_wrong_key` |
| 11 | Quota : 5 × 200 puis 429 | `test_rate_limit.py::test_quota` |
| 12 | Expiration (horloge simulée +61 s) | `test_rate_limit.py::test_quota_expires` |
| 13 | Identifiants distincts, y compris 401 | `test_observability.py::test_request_ids_are_unique` |
| 14 | `dependency_overrides` + modèle factice | `test_async_api.py::test_fake_model` |
| + | Client asynchrone avec lifespan | `test_async_api.py::test_predict_async` |
| + | Logs JSON sans secret ni corps | `test_observability.py` |

Les tests TP4 envoient désormais `valid_headers` ; aucune assertion historique n'a été modifiée. Les imports `sales_processing` des tests sont devenus `src.sales_processing` pour que `--cov=src.sales_processing` mesure le module.

### Commandes
```bash
make install   # poetry install --with dev,docs
make train
make test      # couverture >= 80 % sur src.sales_processing
make lint
make build     # wheel + sdist dans dist/
make docs      # HTML dans docs/_build/html
docker compose up --build
```

### Version
L'obligation de clé API est une rupture pour les anciens clients : la version logicielle passe de 1.0.0 à **2.0.0** (`poetry version major`, alignée dans `app.__version__` et FastAPI). La version du modèle reste 1.0.0. Publication simulée : `poetry publish --repository training --dry-run` (registry fictif).

### Limites
Le quota est en mémoire dans un seul processus (plusieurs workers nécessiteraient Redis). `SecretStr` masque la clé sans la chiffrer. Le modèle reste pédagogique (données synthétiques).
