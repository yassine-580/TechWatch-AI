# Diagrammes UML et modélisation — TechWatch AI

## 1. Présentation

Ce document présente la modélisation fonctionnelle
et technique de TechWatch AI.

Les diagrammes permettent de comprendre les acteurs,
les composants logiciels, les échanges entre services,
la structure des données et le déploiement.

Ils sont réalisés avec Mermaid afin de faciliter
leur maintenance et leur consultation sur GitHub.

Les diagrammes de cas d'utilisation et de déploiement
sont des représentations simplifiées inspirées d'UML.

Version de référence : ee08862.

Les fonctionnalités cibles qui nécessitent encore
une intégration sont identifiées explicitement.

## 2. Acteurs du système

| Acteur | Responsabilité |
|---|---|
| Utilisateur | Consultation, recherche et interrogation |
| Opérateur local | Configuration et exploitation du projet |
| APScheduler | Déclenchement des tâches planifiées |
| Sources RSS | Fourniture des articles technologiques |
| Google Gemini | Génération de texte et embeddings |
| Serveur SMTP | Transmission des rapports |
| Destinataire | Réception du bulletin technologique |

L'opérateur local représente une responsabilité
d'exploitation et non un rôle d'authentification
implémenté dans l'application.

## 3. Diagramme de cas d'utilisation

```mermaid
flowchart LR
    U([Utilisateur])
    O([Operateur local])
    S([Planificateur])
    RSS([Sources RSS])
    G([Google Gemini])
    SMTP([Serveur SMTP])
    D([Destinataire])

    subgraph SYS[TechWatch AI]
        UC1([Consulter tableau de bord])
        UC2([Consulter catalogue RSS])
        UC3([Analyser un article])
        UC4([Recherche semantique])
        UC5([Interroger assistant RAG])
        UC6([Consulter quotas Gemini])
        UC7([Collecter articles RSS])
        UC8([Traiter catalogue])
        UC9([Preparer bulletin])
        UC10([Generer rapport PDF])
        UC11([Envoyer rapport])
        UC12([Configurer application])
    end

    U --> UC1
    U --> UC2
    U --> UC3
    U --> UC4
    U --> UC5
    U --> UC6

    O --> UC12
    O --> UC7
    O --> UC8
    O --> UC9
    O --> UC10
    O --> UC11

    S --> UC7
    S -. Integration cible .-> UC8
    S -. Integration cible .-> UC9

    RSS --> UC7

    UC3 --> G
    UC4 --> G
    UC5 --> G
    UC8 --> G

    UC9 -. Integration cible .-> UC10
    UC10 -. Workflow cible .-> UC11
    UC11 --> SMTP
    SMTP --> D
```

Le diagramme distingue les fonctionnalités actuelles
et le workflow hebdomadaire cible.

La version de référence automatise la collecte RSS.

Les services de génération PDF et SMTP existent,
mais leur raccordement au bulletin filtré et au
scheduler reste à finaliser.

## 4. Diagramme de classes du système IA

Ce diagramme présente les principales classes
du pipeline IA et du moteur RAG.

Les attributs et opérations représentés sont
sélectionnés pour faciliter la compréhension.

Il ne constitue pas une transcription exhaustive
du code source Python.

```mermaid
classDiagram
    class GeminiService {
        +generate_text(prompt)
    }

    class ArticleSummarizer {
        +summarize(title, content)
    }

    class ArticleAnalyzer {
        +analyze(title, content)
    }

    class EmbeddingService {
        +model
        +embed(text)
    }

    class ArticlePipeline {
        +run(limit)
    }

    class VectorStore {
        +collection
        +add_article(article_id, title, content, category, url)
        +search(query, limit)
        +count()
        +delete_article(article_id)
    }

    class RAGEngine {
        +ask(question, limit)
    }

    class Article {
        +id
        +title
        +link
        +source
        +published
        +content
    }

    class ArticleAnalysis {
        +article_id
        +summary
        +category
        +keywords
        +score
        +score_details
        +indexed
    }

    ArticleAnalyzer --> GeminiService : service partage
    ArticleAnalyzer --> ArticleSummarizer : resume
    ArticleSummarizer --> GeminiService : generation
    ArticlePipeline --> ArticleAnalyzer : analyse
    ArticlePipeline --> VectorStore : indexation
    ArticlePipeline --> Article : lecture
    ArticlePipeline --> ArticleAnalysis : sauvegarde
    VectorStore --> EmbeddingService : vectorisation
    RAGEngine --> VectorStore : recuperation
    RAGEngine --> GeminiService : generation

    Article "1" -- "0..1" ArticleAnalysis : analyse associee
```

