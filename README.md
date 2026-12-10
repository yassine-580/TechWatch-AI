# TechWatch AI

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-REST-009688)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B)
![Gemini](https://img.shields.io/badge/Google-Gemini-4285F4)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector%20Database-purple)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![Tests](https://img.shields.io/badge/Tests-281%20passed-brightgreen)

## Présentation

TechWatch AI est une plateforme intelligente de veille
technologique permettant de collecter, analyser, organiser
et exploiter des articles provenant de flux RSS.

Le projet utilise Google Gemini pour enrichir les articles
avec des résumés, des catégories, des mots-clés et des scores
de pertinence.

Les articles sont conservés dans SQLite et indexés
dans ChromaDB afin de proposer une recherche sémantique
et un assistant intelligent fondé sur le RAG
(Retrieval-Augmented Generation).

Une interface Streamlit permet de consulter les résultats,
d'interroger les connaissances collectées et de superviser
la consommation des ressources Gemini.

Le projet comprend également des services de préparation
de bulletins technologiques, de génération PDF et d'envoi SMTP.

## Membres du projet

| Membre | Responsabilités principales |
|---|---|
| Yassine Benkassou | IA, RAG, interface, protection Gemini et Docker |
| Aymen Abouzya | Collecte RSS, SQLite initiale, automatisation et reporting |

L'architecture, l'intégration, les tests, la documentation
et la validation finale constituent des responsabilités
collaboratives.

Voir [Contributions et organisation du travail](docs/contributions.md).

## Fonctionnalités

### Collecte et stockage

- Collecte d'articles depuis des flux RSS.
- Configuration des sources autorisées.
- Déduplication des articles par lien.
- Persistance des données avec SQLite.
- Planification périodique avec APScheduler.

### Intelligence artificielle

- Résumé automatique en français.
- Classification thématique.
- Extraction des mots-clés.
- Score de pertinence sur 100.
- Analyse et indexation des articles RSS.
- Réutilisation des analyses existantes.

### Recherche et RAG

- Génération des embeddings avec Gemini.
- Stockage vectoriel persistant avec ChromaDB.
- Recherche sémantique par distance cosinus.
- Assistant intelligent contextualisé.
- Présentation des sources documentaires.
- Construction des prompts avec LangChain Core.

### Interface utilisateur

- Tableau de bord dynamique.
- Catalogue RSS enrichi.
- Recherche et filtres.
- Analyse manuelle des articles.
- Assistant RAG.
- Recherche sémantique.
- Supervision des budgets Gemini.

### Robustesse

- Validation des requêtes.
- Restriction des opérations IA aux clients locaux directs.
- Budget journalier persistant.
- Réservations atomiques des appels Gemini.
- Cooldown persistant après limitation du fournisseur.
- Gestion des erreurs HTTP.
- Reprise de l'indexation des articles.

### Reporting

- Sélection des articles pertinents.
- Période glissante configurable.
- Limitation du bulletin à dix articles.
- Historique des articles envoyés.
- Services de génération PDF et d'envoi SMTP.

Le raccordement du bulletin hebdomadaire filtré
et de l'analyse automatique au scheduler reste
à finaliser dans la version de référence.

### Déploiement

- Dockerfile.
- Docker Compose.
- Services backend et frontend distincts.
- Contrôle de santé du backend.
- Volumes persistants SQLite et ChromaDB.
- Volume destiné aux rapports PDF.

## Architecture générale

```mermaid
flowchart TD
    RSS[Sources RSS]
    SCHED[APScheduler]
    COL[Collecte RSS]
    SQL[(SQLite)]
    PIPE[Pipeline IA]
    QUOTA[Protection Gemini]
    GEM[Google Gemini]
    CHR[(ChromaDB)]
    RAG[Moteur RAG]
    API[FastAPI]
    UI[Streamlit]
    REPORT[Preparation du bulletin]
    PDF[Generation PDF]
    SMTP[Envoi SMTP]

    SCHED --> COL
    RSS --> COL
    COL --> SQL

    UI --> API
    API --> COL
    API --> PIPE
    API --> SQL
    API --> CHR
    API --> RAG
    API --> QUOTA

    SQL --> PIPE
    PIPE --> QUOTA
    QUOTA --> GEM
    PIPE --> SQL
    PIPE --> CHR

    RAG --> CHR
    RAG --> QUOTA

    SQL --> REPORT
    REPORT -. Integration cible .-> PDF
    PDF -. Workflow hebdomadaire cible .-> SMTP
```

Le scheduler automatise actuellement la collecte RSS.

Le pipeline IA peut être déclenché depuis l'API
ou par un appel explicite au service
run_automatic_analysis().

La planification automatique de l'analyse IA
et du bulletin hebdomadaire reste à intégrer.

Voir [Architecture technique](docs/architecture.md)
et [Diagrammes UML](docs/uml.md).

## Technologies utilisées

| Domaine | Technologie |
|---|---|
| Langage | Python |
| Backend | FastAPI, Uvicorn |
| Validation | Pydantic |
| Frontend | Streamlit |
| Intelligence artificielle | Google Gemini |
| Embeddings | gemini-embedding-001 |
| RAG | LangChain Core |
| Base relationnelle | SQLite, SQLAlchemy |
| Base vectorielle | ChromaDB |
| Collecte | Feedparser |
| Planification | APScheduler |
| Rapports | ReportLab |
| Messagerie | SMTP |
| Configuration | python-dotenv |
| Tests | pytest |
| Déploiement | Docker Compose |
| Versionnement | Git et GitHub |

Les dépendances Python sont épinglées
dans [requirements.txt](requirements.txt).

## Organisation du dépôt

```text
TechWatch-AI/
|
+-- backend/
|   +-- ai/
|   +-- api/
|   +-- automation/
|   +-- collection/
|   +-- database/
|   +-- integration/
|   +-- rag/
|   +-- reports/
|   +-- main.py
|   +-- demo_api.py
|
+-- frontend/
|   +-- app.py
|   +-- api_client.py
|   +-- catalog.py
|   +-- dashboard.py
|   +-- quota_dashboard.py
|
+-- tests/
+-- docs/
|   +-- architecture.md
|   +-- ai_pipeline.md
|   +-- rag.md
|   +-- quota_management.md
|   +-- api_reference.md
|   +-- docker_deployment.md
|   +-- testing.md
|   +-- uml.md
|   +-- contributions.md
|
+-- .streamlit/
+-- .dockerignore
+-- .env.example
+-- .gitignore
+-- Dockerfile
+-- compose.yaml
+-- requirements.txt
+-- README.md
```

## Prérequis

- Git.
- Python 3.11 pour reproduire l'environnement validé.
- Docker et Docker Compose pour le déploiement conteneurisé.
- Une connexion Internet.
- Une clé API Google Gemini valide.
- Des paramètres SMTP pour les fonctionnalités d'envoi.

Python 3.11.9 a été utilisé lors de la validation
locale de la version de référence.

Une validation antérieure du projet utilisait
également Python 3.14.3.

## Installation

### 1. Cloner le dépôt

```powershell
git clone https://github.com/yassine-580/TechWatch-AI.git
cd TechWatch-AI
```

Pour reproduire précisément la version fonctionnelle
Docker validée, utiliser le commit de référence :

```powershell
git fetch origin
git switch -c reproduction-docker ee08862
```

Cette commande est destinée à une nouvelle installation.

### 2. Configuration

Créer le fichier .env si nécessaire :

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Ouvrir la configuration :

```powershell
notepad .env
```

Renseigner les paramètres nécessaires.

Ne jamais partager le fichier .env ni publier
les clés API ou les identifiants SMTP.

## Variables d'environnement

### Intelligence artificielle

| Variable | Valeur de référence |
|---|---|
| GEMINI_API_KEY | Clé confidentielle |
| GEMINI_MODEL | gemini-3.5-flash-lite |
| GEMINI_EMBEDDING_MODEL | gemini-embedding-001 |
| AI_ANALYSIS_LIMIT | 3 |

Les modèles sont configurables.

Leur disponibilité dépend du fournisseur
et du compte Gemini utilisé.

### Stockage et API

| Variable | Valeur par défaut |
|---|---|
| SQLITE_DB_PATH | techwatch.db à la racine |
| CHROMA_DB_PATH | data/chroma_db |
| TECHWATCH_API_URL | http://127.0.0.1:8000/api/ai |

Les chemins SQLite et ChromaDB sont adaptés
automatiquement par Docker Compose pour utiliser
les volumes persistants.

### Collecte RSS

```dotenv
RSS_FEED_URLS=https://techcrunch.com/feed/,https://www.wired.com/feed/rss,https://www.theverge.com/rss/index.xml
RSS_COLLECTION_INTERVAL_MINUTES=60
```

Ces URL constituent un exemple de configuration.

Sans flux RSS configuré, le scheduler
ne planifie pas de collecte.

Les demandes manuelles d'ingestion doivent
également utiliser les flux autorisés.

### Protection Gemini

| Variable | Valeur par défaut |
|---|---:|
| GEMINI_DAILY_GENERATION_BUDGET | 100 |
| GEMINI_DAILY_EMBEDDING_BUDGET | 100 |
| GEMINI_QUOTA_COOLDOWN_MINUTES | 60 |

Ces budgets sont des limites locales
et non les quotas officiels Google Gemini.

Les compteurs utilisent la journée UTC.

### Bulletin hebdomadaire

| Variable | Valeur par défaut |
|---|---|
| REPORT_MIN_SCORE | 60 |
| REPORT_MAX_ARTICLES | 10 |
| REPORT_LOOKBACK_DAYS | 7 |
| REPORT_EXCLUDE_SENT | true |

### SMTP

| Variable | Description |
|---|---|
| SMTP_HOST | Serveur SMTP |
| SMTP_PORT | Port SMTP, 587 par défaut |
| SMTP_SENDER | Adresse expéditrice |
| SMTP_PASSWORD | Mot de passe confidentiel |
| SMTP_RECIPIENT | Adresse destinataire |

Les paramètres SMTP ne sont nécessaires
que pour les fonctionnalités d'envoi.

Voir [.env.example](.env.example).

## Démarrage avec Docker Compose

Cette méthode est recommandée pour reproduire
le déploiement conteneurisé validé.

### 1. Vérifier Docker

```powershell
docker version
docker compose version
```

### 2. Construire et démarrer

```powershell
docker compose config --quiet
docker compose up -d --build
```

### 3. Vérifier les services

```powershell
docker compose ps
```

Le backend doit devenir healthy.

Le frontend doit être en cours d'exécution.

### 4. Ouvrir l'application

http://127.0.0.1:8501

Sous PowerShell :

```powershell
Start-Process "http://127.0.0.1:8501"
```

### 5. Vérifier le backend

```powershell
docker compose exec -T frontend python -c "import requests; r=requests.get('http://127.0.0.1:8000/health',timeout=10); r.raise_for_status(); print(r.json())"
```

### 6. Arrêter les services

```powershell
docker compose down
```

Les volumes persistants sont conservés.

Ne pas utiliser docker compose down -v
pour un arrêt ou un redémarrage normal,
car cette option supprime les volumes du projet.

### Architecture Docker

```mermaid
flowchart TD
    U[Navigateur local]

    subgraph DC[Docker Compose]
        subgraph NET[Espace reseau partage]
            F[Streamlit]
            B[FastAPI et APScheduler]
            F -->|127.0.0.1:8000| B
        end

        D[(techwatch_data)]
        R[(techwatch_reports)]

        B --> D
        B --> R
    end

    U -->|127.0.0.1:8501| F
```

Seul le port Streamlit est publié sur l'hôte.

Le backend FastAPI reste accessible dans
l'espace réseau partagé des services.

### Persistance

| Donnée | Chemin Docker |
|---|---|
| SQLite | /app/data/techwatch.db |
| ChromaDB | /app/data/chroma_db |
| Rapports PDF | /app/backend/reports/generated |

Les données Docker sont indépendantes
des données locales Windows.

Voir [Guide Docker Compose](docs/docker_deployment.md).

## Installation et lancement sans Docker

### 1. Créer un environnement virtuel

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Installer les dépendances

```powershell
python -m pip install -r requirements.txt
python -m pip check
```

### 3. Démarrer FastAPI

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Documentation interactive :

http://127.0.0.1:8000/docs

### 4. Démarrer Streamlit

Dans un second terminal avec le même environnement :

```powershell
python -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8502
```

Interface locale :

http://127.0.0.1:8502

Le port 8502 permet de distinguer cette installation
de la configuration Docker utilisant le port 8501.

## API REST

| Méthode | Endpoint | Fonctionnalité |
|---|---|---|
| GET | /health | État du backend |
| POST | /api/ingest | Collecte RSS |
| GET | /api/articles | Articles SQLite |
| GET | /api/ai/status | État du service IA |
| POST | /api/ai/analyze | Analyse manuelle |
| POST | /api/ai/search | Recherche sémantique |
| POST | /api/ai/chat | Assistant RAG |
| GET | /api/ai/stats | Statistiques vectorielles |
| POST | /api/ai/process | Pipeline IA |
| GET | /api/ai/catalog | Catalogue RSS enrichi |
| GET | /api/ai/quota | Budgets et blocages Gemini |

Les opérations IA coûteuses sont réservées
aux clients locaux directs.

Les routes de santé ne garantissent pas
la disponibilité des services externes.

Voir [Référence API REST](docs/api_reference.md).

## Pipeline intelligent

Le pipeline traite les articles RSS
selon les étapes suivantes :

1. Lecture des articles dans SQLite.
2. Vérification des données disponibles.
3. Recherche d'une analyse existante.
4. Résumé automatique avec Gemini.
5. Classification thématique.
6. Extraction des mots-clés.
7. Calcul du score de pertinence.
8. Sauvegarde de l'analyse dans SQLite.
9. Génération de l'embedding.
10. Indexation dans ChromaDB.

Une analyse existante peut être réutilisée
lorsque l'indexation doit être reprise.

### Classification

Les catégories prises en charge sont :

- Intelligence artificielle.
- Cybersecurite.
- Cloud Computing.
- Developpement logiciel.
- Data Science.
- DevOps.
- Reseaux et IoT.
- Autre.

### Scoring

| Critère | Maximum |
|---|---:|
| Pertinence technologique | 40 |
| Importance | 30 |
| Innovation | 20 |
| Intérêt professionnel | 10 |
| Total | 100 |

Le score constitue une estimation produite
par le modèle IA, et non une mesure objective
de la qualité de l'information.

Voir [Pipeline IA](docs/ai_pipeline.md).

## Recherche sémantique et RAG

Le système RAG combine :

1. Vectorisation de la question.
2. Recherche des articles dans ChromaDB.
3. Récupération du contexte documentaire.
4. Construction du prompt avec LangChain Core.
5. Génération de la réponse avec Gemini.
6. Présentation des sources.

Les réponses dépendent du contenu indexé
et peuvent nécessiter une vérification humaine.

Voir [Recherche sémantique et RAG](docs/rag.md).

## Protection Gemini

Le projet implémente deux mécanismes complémentaires.

### Budget journalier

Chaque opération possède son propre compteur
journalier persistant dans SQLite.

Une réservation atomique est effectuée
avant l'appel externe.

### Cooldown

Lorsqu'une limitation HTTP 429 est détectée,
un blocage temporaire est enregistré.

Les appels suivants de l'opération concernée
sont refusés avant de contacter Gemini,
jusqu'à expiration du blocage.

### Consommation nominale

| Fonctionnalité | Génération | Embeddings |
|---|---:|---:|
| Analyse complète et indexation | 4 | 1 |
| Recherche sémantique | 0 | 1 |
| RAG avec contexte | 1 | 1 |
| Préparation du bulletin | 0 | 0 |

Les nouvelles tentatives peuvent augmenter
la consommation des compteurs locaux.

Voir [Protection des quotas Gemini](docs/quota_management.md).

## Bulletin hebdomadaire

Le service prepare_report_data() sélectionne
les articles pertinents à partir de SQLite.

Les règles par défaut sont :

- Articles publiés durant les sept derniers jours.
- Score minimum de 60/100.
- Maximum de dix articles.
- Tri décroissant par score.
- Exclusion des articles déjà envoyés.

Cette préparation ne nécessite aucun appel Gemini.

Les services PDF et SMTP existent dans le projet.

Le workflow hebdomadaire combiné, comprenant
la génération du bulletin filtré, l'envoi
et la mise à jour de l'historique après envoi,
reste à intégrer et à valider.

## Tests automatisés

### Sous Windows

Depuis l'environnement virtuel :

```powershell
python -m pytest -q
```

### Sous Docker Linux

Construire l'image :

```powershell
docker compose build backend
```

Exécuter la suite dans un conteneur temporaire
sans monter les volumes de données :

```powershell
docker run --rm techwatch-ai:local python -m pytest -q
```

### Résultats de référence

| Environnement | Réussis | Échoués |
|---|---:|---:|
| Windows Python 3.11.9 | 281 | 0 |
| Docker Linux Python 3.11 | 281 | 0 |

Il s'agit de la même suite de 281 tests
exécutée sur deux plateformes.

Le taux de réussite ne constitue pas
une mesure de couverture du code.

Voir [Tests et validation technique](docs/testing.md).

## Validation fonctionnelle réelle

Version de référence : ee08862.

Date : 10 décembre 2026.

| Indicateur | Résultat |
|---|---|
| Articles RSS collectés et conservés | 83 |
| Liens uniques | 83 |
| Doublons de liens | 0 |
| Articles analysés | 1 |
| Articles indexés | 1 |
| Score de pertinence | 73/100 |
| Recherche sémantique | Validée |
| Assistant RAG | Validé avec source |
| Générations Gemini réservées | 5 |
| Embeddings Gemini réservés | 3 |
| Persistance SQLite et ChromaDB | Validée |
| Persistance des compteurs Gemini | Validée |
| Préparation du bulletin | 1 article sélectionné |
| Démarrage du scheduler de test | Validé |

Les résultats correspondent à un scénario
de validation réel sous Docker.

Ils ne constituent pas une évaluation exhaustive
de la qualité du RAG ou des performances.

## Documentation technique

| Document | Contenu |
|---|---|
| [Architecture](docs/architecture.md) | Organisation générale et composants |
| [Pipeline IA](docs/ai_pipeline.md) | Analyse, scoring et persistance |
| [RAG](docs/rag.md) | Embeddings et recherche sémantique |
| [Protection Gemini](docs/quota_management.md) | Budgets, cooldown et robustesse |
| [API REST](docs/api_reference.md) | Endpoints et réponses HTTP |
| [Docker Compose](docs/docker_deployment.md) | Installation et déploiement |
| [Tests](docs/testing.md) | Stratégie et résultats de validation |
| [Diagrammes UML](docs/uml.md) | Modélisation du système |
| [Contributions](docs/contributions.md) | Répartition du travail |

## Sécurité

Le projet est destiné à une utilisation locale.

Les principales protections comprennent :

- Secrets exclus du dépôt Git.
- Secrets exclus du contexte Docker.
- Restriction des opérations IA.
- Validation des flux RSS autorisés.
- Budgets Gemini persistants.
- Blocage temporaire après limitation.
- Publication locale du port Streamlit.

Ces mécanismes ne remplacent pas
une authentification complète.

Le déploiement actuel ne doit pas être exposé
directement sur Internet sans adaptation.

## État du projet

### Fonctionnalités validées

- Collecte RSS et déduplication.
- Persistance SQLite.
- Analyse intelligente.
- Embeddings et ChromaDB.
- Recherche sémantique.
- Assistant RAG.
- API FastAPI.
- Interface Streamlit.
- Protection des quotas.
- Préparation du bulletin.
- Docker Compose.
- Persistance après recréation des conteneurs.

### Intégrations restantes

- Raccordement du pipeline automatique au scheduler.
- Intégration finale du bulletin hebdomadaire.
- Validation PDF et SMTP de bout en bout.
- Validation de l'historique après envoi.
- Évaluation RAG avec plusieurs articles.
- Validation de la version combinée finale.

## Dépôt GitHub

https://github.com/yassine-580/TechWatch-AI

## Conclusion

TechWatch AI associe l'intelligence artificielle
générative, la recherche vectorielle, l'automatisation
et la persistance des données dans une architecture
modulaire.

Le projet vise à faciliter la veille technologique
tout en améliorant la pertinence des informations,
la traçabilité des sources et la maîtrise
des ressources IA.

Son architecture permet de poursuivre l'intégration,
les tests et les améliorations dans un cadre collaboratif.
