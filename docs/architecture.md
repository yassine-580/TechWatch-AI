# Architecture technique - TechWatch AI

## 1. Presentation

TechWatch AI est une plateforme intelligente de veille
technologique permettant de collecter, analyser, organiser
et exploiter des articles issus de flux RSS.

Le projet combine intelligence artificielle generative,
persistance relationnelle et vectorielle, recherche
semantique, API REST, interface web et reporting automatise.

Cette documentation decrit la version en cours d'integration
sur la branche feature/final-release.

## 2. Objectifs

- Collecter automatiquement les articles RSS.
- Eviter les doublons dans SQLite.
- Generer des resumes avec Google Gemini.
- Classifier les articles.
- Extraire les mots-cles.
- Calculer un score de pertinence.
- Indexer les articles dans ChromaDB.
- Fournir une recherche semantique.
- Proposer un assistant intelligent RAG.
- Superviser les budgets et blocages Gemini.
- Generer un bulletin hebdomadaire PDF.
- Envoyer le bulletin par SMTP.
- Conserver un historique persistant des envois.
- Faciliter le deploiement avec Docker Compose.

## 3. Architecture generale

```mermaid
flowchart TD
    RSS[Sources RSS]
    SCHED[APScheduler]
    COL[Collecteur RSS]
    SQL[(SQLite)]
    PIPE[Pipeline IA]
    AUTO[Analyse automatique]
    GEM[Google Gemini]
    EMB[Service Embeddings]
    VECTOR[VectorStore]
    CHR[(ChromaDB)]
    RAG[Moteur RAG]
    API[FastAPI]
    UI[Streamlit]
    QUOTA[Protection des quotas]
    WEEKLY[Workflow hebdomadaire]
    REPORT[Selection des articles]
    PDF[Generation PDF]
    SMTP[Envoi SMTP]
    HISTORY[Historique des envois]

    RSS --> COL
    SCHED --> COL
    COL --> SQL
    API --> COL
    API --> PIPE
    AUTO --> PIPE
    SQL --> PIPE
    PIPE --> QUOTA
    QUOTA --> GEM
    PIPE --> SQL
    PIPE --> VECTOR
    VECTOR --> EMB
    EMB --> QUOTA
    VECTOR --> CHR
    API --> RAG
    RAG --> VECTOR
    RAG --> QUOTA
    UI --> API
    API --> SQL
    API --> CHR
    API --> QUOTA
    SCHED --> WEEKLY
    WEEKLY --> REPORT
    SQL --> REPORT
    REPORT --> PDF
    PDF --> SMTP
    SMTP -->|Succes SMTP| HISTORY
    HISTORY --> SQL
    COL -->|Si IA activee| AUTO
```

Le scheduler automatise la collecte RSS et peut
declencher le bulletin hebdomadaire lorsque cette
fonctionnalite est explicitement activee.

Le pipeline IA peut etre declenche par l'API ou
par le service run_automatic_analysis().

Son raccordement automatique au scheduler est
implemente avec une activation configurable.

## 4. Architecture en couches

| Couche | Technologie | Responsabilite |
|---|---|---|
| Presentation | Streamlit | Interface utilisateur |
| Communication | FastAPI | API REST |
| Validation | Pydantic | Validation des requetes |
| Metier | Python | Analyse et orchestration |
| Intelligence artificielle | Google Gemini | Generation et embeddings |
| RAG | LangChain Core | Construction des prompts |
| Persistance relationnelle | SQLite et SQLAlchemy | Articles, analyses et quotas |
| Persistance vectorielle | ChromaDB | Indexation et recherche |
| Collecte | Feedparser | Lecture des flux RSS |
| Automatisation | APScheduler | Planification des taches |
| Reporting | ReportLab | Generation PDF |
| Messagerie | SMTP et STARTTLS | Envoi des rapports |
| Deploiement | Docker Compose | Conteneurisation |
| Qualite | pytest | Tests automatises |

## 5. Organisation des modules

### backend/collection

Collecte RSS, normalisation des articles et ingestion
dans la base SQLite.

### backend/database

Gestion des articles, des analyses, du catalogue et
de l'historique persistant des articles envoyes.

### backend/ai

Generation Gemini, resume, classification, mots-cles,
scoring, embeddings et protection des quotas.

### backend/rag

Gestion de ChromaDB, recherche semantique et
generation de reponses contextualisees.

### backend/integration

Orchestration du pipeline IA, analyse automatique,
configuration du reporting, selection des articles
et execution du bulletin hebdomadaire.

### backend/api

Exposition des fonctionnalites par des endpoints REST.

### backend/automation