ArticleAnalyzer coordonne également la classification,
l'extraction des mots-clés et le scoring.

Ces composants ne sont pas tous détaillés dans
ce diagramme afin de conserver sa lisibilité.

## 5. Diagramme des exceptions Gemini

```mermaid
classDiagram
    class RuntimeError

    class GeminiQuotaExceeded {
        +operation
    }

    class GeminiBudgetExceeded {
        +operation
    }

    class GeminiCooldownActive {
        +blocked_until
    }

    RuntimeError <|-- GeminiQuotaExceeded
    RuntimeError <|-- GeminiBudgetExceeded
    GeminiQuotaExceeded <|-- GeminiCooldownActive
```

GeminiQuotaExceeded représente une limitation
rencontrée auprès du fournisseur.

GeminiBudgetExceeded représente un dépassement
du budget journalier local.

GeminiCooldownActive représente une opération
dont le délai de blocage n'est pas expiré.

Son héritage permet de la traiter comme
une limitation de quota dans les couches supérieures.

## 6. Modèle de données relationnelles

Le stockage relationnel utilise SQLite
avec SQLAlchemy.

```mermaid
erDiagram
    ARTICLES {
        int id PK
        string title
        string link UK
        string source
        string published
        text content
    }

    ARTICLE_ANALYSES {
        int article_id PK, FK
        text summary
        string category
        json keywords
        int score
        json score_details
        boolean indexed
    }

    SENT_ARTICLES {
        int article_id PK, FK
        string sent_at
    }

    GEMINI_DAILY_USAGE {
        string day PK
        string operation PK
        int calls
    }

    GEMINI_QUOTA_STATE {
        string operation PK
        string blocked_until
    }

    ARTICLES ||--o| ARTICLE_ANALYSES : possede
    ARTICLES ||--o| SENT_ARTICLES : historique
```

### Règles de données

- Chaque article possède un identifiant unique.
- Le lien RSS est soumis à une contrainte d'unicité.
- Un article possède au maximum une analyse enregistrée.
- Un article possède au maximum une entrée dans
  l'historique des articles envoyés.
- Les budgets utilisent une clé primaire composée
  de la journée UTC et du type d'opération.
- Chaque type d'opération possède au maximum
  une entrée de blocage temporaire.

Les tables de protection Gemini ne possèdent pas
de relation directe avec les articles.

## 7. Correspondance SQLite et ChromaDB

ChromaDB constitue un système de stockage distinct.

```mermaid
flowchart LR
    subgraph SQL[SQLite]
        A[Article id 1]
        B[Analyse article_id 1]
        A --> B
    end

    subgraph CH[ChromaDB]
        C[Document rss-1]
        D[Embedding]
        E[Metadonnees]
        C --> D
        C --> E
    end

    A -. Correspondance logique .-> C
```

Les identifiants de la forme rss-ID assurent
la correspondance logique avec SQLite.

Cette relation ne constitue pas une clé étrangère
entre les deux systèmes de stockage.

La cohérence est maintenue par le pipeline
et vérifiée par les mécanismes de reprise.

## 8. Diagramme de séquence de collecte RSS

```mermaid
sequenceDiagram
    actor O as Operateur
    participant API as FastAPI
    participant S as Configuration RSS
    participant I as IngestionService
    participant R as Collecteur RSS
    participant F as Sources RSS
    participant DB as SQLite

    O->>API: POST /api/ingest
    API->>S: Verifier les flux autorises

    alt Flux non configure
        API-->>O: HTTP 403
    else Flux autorises
        API->>I: collect_and_store_articles
        I->>R: Collecter les flux
        R->>F: Recuperer les flux RSS
        F-->>R: Contenu RSS
        R-->>I: Articles extraits
        I->>DB: Enregistrer les nouveaux liens
        DB-->>I: Nombre de nouveaux articles
        I-->>API: Compteurs de collecte
        API-->>O: HTTP 200 et JSON
    end
```

