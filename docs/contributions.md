# Contributions et organisation du travail — TechWatch AI

## 1. Présentation du projet

TechWatch AI est un projet collaboratif consacré
à la conception et au développement d'un agent
intelligent de veille technologique.

Le projet combine la collecte automatisée
d'informations, l'intelligence artificielle,
la recherche sémantique, la persistance des données
et la diffusion de bulletins technologiques.

## 2. Membres du projet

| Membre | Responsabilité principale |
|---|---|
| Yassine Benkassou | Intelligence artificielle, RAG et interface |
| Aymen Abouzya | Collecte, automatisation et reporting |

La répartition initiale du travail repose
sur une organisation équilibrée du binôme,
avec un objectif de participation de 50 % chacun.

Cette répartition représente une organisation
des responsabilités et non une mesure exacte
du volume de code ou des heures de travail.

## 3. Organisation collaborative

Le projet repose sur une séparation des modules
afin de permettre le développement parallèle.

Les membres collaborent notamment à travers :

- Une architecture commune.
- Un dépôt GitHub partagé.
- Des branches de développement distinctes.
- Des commits identifiables.
- Des Pull Requests.
- Des échanges techniques réguliers.
- Des tests automatisés.
- Des phases d'intégration contrôlées.

Les contributions sont regroupées progressivement
afin de préserver la stabilité du projet.

## 4. Contribution de Yassine Benkassou

### 4.1. Intelligence artificielle générative

Intégration de Google Gemini pour les opérations
de génération de texte.

Les fonctionnalités développées comprennent :

- Configuration du service Gemini.
- Gestion des paramètres du modèle.
- Validation des entrées.
- Résumé automatique des articles.
- Classification thématique.
- Extraction des mots-clés.
- Scoring de pertinence.
- Gestion des réponses et des exceptions.

### 4.2. Pipeline d'analyse intelligente

Développement du pipeline permettant
de transformer les articles RSS bruts
en informations structurées.

Les responsabilités comprennent :

- Orchestration des opérations IA.
- Enregistrement des analyses dans SQLite.
- Réutilisation des analyses existantes.
- Indexation des articles dans ChromaDB.
- Vérification des documents vectoriels.
- Gestion des erreurs de traitement.
- Limitation du nombre d'articles par cycle.

### 4.3. Embeddings et recherche sémantique

Développement du service de vectorisation
des contenus textuels avec Gemini.

Les fonctionnalités comprennent :

- Génération des embeddings.
- Configuration de ChromaDB.
- Création et gestion de la collection vectorielle.
- Stockage des documents et métadonnées.
- Recherche par proximité sémantique.
- Correspondance des identifiants SQLite et ChromaDB.
- Persistance des documents indexés.

### 4.4. Assistant RAG

Développement d'un moteur de génération
augmentée par récupération documentaire.

Les responsabilités comprennent :

- Récupération des articles pertinents.
- Construction du contexte documentaire.
- Construction des prompts avec LangChain Core.
- Génération des réponses avec Gemini.
- Présentation des sources documentaires.
- Gestion des erreurs et limitations.

### 4.5. API REST intelligente

Développement des endpoints FastAPI
associés aux fonctionnalités IA.

| Endpoint | Fonctionnalité |
|---|---|
| GET /api/ai/status | État du service IA |
| POST /api/ai/analyze | Analyse manuelle |
| POST /api/ai/search | Recherche sémantique |
| POST /api/ai/chat | Assistant RAG |
| GET /api/ai/stats | Statistiques vectorielles |
| POST /api/ai/process | Traitement du catalogue |
| GET /api/ai/catalog | Catalogue RSS enrichi |
| GET /api/ai/quota | Supervision des protections Gemini |

Certaines protections et adaptations de l'API
résultent également des contributions intégrées
depuis la branche develop.

### 4.6. Interface Streamlit

Développement de l'interface utilisateur
permettant d'exploiter les services du backend.

Les fonctionnalités comprennent :

- Tableau de bord dynamique.
- Catalogue des articles RSS.
- Filtres et recherche dans le catalogue.
- Présentation des résumés et scores.
- Analyse manuelle des articles.
- Recherche sémantique.
- Assistant IA.
- Présentation des sources.
- Supervision des budgets Gemini.
- Gestion des erreurs HTTP.

