
# Architecture de TechWatch AI

TechWatch AI est une application locale composée d'un frontend Streamlit et d'une API FastAPI. Les deux partagent les modules backend, mais le frontend ne lance pas directement la collecte, le traitement IA ou l'envoi d'e-mail.

## Vue d'ensemble

```mermaid
flowchart LR
    RSS[Flux RSS configurés] --> SCHED[APScheduler dans le cycle de vie FastAPI]
    SCHED --> COLLECT[Collecteur RSS]
    SCHED --> WEEKLY[Bulletin hebdomadaire optionnel]
    INGEST[POST /api/ingest] --> COLLECT
    COLLECT --> STORE[Service d'ingestion et déduplication]
    STORE --> SQL[(SQLite : articles)]

    SQL --> PIPE[Pipeline d'analyse]
    PIPE --> GEM[Gemini : résumé, catégorie, mots-clés, score]
    GEM --> ANALYSIS[(SQLite : article_analyses)]
    PIPE --> EMB[Gemini : embeddings]
    EMB --> CHROMA[(ChromaDB)]

    USER[Utilisateur] --> UI[Streamlit]
    UI --> API[FastAPI]
    API --> SQL
    API --> CHROMA
    CHROMA --> RAG[Moteur RAG]
    RAG --> GEM
    GEM --> RAG
    RAG --> API
    API --> UI

    SQL --> CATALOG[Catalogue de rapports]
    CATALOG --> WEEKLY
    WEEKLY --> PDF[Générateur ReportLab]
    PDF --> PDFOUT[backend/reports/generated/]
    PDFOUT --> MAIL[Service SMTP/STARTTLS]
    MAIL --> RECIP[Destinataire configuré]
```

## Composants et flux

### Frontend Streamlit

`frontend/app.py` fournit la navigation entre tableau de bord, catalogue, assistant, recherche sémantique et analyse d'article. Il utilise `requests` pour appeler les routes `/api/ai/stats`, `/api/ai/catalog`, `/api/ai/chat`, `/api/ai/search` et `/api/ai/analyze`. Il n'expose pas de commande d'ingestion, de pipeline, d'export PDF ou d'envoi d'e-mail.

### Backend FastAPI

`backend/main.py` assemble les routes de `backend/api/routes.py` et `backend/api/ai_routes.py`. Son cycle de vie démarre puis arrête APScheduler. Les opérations IA coûteuses sont réservées aux connexions locales directes ; cette vérification ne constitue pas une authentification pour un déploiement réseau ou derrière un proxy.

### SQLite et ingestion RSS

`backend/collection/rss_collector.py` lit les flux configurés. `ingestion_service.py` transmet les articles au stockage SQLite, qui déduplique sur l'URL. `backend/database/database.py` définit les tables `articles` et `article_analyses`. Le chemin de SQLite est actuellement codé dans le module à la racine du dépôt (`techwatch.db`), et n'est pas configurable par variable d'environnement.

APScheduler planifie la collecte RSS et peut aussi lancer le bulletin hebdomadaire si `REPORT_SCHEDULE_ENABLED=true`. Sans flux RSS et sans bulletin activé, il ne démarre pas. La première collecte planifiée survient après l'intervalle indiqué. `POST /api/ingest` peut également déclencher une collecte, mais uniquement pour des URLs qui figurent déjà dans la configuration.

### Analyse, embeddings et index vectoriel

`ArticlePipeline` lit les articles SQLite, demande à Gemini un résumé, une catégorie, des mots-clés et un score, enregistre ces résultats, puis crée les embeddings et indexe les documents dans ChromaDB. La route `/api/ai/process` lance le pipeline à la demande ; APScheduler ne planifie pas ce traitement.

`VectorStore` conserve les documents, métadonnées et embeddings dans ChromaDB, sous `CHROMA_DB_PATH` ou `data/chroma_db`. Recherche et chat utilisent les embeddings. Le chat passe les résultats récupérés au moteur RAG, qui compose une réponse avec Gemini et retourne les références disponibles.

### Rapports PDF et e-mail

`run_weekly_report()` sélectionne les articles selon la période, le score minimal et l'historique d'envoi. `generate_pdf_report(articles, output_dir=None)` reçoit explicitement la sélection et crée un PDF ReportLab dans `backend/reports/generated/`.

Le document inclut les métadonnées utiles de chaque article : titre, source, date de publication, catégorie, score et lien. Lorsqu'un résumé est disponible, il est affiché en priorité ; sinon, le contenu de l'article est utilisé. Les mots-clés ne sont pas inclus dans le bulletin. Les rapports générés ne sont pas servis par une route FastAPI.

`send_report_email(pdf_path)` joint le PDF fourni et l'envoie via SMTP avec STARTTLS et validation TLS standard. Le workflow hebdomadaire marque les articles comme envoyés seulement après succès SMTP. L'activation de l'envoi planifié est explicite et désactivée par défaut ; aucune route HTTP ou action Streamlit ne déclenche l'envoi.

## Exécution et persistance

- Exécuter les commandes depuis la racine du dépôt, afin que les imports `backend.*` et les chemins relatifs aient le contexte attendu.
- SQLite est située dans `techwatch.db` ; ChromaDB est située dans `data/chroma_db` par défaut.
- Les rapports sont écrits dans `backend/reports/generated/` et ne font pas l'objet d'un nettoyage automatique.
- Les accès à Gemini, aux flux RSS et à SMTP nécessitent une configuration et peuvent contacter des services externes lorsqu'une opération correspondante est lancée.
- Les tests automatisés utilisent des ressources temporaires et des simulations pour ces intégrations.

## Conteneurisation

Le dépôt ne contient pas de Dockerfile, de fichier Compose ou de `.dockerignore`. La section « Docker et déploiement » du [README](../README.md) décrit cette limite et les contraintes de mono-worker pour APScheduler. Aucune configuration Docker n'est fournie.
