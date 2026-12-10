# Tests et validation technique — TechWatch AI

## 1. Présentation

La qualité logicielle de TechWatch AI repose sur
une combinaison de tests automatisés et de
vérifications fonctionnelles réelles.

Les tests automatisés vérifient le comportement
des composants dans des conditions contrôlées.

Les validations réelles permettent de vérifier
le fonctionnement de l'application avec ses
services externes et son environnement Docker.

Version de référence : ee08862.

Date de validation : 10 décembre 2026.

## 2. Objectifs

- Vérifier le fonctionnement des composants.
- Détecter les régressions fonctionnelles.
- Contrôler la validité des données.
- Vérifier la communication entre les modules.
- Tester les mécanismes de gestion des erreurs.
- Vérifier les protections Gemini.
- Contrôler la persistance des données.
- Vérifier la compatibilité Windows et Linux.
- Faciliter les futures intégrations du projet.

## 3. Technologies de test

| Technologie | Responsabilité |
|---|---|
| pytest | Exécution des tests automatisés |
| unittest.mock | Simulation des dépendances |
| FastAPI TestClient | Tests des endpoints HTTP |
| SQLite temporaire | Tests de persistance relationnelle |
| ChromaDB temporaire | Tests de stockage vectoriel |
| Docker | Validation dans un environnement Linux |
| PowerShell | Exécution des scénarios fonctionnels |

Les tests utilisent des simulations des services
externes lorsque cela est nécessaire.

Ils ne nécessitent pas de consommer volontairement
les quotas Google Gemini.

## 4. Stratégie de validation

La validation comprend trois niveaux complémentaires.

### Tests unitaires

Ils vérifient le comportement de composants
individuels avec des entrées contrôlées.

Exemples :

- Validation des paramètres.
- Classification des articles.
- Extraction des mots-clés.
- Calcul des scores.
- Gestion des erreurs.
- Configuration des budgets.

### Tests d'intégration

Ils vérifient les interactions entre plusieurs
composants du projet.

Exemples :

- Communication entre FastAPI et les services.
- Persistance des analyses dans SQLite.
- Indexation des articles dans ChromaDB.
- Reprise d'une indexation manquante.
- Protection du pipeline automatique.
- Gestion des erreurs HTTP liées aux quotas.

### Vérifications fonctionnelles réelles

Elles permettent de vérifier l'application
dans son environnement d'utilisation.

Exemples :

- Collecte de véritables flux RSS.
- Analyse réelle avec Gemini.
- Recherche sémantique.
- Assistant RAG.
- Interface Streamlit.
- Persistance après recréation des conteneurs.

## 5. Organisation des tests

Le dossier tests contient les modules
de validation automatisée du projet.

### Collecte RSS et base de données

| Fichier | Domaine |
|---|---|
| test_rss_collector.py | Collecte RSS |
| test_ingestion_service.py | Service d'ingestion |
| test_database.py | Stockage SQLite |
| test_database_config.py | Configuration du chemin SQLite |
| test_catalog.py | Catalogue des articles |
| test_sent_articles.py | Historique des envois |

### Intelligence artificielle

| Fichier | Domaine |
|---|---|
| test_gemini.py | Service de génération Gemini |
| test_summarizer.py | Résumé automatique |
| test_classifier.py | Classification |
| test_keywords.py | Extraction des mots-clés |
| test_scoring.py | Score de pertinence |
| test_analyzer.py | Orchestration de l'analyse |
| test_embeddings.py | Génération des embeddings |

### Recherche et RAG

| Fichier | Domaine |
|---|---|
| test_vector_store.py | Base vectorielle ChromaDB |
| test_rag.py | Récupération documentaire et RAG |

### Pipeline d'intégration

| Fichier | Domaine |
|---|---|
| test_pipeline.py | Traitement des articles |
| test_pipeline_persistence.py | Persistance et reprise |
| test_pipeline_quota.py | Limitation du traitement |
| test_automatic_analysis.py | Analyse automatique |
| test_automatic_budget.py | Vérification des budgets |
| test_automatic_quota.py | Vérification des blocages |