### 4.7. Préparation du bulletin hebdomadaire

Développement des services de sélection
des articles destinés au bulletin.

Les fonctionnalités comprennent :

- Configuration du score minimal.
- Sélection sur une période glissante.
- Limitation à dix articles.
- Tri par pertinence.
- Normalisation des dates en UTC.
- Exclusion des articles déjà envoyés.
- Gestion persistante de l'historique des articles.

La préparation du bulletin ne nécessite
aucun appel supplémentaire à Gemini.

La génération finale du PDF, son envoi SMTP
et leur orchestration automatique relèvent
de l'intégration avec la contribution d'Aymen.

### 4.8. Protection des ressources Gemini

Développement de mécanismes de robustesse
pour contrôler les appels aux services IA.

Les fonctionnalités comprennent :

- Budget journalier persistant.
- Budgets distincts de génération et d'embeddings.
- Réservations atomiques avec SQLite.
- Protection contre les dépassements concurrents.
- Enregistrement des erreurs de quota.
- Cooldown persistant.
- Protection des appels manuels et automatiques.
- Supervision via FastAPI et Streamlit.

Ces mécanismes limitent la consommation
locale, sans représenter les quotas officiels
attribués par Google.

### 4.9. Conteneurisation

Développement de la configuration Docker
et Docker Compose du projet.

Les responsabilités comprennent :

- Création du Dockerfile.
- Création du fichier .dockerignore.
- Orchestration du backend et du frontend.
- Configuration du réseau partagé.
- Configuration des volumes persistants.
- Configuration du chemin SQLite.
- Protection des paramètres confidentiels.
- Vérification de la communication HTTP.
- Validation des tests sous Linux.
- Validation de la persistance réelle.

### 4.10. Tests et documentation

Développement de tests automatisés
associés aux fonctionnalités IA, RAG,
aux budgets Gemini et à la persistance.

Rédaction de documentation technique
sur l'architecture, le pipeline, le RAG,
les quotas, l'API et Docker.

Les résultats de validation sont documentés
dans les fichiers du dossier docs.

## 5. Contribution d'Aymen Abouzya

### 5.1. Collecte RSS

Développement des fonctionnalités
de récupération des articles technologiques.

Les responsabilités comprennent :

- Lecture des flux RSS.
- Extraction des informations des articles.
- Gestion des sources.
- Gestion des erreurs de collecte.
- Amélioration de la robustesse de l'ingestion.

### 5.2. Persistance initiale SQLite

Développement de la structure initiale
de stockage des articles collectés.

Les responsabilités comprennent :

- Modèle relationnel des articles RSS.
- Initialisation de la base SQLite.
- Enregistrement des articles.
- Déduplication par lien.
- Consultation des données stockées.

La persistance des analyses, des budgets,
des blocages et d'autres données a ensuite
été enrichie durant les phases d'intégration.

### 5.3. API d'ingestion

Développement des routes FastAPI
de collecte et de consultation des articles.

Les fonctionnalités comprennent notamment :

- POST /api/ingest.
- GET /api/articles.
- Validation des URL demandées.
- Restriction aux flux RSS configurés.
- Retour des compteurs de collecte.
- Gestion des erreurs de stockage.

### 5.4. Automatisation RSS

Développement du scheduler fondé
sur APScheduler.

Les responsabilités comprennent :

- Configuration des flux RSS.
- Configuration de l'intervalle de collecte.
- Démarrage du planificateur.
- Arrêt du planificateur.
- Intégration au cycle de vie de FastAPI.

Le raccordement automatique du pipeline IA
au scheduler constitue une tâche d'intégration
à finaliser entre les deux membres.

### 5.5. Génération des rapports PDF

Développement des fonctionnalités
de génération des rapports technologiques.

Les responsabilités comprennent :

- Construction des documents PDF.
- Présentation des articles.
- Présentation des métadonnées.
- Exploitation des résumés disponibles.
- Enregistrement des rapports générés.

L'adaptation au bulletin hebdomadaire filtré
fait partie des modifications locales annoncées
par Aymen et restant à intégrer.

### 5.6. Service d'envoi SMTP