Planification de la collecte RSS et du bulletin
hebdomadaire optionnel.

### backend/reports

Generation PDF et envoi des rapports par SMTP.

### frontend

Application Streamlit, tableau de bord, catalogue RSS,
assistant RAG, recherche semantique, analyse manuelle,
client HTTP et supervision des quotas Gemini.

### tests

Tests unitaires, tests d'integration, tests de
persistance et tests de l'interface Streamlit.

## 6. Architecture des donnees

### 6.1. SQLite

SQLite constitue la source principale des donnees
relationnelles du projet.

| Table | Responsabilite |
|---|---|
| articles | Articles RSS collectes |
| article_analyses | Resumes, categories, scores et mots-cles |
| sent_articles | Historique des articles envoyes |
| gemini_daily_usage | Compteurs journaliers Gemini |
| gemini_quota_state | Blocages temporaires Gemini |

Le lien d'un article est unique.

Les analyses et les historiques sont associes aux
articles par leurs identifiants.

Le chemin de SQLite peut etre configure avec
SQLITE_DB_PATH.

Par defaut, le fichier techwatch.db est situe
a la racine du projet.

### 6.2. ChromaDB

ChromaDB conserve les documents, les metadonnees et
les representations vectorielles des articles dans
la collection techwatch_articles_v1.

Les articles RSS indexes utilisent des identifiants
de la forme rss-ID.

La recherche utilise la distance cosinus entre
les embeddings de la requete et ceux des documents.

Le chemin de stockage est configurable avec
CHROMA_DB_PATH.

## 7. Architecture du frontend

```mermaid
flowchart TD
    USER[Utilisateur]
    APP[Application Streamlit]
    ENV[Configuration frontend]
    CLIENT[Client API partage]
    ERRORS[Gestion des erreurs HTTP]
    DASH[Tableau de bord]
    CACHE[Cache statistiques 60 secondes]
    QUOTA[Supervision Gemini]
    CATALOG[Catalogue RSS]
    API[FastAPI]

    USER --> APP
    APP --> ENV
    APP --> CLIENT
    APP --> DASH
    APP --> CATALOG
    CLIENT --> ERRORS
    CLIENT --> API
    DASH --> CACHE
    CACHE -->|GET stats| API
    DASH --> QUOTA
    QUOTA -->|GET quota| API
    CATALOG -->|GET catalog| API
```

Le frontend permet de naviguer entre cinq pages :

- Tableau de bord.
- Catalogue RSS.
- Assistant IA.
- Recherche semantique.
- Analyse intelligente d'un article.

Les requetes POST sont centralisees dans api_client.py.

Le client gere notamment les erreurs HTTP 429,
les budgets locaux Gemini, les quotas Google,
les erreurs de connexion, les timeouts et les
reponses JSON invalides.

Les statistiques ChromaDB sont mises en cache
pendant 60 secondes.

Un bouton permet leur actualisation explicite.

Les compteurs Gemini sont recuperes sans utiliser
ce cache afin de disposer de valeurs actualisees
lors des reexecutions du tableau de bord.

Les reponses JSON, les scores, les liens externes
et les donnees d'affichage font l'objet de validations.

Le frontend ne declenche pas directement l'envoi SMTP.

## 8. Architecture du reporting hebdomadaire

### 8.1. Configuration

| Variable | Valeur par defaut |
|---|---|
| REPORT_MIN_SCORE | 60 |
| REPORT_MAX_ARTICLES | 10 |
| REPORT_LOOKBACK_DAYS | 7 |
| REPORT_EXCLUDE_SENT | true |
| REPORT_SCHEDULE_ENABLED | false |
| REPORT_SCHEDULE_DAY_OF_WEEK | mon |
| REPORT_SCHEDULE_HOUR | 8 |
| REPORT_SCHEDULE_MINUTE | 0 |

Le bulletin planifie est desactive par defaut.

Lorsqu'il est active avec les valeurs par defaut,
il est planifie le lundi a 08:00 UTC.

### 8.2. Workflow hebdomadaire

```mermaid
flowchart TD
    START[Declenchement hebdomadaire]
    LOCK[Verrou exclusif]
    SELECT[prepare_report_data]
    CHECK{Articles eligibles}
    EMPTY[Aucun PDF ni email]
    PDF[Generation PDF]
    SMTP[Envoi SMTP]
    SUCCESS{Succes SMTP}
    HISTORY[Enregistrement SQLite]
    END[Bulletin termine]
    ERROR[Erreur sans historisation]

    START --> LOCK
    LOCK --> SELECT
    SELECT --> CHECK
    CHECK -->|Non| EMPTY
    CHECK -->|Oui| PDF
    PDF --> SMTP
    SMTP --> SUCCESS
    SUCCESS -->|Oui| HISTORY
    SUCCESS -->|Non| ERROR
    HISTORY --> END
```

