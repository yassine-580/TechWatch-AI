# Machine Learning — TechWatch AI

## Objectif

Classifier automatiquement les articles de veille technologique
sans dépendre d'une API d'intelligence artificielle externe.

## Technologies

- Python
- Scikit-learn
- Pandas
- NumPy
- TF-IDF
- Logistic Regression
- Joblib
- FastAPI
- Streamlit
- Docker

## Evolution des modeles

- V1 : modele initial entraine sur des publications arXiv.
- V2 : augmentation des donnees et optimisation des hyperparametres.
- V3 : adaptation au domaine des articles RSS technologiques.

Le modele V3 utilise 799 documents d'entrainement :
- 560 publications arXiv avec labels faibles ;
- 237 articles RSS preannotes par IA ;
- 2 articles RSS valides humainement.

## Evaluation RSS

Evaluation sur 100 articles reserves au test.
Les references sont des preannotations IA provisoires.

| Modele | Accuracy | Precision macro | Recall macro | F1 macro |
|---|---:|---:|---:|---:|
| V1 | 36.00% | 29.08% | 30.04% | 24.98% |
| V2 | 36.00% | 26.47% | 27.25% | 23.65% |
| V3 | 73.00% | 57.74% | 55.38% | 55.97% |

Sur les 70 articles sans ambiguite signalee,
V3 atteint un accord de 91.43% avec les references IA.

## Limites

- Les references du test ne sont pas validees humainement.
- Le jeu de test contient 38 articles sans contenu autre que le titre.
- Les huit categories sont desequilibrees.
- Les probabilites des modeles ne sont pas calibrees.
- Une partie de l'entrainement utilise des pseudo-labels IA.
- Les donnees brutes ne sont pas distribuees dans le depot Git.

## Integration

Endpoint : POST /api/ai/classify-local

Versions disponibles : v1, v2 et v3.

Les modeles sont charges localement et leur integrite
est verifiee avant utilisation.

Une page Streamlit permet de classifier un article
et de comparer les trois modeles sans appel Gemini.

## Validation logicielle

- 402 tests de non-regression reussis.
- 7 tests supplementaires ML reussis dans Docker sans reseau.

## Auteurs

Yassine Benkassou et Aymen Abouzya
EMSI Casablanca
