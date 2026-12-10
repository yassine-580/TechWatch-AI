# Référence API REST — TechWatch AI

## 1. Présentation

TechWatch AI expose ses fonctionnalités à travers
une API REST développée avec FastAPI.

Cette API constitue l'intermédiaire entre
l'interface Streamlit et les services du backend.

Elle permet notamment la collecte RSS,
la consultation des articles, leur analyse,
la recherche sémantique, le RAG et la supervision
des ressources Gemini.

Version de référence : ee08862.

## 2. Architecture des communications

```mermaid
flowchart LR
    U[Utilisateur]
    F[Streamlit]
    A[FastAPI]
    S[(SQLite)]
    C[(ChromaDB)]
    G[Google Gemini]
    R[Collecteur RSS]

    U --> F
    F -->|HTTP JSON| A
    A --> S
    A --> C
    A --> G
    A --> R
    A -->|Reponse JSON| F
```

L'interface Streamlit transmet les requêtes
aux endpoints FastAPI.

Le backend orchestre les opérations métier
et retourne des réponses structurées en JSON.

## 3. Organisation des modules

| Fichier | Responsabilité |
|---|---|
| backend/main.py | Application FastAPI principale |
| backend/api/routes.py | Collecte RSS et articles |
| backend/api/ai_routes.py | Analyse, recherche, RAG et quotas |
| frontend/api_client.py | Appels POST et gestion des erreurs |
| frontend/app.py | Interface utilisateur |
| frontend/catalog.py | Consultation du catalogue |
| frontend/dashboard.py | Statistiques vectorielles |
| frontend/quota_dashboard.py | Supervision Gemini |

L'application principale est backend.main:app.

Le module backend.demo_api constitue une application
de démonstration distincte.

## 4. Adresse de l'API

En environnement local :

http://127.0.0.1:8000

Adresse de base des fonctionnalités IA :

http://127.0.0.1:8000/api/ai

La configuration Streamlit utilise la variable
TECHWATCH_API_URL.

Sous Docker, les services backend et frontend
partagent le même espace réseau.

Le frontend peut donc accéder au backend
via 127.0.0.1:8000.

Le port 8000 n'est pas directement publié sur l'hôte
dans la configuration Docker Compose actuelle.

## 5. Documentation interactive

FastAPI génère automatiquement une documentation
OpenAPI à partir des routes et modèles Pydantic.

| Adresse | Fonctionnalité |
|---|---|
| /docs | Interface Swagger UI |
| /redoc | Documentation ReDoc |
| /openapi.json | Description OpenAPI |

Ces adresses sont directement accessibles depuis
l'hôte lorsque FastAPI est lancé localement.

Dans Docker, elles restent internes au réseau
partagé des deux services.

## 6. Inventaire des endpoints

| Méthode | Endpoint | Description |
|---|---|---|
| GET | /health | Vérification du backend |
| POST | /api/ingest | Collecte RSS |
| GET | /api/articles | Articles enregistrés |
| GET | /api/ai/status | État du service IA |
| POST | /api/ai/analyze | Analyse manuelle |
| POST | /api/ai/search | Recherche sémantique |
| POST | /api/ai/chat | Assistant RAG |
| GET | /api/ai/stats | Statistiques ChromaDB |
| POST | /api/ai/process | Traitement du catalogue |
| GET | /api/ai/catalog | Catalogue RSS enrichi |
| GET | /api/ai/quota | État des protections Gemini |

## 7. Vérification du backend

### GET /health

Vérifie que l'application FastAPI répond.

Exemple de réponse :

```json
{
    "status": "ok"
}
```

Cette route est notamment utilisée par le
healthcheck Docker Compose.

Elle ne vérifie pas la disponibilité de Gemini,
de SMTP ou des sources RSS.

## 8. Collecte RSS

### POST /api/ingest

Déclenche la collecte des flux RSS demandés.

Exemple de corps JSON :

```json
{
    "feed_urls": [
        "https://techcrunch.com/feed/",
        "https://www.wired.com/feed/rss",
        "https://www.theverge.com/rss/index.xml"
    ]
}
```

