# Déploiement Docker Compose — TechWatch AI

## 1. Présentation

TechWatch AI dispose d'un environnement conteneurisé
permettant d'exécuter le backend FastAPI et le frontend
Streamlit dans un environnement Linux reproductible.

Docker Compose assure l'orchestration des services,
leur démarrage et la persistance des données.

Version de référence : ee08862.

## 2. Objectifs

- Simplifier l'installation du projet.
- Reproduire un environnement Python compatible.
- Réduire les différences entre les environnements.
- Séparer les services backend et frontend.
- Conserver les données après recréation des conteneurs.
- Protéger les paramètres confidentiels.
- Faciliter les tests et les démonstrations.
- Conserver les restrictions réseau du backend.

## 3. Environnement de validation

| Composant | Version ou environnement |
|---|---|
| Système hôte | Windows |
| Virtualisation Linux | WSL 2 |
| Distribution WSL | Ubuntu 24.04 |
| Python local | 3.11.9 |
| Image Docker | python:3.11-slim |
| Docker Engine | 29.1.3 |
| Docker Compose | v2.40.3-desktop.1 |

Ces versions correspondent à l'environnement
utilisé lors de la validation du projet.

Elles ne constituent pas des versions minimales
officiellement exigées.

## 4. Prérequis

Pour utiliser le déploiement Docker, disposer de :

- Git.
- Docker Engine et Docker Compose.
- Docker Desktop avec WSL 2 sous Windows,
  ou un environnement Docker compatible.
- Une connexion Internet.
- Une clé Google Gemini valide pour les opérations IA.
- Des paramètres SMTP valides pour l'envoi des rapports.

Les paramètres SMTP ne sont pas nécessaires
pour utiliser les fonctionnalités de recherche
et d'analyse intelligente.

Vérifier l'installation avec :

```powershell
docker version
docker compose version
```

Sous Windows, vérifier également WSL :

```powershell
wsl --list --verbose
```

## 5. Fichiers de déploiement

| Fichier | Responsabilité |
|---|---|
| Dockerfile | Construction de l'image Python |
| compose.yaml | Configuration des services et volumes |
| .dockerignore | Exclusion des fichiers inutiles ou confidentiels |
| .env.example | Modèle de configuration |
| requirements.txt | Dépendances Python épinglées |
| .streamlit/config.toml | Configuration visuelle de Streamlit |

Les deux services utilisent une image commune
nommée techwatch-ai:local.

## 6. Construction de l'image

Le Dockerfile utilise python:3.11-slim
comme image de base.

Les principales étapes sont :

1. Configuration de l'environnement Python.
2. Définition de /app comme répertoire de travail.
3. Copie du fichier requirements.txt.
4. Installation des dépendances.
5. Vérification des dépendances avec pip check.
6. Copie du backend, du frontend et des tests.
7. Copie de la configuration Streamlit.
8. Création des répertoires nécessaires.
9. Définition de la commande FastAPI par défaut.

Les dépendances sont épinglées afin de limiter
les variations entre les installations.

L'image de base reste toutefois référencée par
un tag, et non par un digest immuable.

La reproductibilité exacte de chaque construction
n'est donc pas garantie.

## 7. Exclusion des fichiers sensibles

Le fichier .dockerignore exclut notamment :

- Le dépôt Git.
- Les environnements virtuels Python.
- Les fichiers .env et leurs variantes.
- Les bases SQLite locales.
- Les données ChromaDB locales.
- Les rapports PDF générés.
- Les caches Python et pytest.
- Certains fichiers de configuration des IDE.

Les secrets et les données personnelles
de l'installation locale ne doivent pas être
incorporés à l'image Docker.

Les dépendances et le code nécessaires
sont copiés explicitement par le Dockerfile.

## 8. Architecture des services

```mermaid
flowchart TD
    USER[Navigateur local]

    subgraph DOCKER[Docker Compose]
        subgraph NET[Espace reseau partage]
            F[Frontend Streamlit]
            B[Backend FastAPI]
            S[APScheduler]
        end

        D[(Volume techwatch_data)]
        R[(Volume techwatch_reports)]

        F -->|127.0.0.1:8000| B
        B --> S
        B --> D
        B --> R
    end

    RSS[Sources RSS]
    G[Google Gemini]
    SMTP[Serveur SMTP]

    USER -->|127.0.0.1:8501| F
    S --> RSS
    B --> G
    B -. Envoi configure .-> SMTP
```