Le workflow run_weekly_report() orchestre la
selection, la generation PDF, l'envoi SMTP
et l'historisation des articles.

La selection conserve uniquement les articles
analyses, respectant le score minimal et la
periode de publication configuree.

Les articles deja envoyes sont exclus lorsque
REPORT_EXCLUDE_SENT est active.

Le classement est effectue par score decroissant,
puis par identifiant decroissant.

Le bulletin contient au maximum dix articles.

La preparation des donnees ne necessite aucun
appel Gemini supplementaire.

Le contenu RSS brut n'est pas automatiquement
transmis au generateur du bulletin.

### 8.3. Generation PDF et envoi SMTP

Le generateur PDF recoit explicitement la selection
des articles a inclure dans le rapport.

Le module SMTP transmet le fichier PDF au
destinataire configure.

L'historique SQLite est mis a jour seulement
apres le succes de l'operation SMTP.

L'acceptation SMTP ne garantit pas la livraison
effective dans la boite de reception.

### 8.4. Concurrence et limites

Le workflow utilise un verrou local au processus
ainsi qu'un verrou fichier compatible Windows
et Linux pour serialiser les executions
concurrentes partageant le meme chemin SQLite.

La generation PDF, l'envoi SMTP et l'historisation
SQLite ne constituent pas une transaction atomique.

Une interruption apres acceptation SMTP mais
avant validation de l'historique peut provoquer
un nouvel envoi lors d'un prochain cycle.

## 9. Architecture de deploiement

```mermaid
flowchart TD
    USER[Navigateur local]
    UI[Conteneur Streamlit]
    API[Conteneur FastAPI et Scheduler]
    DATA[(Volume techwatch_data)]
    REPORTS[(Volume techwatch_reports)]
    GEM[API Google Gemini]
    SMTP[Serveur SMTP]
    RSS[Flux RSS]

    USER -->|Port 8501| UI
    UI -->|127.0.0.1:8000| API
    API --> DATA
    API --> REPORTS
    API --> GEM
    API --> SMTP
    API --> RSS
```

Docker Compose utilise deux services partageant
le meme espace reseau.

Cette architecture conserve la restriction
des operations IA aux connexions locales directes.

Seul le port Streamlit est publie sur l'hote,
avec une ecoute limitee a 127.0.0.1.

Le backend reste accessible depuis l'espace
reseau partage des deux services.

### Stockage persistant

| Donnee | Emplacement Docker |
|---|---|
| SQLite | /app/data/techwatch.db |
| ChromaDB | /app/data/chroma_db |
| Rapports | /app/backend/reports/generated |

Les volumes nommes permettent la conservation
des donnees lors de la recreation des conteneurs.

Les donnees Docker sont independantes des
donnees de l'installation Windows locale.

Le backend doit fonctionner avec un seul
processus scheduler dans cette configuration.

## 10. Securite et robustesse

Les mecanismes du projet comprennent :

- Validation des requetes avec Pydantic.
- Restriction des operations IA aux clients locaux.
- Collecte limitee aux flux RSS configures.
- Exclusion des secrets du depot Git.
- Exclusion des secrets du contexte Docker.
- Budgets journaliers Gemini persistants.
- Reservations atomiques des appels IA.
- Blocage temporaire apres une erreur Google 429.
- Verification du blocage avant les appels IA.
- Nouvelles tentatives limitees sur certaines erreurs.
- Gestion des erreurs FastAPI et Streamlit.
- Validation des reponses JSON du frontend.
- Verification des identifiants des articles.
- Historisation apres succes SMTP.
- Verrouillage des executions du bulletin.

Les budgets locaux ne representent pas les
quotas officiels attribues par Google Gemini.

La restriction reseau ne constitue pas un
systeme complet d'authentification.

## 11. Validation technique

### 11.1. Version Docker initiale

Version de reference : ee08862.

Date de validation : 10 decembre 2026.

| Verification | Resultat |
|---|---|
| Tests automatises Windows | 281 reussis |
| Tests automatises Docker Linux | 281 reussis |
| Communication Streamlit - FastAPI | Validee |
| Collecte RSS reelle | 83 articles |
| Liens uniques SQLite | 83 |
| Doublons | 0 |
| Articles analyses et indexes | 1 |
| Score de l'article analyse | 73/100 |
| Recherche semantique reelle | Validee |
| Assistant RAG reel | Valide avec source |
| Persistance SQLite | Validee |
| Persistance des identifiants ChromaDB | Validee |
| Persistance des compteurs Gemini | Validee |
| Preparation du bulletin | 1 article eligible |
| Demarrage du scheduler de test | Valide |