### Protection Gemini

| Fichier | Domaine |
|---|---|
| test_gemini_quota.py | Gestion des limitations Gemini |
| test_quota_guard.py | Blocages temporaires |
| test_quota_budget.py | Budgets journaliers |
| test_budget_integration.py | Réservations des appels |
| test_cooldown_integration.py | Protection des services |
| test_quota_api.py | Supervision des quotas |
| test_quota_http_errors.py | Réponses HTTP liées aux quotas |
| test_quota_dashboard.py | Tableau de bord des quotas |
| test_api_client.py | Gestion des erreurs côté frontend |

### API et automatisation

| Fichier | Domaine |
|---|---|
| test_main.py | Application FastAPI principale |
| test_api_routes.py | Routes RSS et articles |
| test_ai_routes.py | Routes IA |
| test_api_integration.py | Intégration de l'API |
| test_scheduler.py | Planification RSS |

### Reporting

| Fichier | Domaine |
|---|---|
| test_pdf_generator.py | Génération PDF |
| test_email_sender.py | Service SMTP simulé |
| test_report_config.py | Configuration du bulletin |
| test_report_data.py | Sélection des articles |

## 6. Exécution locale sous Windows

Depuis la racine du dépôt, activer
l'environnement Python du projet :

```powershell
.\.venv\Scripts\Activate.ps1
```

Vérifier la version Python :

```powershell
python --version
```

Vérifier les dépendances installées :

```powershell
python -m pip check
```

Exécuter la suite complète :

```powershell
python -m pytest -q
```

Exécuter un module particulier :

```powershell
python -m pytest tests/test_quota_budget.py -v
```

Afficher les tests collectés sans les exécuter :

```powershell
python -m pytest --collect-only -q
```

## 7. Exécution sous Docker Linux

Construire l'image du projet si nécessaire :

```powershell
docker compose build backend
```

Exécuter les tests dans un conteneur temporaire,
sans monter les volumes de l'application :

```powershell
docker run --rm techwatch-ai:local python -m pytest -q
```

Cette commande utilise l'image construite,
mais ne monte pas les bases de données
persistantes de Docker Compose.

Elle ne transmet pas non plus le fichier
.env du projet au conteneur de test.

Cette isolation réduit les risques d'interaction
avec les données réelles et les secrets.

## 8. Résultats de référence

Les résultats suivants ont été obtenus
pour la version fonctionnelle ee08862.

| Environnement | Tests réussis | Tests échoués |
|---|---:|---:|
| Windows Python 3.11.9 | 281 | 0 |
| Docker Linux Python 3.11 | 281 | 0 |

La même suite de tests a été exécutée
dans deux environnements différents.

Le nombre de tests distincts est de 281,
et non de 562.

Le taux de réussite observé est de 100 %
pour les tests exécutés.

Ce résultat ne représente pas un taux
de couverture de 100 % du code source.

Aucune mesure quantitative de couverture
du code n'est revendiquée dans ce document.

## 9. Validation des protections Gemini

Les protections Gemini font l'objet
de tests dédiés.

Les scénarios vérifient notamment :

- La validation des limites configurées.
- L'indépendance des budgets.
- La réservation préalable des appels.
- Le refus des appels lorsque le budget est épuisé.
- Le changement de journée UTC.
- La persistance des compteurs.
- L'enregistrement d'un blocage après une erreur 429.
- L'expiration du blocage.
- Le refus des appels pendant le cooldown.
- L'absence de réservation supplémentaire
  lorsqu'une opération est déjà bloquée.
- L'interruption contrôlée du pipeline.
- La présentation des erreurs dans l'API et le frontend.

Les réponses Gemini 429 sont notamment
simulées afin de tester ces comportements
sans épuiser volontairement les quotas réels.

## 10. Test de concurrence du budget

Les réservations atomiques SQLite ont été
testées avec des demandes concurrentes.

Un scénario utilise vingt demandes pour
un budget maximal de cinq appels.