Le raccordement automatique du bulletin
hebdomadaire au scheduler reste à finaliser
dans la version de référence.

## 9. Service backend

Le service backend exécute :

```text
python -m uvicorn backend.main:app --workers 1
```

Uvicorn écoute sur :

127.0.0.1:8000

dans l'espace réseau du conteneur.

Le service backend regroupe notamment :

- L'API FastAPI.
- Les services Gemini.
- Le pipeline d'analyse.
- La gestion SQLite.
- La gestion ChromaDB.
- Le scheduler RSS.
- Les services de reporting.

Les variables confidentielles sont chargées
depuis le fichier .env à l'exécution.

## 10. Service frontend

Le service frontend exécute Streamlit
à partir du fichier frontend/app.py.

Streamlit écoute sur le port 8501
dans l'espace réseau partagé.

Le frontend utilise l'adresse :

http://127.0.0.1:8000/api/ai

pour communiquer avec FastAPI.

Le frontend ne reçoit pas directement
le fichier .env contenant la clé Gemini
et les identifiants SMTP.

Les opérations utilisant ces secrets
sont réalisées par le backend.

## 11. Configuration réseau

Les deux services utilisent un espace
réseau partagé.

Le frontend est configuré avec :

```yaml
network_mode: "service:backend"
```

Cette configuration permet au frontend
de contacter FastAPI via l'adresse loopback.

Elle conserve la compatibilité avec
la restriction locale des routes IA.

Le port publié sur l'hôte est :

```yaml
ports:
  - "127.0.0.1:8501:8501"
```

Cette publication est définie dans
le service backend, propriétaire
de l'espace réseau partagé.

Le port 8000 de FastAPI n'est pas
directement publié sur l'hôte.

## 12. Healthcheck et démarrage

Le backend possède un contrôle de santé
fondé sur la route GET /health.

| Paramètre | Valeur |
|---|---|
| Intervalle | 15 secondes |
| Timeout | 10 secondes |
| Nombre de tentatives | 5 |
| Période de démarrage | 30 secondes |

Le frontend dépend du backend avec
la condition service_healthy.

Cette configuration permet de démarrer
Streamlit après la validation du backend.

```mermaid
sequenceDiagram
    participant D as Docker Compose
    participant B as Backend
    participant H as Healthcheck
    participant F as Frontend

    D->>B: Demarrer FastAPI
    H->>B: GET /health
    B-->>H: HTTP 200
    H-->>D: Backend healthy
    D->>F: Demarrer Streamlit
    F->>B: Requetes API
    B-->>F: Reponses JSON
```

Le healthcheck vérifie la réponse HTTP
du backend, mais pas la disponibilité
de tous les services externes.

Le frontend ne possède pas encore
son propre healthcheck dans cette version.

## 13. Volumes persistants

Docker Compose utilise deux volumes nommés.

### Volume techwatch_data

Ce volume est monté dans :

/app/data

Il contient notamment :

| Donnée | Chemin |
|---|---|
| SQLite | /app/data/techwatch.db |
| ChromaDB | /app/data/chroma_db |

SQLite conserve les articles, les analyses,
l'historique des envois, les budgets Gemini
et les blocages temporaires.

ChromaDB conserve les documents indexés
et leurs représentations vectorielles.

### Volume techwatch_reports

Ce volume est monté dans :

/app/backend/reports/generated

Il est destiné aux rapports PDF générés.

Les volumes restent disponibles après
une commande docker compose down
sans option de suppression des volumes.

## 14. Configuration du chemin SQLite

Le module backend/database/database.py
accepte la variable SQLITE_DB_PATH.

En l'absence de configuration, SQLite
utilise techwatch.db à la racine du projet.

Un chemin relatif est résolu
depuis la racine du dépôt.

Un chemin absolu peut également
être fourni.

Docker Compose impose le chemin :

SQLITE_DB_PATH=/app/data/techwatch.db

Cette configuration garantit que la base
est placée dans le volume persistant.