Ces resultats concernent une version anterieure
a l'integration du reporting hebdomadaire.

### 11.2. Validation intermediaire de l'integration

Branche : feature/final-release.

| Suite | Resultat |
|---|---|
| Client API | 10 tests reussis |
| Frontend combine | 41 tests reussis |
| Configuration et selection du reporting | 67 tests reussis |
| Reporting et historique SQLite | 90 tests reussis |

Certaines suites se recouvrent.

Ces nombres ne doivent donc pas etre additionnes
pour determiner le nombre total de tests du projet.

La suite complete est validee sous Windows.
La validation Docker reste a effectuer.

## 12. Travaux et validations restants

- Finaliser la fusion de la documentation.
- Executer l'ensemble des tests automatises.
- Valider le cycle IA planifie en conditions reelles.
- Valider le workflow PDF et SMTP combine.
- Verifier les comportements apres redemarrage.
- Valider le deploiement Docker final.
- Actualiser les autres documents techniques.
- Effectuer la revue commune des contributions.
- Preparer la Pull Request vers develop.

## 13. Documentation complementaire

- [Pipeline IA](ai_pipeline.md)
- [Architecture RAG](rag.md)
- [Protection des quotas](quota_management.md)
- [Reference API](api_reference.md)
- [Documentation API complementaire](api.md)
- [Reporting hebdomadaire](weekly-reporting.md)
- [Deploiement Docker](docker_deployment.md)
- [Tests](testing.md)
- [Diagrammes UML](uml.md)
- [Contributions](contributions.md)

Les documents complementaires issus des deux
branches doivent encore etre harmonises avec
la version finale apres validation.

## 14. Conclusion

TechWatch AI repose sur une architecture modulaire
separant les responsabilites de collecte, analyse,
persistance, recherche, presentation et reporting.

Cette organisation facilite le travail collaboratif,
les tests, la maintenance et le deploiement
reproductible avec Docker Compose.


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



## Architecture de l'analyse automatique planifiee

```mermaid
flowchart TD
    SCHED[APScheduler]
    RSS[Collecte RSS]
    SQL[(SQLite)]
    ENABLED{Analyse IA activee}
    COOLDOWN{Cooldown actif}
    BUDGET{Budget disponible}
    PIPE[Pipeline IA]
    INDEX[(ChromaDB)]
    END[Fin du cycle]

    SCHED --> RSS
    RSS --> SQL
    SQL --> ENABLED
    ENABLED -->|Non| END
    ENABLED -->|Oui| COOLDOWN
    COOLDOWN -->|Oui| END
    COOLDOWN -->|Non| BUDGET
    BUDGET -->|Non| END
    BUDGET -->|Oui| PIPE
    PIPE --> SQL
    PIPE --> INDEX
    PIPE --> END
```

Le parametre AI_AUTO_ANALYSIS_ENABLED controle
le declenchement automatique du traitement IA.

Sa valeur par defaut est false.

Le scheduler reutilise le service
run_automatic_analysis() sans dupliquer les
mecanismes de protection Gemini.

La collecte et l'analyse sont executees dans
la meme tache periodique RSS.

Le parametre max_instances=1 limite les
executions simultanees de cette tache au
sein du meme scheduler.

Une erreur IA est journalisee sans annuler
les resultats de la collecte deja terminee.

Le bulletin hebdomadaire utilise une tache
independante. Il peut donc selectionner les
analyses deja enregistrees pendant un cycle IA.

### Validation Windows

- Version de reference : 85ccf3b.
- Tests de reference : 363.
- Tests supplementaires : 30.
- Suite complete : 393 tests reussis.
- Echecs : 0.
- Duree : 44.13 secondes.

Les tests utilisent des dependances simulees
pour les appels aux services externes.

La validation Docker finale reste a effectuer.


See [Automatic AI analysis](automatic_analysis.md).

## Single-process vector storage architecture

The supported embedded ChromaDB architecture requires one
backend worker and one backend replica.

FastAPI request handlers and APScheduler background jobs
share the same Python process.

The scheduler is started and stopped through the FastAPI
lifespan. Its operational messages are configured at INFO
level during application startup.

Direct cross-process writes to the active persistent
ChromaDB directory are outside the supported architecture.

A successful same-process integration experiment validated
immediate indexing, semantic search, and RAG retrieval
without restarting the backend.

See [Vector consistency and runtime hardening](vector_consistency.md)
for the detailed experimental evidence and limitations.
