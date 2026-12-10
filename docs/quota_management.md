# Protection des quotas Gemini — TechWatch AI

## 1. Présentation

TechWatch AI dépend des services Google Gemini
pour la génération de texte et les embeddings.

Ces services peuvent être soumis à des limitations
de fréquence, de consommation et de disponibilité.

Une consommation non contrôlée peut entraîner
des erreurs HTTP 429, des interruptions de traitement
et des appels externes inutiles.

Le projet implémente deux mécanismes complémentaires :

- Un budget journalier persistant.
- Un mécanisme de blocage temporaire de type Circuit Breaker.

Ces protections s'appliquent aux opérations manuelles
et automatiques utilisant les services Gemini du projet.

## 2. Objectifs

- Contrôler la consommation des appels IA.
- Éviter les appels répétés pendant un blocage.
- Limiter les risques d'épuisement des quotas.
- Conserver les compteurs après redémarrage.
- Séparer la génération des embeddings.
- Protéger les accès concurrents au budget.
- Informer l'utilisateur depuis Streamlit.
- Permettre une reprise automatique après expiration
  du blocage, lors du prochain appel autorisé.

## 3. Organisation des modules

| Fichier | Responsabilité |
|---|---|
| backend/ai/quota_budget.py | Gestion du budget journalier |
| backend/ai/quota_guard.py | Gestion des blocages temporaires |
| backend/ai/exceptions.py | Exceptions spécifiques |
| backend/ai/gemini.py | Génération de texte protégée |
| backend/ai/embeddings.py | Embeddings protégés |
| backend/integration/pipeline.py | Arrêt contrôlé du traitement |
| backend/integration/automatic_analysis.py | Vérification préalable |
| backend/api/ai_routes.py | Supervision et erreurs HTTP |
| frontend/quota_dashboard.py | Affichage des budgets |
| frontend/api_client.py | Gestion des erreurs API |

## 4. Configuration

Les paramètres suivants sont configurables dans .env.

| Variable | Valeur par défaut |
|---|---:|
| GEMINI_DAILY_GENERATION_BUDGET | 100 |
| GEMINI_DAILY_EMBEDDING_BUDGET | 100 |
| GEMINI_QUOTA_COOLDOWN_MINUTES | 60 |
| AI_ANALYSIS_LIMIT | 3 |

Les budgets journaliers acceptent des valeurs
comprises entre 1 et 1000000.

La durée du cooldown doit être comprise
entre 1 et 1440 minutes.

AI_ANALYSIS_LIMIT accepte une valeur
comprise entre 1 et 100 articles.

Ces paramètres représentent des limites locales
définies par TechWatch AI.

Ils ne correspondent pas nécessairement
aux quotas officiels attribués par Google.

## 5. Séparation des opérations

Le système distingue deux opérations principales.

### generate_text

Cette opération concerne notamment :

- Le résumé automatique.
- La classification.
- L'extraction des mots-clés.
- Le scoring.
- La génération des réponses RAG.

### embed

Cette opération concerne notamment :

- L'indexation des articles.
- La vectorisation des recherches.
- La vectorisation des questions RAG.

Chaque opération possède son propre budget
et son propre état de blocage.

Un blocage de génération n'interdit donc pas
nécessairement une opération d'embedding manuelle.

Le service d'analyse automatique applique toutefois
une stratégie plus conservatrice lorsqu'une opération
est bloquée ou que son budget est épuisé.

## 6. Budget journalier persistant

Le module quota_budget.py conserve l'utilisation
journalière dans SQLite.

La table gemini_daily_usage possède les champs :

| Champ | Description |
|---|---|
| day | Date de référence UTC |
| operation | Type d'opération |
| calls | Nombre de réservations effectuées |

La clé primaire combine day et operation.

Cette organisation permet de maintenir
des compteurs indépendants pour chaque journée
et chaque type d'opération.

Le changement de journée est déterminé en UTC.

Une nouvelle journée utilise une nouvelle clé
dans la table, sans dépendre d'un redémarrage
de l'application.

Les anciennes lignes ne sont pas automatiquement
supprimées par ce mécanisme.

## 7. Réservation atomique

Avant chaque appel externe autorisé,
le service réserve une unité du budget correspondant.

La fonction reserve_call() utilise une opération
SQLite conditionnelle de type INSERT ON CONFLICT.

Si aucune ligne n'existe pour la journée
et l'opération, un premier appel est enregistré.

Si la ligne existe, le compteur est incrémenté
uniquement lorsque la limite n'est pas atteinte.

