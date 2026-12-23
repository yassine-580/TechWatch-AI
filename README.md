# TechWatch AI

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-REST-009688)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B)
![Gemini](https://img.shields.io/badge/Google-Gemini-4285F4)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector%20Database-purple)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![Reference tests](https://img.shields.io/badge/Reference%20tests-281%20passed-brightgreen)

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

## Etat de la version

La branche `feature/final-release` combine
les contributions des deux membres.

- Version de depart : `0e51555`.
- Contribution reporting : `28f028f`.
- Ancetre commun : `25356e0`.

La validation finale est en cours.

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
- Cache des statistiques pendant 60 secondes.
- Actualisation manuelle des statistiques.
- Validation des reponses JSON.
- Gestion centralisee des erreurs HTTP.
- Validation des scores et des liens externes.

### Robustesse

- Validation des requêtes.
- Restriction des opérations IA aux clients locaux directs.
- Budget journalier persistant.
- Réservations atomiques des appels Gemini.
- Cooldown persistant après limitation du fournisseur.
- Gestion des erreurs HTTP.
- Reprise de l'indexation des articles.

### Reporting

- Selection des articles pertinents.
- Periode glissante configurable.
- Maximum absolu de dix articles.
- Historique persistant des envois.
- Exclusion des articles deja envoyes.
- Generation PDF.
- Envoi SMTP.
- Planification hebdomadaire optionnelle.
- Verrouillage des executions concurrentes.
- Historisation apres succes SMTP.

Le workflow hebdomadaire est integre dans le code.
Sa validation complete reste a effectuer.

### Déploiement

- Dockerfile.
- Docker Compose.
- Services backend et frontend distincts.
- Contrôle de santé du backend.
- Volumes persistants SQLite et ChromaDB.
- Volume destiné aux rapports PDF.

## Architecture generale

```mermaid
flowchart TD
    RSS[Sources RSS]
    SCHED[APScheduler]
    COL[Collecte RSS]
    SQL[(SQLite)]
    PIPE[Pipeline IA]
    AUTO[Analyse automatique]
    QUOTA[Protection Gemini]
    GEM[Google Gemini]
    VECTOR[VectorStore]
    CHR[(ChromaDB)]
    RAG[Moteur RAG]
    API[FastAPI]
    UI[Streamlit]
    WEEKLY[Workflow hebdomadaire]
    REPORT[Selection des articles]
    PDF[Generation PDF]
    SMTP[Envoi SMTP]
    HISTORY[Historique des envois]

    RSS --> COL
    SCHED --> COL
    COL --> SQL
    UI --> API
    API --> COL
    API --> PIPE
    API --> RAG
    API --> SQL
    API --> CHR
    API --> QUOTA
    SQL --> PIPE
    PIPE --> QUOTA
    QUOTA --> GEM
    PIPE --> SQL
    PIPE --> VECTOR
    VECTOR --> CHR
    VECTOR --> QUOTA
    RAG --> VECTOR
    RAG --> QUOTA
    SCHED --> WEEKLY
    COL -->|Si IA activee| AUTO
    AUTO --> PIPE
    SQL --> REPORT
    WEEKLY --> REPORT
    REPORT --> PDF
    PDF --> SMTP
    SMTP -->|Succes SMTP| HISTORY
    HISTORY --> SQL
```

APScheduler planifie la collecte RSS et le bulletin
hebdomadaire optionnel.

FastAPI gere le cycle de vie du scheduler.

Le pipeline IA est raccorde au scheduler.
Son activation reste explicite et configurable.

Utiliser un seul worker et une seule replique.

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
|   +-- api_errors.py
|   +-- frontend_env.py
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
|   +-- api.md
|   +-- weekly-reporting.md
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

### 1. Cloner le depot

```powershell
git clone https://github.com/yassine-580/TechWatch-AI.git
cd TechWatch-AI
```

Apres publication de la branche combinee :

```powershell
git fetch origin
git switch feature/final-release
```

Avant publication, utiliser le depot local
contenant la branche d'integration.

Le commit ee08862 correspond a la validation
Docker historique avant la fusion du reporting.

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
| AI_AUTO_ANALYSIS_ENABLED | false |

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
| REPORT_SCHEDULE_ENABLED | false |
| REPORT_SCHEDULE_DAY_OF_WEEK | mon |
| REPORT_SCHEDULE_HOUR | 8 |
| REPORT_SCHEDULE_MINUTE | 0 |

Le bulletin est desactive par defaut.
Son horaire par defaut est le lundi a 08:00 UTC.

Configurer SMTP avant toute activation reelle.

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
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --workers 1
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

Le service `prepare_report_data()` selectionne
les articles analyses selon leur score,
leur date de publication et leur historique.

Configuration par defaut :

- Score minimal : 60/100.
- Periode glissante : sept jours.
- Maximum : dix articles.
- Exclusion des articles deja envoyes.
- Tri par score puis identifiant decroissants.

Aucun appel Gemini supplementaire.

Le service `run_weekly_report()` orchestre :

1. Acquisition d'un verrou exclusif.
2. Selection des articles eligibles.
3. Generation du PDF.
4. Envoi SMTP avec piece jointe.
5. Historisation des articles dans SQLite.

Un bulletin vide ne genere aucun PDF ni email.

Le contenu RSS brut est exclu de la selection
transmise au generateur PDF.

Les rapports sont conserves dans
`backend/reports/generated/`.

La planification est controlee par
`REPORT_SCHEDULE_ENABLED`.

Aucune route HTTP ni action Streamlit ne
declenche directement l'envoi SMTP.

L'historisation intervient apres acceptation SMTP.

Les insertions dans sent_articles sont idempotentes.

Un verrou processus et un verrou fichier limitent
les executions concurrentes partageant la meme base.

SMTP et SQLite ne constituent pas une transaction
atomique. Une interruption entre ces operations
peut provoquer un nouvel envoi.

L'acceptation SMTP ne garantit pas la livraison
effective dans la boite de reception.

Voir [Reporting hebdomadaire](docs/weekly-reporting.md).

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

### Validation intermediaire

Branche : feature/final-release.

| Suite | Resultat |
|---|---|
| Client API | 10 tests reussis |
| Frontend combine | 41 tests reussis |
| Configuration et selection | 67 tests reussis |
| Reporting et persistance SQLite | 90 tests reussis |
| Syntaxe Python globale | Validee |

Les 281 tests historiques concernent ee08862.

Les suites intermediaires se recouvrent et
ne doivent pas etre additionnees.

La suite complete combinee est validee sous Windows.

Les tests simules ne valident pas la disponibilite
reelle des services Gemini et SMTP.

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
| [API complementaire](docs/api.md) | Reference API |
| [Reporting hebdomadaire](docs/weekly-reporting.md) | PDF et SMTP |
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

### Integrations et validations restantes

- Reexecuter la suite pytest apres les prochaines modifications.
- Valider le cycle IA planifie en conditions reelles.
- Valider le workflow PDF et SMTP.
- Verifier l'historique apres envoi.
- Evaluer le RAG avec plusieurs articles.
- Revalider Docker Compose.
- Harmoniser les documents techniques.
- Effectuer une revue commune des contributions.
- Publier feature/final-release.
- Preparer la Pull Request vers develop.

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


### Validation complete Windows

Date : 10 decembre 2026.

| Indicateur | Resultat |
|---|---|
| Branche | feature/final-release |
| Python | 3.11.9 |
| pytest | 9.2.0 |
| Tests collectes | 363 |
| Tests reussis | 363 |
| Tests echoues | 0 |
| Taux de reussite | 100 % |
| Duree | 43.54 secondes |
| Conflits Git restants | 0 |

La suite complete de la version combinee
est validee sous Windows.

La validation Docker Linux de cette version
reste a effectuer.

Les tests simules ne constituent pas une
validation reelle de la livraison SMTP.



## Automatisation du pipeline IA

Le scheduler peut declencher automatiquement
le pipeline IA apres une collecte RSS reussie.

### Configuration

```dotenv
AI_AUTO_ANALYSIS_ENABLED=false
AI_ANALYSIS_LIMIT=3
```

L'analyse automatique est desactivee par defaut.

Pour l'activer, definir AI_AUTO_ANALYSIS_ENABLED=true
dans la configuration locale, puis redemarrer
les services apres validation.

### Deroulement du cycle

1. Collecte des flux RSS autorises.
2. Enregistrement et deduplication dans SQLite.
3. Verification de l'activation automatique.
4. Verification du cooldown Gemini.
5. Verification des budgets journaliers.
6. Analyse des articles en attente.
7. Enregistrement des analyses.
8. Indexation dans ChromaDB.

Une collecte sans nouvel article peut toujours
declencher le traitement des articles en attente.

Une erreur de collecte empeche le declenchement IA.

Une erreur IA ne supprime pas les articles collectes.

Le bulletin hebdomadaire conserve sa propre
planification independante.

### Validation de l'automatisation

| Verification | Resultat |
|---|---|
| Tests de reference | 363 |
| Nouveaux tests de configuration | 18 |
| Nouveaux tests du scheduler IA | 12 |
| Total de tests collectes | 393 |
| Tests reussis sous Windows | 393 |
| Tests echoues | 0 |
| Duree | 44.13 secondes |

La validation Docker de cette version et les essais
periodiques reels restent a effectuer.


See [Automatic AI analysis](docs/automatic_analysis.md).

## Runtime consistency and deployment constraints

TechWatch AI uses a single Uvicorn worker for its embedded
persistent ChromaDB deployment.

The FastAPI API and APScheduler share the same backend
process. Independent processes must not write to the same
active vector database directory.

The supplied Dockerfile and Docker Compose configuration
explicitly enforce `--workers 1`.

Gemini budget availability does not indicate that
scheduled AI analysis is enabled.

See [Vector consistency and runtime hardening](docs/vector_consistency.md)
for experimental results, regression tests, operational
constraints, and recovery procedures.

### Runtime hardening validation

The updated regression suite was validated on December 10, 2026.

| Environment | Python | Passed | Failed | Duration |
|---|---|---:|---:|---:|
| Windows | 3.11.9 | 401 | 0 | 40.60 s |
| Docker Linux | 3.11.18 | 401 | 0 | 57.51 s |

The eight additional regression tests cover same-process
vector consistency and the FastAPI scheduler lifecycle.

An isolated Docker runtime validation also confirmed
scheduler startup and shutdown logging and a clean
container exit with code 0.

See [Vector consistency and runtime hardening](docs/vector_consistency.md)
for the complete experimental results and limitations.

## Scheduled weekly reporting validation

The weekly reporting workflow was validated through the
real FastAPI lifespan and APScheduler execution engine.

The integration test uses temporary SQLite storage,
synthetic articles, real PDF generation, and a mocked
SMTP transport.

The complete regression suite was executed twice in
each environment on December 10, 2026.

| Environment | Run | Passed | Failed | Duration |
|---|---:|---:|---:|---:|
| Windows | 1 | 402 | 0 | 55.03 s |
| Windows | 2 | 402 | 0 | 58.45 s |
| Docker Linux | 1 | 402 | 0 | 61.34 s |
| Docker Linux | 2 | 402 | 0 | 51.08 s |

The targeted reporting and scheduler suite also passed
138 tests in 23.40 seconds.

See [Weekly reporting](docs/weekly-reporting.md) for
the validation procedure and remaining limitations.

## Machine Learning and Human-in-the-Loop

TechWatch AI includes independently trained local classifiers
based on TF-IDF and Logistic Regression.

- Trained models V1 and V2
- Training and evaluation scripts
- Classification metrics and confusion matrices
- Human-in-the-Loop annotation dashboard

See the [Machine Learning documentation](machine_learning/README.md)
for installation, local prediction and annotation instructions.

The V3 model and hybrid ML/Gemini production integration
remain planned improvements.

## Machine Learning

TechWatch AI integre trois modeles locaux de classification
des articles technologiques, accessibles depuis Streamlit
et FastAPI, sans consommation du quota Gemini.

[Documentation et evaluation Machine Learning](docs/MACHINE_LEARNING.md)
