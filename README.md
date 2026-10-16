# TP1 Clean Code — Version étudiant V2

## Commencer
1. Lire `GUIDE_ETUDIANT_COMPLET.pdf`.
2. Ouvrir `notebooks/TP1_Clean_Code_Etudiant.ipynb`.
3. Diagnostiquer `src/initial.py` **sans le modifier**.
4. Construire la solution dans `src/sales_processing.py`.
5. Utiliser Ruff seulement après les corrections manuelles demandées.

## Rôle des fichiers
- `src/initial.py` : code volontairement mauvais.
- `src/sales_processing.py` : squelette à compléter.
- `data/sales_data.csv` : données fictives.

## TP3 — Code smell et refactoring
- **Smell :** valeur magique `"True"` codée en dur dans `has_priority`.
- **Risque :** valeur peu explicite et dispersée ; un changement du format des données obligerait à chercher toutes ses occurrences.
- **Amélioration :** extraction de la constante métier `PRIORITY_FLAG`, sans changement de comportement (tests toujours au vert).
- **Note :** la couverture se mesure avec `--cov=sales_processing`, car le module est importé via `pythonpath = ["src"]`.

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