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