# TechWatch AI

## Présentation

TechWatch AI est une plateforme locale de veille technologique. Elle collecte
des articles RSS, les conserve dans SQLite, peut les analyser avec Google
Gemini, les indexer dans ChromaDB pour la recherche sémantique et le RAG, et
les présenter dans une interface Streamlit. Des services distincts génèrent
des rapports PDF et peuvent les envoyer par e-mail.

Les modules IA, RAG et Streamlit sont implémentés. Les tests automatisés
simulent les appels aux services externes; ils ne constituent pas une
validation en direct des identifiants, quotas ou disponibilités de Gemini et
SMTP.

## Architecture et flux de données

1. APScheduler déclenche périodiquement la collecte des flux configurés.
   FastAPI démarre et arrête le planificateur avec son cycle de vie.
2. Le collecteur RSS extrait les articles et l'ingestion les enregistre dans
   `techwatch.db`. Le lien est unique; une collecte ne remplace pas les
   articles déjà stockés.
3. Le pipeline d'analyse appelle Gemini pour produire un résumé, une catégorie,
   des mots-clés et un score, puis conserve l'analyse dans SQLite et indexe
   l'article dans ChromaDB avec ses embeddings.
4. Les fonctions de recherche et de chat récupèrent du contexte dans ChromaDB;
   le RAG transmet ce contexte à Gemini pour composer une réponse avec ses
   sources.
5. Streamlit appelle les endpoints FastAPI pour le tableau de bord, le
   catalogue, l'analyse, la recherche sémantique et le chat.
6. Le workflow de bulletin sélectionne les articles éligibles dans SQLite,
   génère un PDF, l'envoie par SMTP et enregistre les articles envoyés après
   confirmation SMTP.

APScheduler planifie la collecte RSS et, si `REPORT_SCHEDULE_ENABLED=true`,
le workflow de bulletin hebdomadaire. Le pipeline IA est déclenché par
l'endpoint `/api/ai/process` ou par le service `run_automatic_analysis()`
appelé explicitement; il n'est pas planifié par APScheduler. Le PDF et l'e-mail
ne sont pas exposés par une route HTTP ou une action Streamlit.

## Technologies

- Python (environnement validé : Python 3.14.3)
- FastAPI, Pydantic et Uvicorn
- `python-dotenv` pour charger la configuration locale
- Feedparser pour la lecture RSS
- SQLAlchemy et SQLite pour les articles et analyses
- APScheduler pour la collecte périodique
- Google Gen AI pour l'analyse, les embeddings et les réponses RAG
- ChromaDB pour l'index vectoriel; LangChain Core pour les prompts
- Streamlit, Requests et Pandas pour l'interface
- ReportLab pour les rapports PDF; `smtplib` et `email.message` pour SMTP
- pytest pour les tests

Les dépendances Python sont épinglées dans [requirements.txt](requirements.txt).

## Organisation du dépôt

```text
TechWatch-AI/
├── backend/
│   ├── ai/                 # Gemini, analyse, embeddings
│   ├── api/                # Routes RSS/articles et routes IA
│   ├── automation/         # Scheduler RSS
│   ├── collection/         # Collecteur RSS et ingestion
│   ├── database/           # SQLite, analyses, catalogue et historique d'envoi
│   ├── integration/        # Pipeline IA et workflow de bulletin
│   ├── rag/                # ChromaDB, recherche et RAG
│   ├── reports/            # Génération PDF et envoi e-mail
│   ├── demo_api.py         # Application de démonstration distincte
│   └── main.py             # Application FastAPI principale
├── frontend/               # Application Streamlit et ses vues
├── tests/                  # Tests automatisés
├── docs/                   # Références API, architecture et bulletins
├── .streamlit/             # Configuration de présentation Streamlit
├── .env.example            # Modèle des variables d'environnement
├── requirements.txt
└── README.md
```

Les données locales incluent `techwatch.db`, le répertoire ChromaDB configuré
et les PDF générés. `backend.demo_api` est une application distincte; les
commandes et endpoints ci-dessous concernent `backend.main:app`.

## Installation

Depuis PowerShell, à la racine du dépôt, créez l'environnement dédié et
installez les dépendances :

```powershell
python -m venv .venv-1
.\.venv-1\Scripts\python.exe -m pip install -r requirements.txt
```

Python 3.14.3 est la version utilisée pour la validation du projet. Si vous
utilisez une autre version, vérifiez la compatibilité des dépendances épinglées.

## Configuration

Créez le fichier local `.env` à partir du modèle :

```powershell
Copy-Item .env.example .env
```

