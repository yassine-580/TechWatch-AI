# Pipeline d'analyse intelligente — TechWatch AI

## 1. Présentation

Le pipeline intelligent transforme les articles RSS bruts
en informations structurées et exploitables.

Il utilise Google Gemini pour produire un résumé,
une classification thématique, des mots-clés et un score
de pertinence.

Les résultats sont enregistrés dans SQLite, puis les articles
sont indexés dans ChromaDB pour permettre leur exploitation
par la recherche sémantique et le moteur RAG.

## 2. Objectifs

- Réduire le temps nécessaire à la lecture des articles.
- Organiser automatiquement les informations technologiques.
- Identifier les sujets importants.
- Faciliter la sélection du bulletin hebdomadaire.
- Permettre une recherche fondée sur le sens des documents.
- Limiter les appels inutiles aux services Gemini.
- Conserver les analyses déjà réalisées.

## 3. Modules principaux

| Fichier | Responsabilité |
|---|---|
| backend/ai/gemini.py | Communication avec Gemini |
| backend/ai/summarizer.py | Résumé automatique |
| backend/ai/classifier.py | Classification thématique |
| backend/ai/keywords.py | Extraction des mots-clés |
| backend/ai/scoring.py | Calcul du score de pertinence |
| backend/ai/analyzer.py | Orchestration de l'analyse |
| backend/ai/embeddings.py | Génération des embeddings |
| backend/database/analysis_store.py | Persistance des analyses |
| backend/integration/pipeline.py | Traitement des articles RSS |
| backend/integration/automatic_analysis.py | Analyse automatique protégée |
| backend/integration/report_data.py | Sélection du bulletin |

## 4. Configuration Gemini

La configuration est fournie par les variables
d'environnement suivantes :

| Variable | Utilisation |
|---|---|
| GEMINI_API_KEY | Clé API confidentielle |
| GEMINI_MODEL | Modèle de génération |
| GEMINI_EMBEDDING_MODEL | Modèle de vectorisation |
| GEMINI_DAILY_GENERATION_BUDGET | Budget de génération |
| GEMINI_DAILY_EMBEDDING_BUDGET | Budget d'embeddings |
| GEMINI_QUOTA_COOLDOWN_MINUTES | Durée du blocage temporaire |

La version validée utilise les modèles configurés suivants :

- Génération : gemini-3.5-flash-lite.
- Embeddings : gemini-embedding-001.

Les modèles sont configurables et leur disponibilité
dépend du fournisseur Gemini et du compte utilisé.

Aucune clé API ne doit être enregistrée dans Git.

## 5. Résumé automatique

Le service ArticleSummarizer produit un résumé en français
à partir du titre et du contenu RSS de l'article.

Le prompt demande un résumé de trois à cinq phrases,
centré sur les informations principales.

Cette étape facilite la lecture du catalogue et la préparation
des bulletins technologiques.

Le résumé dépend des informations disponibles dans le flux RSS.
Il ne constitue pas nécessairement un résumé du texte intégral
de la publication originale.

## 6. Classification automatique

Le service de classification attribue une catégorie
thématique à chaque article.

Les huit catégories prises en charge sont :

| Catégorie | Description |
|---|---|
| Intelligence artificielle | IA, apprentissage automatique et agents |
| Cybersecurite | Sécurité informatique et menaces |
| Cloud Computing | Infrastructure et services cloud |
| Developpement logiciel | Programmation et ingénierie logicielle |
| Data Science | Analyse et traitement des données |
| DevOps | Automatisation et exploitation |
| Reseaux et IoT | Réseaux et objets connectés |
| Autre | Informations hors catégories principales |

La classification permet notamment le filtrage des articles
et la présentation de statistiques thématiques.

## 7. Extraction des mots-clés

Le module keywords demande à Gemini une liste structurée
de mots-clés représentatifs de l'article.

La cible est comprise entre trois et sept mots-clés.

Le résultat est interprété comme une liste JSON de chaînes,
puis validé et nettoyé afin de limiter les valeurs invalides
et les doublons.

Les mots-clés sont conservés dans SQLite et affichés
dans le catalogue RSS enrichi.

## 8. Scoring de pertinence

Le scoring attribue une note comprise entre 0 et 100.

Le score total combine quatre dimensions :

