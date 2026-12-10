# Architecture technique — TechWatch AI

## 1. Présentation

TechWatch AI est une plateforme intelligente de veille
technologique permettant de collecter, analyser, organiser
et exploiter automatiquement des articles issus de flux RSS.

Le projet combine l'intelligence artificielle générative,
une base de données relationnelle, une base vectorielle,
une API REST et une interface web interactive.

## 2. Objectifs

- Collecter des articles provenant de sources RSS.
- Éviter les doublons dans la base de données.
- Résumer et classifier les articles avec Google Gemini.
- Extraire les mots-clés et calculer un score de pertinence.
- Indexer les articles dans ChromaDB.
- Fournir une recherche sémantique.
- Proposer un assistant intelligent fondé sur le RAG.
- Superviser la consommation des services Gemini.
- Préparer un bulletin hebdomadaire pertinent.
- Garantir la persistance des données sous Docker.

## 3. Architecture générale

```mermaid
flowchart TD
    RSS[Sources RSS]
    SCHED[APScheduler]
    COL[Collecteur RSS]
    SQL[(SQLite)]
    PIPE[Pipeline IA]
    GEM[Google Gemini]
    EMB[Service Embeddings]
    CHR[(ChromaDB)]
    RAG[Moteur RAG]
    API[FastAPI]
    UI[Streamlit]
    QUOTA[Protection des quotas]
    REPORT[Preparation du bulletin]
    PDF[Generation PDF]
    SMTP[Envoi SMTP]

    RSS --> COL
    SCHED --> COL
    COL --> SQL
    API --> COL
    API --> PIPE
    SQL --> PIPE
    PIPE --> QUOTA
    QUOTA --> GEM
    PIPE --> SQL
    PIPE --> EMB
    EMB --> QUOTA
    EMB --> CHR
    API --> RAG
    RAG --> CHR
    RAG --> EMB
    RAG --> QUOTA
    UI --> API
    API --> SQL
    API --> CHR
    API --> QUOTA
    SQL --> REPORT
    REPORT -. Integration finale .-> PDF
    PDF -. Integration finale .-> SMTP
```

Le scheduler automatise actuellement la collecte RSS.
L'analyse IA peut être déclenchée par l'API ou par le service
run_automatic_analysis().

Le raccordement automatique de l'analyse IA et du bulletin
hebdomadaire au scheduler reste à finaliser.

## 4. Architecture en couches

| Couche | Technologie | Responsabilité |
|---|---|---|
| Présentation | Streamlit | Interface utilisateur |
| Communication | FastAPI | API REST |
| Validation | Pydantic | Validation des requêtes |
| Métier | Python | Analyse et orchestration |
| Intelligence artificielle | Google Gemini | Génération et embeddings |
| Recherche | LangChain Core | Construction des prompts RAG |
| Persistance relationnelle | SQLite et SQLAlchemy | Articles, analyses et quotas |
| Persistance vectorielle | ChromaDB | Indexation et recherche |
| Collecte | Feedparser | Lecture des flux RSS |
| Automatisation | APScheduler | Planification des tâches |
| Reporting | ReportLab | Génération PDF |
| Messagerie | SMTP | Envoi des rapports |
| Déploiement | Docker Compose | Exécution conteneurisée |
| Qualité | pytest | Tests automatisés |

## 5. Organisation des modules

### backend/collection

Collecte RSS, normalisation des articles et ingestion
dans la base SQLite.

### backend/database

Gestion des articles, des analyses enregistrées,
du catalogue et de l'historique des envois.

### backend/ai

Services Gemini, résumé automatique, classification,
extraction des mots-clés, scoring, embeddings et
protection des quotas.

### backend/rag

Gestion de la collection ChromaDB, recherche
sémantique et génération de réponses contextualisées.

### backend/integration

Orchestration du pipeline IA, analyse automatique,
configuration du bulletin et préparation des articles
éligibles au rapport hebdomadaire.

### backend/api

Exposition des fonctionnalités par des endpoints REST.

### backend/automation

Planification et exécution périodique de la collecte RSS.

### backend/reports

Génération des documents PDF et envoi par SMTP.

### frontend

Application Streamlit, tableau de bord, catalogue RSS,
assistant RAG, recherche sémantique, analyse manuelle
et supervision des quotas.

### tests

Tests unitaires, tests d'intégration et tests de
persistance avec des services externes simulés.

## 6. Architecture des données

### SQLite

SQLite constitue la source principale des données
relationnelles du projet.