Renseignez dans `.env` les valeurs nécessaires à votre installation. Le
fichier `.env` est ignoré par Git : ne publiez ni ne partagez ses secrets.
L'application charge `.env`, pas `.env.example`.

| Variable | Utilisation |
|---|---|
| `RSS_FEED_URLS` | URL des flux RSS autorisés, séparées par des virgules. Aucun flux n'est configuré par défaut dans le modèle. |
| `RSS_COLLECTION_INTERVAL_MINUTES` | Intervalle positif de collecte; valeur du modèle : `60` minutes. |
| `GEMINI_API_KEY` | Clé d'accès à Google Gemini; ne jamais la partager ni la committer. |
| `GEMINI_MODEL` | Modèle Gemini utilisé pour l'analyse et la génération de texte. |
| `GEMINI_EMBEDDING_MODEL` | Modèle Gemini utilisé pour créer les embeddings. |
| `CHROMA_DB_PATH` | Répertoire de persistance ChromaDB; un chemin relatif est résolu depuis la racine du dépôt. |
| `TECHWATCH_API_URL` | URL de base de l'API IA utilisée par Streamlit; valeur du modèle : `http://127.0.0.1:8000/api/ai`. |
| `AI_ANALYSIS_LIMIT` | Nombre maximal d'articles traités par l'endpoint `/api/ai/process`; valeur du modèle : `3`. |
| `SMTP_HOST` | Hôte du serveur SMTP. |
| `SMTP_PORT` | Port SMTP; valeur du modèle : `587`. |
| `SMTP_SENDER` | Adresse e-mail de l'expéditeur. |
| `SMTP_PASSWORD` | Mot de passe SMTP; ne jamais le partager ni le committer. |
| `SMTP_RECIPIENT` | Adresse e-mail destinataire du rapport. |
| `REPORT_MIN_SCORE` | Score minimal des articles du bulletin; valeur du modèle : `60`. |
| `REPORT_MAX_ARTICLES` | Nombre maximal d'articles; valeur du modèle : `10`. |
| `REPORT_LOOKBACK_DAYS` | Période de sélection; valeur du modèle : `7` jours. |
| `REPORT_EXCLUDE_SENT` | Exclut les articles déjà envoyés; valeur du modèle : `true`. |
| `REPORT_SCHEDULE_ENABLED` | Active l'envoi planifié; valeur du modèle : `false`. |
| `REPORT_SCHEDULE_DAY_OF_WEEK` | Jour d'envoi UTC (`mon`–`sun`); valeur du modèle : `mon`. |
| `REPORT_SCHEDULE_HOUR` | Heure UTC du bulletin; valeur du modèle : `8`. |
| `REPORT_SCHEDULE_MINUTE` | Minute UTC du bulletin; valeur du modèle : `0`. |

Si `RSS_FEED_URLS` est absent ou vide, FastAPI peut démarrer, mais le scheduler
ne planifie pas de collecte. Le premier déclenchement périodique intervient
après l'intervalle configuré. L'endpoint `/api/ingest` n'accepte que des URL
présentes dans la configuration RSS.

Le bulletin hebdomadaire est désactivé par défaut. Pour l'activer, renseignez
`REPORT_SCHEDULE_ENABLED=true` et configurez le serveur SMTP. L'horaire par
défaut est le lundi à 08:00 UTC. Seuls les articles analysés, dans la période
configurée et au score suffisant sont sélectionnés; un rapport vide n'envoie
aucun e-mail. Voir [docs/weekly-reporting.md](docs/weekly-reporting.md).

SQLite est stockée dans `techwatch.db` à la racine du dépôt. Le chemin ChromaDB
par défaut est `data/chroma_db` (résolu depuis la racine). Les rapports PDF
sont générés dans `backend/reports/generated/`.

## Lancement local

Lancez l'API depuis la racine du dépôt :

```powershell
.\.venv-1\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

La documentation interactive FastAPI est disponible à
`http://127.0.0.1:8000/docs`. Le scheduler RSS démarre avec le `lifespan` si
des flux sont configurés et s'arrête à la fermeture de l'application.
APScheduler s'exécute dans le processus FastAPI : en déploiement, utilisez un
seul worker et une seule réplique, sinon chaque processus créerait son propre
planificateur et pourrait déclencher des collectes ou rapports en double.

Dans un second terminal, lancez Streamlit :

```powershell
.\.venv-1\Scripts\python.exe -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8502
```

L'interface est alors accessible à `http://127.0.0.1:8502`. Les endpoints
coûteux d'analyse, de recherche, de chat et de traitement IA sont restreints
aux clients locaux directs. Cette protection ne remplace pas une authentification
pour un déploiement réseau ou derrière un proxy; ne publiez pas l'application
telle quelle sur Internet.