| Indicateur | Résultat |
|---|---:|
| Demandes concurrentes | 20 |
| Budget configuré | 5 |
| Réservations acceptées | 5 |
| Réservations refusées | 15 |
| Dépassements du budget | 0 |

Le scénario vérifie que la réservation
conditionnelle protège le compteur local
contre les demandes concurrentes.

Il ne mesure pas la capacité maximale
de traitement du système.

Il ne garantit pas non plus l'absence
de tout problème de concurrence
dans les autres composants du projet.

## 11. Validation des mécanismes de reprise

Les tests du pipeline vérifient notamment
la réutilisation des analyses existantes.

Le scénario général est le suivant :

```mermaid
flowchart TD
    A[Article deja analyse]
    B{Document vectoriel present ?}
    C[Ignorer article]
    D[Reutiliser analyse SQLite]
    E[Generer embedding]
    F[Reindexer dans ChromaDB]

    A --> B
    B -->|Oui| C
    B -->|Non| D
    D --> E
    E --> F
```

Cette stratégie évite de régénérer
systématiquement le résumé, la catégorie,
les mots-clés et le score lorsqu'une
analyse existe déjà.

## 12. Validation réelle de la collecte RSS

Trois sources ont été configurées :

- TechCrunch.
- WIRED.
- The Verge.

La première demande de collecte,
effectuée sans configuration autorisée,
a retourné HTTP 403.

Après configuration des flux RSS,
une première collecte réussie a retourné :

| Indicateur | Résultat |
|---|---:|
| Articles collectés | 80 |
| Articles enregistrés | 80 |
| Statut HTTP | 200 |

Une deuxième collecte a retourné :

| Indicateur | Résultat |
|---|---:|
| Articles collectés | 80 |
| Nouveaux enregistrements | 3 |
| Articles non réinsérés | 77 |

Le contrôle direct de SQLite a ensuite confirmé :

| Indicateur | Résultat |
|---|---:|
| Articles conservés | 83 |
| Liens uniques | 83 |
| Doublons de liens | 0 |

Le résultat confirme l'absence de liens
dupliqués dans la base vérifiée.

Il ne constitue pas une déduplication
sémantique des articles portant sur
un même événement.

## 13. Validation réelle du pipeline IA

Un article RSS a été traité avec
une limite volontaire d'un article.

Article :

Instinct brings its AI agent to Google Messages with RCS support.

Source : TechCrunch.

Les résultats obtenus sont :

| Indicateur | Résultat |
|---|---|
| Identifiant SQLite | 1 |
| Identifiant ChromaDB | rss-1 |
| Catégorie | Intelligence artificielle |
| Score de pertinence | 73/100 |
| Résumé généré | Disponible |
| Mots-clés | 4 |
| Articles traités | 1 |
| Articles analysés | 1 |
| Articles indexés | 1 |
| Échecs | 0 |
| Statut HTTP | 200 |

L'analyse complète a réservé quatre appels
de génération et un appel d'embedding.

## 14. Validation de la recherche sémantique

La recherche a utilisé le titre
de l'article indexé comme requête.

| Indicateur | Résultat |
|---|---|
| Statut HTTP | 200 |
| Nombre de résultats | 1 |
| Document retrouvé | rss-1 |
| Distance cosinus | 0.029221057891845703 |

Le document attendu a été retrouvé.

La faible distance observée indique
une proximité vectorielle élevée.

Ce scénario ne permet pas de mesurer
la précision globale du moteur de recherche.

Une évaluation sur plusieurs documents
et plusieurs types de requêtes reste nécessaire.

## 15. Validation de l'assistant RAG

Une question demandant une explication
en français de l'article indexé a été utilisée.

| Indicateur | Résultat |
|---|---|
| Statut HTTP | 200 |
| Nombre de sources | 1 |
| Document source | rss-1 |
| Distance cosinus | 0.07467252016067505 |
| Réponse en français | Oui |
| Citation documentaire | [1] |

La réponse générée était cohérente
avec le contenu RSS fourni au modèle.