Le champ feed_urls doit contenir au moins
une URL HTTP ou HTTPS valide.

Les flux demandés doivent être autorisés
dans la variable RSS_FEED_URLS.

Exemple de réponse réelle sous Docker :

```json
{
    "collected_count": 80,
    "stored_count": 80
}
```

| Champ | Signification |
|---|---|
| collected_count | Nombre d'articles collectés |
| stored_count | Nombre de nouveaux articles enregistrés |

Le nombre d'articles enregistrés peut être inférieur
au nombre collecté en raison de la déduplication.

### Protection

Une URL absente de la configuration autorisée
entraîne une réponse HTTP 403.

Exemple :

```json
{
    "detail": "Un flux RSS demandé n'est pas configuré."
}
```

Cette restriction limite les destinations
que l'API de collecte peut contacter.

## 9. Consultation des articles

### GET /api/articles

Retourne les articles conservés dans SQLite.

La réponse contient une liste d'objets
comportant les champs suivants :

| Champ | Description |
|---|---|
| id | Identifiant SQLite |
| title | Titre |
| link | Lien original |
| source | Source RSS |
| published | Date de publication |
| content | Contenu RSS |

Certains champs textuels peuvent être nuls.

Cette route ne nécessite aucun appel Gemini.

## 10. État du service IA

### GET /api/ai/status

Retourne un indicateur de disponibilité de la route.

```json
{
    "status": "ok",
    "service": "TechWatch AI"
}
```

Ce statut ne constitue pas une vérification
en direct du fournisseur Gemini.

## 11. Analyse manuelle

### POST /api/ai/analyze

Analyse un article fourni directement
dans le corps de la requête.

Exemple :

```json
{
    "title": "Une innovation en intelligence artificielle",
    "content": "Présentation du contenu technologique."
}
```

### Validation

| Champ | Type | Longueur |
|---|---|---|
| title | Texte | 1 à 500 caractères |
| content | Texte | 1 à 30000 caractères |

Les chaînes contenant uniquement des espaces
sont également refusées.

### Réponse

La réponse contient notamment :

| Champ | Description |
|---|---|
| title | Titre de l'article |
| summary | Résumé automatique |
| category | Catégorie attribuée |
| keywords | Liste des mots-clés |
| score | Score de pertinence |
| score_details | Détails du scoring |

Cette route effectue normalement quatre appels
de génération Gemini.

Elle n'enregistre pas automatiquement
l'article dans le catalogue RSS et
ne réalise pas son indexation vectorielle.

## 12. Recherche sémantique

### POST /api/ai/search

Recherche les documents les plus proches
de la requête dans ChromaDB.

Exemple :

```json
{
    "query": "agents intelligents et intelligence artificielle",
    "limit": 5
}
```

### Validation

| Champ | Contraintes |
|---|---|
| query | 1 à 2000 caractères |
| limit | Entier entre 1 et 10 |
| limit par défaut | 5 |

### Réponse

| Champ | Description |
|---|---|
| query | Requête originale |
| count | Nombre de résultats |
| results | Liste des documents retrouvés |

Chaque document contient :

- id
- title
- category
- url
- content
- distance

La distance correspond à la distance cosinus.

Une valeur plus faible indique une proximité
vectorielle plus élevée.

Cette route nécessite normalement
un appel d'embedding.

## 13. Assistant RAG

### POST /api/ai/chat

Produit une réponse contextualisée
à partir des articles indexés.

Exemple :

```json
{
    "question": "Quelles sont les innovations recentes en IA ?",
    "limit": 3
}
```

### Validation

| Champ | Contraintes |
|---|---|
| question | 1 à 2000 caractères |
| limit | Entier entre 1 et 10 |
| limit par défaut | 3 |

### Réponse

| Champ | Description |
|---|---|
| question | Question originale |
| answer | Réponse générée |
| sources | Sources documentaires retrouvées |

Chaque source contient notamment :

- number
- id
- title
- category
- url
- distance

Le moteur RAG demande à Gemini de citer
les sources dans la réponse.

Les citations doivent néanmoins être
vérifiées par l'utilisateur.