Le scheduler utilise également le service
d'ingestion pour les flux configurés.

La route HTTP applique une vérification
des URL autorisées avant la collecte.

Les articles déjà présents ne sont pas
réinsérés dans SQLite.

## 9. Diagramme de séquence du pipeline IA

```mermaid
sequenceDiagram
    actor O as Operateur local
    participant API as FastAPI
    participant P as ArticlePipeline
    participant DB as SQLite
    participant A as ArticleAnalyzer
    participant G as GeminiService
    participant Q as Protection Gemini
    participant V as VectorStore
    participant E as EmbeddingService
    participant C as ChromaDB

    O->>API: POST /api/ai/process
    API->>P: run(limit)
    P->>DB: Lire les articles
    DB-->>P: Articles disponibles

    P->>DB: Rechercher analyse existante

    alt Analyse absente
        P->>A: analyze(title, content)

        loop Quatre operations de generation
            A->>G: Demander generation
            G->>Q: Verifier blocage et reserver budget
            Q-->>G: Appel autorise
            G-->>A: Resultat Gemini
        end

        A-->>P: Analyse structuree
        P->>DB: Sauvegarder analyse

    else Analyse existante
        DB-->>P: Analyse sauvegardee
    end

    Note over P,C: Si une indexation est necessaire

    P->>V: add_article
    V->>E: embed
    E->>Q: Verifier blocage et reserver budget
    Q-->>E: Appel autorise
    E-->>V: Embedding Gemini
    V->>C: Upsert document
    C-->>V: Confirmation
    V-->>P: Indexation reussie
    P->>DB: Marquer indexe
    P-->>API: Compteurs du traitement
    API-->>O: Resultat JSON
```

Ce diagramme présente le chemin nominal
d'un article nécessitant une indexation.

Les erreurs de budget, de quota et les
autres exceptions peuvent interrompre
ou modifier ce déroulement.

## 10. Diagramme de séquence de recherche sémantique

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant F as Streamlit
    participant A as FastAPI
    participant V as VectorStore
    participant E as EmbeddingService
    participant G as Gemini
    participant C as ChromaDB

    U->>F: Saisir une recherche
    F->>A: POST /api/ai/search
    A->>V: search(query, limit)
    V->>E: embed(query)
    E->>G: Generer embedding
    G-->>E: Vecteur
    E-->>V: Embedding
    V->>C: Recherche vectorielle
    C-->>V: Documents et distances
    V-->>A: Resultats
    A-->>F: JSON
    F-->>U: Articles retrouves
```

Les protections Gemini s'appliquent au service
d'embeddings avant l'appel externe.

Elles ne sont pas représentées ici afin
de simplifier le diagramme.

## 11. Diagramme de séquence du RAG

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant F as Streamlit
    participant A as FastAPI
    participant R as RAGEngine
    participant V as VectorStore
    participant E as EmbeddingService
    participant C as ChromaDB
    participant G as Gemini

    U->>F: Poser une question
    F->>A: POST /api/ai/chat
    A->>R: ask(question, limit)
    R->>V: Rechercher les documents
    V->>E: Vectoriser la question
    E->>G: Generer embedding
    G-->>E: Vecteur
    E-->>V: Embedding
    V->>C: Recherche par distance cosinus
    C-->>V: Documents retrouves
    V-->>R: Contexte documentaire
    R->>R: Construire prompt avec LangChain Core

    Note over R,G: Chemin nominal avec contexte disponible

    R->>G: Question et contexte
    G-->>R: Reponse contextualisee
    R-->>A: Reponse et sources
    A-->>F: Resultat JSON
    F-->>U: Reponse et references
```

Le RAG exploite les articles effectivement
présents dans la collection vectorielle.

Les sources retournées facilitent la vérification
des informations générées.

## 12. Diagramme d'activités du pipeline