Le répertoire parent est créé si nécessaire.

## 15. Installation du projet

Cloner le dépôt :

```powershell
git clone https://github.com/yassine-580/TechWatch-AI.git
cd TechWatch-AI
```

Pour reproduire la version Docker validée,
utiliser le commit de référence dans
une nouvelle branche locale :

```powershell
git fetch origin
git switch -c reproduction-docker ee08862
```

Cette commande est destinée à une
nouvelle installation.

Elle ne doit pas remplacer une branche
de développement contenant des modifications.

## 16. Configuration initiale

Depuis la racine du projet,
créer .env si le fichier n'existe pas :

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Ouvrir le fichier dans un éditeur :

```powershell
notepad .env
```

Renseigner les paramètres nécessaires.

### Intelligence artificielle

| Variable | Exemple ou valeur |
|---|---|
| GEMINI_API_KEY | Clé personnelle confidentielle |
| GEMINI_MODEL | gemini-3.5-flash-lite |
| GEMINI_EMBEDDING_MODEL | gemini-embedding-001 |

La disponibilité des modèles dépend
du fournisseur et du compte utilisé.

### Collecte RSS

| Variable | Valeur |
|---|---|
| RSS_FEED_URLS | Liste des flux autorisés |
| RSS_COLLECTION_INTERVAL_MINUTES | 60 |

Exemple de configuration :

```dotenv
RSS_FEED_URLS=https://techcrunch.com/feed/,https://www.wired.com/feed/rss,https://www.theverge.com/rss/index.xml
RSS_COLLECTION_INTERVAL_MINUTES=60
```

Sans flux configuré, le scheduler RSS
ne planifie pas de collecte.

### Protection Gemini

```dotenv
GEMINI_DAILY_GENERATION_BUDGET=100
GEMINI_DAILY_EMBEDDING_BUDGET=100
GEMINI_QUOTA_COOLDOWN_MINUTES=60
AI_ANALYSIS_LIMIT=3
```

### Bulletin hebdomadaire

```dotenv
REPORT_MIN_SCORE=60
REPORT_MAX_ARTICLES=10
REPORT_LOOKBACK_DAYS=7
REPORT_EXCLUDE_SENT=true
```

### Configuration SMTP

| Variable | Utilisation |
|---|---|
| SMTP_HOST | Serveur SMTP |
| SMTP_PORT | Port, généralement 587 |
| SMTP_SENDER | Adresse expéditrice |
| SMTP_PASSWORD | Identifiant secret ou mot de passe |
| SMTP_RECIPIENT | Adresse destinataire |

Ne jamais publier le contenu réel
du fichier .env.

## 17. Construction et démarrage

Vérifier la syntaxe de la configuration :

```powershell
docker compose config --quiet
```

Construire l'image et démarrer les services :

```powershell
docker compose up -d --build
```

Vérifier leur état :

```powershell
docker compose ps
```

Le backend doit devenir healthy.

Le frontend doit être en cours d'exécution.

Ouvrir l'application :

```powershell
Start-Process "http://127.0.0.1:8501"
```

L'interface Streamlit est alors disponible
dans le navigateur local.

## 18. Consultation des journaux

Consulter les derniers journaux :

```powershell
docker compose logs --tail=50 backend
docker compose logs --tail=50 frontend
```

Suivre les journaux du backend :

```powershell
docker compose logs -f backend
```

Utiliser Ctrl+C pour quitter le suivi.

Cela n'arrête pas les conteneurs.

Vérifier les journaux avant de les partager
afin d'éviter toute divulgation de secrets.

## 19. Vérification de la communication

Exécuter une requête de santé depuis
le conteneur frontend :

```powershell
docker compose exec -T frontend python -c "import requests; r=requests.get('http://127.0.0.1:8000/health',timeout=10); r.raise_for_status(); print(r.status_code,r.json())"
```

Résultat attendu :

```text
200 {'status': 'ok'}
```

Consulter les quotas locaux :

```powershell
docker compose exec -T frontend python -c "import requests; r=requests.get('http://127.0.0.1:8000/api/ai/quota',timeout=30); r.raise_for_status(); print(r.json())"
```

Ces vérifications ne consomment
aucun appel Gemini.