Ce test valide un scénario fonctionnel
de récupération et de génération contextualisée.

Il ne constitue pas une évaluation
exhaustive des hallucinations ou
de la qualité des réponses RAG.

## 16. Validation de la consommation Gemini

La consommation mesurée pendant les
vérifications réelles était la suivante :

| Opération | Génération | Embeddings |
|---|---:|---:|
| Analyse de l'article | 4 | 1 |
| Recherche sémantique | 0 | 1 |
| Assistant RAG | 1 | 1 |
| Total | 5 | 3 |

Les compteurs observés correspondaient
au fonctionnement nominal attendu.

Les budgets configurés étaient de
100 appels par opération et par jour UTC.

Aucune erreur Gemini 429 réelle
n'a été rencontrée durant ce scénario.

## 17. Validation de la cohérence des bases

Les identifiants des articles déclarés
indexés dans SQLite ont été comparés
aux identifiants présents dans ChromaDB.

Résultat :

```text
SQLite   : {'rss-1'}
ChromaDB : {'rss-1'}
COHERENCE SQLITE CHROMADB : OK
```

Cette vérification confirme la correspondance
des identifiants dans le scénario testé.

Elle ne constitue pas une garantie
d'atomicité entre les deux systèmes.

## 18. Validation de la persistance Docker

Les conteneurs ont été supprimés
et recréés avec :

```powershell
docker compose down
docker compose up -d
```

Les volumes nommés ont été conservés.

Les données suivantes ont ensuite
été vérifiées :

| Donnée | Avant | Après |
|---|---:|---:|
| Articles collectés | 83 | 83 |
| Articles analysés | 1 | 1 |
| Articles indexés | 1 | 1 |
| Articles en attente | 82 | 82 |
| Score de pertinence | 73 | 73 |
| Générations utilisées | 5 | 5 |
| Embeddings utilisés | 3 | 3 |

Le résumé et les mots-clés étaient
également toujours disponibles.

Le document vectoriel rss-1 était
toujours présent dans ChromaDB.

Les compteurs ont été comparés pendant
la même journée UTC.

Aucune perte n'a été observée parmi
les données vérifiées.

## 19. Validation du bulletin hebdomadaire

Le service prepare_report_data()
a été exécuté sous Docker.

Les paramètres de sélection étaient :

| Paramètre | Valeur |
|---|---|
| Période glissante | 7 jours |
| Score minimal | 60 |
| Maximum d'articles | 10 |
| Exclusion des articles envoyés | Activée |

Le résultat contenait un article
éligible avec un score de 73/100.

La préparation du bulletin n'a nécessité
aucun nouvel appel Gemini.

La génération PDF hebdomadaire,
l'envoi SMTP et la mise à jour de
l'historique après envoi restent
à valider dans le workflow combiné.

## 20. Validation du scheduler

Un processus de test indépendant
a été utilisé pour vérifier APScheduler.

Les résultats observés étaient :

| Indicateur | Résultat |
|---|---|
| Scheduler démarré | Oui |
| Nombre de tâches | 1 |
| Identifiant | rss_collection |
| Déclencheur | interval |
| Intervalle | 60 minutes |
| Arrêt propre | Oui |

Ce scénario confirme la création,
le démarrage et l'arrêt du planificateur.

Il ne démontre pas l'exécution effective
d'une collecte automatique par le
scheduler du processus FastAPI principal.

Le raccordement de l'analyse automatique
et du bulletin hebdomadaire reste à finaliser.

## 21. Validation de l'interface Streamlit

Des vérifications visuelles ont été
effectuées dans le navigateur local.

Les éléments observés comprenaient :

- L'interface principale.
- Le thème sombre.
- Le menu de navigation.
- Le tableau de bord.
- Le catalogue RSS.
- Les compteurs d'articles.
- Les statistiques ChromaDB.
- La supervision des budgets Gemini.

Ces vérifications complètent les tests
automatisés des services du frontend.

Elles ne constituent pas une suite
automatisée exhaustive de tests d'interface.