| Critère | Maximum |
|---|---:|
| Pertinence technologique | 40 |
| Importance | 30 |
| Innovation | 20 |
| Intérêt professionnel | 10 |
| Total | 100 |

Le score et ses détails sont conservés dans SQLite.

Le score représente une estimation générée par le modèle.
Il ne constitue ni une mesure objective de qualité,
ni une garantie de véracité de l'article.

Le bulletin utilise par défaut un seuil minimum de 60/100.

## 9. Orchestration avec ArticleAnalyzer

La classe ArticleAnalyzer regroupe les quatre opérations
d'analyse autour du service Gemini.

```mermaid
flowchart TD
    A[Article RSS]
    B[ArticleAnalyzer]
    C[Resume automatique]
    D[Classification]
    E[Extraction des mots-cles]
    F[Scoring]
    G[Analyse structuree]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
```

Une analyse complète d'un article nouveau nécessite
normalement quatre appels de génération.

Des erreurs transitoires et des nouvelles tentatives
peuvent augmenter cette consommation.

## 10. Persistance des analyses

Les résultats de l'analyse sont enregistrés dans la table
article_analyses de SQLite.

| Champ | Description |
|---|---|
| article_id | Identifiant de l'article |
| summary | Résumé généré |
| category | Catégorie attribuée |
| keywords | Liste des mots-clés |
| score | Score global |
| score_details | Détails du score |
| indexed | État déclaré de l'indexation |

L'analyse est enregistrée avant l'indexation vectorielle.

Cette organisation permet de réutiliser une analyse
existante si l'indexation doit être reprise.

## 11. Pipeline d'intégration

La classe ArticlePipeline coordonne :

1. La lecture des articles SQLite.
2. La vérification de leur titre et de leur contenu.
3. La recherche d'une analyse existante.
4. L'analyse Gemini si nécessaire.
5. La sauvegarde des résultats.
6. La génération de l'embedding.
7. L'enregistrement du document dans ChromaDB.
8. La mise à jour de l'état d'indexation.

Le pipeline limite le nombre d'articles traités
pendant une exécution.

Les articles déjà analysés et correctement indexés
sont ignorés.

Le pipeline vérifie également la présence du document
dans ChromaDB afin de permettre sa réindexation
lorsque le document vectoriel est manquant.

```mermaid
flowchart TD
    A[Lire un article SQLite]
    B{Contenu exploitable ?}
    C{Analyse existante ?}
    D[Appeler ArticleAnalyzer]
    E[Enregistrer analyse]
    F{Deja indexe et present ?}
    G[Generer embedding]
    H[Upsert dans ChromaDB]
    I[Marquer indexe]
    J[Ignorer article]

    A --> B
    B -->|Non| J
    B -->|Oui| C
    C -->|Non| D
    D --> E
    E --> G
    C -->|Oui| F
    F -->|Oui| J
    F -->|Non| G
    G --> H
    H --> I
```

## 12. Gestion des erreurs

Le pipeline distingue notamment :

- Les erreurs ordinaires de traitement.
- Les dépassements du budget local.
- Les réponses Gemini signalant une limite de quota.
- Les blocages temporaires actifs.

En cas de quota ou de budget dépassé, le pipeline
interrompt le traitement de nouveaux articles.

Les résultats déjà enregistrés restent disponibles.

Les analyses et les documents vectoriels utilisent
deux systèmes de stockage distincts.

Il n'existe donc pas de transaction atomique unique
couvrant simultanément SQLite et ChromaDB.

Le mécanisme de reprise réduit les appels redondants,
sans supprimer tous les risques d'incohérence.

## 13. Analyse automatique

Le service run_automatic_analysis() fournit un point
d'entrée pour l'orchestration automatique.

Avant de déclencher le pipeline, il vérifie les
blocages Gemini et les budgets disponibles.

La variable AI_ANALYSIS_LIMIT définit le nombre maximal
d'articles à traiter par exécution.

Sa valeur par défaut est de trois articles.

Dans la version ee08862, ce service est disponible,
mais son raccordement à APScheduler reste à finaliser.

## 14. Déclenchement par API REST

Le pipeline peut être exécuté avec :

POST /api/ai/process?limit=1

Le paramètre limit permet de contrôler le nombre
d'articles traités.