```mermaid
flowchart TD
    A([Debut])
    B[Lire les articles SQLite]
    C{Limite atteinte ou liste terminee ?}
    D[Selectionner article suivant]
    E{Titre et contenu exploitables ?}
    F{Analyse existante ?}
    G[Analyser avec Gemini]
    H[Enregistrer analyse SQLite]
    I{Document deja indexe et present ?}
    J[Generer embedding]
    K[Enregistrer dans ChromaDB]
    L[Marquer article indexe]
    M[Ignorer article]
    N[Enregistrer erreur]
    O[Arreter traitement sur quota ou budget]
    P([Retourner compteurs])

    A --> B
    B --> C

    C -->|Oui| P
    C -->|Non| D

    D --> E
    E -->|Non| M
    E -->|Oui| F

    F -->|Non| G
    G --> H
    H --> J

    F -->|Oui| I
    I -->|Oui| M
    I -->|Non| J

    J --> K
    K --> L

    G -. Erreur ordinaire .-> N
    J -. Erreur ordinaire .-> N
    K -. Erreur ordinaire .-> N

    G -. Quota ou budget .-> O
    J -. Quota ou budget .-> O

    L --> C
    M --> C
    N --> C
    O --> P
```

Le pipeline peut réutiliser une analyse existante
pour éviter des appels de génération redondants.

Les limitations de quota ou de budget provoquent
un arrêt contrôlé du traitement des nouveaux articles.

Le diagramme représente les principales décisions
sans détailler tous les chemins d'erreur possibles.

## 13. Diagramme d'états du cooldown Gemini

```mermaid
stateDiagram-v2
    [*] --> Disponible
    Disponible --> Disponible : Appel autorise sans quota depasse
    Disponible --> Bloque : Reponse Gemini HTTP 429
    Bloque --> Bloque : Appel refuse avant Gemini
    Bloque --> Disponible : Expiration du cooldown
```

L'état est conservé dans SQLite par type d'opération.

Le blocage de génération et le blocage des embeddings
sont indépendants.

L'état Disponible reste soumis à la réservation
du budget journalier.

Le mécanisme ne possède pas d'état HALF_OPEN
explicite avec une sonde unique.

## 14. Diagramme de séquence du budget journalier

```mermaid
sequenceDiagram
    participant S as Service IA
    participant Q as Quota Guard
    participant B as Quota Budget
    participant DB as SQLite
    participant G as Google Gemini

    S->>Q: Verifier disponibilite
    Q->>DB: Consulter blocked_until
    DB-->>Q: Etat

    alt Cooldown actif
        Q-->>S: GeminiCooldownActive
    else Aucun blocage
        Q-->>S: Operation disponible
        S->>B: reserve_call(operation)
        B->>DB: Reservation atomique

        alt Budget epuise
            B-->>S: GeminiBudgetExceeded
        else Budget disponible
            DB-->>B: Reservation acceptee
            B-->>S: Appel autorise
            S->>G: Requete externe

            alt Quota fournisseur atteint
                G-->>S: HTTP 429
                S->>Q: block_operation
                Q->>DB: Enregistrer expiration
                Q-->>S: Blocage enregistre
            else Reponse normale
                G-->>S: Resultat
            end
        end
    end
```

La réservation atomique empêche les demandes
concurrentes de dépasser la limite locale configurée.

Le contrôle du blocage et la réservation du budget
restent deux opérations distinctes.

## 15. Diagramme de séquence du bulletin hebdomadaire cible

Attention : ce diagramme décrit le workflow cible
à finaliser avec les contributions de reporting.

Il ne représente pas une automatisation complète
déjà intégrée dans le commit ee08862.

```mermaid
sequenceDiagram
    participant S as APScheduler
    participant R as Orchestrateur hebdomadaire
    participant P as prepare_report_data
    participant DB as SQLite
    participant PDF as Generateur PDF
    participant E as Service SMTP
    participant SMTP as Serveur SMTP

    S->>R: Declencher bulletin hebdomadaire
    R->>P: Preparer les articles eligibles
    P->>DB: Lire analyses et historique
    DB-->>P: Donnees disponibles
    P->>P: Filtrer dates et scores
    P->>P: Exclure articles envoyes et limiter a dix
    P-->>R: Articles selectionnes

    alt Aucun article eligible
        R-->>S: Aucun envoi necessaire
    else Articles eligibles
        R->>PDF: Generer bulletin filtre
        PDF-->>R: Fichier PDF
        R->>E: Envoyer le bulletin
        E->>SMTP: Transmission du message

        alt Envoi accepte
            SMTP-->>E: Confirmation SMTP
            E-->>R: Envoi reussi
            R->>DB: Marquer les identifiants envoyes
            DB-->>R: Historique enregistre
        else Echec de transmission
            E-->>R: Erreur SMTP
            Note over R,DB: Ne pas marquer les articles envoyes
        end
    end
```

