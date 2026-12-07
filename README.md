# TechWatch AI

## Présentation

TechWatch-AI est une plateforme de veille technologique. La partie actuellement
documentée fournit la collecte de flux RSS, le stockage SQLite, une API FastAPI,
une collecte périodique optionnelle et la génération de rapports PDF.

## Technologies actuellement utilisées

- Python 3.11 ou plus récent
- Feedparser pour lire les flux RSS
- FastAPI et Pydantic pour l'API
- SQLAlchemy et SQLite pour stocker les articles
- APScheduler pour planifier la collecte
- ReportLab pour générer les rapports PDF
- `smtplib` et `email.message` pour le module d'envoi d'e-mails
- `python-dotenv` pour charger `.env`
- pytest et `httpx2` pour les tests
- Uvicorn pour lancer l'API

Google Gemini, LangChain, ChromaDB/RAG et Streamlit sont prévus ou en
développement; ils ne sont pas présentés ici comme des fonctionnalités
opérationnelles.

## Structure du projet

```text
TechWatch-AI/
├── backend/
│   ├── api/
│   │   └── routes.py
│   ├── automation/
│   │   └── scheduler.py
│   ├── collection/
│   │   ├── rss_collector.py
│   │   └── ingestion_service.py
│   ├── database/
│   │   └── database.py
│   ├── reports/
│   │   ├── pdf_generator.py
│   │   └── email_sender.py
│   └── main.py
├── tests/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

Les répertoires `backend/ai/`, `backend/rag/` et `frontend/` sont réservés aux
fonctionnalités IA, RAG et interface qui ne sont pas encore documentées comme
opérationnelles.

## Prérequis

- Windows avec PowerShell
- Python 3.11 ou plus récent
- Un terminal ouvert à la racine du dépôt

## Installation

Depuis la racine du dépôt, créez puis activez un environnement virtuel :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Installez les dépendances déclarées :

```powershell
python -m pip install -r requirements.txt
```

## Configuration

Copiez le modèle de configuration à la racine du projet :

```powershell
Copy-Item .env.example .env
```

Remplacez les valeurs entre chevrons dans `.env` par vos propres paramètres.
Le fichier `.env` est ignoré par Git; ne partagez pas ses valeurs sensibles.
L'application charge `.env`, pas `.env.example`.

| Variable | Utilisation |
|---|---|
| `RSS_FEED_URLS` | URL des flux RSS à collecter, séparées par des virgules. Aucune URL n'est ajoutée par défaut. |
| `RSS_COLLECTION_INTERVAL_MINUTES` | Intervalle de collecte en minutes; entier strictement positif. Valeur par défaut : `60`. |
| `SMTP_HOST` | Hôte du serveur SMTP. |
| `SMTP_PORT` | Port SMTP, entier entre `1` et `65535`. |
| `SMTP_SENDER` | Adresse de l'expéditeur. |
| `SMTP_PASSWORD` | Mot de passe SMTP. |
| `SMTP_RECIPIENT` | Adresse du destinataire du bulletin. |

Si `RSS_FEED_URLS` est absent ou vide, l'API peut démarrer, mais le scheduler
ne lance pas de collecte périodique. Les paramètres SMTP sont requis lorsque
`send_report_email()` est appelé. L'envoi d'e-mail n'est pas déclenché par une
route API ou par le scheduler.

La base SQLite `techwatch.db` est créée à la racine du projet à l'initialisation.
Les rapports PDF sont enregistrés dans `backend/reports/generated/`.

## Lancement de l'API

Depuis la racine du dépôt, avec l'environnement virtuel activé et `.env`
configuré :

```powershell
python -m uvicorn backend.main:app --reload
```

Le scheduler démarre avec l'application si des flux sont configurés et s'arrête
à la fermeture de l'application.

## Endpoints disponibles

| Méthode et chemin | Fonction |
|---|---|
| `GET /health` | Vérifie que l'API répond; retourne `{"status": "ok"}`. |
| `POST /api/ingest` | Reçoit un objet JSON avec `feed_urls`, collecte les flux et enregistre les nouveaux articles. Au moins une URL HTTP(S) est requise. Retourne `collected_count` et `stored_count`. |
| `GET /api/articles` | Retourne les articles stockés avec leurs champs `id`, `title`, `link`, `source`, `published` et `content`. |

## Rapports PDF et e-mails

Le module PDF récupère les articles de SQLite et écrit des rapports distincts
dans `backend/reports/generated/`. Le module `email_sender` peut générer un
rapport et l'envoyer en pièce jointe lorsque `send_report_email()` est appelé.
Ces fonctions ne sont pas exposées par les endpoints listés ci-dessus; l'envoi
n'est pas automatisé par le scheduler.

## Tests

Depuis la racine du dépôt, exécutez :

```powershell
python -m pytest -q
```

Les tests simulent les flux RSS et SMTP et utilisent une base SQLite temporaire;
ils ne nécessitent pas de collecte réelle ni d'envoi d'e-mail.