Le résultat de l'opération permet de déterminer
si la réservation est acceptée ou refusée.

```mermaid
flowchart TD
    A[Demande de reservation]
    B[Identifier jour UTC et operation]
    C[Lire limite configuree]
    D[Insertion ou mise a jour atomique]
    E{Reservation acceptee ?}
    F[Valider transaction SQLite]
    G[Autoriser appel Gemini]
    H[Lever GeminiBudgetExceeded]

    A --> B
    B --> C
    C --> D
    D --> E
    E -->|Oui| F
    F --> G
    E -->|Non| H
```

Cette approche évite une simple lecture suivie
d'une mise à jour non protégée, qui pourrait
autoriser trop d'appels simultanés.

Le budget est réservé avant l'appel externe.

Une tentative échouée peut donc consommer
une unité du budget.

Les compteurs représentent les tentatives
réservées par l'application, et non uniquement
les réponses réussies du fournisseur.

Les réservations ne sont pas remboursées
automatiquement après un échec.

## 8. Protection de type Circuit Breaker

Lorsqu'une opération Gemini retourne
une erreur de limitation de quota HTTP 429,
le projet enregistre un blocage temporaire.

Ce mécanisme empêche les appels suivants
de contacter immédiatement le fournisseur.

Le délai par défaut est de 60 minutes.

Le blocage est enregistré par type d'opération
dans la table gemini_quota_state.

| Champ | Description |
|---|---|
| operation | Identifiant de l'opération |
| blocked_until | Date UTC de fin du blocage |

La date d'expiration est conservée dans SQLite.

Le redémarrage de FastAPI ou des conteneurs
ne supprime donc pas un blocage encore actif.

## 9. États du mécanisme

```mermaid
stateDiagram-v2
    [*] --> Disponible
    Disponible --> Bloque : Gemini HTTP 429
    Bloque --> Bloque : Nouvelle demande refusee
    Bloque --> Disponible : Expiration du delai
```

### Disponible

L'opération n'est pas bloquée.

Un appel reste soumis au budget journalier
et aux autres validations.

### Bloqué

Le délai de blocage n'est pas expiré.

Les nouvelles demandes sont refusées
avant de contacter Gemini.

Une demande refusée uniquement à cause du
blocage ne réserve pas d'unité supplémentaire.

### Expiration

Lorsque la date de fin est dépassée,
les appels peuvent reprendre sous réserve
du budget encore disponible.

Cette implémentation ne possède pas d'état
HALF_OPEN explicite avec un appel de sondage unique.

Il s'agit d'une protection persistante de type
Circuit Breaker fondée sur une période de cooldown.

## 10. Ordre des protections

Les services Gemini effectuent les opérations
dans l'ordre suivant :

1. Validation de l'entrée.
2. Vérification du blocage actif.
3. Réservation du budget journalier.
4. Appel au fournisseur Gemini.
5. Traitement de la réponse.
6. Enregistrement d'un blocage si une erreur
   de quota est détectée.

```mermaid
sequenceDiagram
    participant C as Client interne
    participant S as Service Gemini
    participant Q as Quota Guard
    participant B as Quota Budget
    participant DB as SQLite
    participant G as Google Gemini

    C->>S: Demande IA
    S->>Q: Verifier disponibilite
    Q->>DB: Lire blocage
    DB-->>Q: Etat du blocage

    alt Blocage actif
        Q-->>C: GeminiCooldownActive
    else Operation disponible
        S->>B: Reserver un appel
        B->>DB: Reservation atomique

        alt Budget epuise
            B-->>C: GeminiBudgetExceeded
        else Budget reserve
            S->>G: Appel externe

            alt Reponse HTTP 429
                S->>Q: Enregistrer blocage
                Q->>DB: Sauvegarder expiration
                S-->>C: GeminiQuotaExceeded
            else Reponse reussie
                G-->>S: Resultat
                S-->>C: Resultat IA
            end
        end
    end
```

Le contrôle du blocage est effectué avant
la réservation afin de ne pas consommer
inutilement le budget pendant le cooldown.

## 11. Gestion des exceptions

Le module exceptions.py définit notamment :

| Exception | Signification |
|---|---|
| GeminiQuotaExceeded | Limitation de quota du fournisseur |
| GeminiBudgetExceeded | Budget journalier local épuisé |
| GeminiCooldownActive | Blocage temporaire encore actif |

GeminiCooldownActive hérite de GeminiQuotaExceeded.

Cette organisation permet de distinguer
le dépassement du budget local de la limitation
du fournisseur.