Le fonctionnement nominal avec contexte
nécessite un appel d'embedding et
un appel de génération.

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant F as Streamlit
    participant A as FastAPI
    participant R as RAGEngine
    participant C as ChromaDB
    participant G as Gemini

    U->>F: Question
    F->>A: POST /api/ai/chat
    A->>R: Traiter question
    R->>G: Vectoriser question via EmbeddingService
    G-->>R: Embedding
    R->>C: Rechercher via VectorStore
    C-->>R: Documents pertinents
    R->>G: Question et contexte
    G-->>R: Reponse
    R-->>A: Reponse et sources
    A-->>F: JSON
    F-->>U: Affichage
```

## 14. Statistiques ChromaDB

### GET /api/ai/stats

Retourne les informations relatives
à la collection vectorielle.

| Champ | Description |
|---|---|
| total_articles | Nombre d'articles indexés |
| total_categories | Nombre de catégories distinctes |
| categories | Répartition par catégorie |
| embedding_model | Modèle d'embeddings configuré |
| articles | Métadonnées des documents indexés |

Les objets articles contiennent leur identifiant,
leur titre, leur catégorie et leur URL.

Cette route alimente le tableau de bord Streamlit.

Elle n'effectue aucun appel d'embedding.

## 15. Traitement intelligent du catalogue

### POST /api/ai/process

Déclenche le pipeline d'analyse et d'indexation
des articles RSS conservés dans SQLite.

Le paramètre limit est un paramètre de requête
et non un champ du corps JSON.

Exemple :

POST /api/ai/process?limit=1

La limite maximale est définie
par AI_ANALYSIS_LIMIT.

La valeur par défaut est trois articles.

En l'absence de paramètre limit,
la limite configurée est utilisée.

### Réponse réelle sous Docker

```json
{
    "total_articles": 80,
    "processed": 1,
    "analyzed": 1,
    "indexed": 1,
    "skipped": 0,
    "failed": 0,
    "quota_exceeded": false,
    "quota_operation": null,
    "budget_exceeded": false,
    "budget_operation": null
}
```

Les compteurs permettent de distinguer
les analyses réalisées, les indexations,
les articles ignorés et les échecs.

Un statut HTTP 200 ne garantit pas
que tous les articles ont été traités.

Le client doit également vérifier
les compteurs et les indicateurs
quota_exceeded et budget_exceeded.

Les articles déjà analysés et indexés
sont normalement ignorés.

Une analyse existante peut être réutilisée
si son indexation doit être reprise.

## 16. Catalogue RSS enrichi

### GET /api/ai/catalog

Retourne les articles collectés,
qu'ils soient analysés ou non.

Cette route combine les données RSS
et les analyses conservées dans SQLite.

Exemple de compteurs observés :

```json
{
    "total_articles": 83,
    "analyzed_articles": 1,
    "indexed_articles": 1,
    "pending_articles": 82
}
```

Cet exemple présente uniquement les compteurs.

La réponse complète contient également
une liste articles.

Chaque article comprend notamment :

| Champ | Description |
|---|---|
| id | Identifiant SQLite |
| title | Titre |
| url | Lien original |
| source | Source RSS |
| published | Date de publication |
| content | Contenu RSS |
| analyzed | Présence d'une analyse |
| indexed | État déclaré de l'indexation |
| summary | Résumé |
| category | Catégorie |
| keywords | Mots-clés |
| score | Score de pertinence |

Les champs d'analyse peuvent être absents
de données utiles ou contenir des valeurs nulles
pour les articles non analysés.

La route ne nécessite aucun appel Gemini.

## 17. Supervision des quotas Gemini

### GET /api/ai/quota

Retourne l'état local des budgets
et des blocages temporaires.

Exemple réel après analyse,
recherche sémantique et RAG :

```json
{
    "day": "2026-12-10",
    "timezone": "UTC",
    "operations": {
        "generate_text": {
            "limit": 100,
            "used": 5,
            "remaining": 95
        },
        "embed": {
            "limit": 100,
            "used": 3,
            "remaining": 97
        }
    },
    "cooldown_minutes": 60,
    "cooldown_active": false,
    "blocked_operations": {},
    "budget_exceeded": false,
    "budget_blocked_operations": [],
    "automatic_analysis_available": true
}
```

Les informations proviennent de SQLite
et de la configuration locale.

Aucun appel externe Gemini n'est nécessaire.

automatic_analysis_available indique
si les conditions locales de budget
et de blocage permettent un traitement.

Cette valeur ne garantit pas que Gemini
est disponible ou que le scheduler
exécute effectivement une analyse.

## 18. Codes de réponse HTTP

| Code | Signification |
|---|---|
| 200 | Requête traitée |
| 400 | Paramètre ou contenu invalide |
| 403 | Opération interdite |
| 404 | Route inexistante |
| 422 | Échec de validation FastAPI/Pydantic |
| 429 | Budget local ou quota Gemini atteint |
| 500 | Erreur interne, notamment SQLite sur les routes RSS |
| 503 | Service ou configuration indisponible |

Les codes effectivement retournés
dépendent de la route et du type d'erreur.

Les erreurs de validation Pydantic
peuvent comporter plusieurs détails
dans la réponse JSON.

## 19. Gestion des limitations Gemini

Les endpoints directs d'analyse,
de recherche et de chat distinguent
les budgets locaux et les quotas Gemini.

### Budget local épuisé

HTTP 429 :

```json
{
    "detail": {
        "code": "GEMINI_BUDGET_EXCEEDED",
        "operation": "generate_text",
        "message": "Budget journalier Gemini epuise."
    }
}
```

### Limitation du fournisseur

HTTP 429 :

```json
{
    "detail": {
        "code": "GEMINI_QUOTA_EXCEEDED",
        "operation": "embed",
        "message": "Quota Google Gemini atteint. Reessayez plus tard."
    }
}
```

Un blocage temporaire encore actif
est actuellement représenté par le code
GEMINI_QUOTA_EXCEEDED.

L'heure d'expiration peut être consultée
dans blocked_operations via /api/ai/quota.

Les messages sont adaptés dans Streamlit
par le module frontend/api_client.py.

Le pipeline /api/ai/process utilise
également des indicateurs métier dans
sa réponse HTTP 200.

## 20. Sécurité des endpoints

Les opérations IA coûteuses suivantes
sont réservées aux clients locaux directs :

- POST /api/ai/analyze
- POST /api/ai/search
- POST /api/ai/chat
- POST /api/ai/process

La fonction require_local_ai_client()
contrôle l'adresse IP du client.

Elle refuse notamment :

- Les adresses IP non locales.
- Les requêtes sans client identifiable.
- Les adresses IP invalides.
- Les requêtes contenant certains en-têtes
  de transfert ou de proxy.

Les en-têtes explicitement contrôlés sont :

- forwarded
- x-forwarded-for
- x-real-ip

Cette protection ne constitue pas
un système complet d'authentification.

Les autres routes ne disposent pas
de cette même dépendance de contrôle local.

Dans le déploiement Docker actuel,
le backend écoute sur 127.0.0.1
dans l'espace réseau partagé.

Seul Streamlit est accessible
depuis le port publié sur l'hôte.

Le projet ne doit pas être exposé
directement sur Internet sans adaptation.

## 21. Consommation nominale des endpoints

| Endpoint | Génération | Embeddings |
|---|---:|---:|
| GET /health | 0 | 0 |
| POST /api/ingest | 0 | 0 |
| GET /api/articles | 0 | 0 |
| GET /api/ai/status | 0 | 0 |
| POST /api/ai/analyze | 4 | 0 |
| POST /api/ai/search | 0 | 1 |
| POST /api/ai/chat avec contexte | 1 | 1 |
| GET /api/ai/stats | 0 | 0 |
| POST /api/ai/process pour un article nouveau | 4 | 1 |
| GET /api/ai/catalog | 0 | 0 |
| GET /api/ai/quota | 0 | 0 |

Les valeurs correspondent au fonctionnement
nominal sans erreur ni nouvelle tentative.

## 22. Exemples PowerShell en environnement local

### Vérifier le backend

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/health"
```