## 20. Collecte RSS manuelle

Les flux demandés doivent être présents
dans RSS_FEED_URLS.

Exemple depuis PowerShell :

```powershell
@"
import requests

response = requests.post(
    'http://127.0.0.1:8000/api/ingest',
    json={
        'feed_urls': [
            'https://techcrunch.com/feed/',
            'https://www.wired.com/feed/rss',
            'https://www.theverge.com/rss/index.xml'
        ]
    },
    timeout=120
)

print(response.status_code)
print(response.json())
response.raise_for_status()
"@ | docker compose exec -T frontend python -
```

Cette commande enregistre les nouveaux
articles dans SQLite.

Une nouvelle collecte n'insère pas
les liens déjà présents.

## 21. Analyse intelligente sous Docker

Lancer le traitement d'un seul article :

```powershell
docker compose exec -T frontend python -c "import requests; r=requests.post('http://127.0.0.1:8000/api/ai/process',params={'limit':1},timeout=240); print(r.status_code,r.json()); r.raise_for_status()"
```

Cette commande peut consommer
quatre appels de génération
et un appel d'embedding.

Le résultat doit être vérifié,
notamment les compteurs failed,
quota_exceeded et budget_exceeded.

Un statut HTTP 200 ne garantit pas
à lui seul qu'un article a été analysé.

Les résultats sont visibles
dans le catalogue Streamlit.

## 22. Exécution des tests

Exécuter la suite automatisée
dans un conteneur temporaire :

```powershell
docker compose run --rm --no-deps backend python -m pytest -q
```

La suite utilise des simulations
et des ressources temporaires
pour les services externes testés.

Pour éviter toute interaction accidentelle
avec les volumes de l'application,
il est préférable d'utiliser directement
l'image avec des chemins de test indépendants :

```powershell
docker run --rm techwatch-ai:local python -m pytest -q
```

Résultat de référence :

```text
281 passed
```

Le nombre de tests peut évoluer
avec les prochaines contributions.

## 23. Arrêt et redémarrage

Arrêter temporairement les services :

```powershell
docker compose stop
```

Redémarrer les services arrêtés :

```powershell
docker compose start
```

Supprimer les conteneurs sans supprimer
les volumes nommés :

```powershell
docker compose down
```

Recréer les services :

```powershell
docker compose up -d
```

Les données persistantes sont conservées.

## 24. Modification de la configuration

Après une modification de .env,
recréer les conteneurs afin de charger
les nouvelles variables d'environnement :

```powershell
docker compose down
docker compose up -d
```

Après une modification du code,
reconstruire l'image :

```powershell
docker compose down
docker compose up -d --build
```

Le code source est intégré à l'image.

Il n'est pas monté comme un répertoire
de développement avec rechargement automatique.

## 25. Protection des volumes

Lister les volumes Docker :

```powershell
docker volume ls
```

Pour le nom de projet techwatch-ai,
les volumes observés sont :

- techwatch-ai_techwatch_data
- techwatch-ai_techwatch_reports

Le préfixe peut varier selon le nom
du projet Compose.

Attention :

La commande docker compose down -v
supprime les volumes associés au projet.

Elle peut entraîner la perte des articles,
des analyses, des embeddings, des quotas
et des rapports stockés dans ces volumes.

Ne pas utiliser cette option pour
un redémarrage normal.

La persistance des volumes ne remplace
pas une véritable stratégie de sauvegarde.

## 26. Données Windows et Docker

Les données de l'installation Windows
et les données Docker sont indépendantes.

Le fichier techwatch.db local
n'est pas automatiquement transféré
dans le volume Docker.

Le répertoire ChromaDB local
n'est pas automatiquement transféré non plus.

Une première installation Docker
peut donc afficher un catalogue vide.

Une migration des données nécessiterait
une procédure dédiée et une vérification
de la cohérence des deux bases.

## 27. Dépannage