Le blocage temporaire conserve également
la date de fin du cooldown.

## 12. Gestion des erreurs transitoires

Le service de génération de texte utilise
un nombre limité de nouvelles tentatives
pour certaines erreurs serveur.

Les erreurs HTTP 500, 502, 503 et 504
peuvent déclencher une nouvelle tentative.

Le service Gemini prévoit jusqu'à trois tentatives,
avec des délais intermédiaires de deux et quatre secondes.

Chaque tentative contrôlée par le service
effectue une nouvelle vérification du blocage
et une nouvelle réservation du budget.

Une erreur HTTP 429 ne déclenche pas
une répétition immédiate de l'appel.

Les nouvelles tentatives internes éventuelles
du SDK ne sont pas nécessairement comptabilisées
individuellement par le budget local.

## 13. Protection du pipeline automatique

Le service run_automatic_analysis() vérifie
les blocages actifs et les budgets disponibles
avant de lancer le pipeline.

Si une opération nécessaire est bloquée
ou si son budget est épuisé, le cycle
automatique est interrompu avant traitement.

Lorsque le pipeline rencontre une limitation
pendant l'analyse, il arrête le traitement
de nouveaux articles.

Les résultats déjà sauvegardés restent disponibles.

Cette stratégie évite de poursuivre inutilement
une série d'articles lorsque Gemini est indisponible.

Dans la version ee08862, le service automatique
est disponible, mais son raccordement au scheduler
reste à finaliser.

## 14. Protection des appels manuels

Les protections sont intégrées aux services
GeminiService et EmbeddingService.

Elles ne dépendent donc pas uniquement
du service d'analyse automatique.

Les opérations manuelles suivantes utilisent
également les mécanismes de protection :

- Analyse d'un article.
- Recherche sémantique.
- Assistant RAG.
- Traitement manuel du catalogue.

Cette intégration améliore la couverture
des différents points d'entrée du projet.

## 15. Supervision par API REST

La route suivante expose l'état des protections :

GET /api/ai/quota

Exemple correspondant à la validation Docker :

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

Cette route consulte les données locales.

Elle ne consomme aucun appel Gemini.

La disponibilité de l'analyse automatique
indiquée par cette route concerne uniquement
les conditions locales de quota et de budget.

Elle ne garantit ni la disponibilité du fournisseur,
ni l'exécution effective du scheduler.

## 16. Gestion des erreurs HTTP

Les routes directes d'analyse, de recherche
et de chat peuvent retourner HTTP 429.

Le champ detail contient notamment
un code d'erreur, une opération et un message.

Les codes principaux sont :

- GEMINI_BUDGET_EXCEEDED
- GEMINI_QUOTA_EXCEEDED

Un cooldown actif est actuellement traité
comme une limitation de quota.

Le pipeline de traitement des articles utilise
également des indicateurs dans sa réponse JSON.

Il peut retourner HTTP 200 avec quota_exceeded
ou budget_exceeded égal à true.

Le client doit donc vérifier les indicateurs
du résultat, et pas uniquement le statut HTTP.

## 17. Tableau de bord Streamlit

Le module frontend/quota_dashboard.py
présente notamment :

- La date UTC des compteurs.
- Le budget de génération.
- Le budget d'embeddings.
- Le nombre d'appels utilisés.
- Le nombre d'appels restants.
- Les blocages actifs.
- Les dates de fin des blocages.
- L'état de disponibilité de l'analyse automatique.

Le module frontend/api_client.py adapte
les messages présentés lors d'une erreur HTTP 429.

L'utilisateur peut ainsi distinguer
un budget local épuisé d'une limitation Gemini.

## 18. Consommation nominale

| Fonctionnalité | Génération | Embeddings |
|---|---:|---:|
| Analyse complète d'un article | 4 | 0 |
| Indexation | 0 | 1 |
| Recherche sémantique | 0 | 1 |
| RAG avec contexte | 1 | 1 |
| Consultation du catalogue | 0 | 0 |
| Consultation des quotas | 0 | 0 |
| Préparation du bulletin | 0 | 0 |

Ces valeurs supposent un fonctionnement
sans erreur ni nouvelle tentative.

Avec un budget de 100 générations,
le maximum théorique est de 25 analyses
complètes si aucune autre opération
de génération n'est réalisée.

## 19. Tests de concurrence

Les réservations atomiques ont été vérifiées
avec des appels concurrents utilisant SQLite.

Un scénario utilise 20 demandes concurrentes
pour un budget configuré à cinq appels.

