# Référence de l'API FastAPI

Cette référence décrit l'application principale `backend.main:app`. Son préfixe IA est `/api/ai` ; les routes d'ingestion et d'articles utilisent `/api`. La documentation OpenAPI interactive est disponible sur `/docs` lorsque l'API locale est démarrée.

## Accès et erreurs générales

Les routes `/api/ai/analyze`, `/api/ai/search`, `/api/ai/chat` et `/api/ai/process` exigent un client local direct. Les adresses distantes et les requêtes portant des en-têtes de proxy (`Forwarded`, `X-Forwarded-For`, `X-Real-IP`) reçoivent `403`. Cette restriction ne remplace pas une authentification pour un déploiement réseau.

FastAPI utilise `{"detail": ...}` pour les erreurs HTTP. Les erreurs de validation Pydantic retournent `422` avec un tableau `detail`.

## Routes système et articles

### `GET /health`

Vérifie que l'application répond ; ne teste pas Gemini, SQLite, ChromaDB ou SMTP.

Réponse `200` :

```json
{"status": "ok"}
```

### `POST /api/ingest`

Collecte les URL RSS demandées, à condition qu'elles soient déjà présentes dans `RSS_FEED_URLS`. Cette requête contacte les flux configurés.

Corps :

```json
{"feed_urls": ["https://feeds.example.invalid/rss"]}
```

`feed_urls` est une liste non vide d'URL HTTP(S). Réponse `200` :

```json
{"collected_count": 12, "stored_count": 8}
```

Erreurs principales : `403` URL non configurée ; `422` corps ou URL invalide ; `500` échec d'enregistrement SQLite ; `503` configuration RSS invalide.

### `GET /api/articles`

Retourne les articles SQLite, du plus ancien au plus récent. La réponse `200` est un tableau d'objets contenant `id` (entier), `title` (chaîne ou `null`), `link` (chaîne), `source`, `published` et `content` (chaîne ou `null`). `500` signale un échec de lecture SQLite.

## Routes IA

### `GET /api/ai/status`

Retourne `{"status":"ok","service":"TechWatch AI"}`. Cette route confirme seulement que la route répond ; elle ne teste pas Gemini.

### `GET /api/ai/stats`

Retourne les statistiques de la collection ChromaDB :

```json
{
  "total_articles": 2,
  "total_categories": 1,
  "categories": {
    "Cybersécurité": 2
  },
  "embedding_model": "gemini-embedding-001",
  "articles": [
    {
      "id": "rss-1",
      "title": "Article synthétique 1",
      "category": "Cybersécurité",
      "url": "https://example.invalid/article-1"
    },
    {
      "id": "rss-2",
      "title": "Article synthétique 2",
      "category": "Cybersécurité",
      "url": "https://example.invalid/article-2"
    }
  ]
}
```

`total_articles` correspond au nombre d'articles récupérés dans la collection. `total_categories` correspond au nombre de catégories distinctes. `categories` contient le nombre d'articles par catégorie, et `articles` contient les articles récupérés avec leurs métadonnées.

Sans collection existante, la route retourne des compteurs et une liste vides. `503` indique une indisponibilité des statistiques/du stockage vectoriel.

### `GET /api/ai/catalog`

Retourne le catalogue SQLite et les états d'analyse/indexation. La réponse contient `total_articles`, `analyzed_articles`, `indexed_articles`, `pending_articles` et `articles`. Chaque article expose `id`, `title`, `url`, `source`, `published`, `content`, `analyzed`, `indexed`, `summary`, `category`, `keywords` et `score`. Une analyse absente est représentée par des valeurs nulles ou une liste vide. `503` indique une indisponibilité du catalogue.

### `POST /api/ai/analyze`

Demande à Gemini d'analyser un article.

Corps :

```json
{"title": "Titre synthétique", "content": "Contenu synthétique de l'article."}
```

`title` contient de 1 à 500 caractères et `content` de 1 à 30 000 caractères. Réponse réussie : `title`, `summary`, `category`, `keywords`, `score` (0–100) et `score_details` (`technology`, `importance`, `innovation`, `professional`, `total`). Erreurs : `400` titre ou contenu vide après suppression des espaces ; `403` client non local ; `422` validation ou longueur ; `503` service IA indisponible.

Le corps de l'analyse est borné à 24 000 caractères avant son traitement par les composants Gemini, même si l'API accepte jusqu'à 30 000 caractères.

### `POST /api/ai/search`

Recherche des articles proches dans ChromaDB et crée un embedding de la requête.

Corps :

```json
{"query": "sécurité des modèles", "limit": 5}
```

`query` contient de 1 à 2 000 caractères ; `limit` est facultatif et compris entre 1 et 10 (défaut `5`). Réponse : `query`, `count` et `results`. Chaque résultat peut contenir `id`, `title`, `category`, `url`, `content` et `distance`. Erreurs : `400` requête blanche ; `403` client non local ; `422` validation ; `503` recherche indisponible.

### `POST /api/ai/chat`

Récupère du contexte depuis ChromaDB, puis demande une réponse RAG à Gemini.

Corps :

```json
{"question": "Quels risques ressortent des articles ?", "limit": 3}
```

`question` contient de 1 à 2 000 caractères ; `limit` est facultatif et compris entre 1 et 10 (défaut `3`). La réponse contient `question`, `answer` et `sources`. Sans source valide, `sources` est vide et une réponse l'indique. Une source inclut `number`, `id`, `title`, `category`, `url` et `distance`. Erreurs : `400` question blanche ; `403` client non local ; `422` validation ; `503` assistant indisponible.

### `POST /api/ai/process`

Traite des articles SQLite à la demande ; cette opération peut contacter Gemini. `limit` est un paramètre de requête facultatif. Sans valeur, la limite provient de `AI_ANALYSIS_LIMIT` (défaut `3`) ; la configuration accepte `1` à `100`.

La réponse contient `total_articles`, `processed`, `analyzed`, `indexed`, `skipped` et `failed`. Erreurs : `400` limite hors plage configurée ; `403` client non local ; `422` paramètre non entier ; `503` configuration ou pipeline indisponible.

## Routes absentes

L'application principale n'a pas de route PDF, d'envoi SMTP, ni d'ingestion déclenchée depuis Streamlit. PDF et e-mail sont des fonctions/services Python séparés, décrits dans [l'architecture](architecture.md).