| Problème | Vérification ou solution |
|---|---|
| Docker indisponible | Vérifier Docker Desktop ou Docker Engine |
| Backend unhealthy | Consulter les journaux du backend |
| Frontend inaccessible | Vérifier le port 8501 et les conteneurs |
| API inaccessible depuis Windows | Comportement normal pour le port 8000 non publié |
| Collecte HTTP 403 | Vérifier les flux autorisés dans RSS_FEED_URLS |
| Catalogue vide | Configurer les flux et lancer une collecte |
| Gemini HTTP 429 | Vérifier les budgets et le cooldown |
| Variables non actualisées | Recréer les conteneurs |
| Code non actualisé | Reconstruire l'image |
| Port 8501 occupé | Arrêter le service concurrent ou adapter le port publié |

Les erreurs Gemini ne nécessitent pas
systématiquement un redémarrage.

Le budget local et le cooldown
sont enregistrés dans SQLite.

Un redémarrage ne réinitialise pas
ces protections.

## 28. Validation réelle du déploiement

Date : 10 décembre 2026.

Version : ee08862.

| Vérification | Résultat |
|---|---|
| Construction de l'image | Réussie |
| Vérification pip check | Réussie |
| Tests Windows | 281 réussis |
| Tests Docker Linux | 281 réussis |
| Backend healthy | Oui |
| Frontend opérationnel | Oui |
| Communication HTTP | Validée |
| Collecte RSS | 83 articles uniques |
| Doublons SQLite | 0 |
| Analyse Gemini réelle | Réussie |
| Indexation ChromaDB | Réussie |
| Recherche sémantique | Réussie |
| Assistant RAG | Réussi avec source |
| Préparation du bulletin | 1 article sélectionné |
| Persistance des données | Validée |
| Démarrage du scheduler de test | Validé |

## 29. Validation de la persistance réelle

Les conteneurs ont été supprimés
et recréés sans suppression des volumes.

Les résultats observés sont :

| Donnée | Avant | Après |
|---|---:|---:|
| Articles SQLite | 83 | 83 |
| Articles analysés | 1 | 1 |
| Articles indexés | 1 | 1 |
| Articles en attente | 82 | 82 |
| Score de pertinence | 73 | 73 |
| Générations utilisées | 5 | 5 |
| Embeddings utilisés | 3 | 3 |

Le résumé et les mots-clés
étaient toujours disponibles.

Le document rss-1 était toujours présent
dans la collection ChromaDB.

Un fichier témoin a également été conservé
après recréation des conteneurs.

La génération et la persistance d'un véritable
bulletin PDF hebdomadaire restent à valider
après l'intégration finale du reporting.

## 30. Sécurité et limites

Le déploiement actuel est destiné
à une utilisation locale.

Les mécanismes présents comprennent :

- Exclusion des secrets de l'image.
- Configuration confidentielle côté backend.
- Publication locale du port Streamlit.
- Backend non publié directement.
- Restriction des opérations IA.
- Contrôle des flux RSS autorisés.
- Budgets Gemini persistants.

Les limites actuelles comprennent :

- Absence d'authentification complète.
- Absence de configuration HTTPS.
- Exécution des conteneurs avec l'utilisateur
  par défaut de l'image, qui est root.
- Présence des dépendances de test dans l'image.
- Absence de healthcheck dédié au frontend.
- Absence de limites explicites de ressources.
- Absence de sauvegarde automatique des volumes.
- Absence de garantie de haute disponibilité.
- Absence de coordination distribuée du scheduler.

Cette configuration ne constitue pas
un déploiement de production sécurisé.

## 31. Améliorations possibles

- Utiliser un utilisateur non privilégié.
- Séparer les dépendances de production et de test.
- Ajouter des contrôles de santé supplémentaires.
- Mettre en place des sauvegardes régulières.
- Ajouter une gestion dédiée des secrets.
- Définir des limites CPU et mémoire.
- Automatiser les constructions et les tests.
- Épingler les images par digest.
- Ajouter une authentification pour un accès distant.

## 32. Conclusion

Docker Compose simplifie le déploiement
et la reproduction de TechWatch AI.

La séparation du frontend et du backend,
le réseau partagé et les volumes persistants
permettent de conserver les fonctionnalités
et les protections de l'application.

La validation sous Windows et Docker Linux,
complétée par des essais réels de collecte,
d'analyse et de recherche, confirme
le fonctionnement du déploiement local.

L'intégration finale du bulletin hebdomadaire
reste une étape distincte.
