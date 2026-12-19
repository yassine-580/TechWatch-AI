# TechWatch AI - Machine Learning

## Authors

- Yassine Benkassou
- Aymen Abouzya

EMSI Casablanca - 5IADO G1
Supervisor: M. Abderrahim Larhlimi

## Objective

Supervised multiclass classification of technological articles
using TF-IDF and Logistic Regression.

## Categories

- Artificial Intelligence
- Cybersecurity
- Cloud Computing
- Software Development
- Data Science
- DevOps
- Networks and IoT
- Other

## Dataset

- 800 arXiv publications with source-derived labels.
- 560 training documents.
- 120 validation documents.
- 120 internal test documents.
- 2238 augmented training examples for V2.
- 492 RSS documents collected for domain adaptation.

Raw datasets and local annotations are excluded from Git.

## Model V1

Selected algorithm: Logistic Regression.

Independent internal arXiv test:

| Metric | Result |
|---|---:|
| Accuracy | 74.17% |
| Precision macro | 74.73% |
| Recall macro | 74.17% |
| F1 macro | 73.62% |

## Model V2

TF-IDF and Logistic Regression with hyperparameter optimization.

| Validation dataset | Accuracy | F1 macro |
|---|---:|---:|
| Full documents | 81.67% | 81.63% |
| Short documents | 75.83% | 75.39% |

These metrics use weak source-derived labels.

The historical V1/V2 comparison contains evaluation overlap:
the saved V1 model was refitted using the validation documents.
Its reported 100% validation score is not independent and must
not be interpreted as generalization performance.

## Installation

    python -m pip install -r requirements.txt -r requirements-ml.txt

## Local prediction demo

Run from the repository root:

    python -c "from machine_learning.annotate_rss_assisted import load_model; m=load_model(); print(m.predict(['A ransomware vulnerability affects enterprise servers']))"

Only load trusted model artifacts. Model integrity and the
scikit-learn version are verified before loading.

## Human-in-the-Loop Annotation

A Streamlit annotation dashboard supports human review,
ML suggestions, category corrections and progress monitoring.

    python -m streamlit run machine_learning/annotation_dashboard.py --server.port 8502 --server.address 127.0.0.1

The dashboard requires the local rss_v3_review.csv dataset,
generated from the collected and prepared RSS corpus.

Only one annotation session should write to the dataset at a time.

## V3 and Hybrid Architecture

The RSS adaptation dataset contains:

- 392 development documents.
- 100 reserved test documents.

Human annotation and independent RSS evaluation are in progress.

The V3 model and the hybrid local ML/Gemini production integration
are planned improvements, not completed production features.

The main TechWatch AI application continues to use Gemini.