Résultat attendu et validé :

| Indicateur | Valeur |
|---|---:|
| Demandes concurrentes | 20 |
| Budget disponible | 5 |
| Réservations acceptées | 5 |
| Réservations refusées | 15 |
| Dépassement du budget | 0 |

Les tests vérifient également l'indépendance
des budgets de génération et d'embeddings.

Ces scénarios utilisent des ressources de test
et ne contactent pas Google Gemini.

## 20. Tests automatisés

Les modules de tests concernés comprennent :

- tests/test_quota_budget.py
- tests/test_quota_guard.py
- tests/test_gemini_quota.py
- tests/test_budget_integration.py
- tests/test_cooldown_integration.py
- tests/test_automatic_budget.py
- tests/test_automatic_quota.py
- tests/test_pipeline_quota.py
- tests/test_quota_api.py
- tests/test_quota_http_errors.py
- tests/test_quota_dashboard.py
- tests/test_api_client.py

Les tests couvrent notamment :

- La validation de la configuration.
- Les réservations atomiques concurrentes.
- L'épuisement du budget.
- L'indépendance des opérations.
- Le changement de journée UTC.
- La persistance des compteurs.
- L'enregistrement des erreurs de quota.
- L'expiration des blocages.
- Le refus des appels pendant un cooldown.
- L'absence de réservation pendant un blocage.
- L'arrêt contrôlé du pipeline.
- La supervision par API et Streamlit.

La suite complète de la version ee08862
comporte 281 tests réussis sous Windows
et sous Docker Linux.

## 21. Validation réelle sous Docker

Date de validation : 10 décembre 2026.

Version de référence : ee08862.

Un article RSS a été analysé et indexé,
puis utilisé pour une recherche sémantique
et une interrogation RAG.

| Étape | Génération | Embeddings |
|---|---:|---:|
| Analyse initiale | 4 | 1 |
| Recherche sémantique | 0 | 1 |
| Assistant RAG | 1 | 1 |
| Total | 5 | 3 |

La consommation mesurée correspond
au fonctionnement nominal attendu.

Après suppression et recréation des conteneurs,
les compteurs présentaient toujours
les mêmes valeurs pour cette journée UTC.

| Indicateur | Résultat |
|---|---|
| Générations utilisées | 5/100 |
| Générations restantes | 95 |
| Embeddings utilisés | 3/100 |
| Embeddings restants | 97 |
| Blocages actifs | 0 |
| Budget épuisé | Non |
| Persistance des compteurs | Validée |

Aucune erreur HTTP 429 réelle n'a été rencontrée
pendant ce scénario Docker.

La gestion des erreurs 429 et du cooldown
est notamment vérifiée par les tests simulés.

## 22. Limites techniques

Les budgets locaux ne représentent pas
les quotas officiels Google Gemini.

Ils ne contrôlent pas les appels effectués
par d'autres applications utilisant la même clé API.

La protection ne constitue pas un mécanisme
complet de limitation par minute ou par token.

Le contrôle du cooldown et la réservation
du budget sont deux opérations distinctes.

Des appels déjà autorisés ou en cours
peuvent se poursuivre lorsqu'un autre appel
déclenche un blocage.

La réservation atomique protège le compteur
journalier, mais ne constitue pas une transaction
globale couvrant l'appel externe.

La protection ne dispose pas actuellement
d'un état HALF_OPEN explicite.

Les budgets ne remplacent pas les mécanismes
de facturation ou les limites du fournisseur.

Les performances du système restent dépendantes
du réseau, de SQLite et des services Gemini.

## 23. Améliorations possibles

- Ajouter une limitation du nombre d'appels par minute.
- Ajouter un état HALF_OPEN avec appel de sondage.
- Introduire un budget fondé sur les tokens.
- Nettoyer ou archiver les anciens compteurs.
- Ajouter des métriques de latence et d'erreurs.
- Ajouter une estimation des coûts.
- Améliorer la coordination de plusieurs processus.
- Centraliser les protections pour un déploiement distribué.

## 24. Conclusion

Le système de protection Gemini améliore
la robustesse de TechWatch AI en combinant
un budget journalier persistant et un mécanisme
de blocage temporaire.

Les réservations atomiques limitent les risques
de dépassement concurrent du budget local.

La persistance SQLite permet de conserver
les compteurs et les blocages indépendamment
du cycle de vie des conteneurs.

La supervision FastAPI et Streamlit rend
l'utilisation des ressources IA observable
et facilite le diagnostic des limitations.