La préparation du bulletin est déjà implémentée
et validée avec des données réelles sous Docker.

Le workflow hebdomadaire complet doit encore
être intégré et testé.

Une acceptation SMTP ne garantit pas
la livraison finale dans la boîte du destinataire.

Un échec SQLite après un envoi SMTP accepté
peut également entraîner un risque de nouvel envoi.

Le workflow ne doit donc pas être présenté
comme une garantie de livraison exactement une fois.

## 16. Diagramme de déploiement

```mermaid
flowchart TD
    subgraph HOST[Machine hote Windows]
        U[Navigateur local]

        subgraph DC[Docker Compose]
            subgraph NET[Espace reseau partage]
                F[Frontend Streamlit port 8501]
                B[Backend FastAPI port 8000]
                S[APScheduler]
                F -->|HTTP loopback| B
                B --> S
            end

            V1[(Volume techwatch_data)]
            V2[(Volume techwatch_reports)]

            B --> V1
            B --> V2
        end

        U -->|127.0.0.1:8501| F
    end

    G[Google Gemini]
    RSS[Sources RSS]
    SMTP[Serveur SMTP]

    B --> G
    S --> RSS
    B -. Envoi SMTP .-> SMTP
```

Le frontend et le backend utilisent deux conteneurs
partageant le même espace réseau.

Le backend possède les volumes persistants
et reçoit les paramètres confidentiels.

Seul le port Streamlit est publié sur l'hôte.

## 17. Cycle de vie des services Docker

```mermaid
sequenceDiagram
    actor O as Operateur
    participant D as Docker Compose
    participant B as Backend
    participant S as APScheduler
    participant F as Frontend
    participant V as Volumes persistants

    O->>D: docker compose up
    D->>B: Demarrer backend
    B->>V: Acceder aux donnees
    B->>S: Demarrer scheduler RSS si configure
    D->>B: Healthcheck
    B-->>D: Backend healthy
    D->>F: Demarrer frontend

    O->>D: docker compose down
    D->>F: Arreter frontend
    D->>B: Arreter backend
    B->>S: Arreter scheduler
    Note over D,V: Volumes conserves sans option -v
```

Le cycle de vie FastAPI coordonne le démarrage
et l'arrêt du scheduler RSS.

Docker Compose attend que le backend soit
healthy avant de démarrer le frontend.

## 18. Traçabilité des diagrammes

| Diagramme | Modules correspondants |
|---|---|
| Cas d'utilisation | frontend/app.py et API |
| Classes IA | backend/ai et backend/rag |
| Exceptions | backend/ai/exceptions.py |
| Modèle relationnel | backend/database et protections Gemini |
| Collecte RSS | backend/collection et backend/api/routes.py |
| Pipeline IA | backend/integration/pipeline.py |
| Recherche | backend/rag/vector_store.py |
| RAG | backend/rag/rag_engine.py |
| Cooldown | backend/ai/quota_guard.py |
| Budget | backend/ai/quota_budget.py |
| Bulletin | report_data.py et backend/reports |
| Déploiement | Dockerfile et compose.yaml |
| Cycle de vie | backend/main.py et scheduler.py |

## 19. Limites de la modélisation

Les diagrammes représentent une vue simplifiée
des responsabilités et interactions principales.

Ils ne détaillent pas toutes les méthodes privées,
les dépendances techniques ou les exceptions.

Les diagrammes de séquence présentent principalement
les scénarios nominaux et certaines alternatives.

La modélisation du bulletin hebdomadaire décrit
une architecture cible dont l'intégration
reste à finaliser.

Les diagrammes devront être actualisés après
la fusion des contributions finales.

## 20. Conclusion

La modélisation de TechWatch AI met en évidence
la séparation des responsabilités entre collecte,
intelligence artificielle, persistance, recherche,
communication et présentation.

Les diagrammes facilitent la compréhension
du code, la maintenance, l'intégration collaborative
et la présentation académique du projet.