| Table | Responsabilité |
|---|---|
| articles | Articles RSS collectés |
| article_analyses | Résumés, catégories, scores et mots-clés |
| sent_articles | Historique des articles envoyés |
| gemini_daily_usage | Compteurs journaliers Gemini |
| gemini_quota_state | Blocages temporaires Gemini |

Le lien d'un article est unique dans SQLite.

Les analyses sont associées aux articles par leur identifiant.

### ChromaDB

ChromaDB conserve les représentations vectorielles
des articles dans la collection techwatch_articles_v1.

Chaque article RSS indexé possède un identifiant
de la forme rss-ID, permettant de retrouver
son article correspondant dans SQLite.

La recherche utilise une distance cosinus entre
l'embedding de la requête et les documents indexés.

## 7. Architecture de déploiement

```mermaid
flowchart TD
    USER[Navigateur local]
    UI[Conteneur Streamlit]
    API[Conteneur FastAPI et Scheduler]
    DATA[(Volume techwatch_data)]
    REPORTS[(Volume techwatch_reports)]
    GEM[API Google Gemini]

    USER -->|Port 8501| UI
    UI -->|127.0.0.1:8000| API
    API --> DATA
    API --> REPORTS
    API --> GEM
```

Docker Compose utilise deux services partageant
le même espace réseau.

Cette architecture conserve la restriction des
opérations IA aux connexions locales directes.

Seul le port Streamlit est publié sur l'hôte,
avec une écoute limitée à 127.0.0.1.

Le backend reste accessible depuis le réseau
partagé des deux services.

### Stockage persistant

| Donnée | Emplacement Docker |
|---|---|
| SQLite | /app/data/techwatch.db |
| ChromaDB | /app/data/chroma_db |
| Rapports | /app/backend/reports/generated |

Les volumes Docker conservent les données lors
de la suppression et de la recréation des conteneurs.

Les données Docker sont indépendantes des
données de l'installation Windows locale.

## 8. Sécurité et robustesse

Les mécanismes implémentés comprennent :

- Validation des données avec Pydantic.
- Restriction des opérations IA aux clients locaux.
- Collecte limitée aux flux RSS configurés.
- Exclusion des secrets du dépôt Git.
- Exclusion des secrets du contexte Docker.
- Budget journalier persistant pour Gemini.
- Réservations atomiques des appels IA.
- Blocage temporaire après une réponse Google 429.
- Vérification du blocage avant chaque appel IA.
- Nouvelles tentatives limitées sur certaines erreurs serveur.
- Gestion explicite des erreurs dans FastAPI et Streamlit.

Les budgets locaux ne représentent pas les quotas
officiels attribués par Google.

La restriction réseau ne remplace pas un système
d'authentification pour un déploiement public.

## 9. Validation technique

Version de référence : ee08862.

Date de validation : 10 décembre 2026.

| Vérification | Résultat |
|---|---|
| Tests automatisés Windows | 281 réussis |
| Tests automatisés Docker Linux | 281 réussis |
| Communication Streamlit - FastAPI | Validée |
| Collecte RSS réelle | 83 articles |
| Liens uniques SQLite | 83 |
| Doublons | 0 |
| Articles analysés et indexés | 1 |
| Score de l'article analysé | 73/100 |
| Recherche sémantique réelle | Validée |
| Assistant RAG réel | Validé avec source |
| Persistance SQLite | Validée |
| Persistance ChromaDB | Validée |
| Persistance des compteurs Gemini | Validée |
| Préparation du bulletin | 1 article éligible |
| Démarrage du scheduler de test | Validé |

Les tests automatisés sont complétés par des
vérifications fonctionnelles réelles sous Docker.

Les résultats ci-dessus constituent un instantané
de validation et non des statistiques permanentes.

## 10. Limites et intégrations restantes

- Connexion du service d'analyse automatique au scheduler.
- Intégration finale du bulletin PDF hebdomadaire.
- Validation de l'envoi SMTP et de son historique.
- Vérification du RAG avec plusieurs articles indexés.
- Validation de l'exécution automatique de bout en bout.

Le projet est actuellement destiné à une utilisation
locale. Une exposition publique nécessiterait notamment
une authentification et une configuration réseau adaptée.

## 11. Conclusion

TechWatch AI repose sur une architecture modulaire
séparant les responsabilités de collecte, d'analyse,
de persistance, de recherche et de présentation.

Cette organisation facilite la maintenance,
les tests, le travail collaboratif et le déploiement
reproductible sous Docker Compose.