Développement du service d'envoi
des rapports PDF par courrier électronique.

Les responsabilités comprennent :

- Configuration du serveur SMTP.
- Gestion des paramètres confidentiels.
- Construction du message.
- Ajout du PDF en pièce jointe.
- Transmission du rapport.
- Gestion des erreurs SMTP.

### 5.7. Bulletin hebdomadaire

Aymen a indiqué avoir développé localement
des adaptations relatives au bulletin hebdomadaire.

Les fonctionnalités annoncées comprennent :

- Exploitation de prepare_report_data().
- Génération du bulletin PDF.
- Envoi du bulletin par SMTP.
- Enregistrement des articles envoyés
  après confirmation de l'envoi.
- Gestion des doublons.
- Validation des identifiants.

Au moment de cette documentation,
ces dernières modifications ne disposent pas
encore d'un commit distant dédié identifié.

Elles doivent être comparées avec la version
Docker avant leur intégration définitive.

### 5.8. Tests et documentation

Aymen contribue également aux tests
de collecte, de persistance, d'API,
de planification et de reporting.

Une suite locale de 171 tests réussis
a été annoncée pour ses modifications.

Ce résultat est déclaré par le collaborateur.
Il ne constitue pas encore une validation
de la version combinée du projet.

## 6. Responsabilités communes

| Domaine | Responsabilité |
|---|---|
| Architecture générale | Conception collaborative |
| Contrats entre modules | Coordination technique |
| GitHub | Gestion des contributions |
| Intégration | Compatibilité des fonctionnalités |
| Tests | Validation des contributions combinées |
| Documentation | Présentation du système |
| Déploiement final | Validation de la version commune |
| Rapport académique | Rédaction collaborative |
| Soutenance | Présentation du projet |

## 7. Historique des contributions de Yassine

Les vingt commits fonctionnels personnels
identifiés sont présentés ci-dessous.

| N° | Commit | Fonctionnalité |
|---:|---|---|
| 1 | 5aca93d | Intégration de Gemini |
| 2 | 2c0e7b9 | Résumé automatique |
| 3 | 733df15 | Classification des articles |
| 4 | 8854b9f | Mots-clés et scoring |
| 5 | 8387d83 | Pipeline d'analyse IA |
| 6 | d3b525c | Embeddings et ChromaDB |
| 7 | a1bc7ff | Assistant RAG avec LangChain |
| 8 | 5289d2b | FastAPI et Streamlit |
| 9 | 6f40d2d | Tableau de bord dynamique |
| 10 | 3243602 | Configuration et API unifiées |
| 11 | 45f8445 | Intégration SQLite, Gemini et ChromaDB |
| 12 | 03f8f08 | Catalogue RSS enrichi |
| 13 | 4c4e0b5 | Analyse automatique et préparation du bulletin |
| 14 | f5dc1c4 | Sélection hebdomadaire et historique |
| 15 | 110ef4d | Limite maximale de dix articles |
| 16 | 6aea704 | Protection persistante et cooldown |
| 17 | 05aa1e0 | Budgets journaliers atomiques |
| 18 | d9f735d | Supervision des quotas et erreurs HTTP |
| 19 | 9ed1ee8 | Protection des appels manuels et automatiques |
| 20 | ee08862 | Docker Compose et stockage persistant |

Les identifiants courts permettent de retrouver
les commits correspondants dans GitHub.

Cette liste présente les contributions
fonctionnelles identifiées et ne représente
pas l'intégralité des opérations Git.

Les commits de fusion sont distingués
des commits fonctionnels personnels.

## 8. Contributions identifiées d'Aymen

Les commits suivants ont notamment été
identifiés dans les branches distantes.

| Commit | Contribution |
|---|---|
| 523bcc9 | Collecte RSS, base de données, API et reporting |
| ac56344 | Résolution des chemins de configuration Gemini et ChromaDB |
| 25356e0 | Robustesse de l'ingestion et amélioration du reporting |

Cette liste est partielle.

Elle doit être complétée avec Aymen
lors de la publication de ses modifications
relatives au bulletin hebdomadaire.

## 9. Intégration collaborative

Le commit de fusion 45ca516 a permis
d'intégrer les contributions de develop
avec les protections IA et la supervision
des quotas.