## 22. Synthèse des validations

| Fonctionnalité | État observé |
|---|---|
| Collecte RSS réelle | Validée |
| Déduplication par lien | Validée |
| Stockage SQLite | Validé |
| Analyse Gemini réelle | Validée sur un article |
| Indexation ChromaDB | Validée sur un article |
| Recherche sémantique | Validée sur un scénario |
| Assistant RAG | Validé sur un scénario |
| Budgets Gemini | Validés par tests et compteurs réels |
| Cooldown Gemini | Validé par tests simulés |
| Cohérence des identifiants | Validée |
| Persistance Docker | Validée sur les données vérifiées |
| Interface Streamlit | Vérifications visuelles réalisées |
| Préparation du bulletin | Validée |
| Démarrage du scheduler | Validé |
| Exécution automatique IA | Intégration restante |
| Bulletin PDF hebdomadaire | Intégration restante |
| Envoi SMTP réel | À valider |

## 23. Limites de la validation

Les tests automatisés vérifient des scénarios
définis, mais ne garantissent pas l'absence
de tous les défauts logiciels.

Les validations réelles utilisent un ensemble
limité de données et de requêtes.

Les points suivants nécessitent encore
des vérifications complémentaires :

- Évaluation RAG avec plusieurs articles.
- Mesure de la couverture du code.
- Tests de charge et de performance.
- Mesure des temps de réponse.
- Tests automatisés complets de l'interface.
- Exécution périodique réelle du pipeline IA.
- Génération du bulletin hebdomadaire intégré.
- Envoi SMTP réel et validation de son historique.

## 24. Perspectives d'amélioration

La stratégie de validation pourrait évoluer
avec les fonctionnalités suivantes :

- Mesure de couverture avec pytest-cov.
- Exécution automatique des tests dans une CI.
- Tests sur plusieurs versions Python.
- Tests de charge sur les endpoints.
- Tests d'interface avec un navigateur automatisé.
- Jeu de questions représentatif pour évaluer le RAG.
- Vérification automatique des citations.
- Tests de sauvegarde et de restauration des volumes.
- Mesure de la latence des services Gemini.

Ces éléments constituent des améliorations
possibles et ne sont pas présentés comme
des fonctionnalités déjà réalisées.

## 25. Conclusion

La version ee08862 de TechWatch AI
a été validée avec 281 tests automatisés
sous Windows et Docker Linux.

Les tests sont complétés par des vérifications
réelles couvrant la collecte RSS, l'analyse Gemini,
la recherche sémantique, le RAG et la persistance.

Les résultats démontrent le fonctionnement
des scénarios testés dans les deux environnements.

L'intégration du bulletin hebdomadaire complet
et l'automatisation de bout en bout constituent
les prochaines étapes de validation.

## Scheduled weekly reporting integration test

Test file:

    tests/test_weekly_report.py

Test function:

    test_real_weekly_scheduler_executes_complete_report

This integration test verifies:

- FastAPI lifespan startup and shutdown.
- Real APScheduler startup.
- Registration of the weekly UTC CronTrigger.
- Execution at an accelerated scheduled date.
- Selection of two eligible synthetic articles.
- Real generation of the PDF attachment.
- SMTP message construction and simulated transmission.
- Persistence of sent article identifiers in SQLite.
- Exclusion of previously sent articles.
- Independence from RSS collection and AI analysis.
- Clean scheduler shutdown.

The test uses temporary application data and does not
contact Gemini or an external SMTP server.

### Repeated regression validation

| Environment | Run 1 | Run 2 | Tests passed |
|---|---:|---:|---:|
| Windows | 55.03 s | 58.45 s | 402 |
| Docker Linux | 61.34 s | 51.08 s | 402 |

All four complete test executions passed without failure.

The targeted reporting and scheduler suite passed
138 tests in 23.40 seconds.

The individual scheduled reporting integration test
passed in 11.06 seconds.

The Linux tests ran without external network access,
production volumes, or injected credentials.

These results were obtained on December 10, 2026.