## Endpoints de l'application FastAPI principale

| Méthode et chemin | Fonctionnement |
|---|---|
| `GET /health` | Vérifie que la route santé répond; retourne `{"status": "ok"}` sans tester les services externes. |
| `POST /api/ingest` | Corps JSON `{"feed_urls": ["https://…"]}`. Collecte uniquement des flux configurés et retourne `collected_count` et `stored_count`. |
| `GET /api/articles` | Retourne les articles SQLite (`id`, `title`, `link`, `source`, `published`, `content`). |
| `GET /api/ai/status` | Vérifie que la route de statut répond; ne garantit pas la disponibilité de Gemini. |
| `POST /api/ai/analyze` | Corps JSON `title` et `content`; retourne résumé, catégorie, mots-clés et scores. |
| `POST /api/ai/search` | Corps JSON `query` et `limit` facultatif; retourne les articles les plus proches dans l'index vectoriel. |
| `POST /api/ai/chat` | Corps JSON `question` et `limit` facultatif; retourne une réponse RAG et ses sources. |
| `GET /api/ai/stats` | Retourne les statistiques et articles indexés dans ChromaDB. |
| `POST /api/ai/process` | Paramètre de requête `limit` facultatif; analyse et indexe jusqu'à `AI_ANALYSIS_LIMIT` articles. |
| `GET /api/ai/catalog` | Retourne les articles SQLite et leurs états d'analyse et d'indexation. |

Les champs requis et limites de validation sont visibles dans la documentation
interactive `/docs`. Les routes `/analyze`, `/search`, `/chat` et `/process`
nécessitent un accès local direct. Il n'existe pas d'endpoint de génération PDF
ou d'envoi d'e-mail dans l'application principale.

## Analyse IA et RAG

`ArticleAnalyzer` utilise Gemini pour produire un résumé, une catégorie, des
mots-clés et un score de pertinence. Le pipeline persiste les analyses dans
SQLite, puis indexe les articles dans la collection ChromaDB
`techwatch_articles_v1`. La recherche sémantique utilise les embeddings
configurés; le chat récupère des articles pertinents avant de demander à Gemini
une réponse fondée sur ces sources.

Le frontend fournit un assistant, une recherche sémantique, une analyse
d'article, un tableau de bord et un catalogue RSS. Les appels réels à Gemini
nécessitent une configuration valide et peuvent utiliser des quotas ou
entraîner des coûts. Les tests ne contactent pas Gemini.

## Rapports PDF et e-mails

`generate_pdf_report(articles, output_dir=None)` crée un nouveau fichier PDF
dans `backend/reports/generated/` sans remplacer les rapports existants. Il
utilise la liste d'articles fournie et inclut les métadonnées, un résumé
disponible ou le contenu de l'article.

`send_report_email(pdf_path)` envoie le PDF fourni en pièce jointe via
SMTP/STARTTLS. Le workflow `run_weekly_report()` prépare la sélection, génère
le PDF, l'envoie puis enregistre les articles envoyés. L'appel planifié est
désactivé par défaut et peut être activé avec `REPORT_SCHEDULE_ENABLED`.
L'envoi exige une configuration SMTP valide. Les tests SMTP sont simulés;
aucun e-mail réel n'est envoyé par les tests.

## Tests

Depuis la racine du dépôt, exécutez la suite avec l'interpréteur de
l'environnement du projet :

```powershell
.\.venv-1\Scripts\python.exe -m pytest -q
```

Les tests couvrent notamment les routes FastAPI, le scheduler, la collecte RSS,
SQLite, le pipeline IA/RAG, les rapports PDF et l'envoi SMTP simulé. Ils
utilisent des mocks et des ressources temporaires; ils ne lancent pas de
collecte RSS réelle, d'appel Gemini ou d'envoi d'e-mail. Dernière validation
complète : **171 tests réussis, 0 échoué**; un avertissement de dépréciation
provient de ChromaDB.

## Documentation détaillée

- [Référence de l'API](docs/api.md)
- [Architecture et flux de données](docs/architecture.md)
- [Workflow du bulletin hebdomadaire](docs/weekly-reporting.md)

## Docker et déploiement

Le dépôt ne fournit actuellement aucun `Dockerfile`, fichier Compose ou
`.dockerignore`; l'application n'est donc pas livrée avec un déploiement
conteneur prêt à l'emploi. Pour toute exécution de production, APScheduler
étant intégré au processus FastAPI, utilisez un seul worker et une seule
réplique, sauf si le scheduler est déplacé vers un service dédié. Ne publiez
pas l'API ou Streamlit sur Internet sans ajouter une authentification adaptée.