Cette phase a nécessité notamment :

- La résolution de conflits Git.
- La conservation de la configuration Gemini.
- La conservation des protections IA.
- La compatibilité avec les restrictions locales.
- L'adaptation de certains tests HTTP.
- La validation de la suite automatisée combinée.

La version Docker ee08862 repose
sur cette intégration intermédiaire.

Elle ne contient pas encore les dernières
modifications locales de reporting d'Aymen.

## 10. Organisation des branches Git

| Branche | Fonction |
|---|---|
| main | Branche principale |
| develop | Intégration commune |
| feature/aymen | Contributions initiales d'Aymen |
| feature/yassine | Fonctionnalités IA initiales et enrichissements |
| feature/ai-hardening | Robustesse et protection Gemini |
| feature/integration-final | Intégration intermédiaire |
| feature/docker-deployment | Conteneurisation validée |
| feature/technical-documentation | Documentation technique |

Les branches spécialisées permettent
de conserver des versions de référence
avant les fusions finales.

## 11. Version de référence

La version fonctionnelle utilisée
pour la documentation est :

Branche : feature/docker-deployment

Commit :

ee088628c67d2f6f980c08c716351fc13422ed27

Date de validation : 10 décembre 2026.

## 12. Résultats de validation combinée

Les résultats obtenus pour cette version
sont présentés ci-dessous.

| Indicateur | Résultat |
|---|---|
| Tests automatisés Windows | 281 réussis |
| Tests automatisés Docker Linux | 281 réussis |
| Articles RSS conservés | 83 |
| Liens uniques | 83 |
| Doublons de liens | 0 |
| Articles réellement analysés | 1 |
| Articles réellement indexés | 1 |
| Score de pertinence | 73/100 |
| Recherche sémantique | Validée |
| Assistant RAG | Validé avec source |
| Persistance Docker | Validée |
| Préparation du bulletin | Validée |
| Scheduler RSS de test | Démarrage et arrêt validés |

Les 281 tests représentent la suite
combinée de la version de référence.

Ils ne doivent pas être attribués
exclusivement à un seul membre.

Les 171 tests locaux annoncés par Aymen
ne doivent pas être additionnés aux 281 tests
sans vérifier les scénarios communs.

## 13. Intégration finale restante

Les prochaines tâches collaboratives comprennent :

- Publication des modifications locales de reporting.
- Comparaison des implémentations.
- Résolution des éventuels conflits.
- Intégration de run_automatic_analysis() au scheduler.
- Génération du bulletin hebdomadaire filtré.
- Validation de l'envoi SMTP.
- Validation de l'historique après envoi.
- Vérification de la protection Gemini.
- Validation complète sous Windows et Docker Linux.
- Actualisation de la documentation.
- Fusion contrôlée dans develop.

## 14. Équilibre des contributions

La quantité de commits ne constitue pas
une mesure suffisante de la participation
individuelle à un projet collaboratif.

La complexité des tâches, les responsabilités,
la conception, les tests, la documentation
et les efforts d'intégration doivent également
être considérés.

La répartition prévue de 50 % par membre
reflète l'organisation initiale du binôme.

L'évaluation finale des contributions doit
prendre en compte l'ensemble des travaux
effectivement réalisés et validés.

## 15. Dépôt GitHub

Le dépôt du projet est disponible à l'adresse :

https://github.com/yassine-580/TechWatch-AI

L'historique Git et les Pull Requests
permettent de retrouver les contributions,
les modifications et les étapes d'intégration.

Les fichiers confidentiels, les clés API,
les identifiants SMTP et les données locales
ne doivent pas être publiés dans le dépôt.

## 16. Conclusion

TechWatch AI repose sur la complémentarité
de deux domaines techniques principaux.

La collecte, la persistance initiale,
l'automatisation et le reporting permettent
d'alimenter et de diffuser les informations.

L'intelligence artificielle, la recherche
sémantique, le RAG et l'interface permettent
d'enrichir et d'exploiter ces informations.

L'intégration collaborative, les protections
Gemini, les tests et la conteneurisation
contribuent à la robustesse du système.

La finalisation du projet repose sur une
validation commune des fonctionnalités
et de leur orchestration complète.