L'endpoint est réservé aux clients locaux directs.

Il retourne notamment les compteurs suivants :

| Compteur | Description |
|---|---|
| total_articles | Nombre total d'articles |
| processed | Nombre d'articles dont le traitement a été tenté |
| analyzed | Nombre de nouvelles analyses enregistrées |
| indexed | Nombre d'indexations réussies |
| skipped | Nombre d'articles ignorés |
| failed | Nombre d'échecs |
| quota_exceeded | Limitation Gemini rencontrée |
| quota_operation | Opération concernée |
| budget_exceeded | Budget local dépassé |
| budget_operation | Opération concernée |

La route d'analyse manuelle /api/ai/analyze est distincte :
elle retourne une analyse sans l'enregistrer automatiquement
dans le catalogue RSS.

## 15. Consommation des appels IA

Dans le cas nominal d'un article nouveau :

| Opération | Génération | Embeddings |
|---|---:|---:|
| Résumé | 1 | 0 |
| Classification | 1 | 0 |
| Mots-clés | 1 | 0 |
| Scoring | 1 | 0 |
| Indexation | 0 | 1 |
| Total | 4 | 1 |

Avec un budget local de 100 générations par jour,
il est théoriquement possible de réaliser 25 analyses
complètes, en l'absence d'autres opérations de génération
et de nouvelles tentatives.

La recherche, le RAG et les analyses manuelles
partagent également les budgets configurés.

Les budgets locaux ne sont pas des garanties
de disponibilité ou de quota du fournisseur.

## 16. Préparation du bulletin hebdomadaire

Le service prepare_report_data() exploite les analyses
enregistrées dans SQLite.

Par défaut, la sélection utilise :

- Une période glissante de sept jours.
- Un score minimal de 60/100.
- Un maximum de dix articles.
- Un tri par score décroissant, puis identifiant décroissant.
- L'exclusion des articles déjà envoyés.

Les dates de publication sont normalisées en UTC.

Les articles sans date exploitable sont exclus
de la sélection temporelle.

Cette préparation n'effectue aucun appel Gemini.

Le service retourne les métadonnées du bulletin
et les articles sélectionnés.

L'intégration finale avec la génération PDF
et l'envoi SMTP reste à valider.

## 17. Validation réelle sous Docker

Version de référence : ee08862.

Date : 10 décembre 2026.

| Indicateur | Résultat |
|---|---|
| Articles collectés | 83 |
| Articles analysés | 1 |
| Articles indexés | 1 |
| Identifiant vectoriel | rss-1 |
| Source | TechCrunch |
| Catégorie | Intelligence artificielle |
| Score | 73/100 |
| Générations pour l'analyse | 4 |
| Embeddings pour l'indexation | 1 |
| Échecs du traitement | 0 |
| Articles sélectionnés pour le bulletin | 1 |

Article analysé :

Instinct brings its AI agent to Google Messages with RCS support.

Mots-clés obtenus :

- Agent IA.
- Google Messages.
- RCS.
- Assistant virtuel.

Après recréation des conteneurs, le résumé,
le score, les mots-clés, le document indexé
et les compteurs Gemini étaient toujours disponibles.

## 18. Limites et améliorations possibles

- La qualité des résultats dépend du contenu RSS disponible.
- Les réponses Gemini peuvent contenir des imprécisions.
- Le score est une estimation et non une vérité objective.
- Les budgets locaux ne couvrent pas nécessairement
  les nouvelles tentatives internes du SDK.
- Une exécution interrompue avant la sauvegarde complète
  d'une analyse peut nécessiter de nouveaux appels.
- SQLite et ChromaDB ne partagent pas de transaction atomique.
- Le verrou du pipeline est limité au processus Python.
- La validation réelle sous Docker porte actuellement
  sur un seul article analysé et indexé.
- L'automatisation complète avec APScheduler reste à intégrer.

## 19. Conclusion

Le pipeline IA constitue le coeur intelligent
de TechWatch AI.

Il transforme les articles RSS en informations structurées,
persistantes et exploitables par la recherche sémantique,
l'assistant RAG et le bulletin hebdomadaire.

La séparation des modules facilite les tests,
la maintenance, la gestion des quotas
et l'intégration des fonctionnalités futures.