### Consulter le catalogue

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/ai/catalog"
```

### Consulter les quotas

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/ai/quota"
```

### Traiter un article

Cette commande peut consommer du quota Gemini.

```powershell
Invoke-RestMethod `
    -Method Post `
    -Uri "http://127.0.0.1:8000/api/ai/process?limit=1"
```

Ces commandes supposent que FastAPI
est lancé directement sur l'hôte.

## 23. Exemples sous Docker

Le port FastAPI n'étant pas publié sur l'hôte,
les requêtes peuvent être exécutées
depuis le conteneur frontend.

### Vérifier le backend

```powershell
docker compose exec -T frontend python -c "import requests; r=requests.get('http://127.0.0.1:8000/health',timeout=10); r.raise_for_status(); print(r.json())"
```

### Consulter les quotas

```powershell
docker compose exec -T frontend python -c "import requests; r=requests.get('http://127.0.0.1:8000/api/ai/quota',timeout=30); r.raise_for_status(); print(r.json())"
```

Ces vérifications ne consomment
aucun appel Gemini.

## 24. Validation réelle de l'API sous Docker

Version de référence : ee08862.

Date : 10 décembre 2026.

| Vérification | Résultat |
|---|---|
| GET /health | HTTP 200 |
| Collecte non autorisée | HTTP 403 |
| Collecte RSS autorisée | HTTP 200 |
| Articles uniques conservés | 83 |
| POST /api/ai/process | HTTP 200 |
| Article analysé et indexé | 1 |
| POST /api/ai/search | HTTP 200 |
| POST /api/ai/chat | HTTP 200 |
| GET /api/ai/catalog | HTTP 200 |
| GET /api/ai/stats | HTTP 200 |
| GET /api/ai/quota | HTTP 200 |
| Cohérence SQLite et ChromaDB | Validée |
| Persistance après recréation | Validée |
| Générations utilisées | 5 |
| Embeddings utilisés | 3 |

La première tentative de collecte RSS
avait retourné HTTP 403.

Après configuration des flux autorisés
dans .env et recréation des conteneurs,
la collecte a réussi sans modification
du mécanisme de sécurité.

## 25. Tests automatisés

Les modules de tests concernés comprennent :

- tests/test_main.py
- tests/test_api_routes.py
- tests/test_ai_routes.py
- tests/test_api_integration.py
- tests/test_quota_api.py
- tests/test_quota_http_errors.py
- tests/test_api_client.py
- tests/test_catalog.py

Les tests vérifient notamment
les réponses HTTP, la validation,
les protections locales, les erreurs Gemini
et les structures de données retournées.

La suite complète de la version de référence
comporte 281 tests réussis sous Windows
et sous Docker Linux.

Les tests automatisés utilisent
des services externes simulés.

Ils sont complétés par les vérifications
fonctionnelles réelles sous Docker.

## 26. Limites et perspectives

- L'API est destinée à une utilisation locale.
- Aucun mécanisme complet d'authentification
  par utilisateur n'est implémenté.
- Le catalogue et les statistiques ne disposent
  pas actuellement d'une pagination côté API.
- Les routes IA sont synchrones et peuvent
  nécessiter des délais de réponse importants.
- Les protections Gemini utilisent des budgets
  locaux et non les véritables quotas Google.
- La validation RAG réelle porte actuellement
  sur un seul article indexé.
- Aucun endpoint de génération PDF ou d'envoi
  SMTP n'est exposé dans l'application principale.
- L'intégration du bulletin hebdomadaire
  au scheduler reste à finaliser.

Des améliorations futures pourraient inclure
une authentification, une pagination serveur,
une gestion des traitements longs,
une version explicite de l'API et des métriques
de performance supplémentaires.

## 27. Conclusion

FastAPI constitue la couche de communication
centrale de TechWatch AI.

L'API sépare l'interface Streamlit
des services de collecte, d'analyse,
de recherche et de persistance.

La validation des requêtes, les protections
locales et la supervision des quotas
améliorent la robustesse du système.

La documentation OpenAPI facilite
les tests, la maintenance et l'intégration
de nouvelles fonctionnalités.
