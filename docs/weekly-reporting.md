# Exécution du bulletin hebdomadaire

Le workflow hebdomadaire sélectionne les articles éligibles, génère un fichier PDF à partir de cette sélection exacte, envoie le PDF par e-mail, puis enregistre les identifiants des articles uniquement après confirmation du succès de l'envoi SMTP. Si aucun article n'est sélectionné, le processus s'arrête avant la génération du PDF et l'envoi de l'e-mail.

## Critères de sélection

Par défaut, les critères de sélection sont les suivants :

- Score minimal : 60.
- Nombre maximal d'articles : 10.
- Période de publication : les 7 derniers jours.
- Exclusion des articles déjà envoyés.

Ces paramètres peuvent être modifiés à l'aide des variables d'environnement suivantes :

- `REPORT_MIN_SCORE`
- `REPORT_MAX_ARTICLES`
- `REPORT_LOOKBACK_DAYS`
- `REPORT_EXCLUDE_SENT`

Les valeurs d'exemple sont disponibles dans le fichier `.env.example`.

## Planification automatique

La planification automatique est désactivée par défaut. Pour l'activer, il faut définir la variable `REPORT_SCHEDULE_ENABLED=true`.

Par défaut, le bulletin est programmé chaque lundi à 08:00 UTC. Les variables suivantes permettent de modifier cette planification :

- `REPORT_SCHEDULE_DAY_OF_WEEK`
- `REPORT_SCHEDULE_HOUR`
- `REPORT_SCHEDULE_MINUTE`

Le scheduler limite chaque tâche à une seule instance simultanée et regroupe les exécutions manquées pendant le fonctionnement du processus.

## Gestion des exécutions simultanées

Le workflow utilise un verrou au niveau du processus ainsi qu'un verrou système sur un fichier situé à côté de la base de données SQLite configurée. Ainsi, plusieurs workers partageant le même chemin de base de données ne peuvent pas exécuter simultanément le bulletin.

Le fichier de verrouillage est volontairement conservé. Le système d'exploitation libère automatiquement le verrou lorsqu'un processus se termine.

APScheduler utilise un stockage de tâches en mémoire. Par conséquent, après un redémarrage, le scheduler programme la prochaine exécution correspondant à la planification configurée, sans rejouer automatiquement une exécution manquée.

## Limites de l'envoi et de l'historique

L'envoi SMTP et l'enregistrement de l'historique dans SQLite ne peuvent pas être validés dans une seule transaction atomique.

Si le processus s'arrête après que le serveur SMTP a accepté le message, mais avant l'enregistrement des articles dans `sent_articles`, une exécution ultérieure peut envoyer les mêmes articles une seconde fois.

Si l'enregistrement de l'historique échoue normalement, le workflow indique que l'e-mail a été envoyé, mais que le bulletin reste incomplet, au lieu de signaler un succès total.

Pour éliminer cette fenêtre de risque, il faudrait mettre en place un mécanisme d'idempotence fourni par le prestataire d'envoi ou un système de boîte d'envoi persistante (*transactional outbox*).

## Scheduled workflow integration validation

The real FastAPI lifespan starts APScheduler and
registers the weekly reporting job using a UTC
CronTrigger.

The integration test replaces the initial trigger
with a nearby date trigger to exercise the complete
reporting workflow without waiting for a weekly
production deadline.

```mermaid
flowchart TD
    API[FastAPI lifespan] --> SCH[APScheduler]
    SCH --> SEL[Select eligible articles]
    SEL --> PDF[Generate real PDF]
    PDF --> SMTP[Mocked SMTP transport]
    SMTP --> SQL[(Temporary SQLite history)]
    SQL --> CHECK[Verify exclusion of sent articles]
    CHECK --> STOP[Stop scheduler]
```

The integration test confirms that:

- The reporting job is registered.
- The scheduled job executes successfully.
- Two synthetic articles are selected.
- A real PDF file is generated.
- The email attachment matches the generated PDF.
- Sent article identifiers are persisted.
- Previously sent articles are excluded.
- RSS collection and AI analysis are not required.
- The scheduler stops cleanly.

### Validation results

| Validation | Result |
|---|---|
| Individual integration test | 1 passed |
| Targeted reporting and scheduler suite | 138 passed |
| Complete Windows suite | 402 passed twice |
| Complete Docker Linux suite | 402 passed twice |

A real SMTP transmission was separately reported
as successful by the reporting contributor on
December 10, 2026.

The automated integration test does not send an
external email.

### Remaining limitations

The accelerated execution validates the real scheduler
engine and reporting workflow, but it does not constitute
a natural weekly production deadline execution.

SMTP acceptance does not guarantee final delivery to
the recipient inbox.

If SMTP accepts a message but history persistence fails,
the email transmission and SQLite transaction cannot be
rolled back atomically.

The reported 132-page PDF still requires inspection
to establish its generation conditions and verify
whether it corresponds to the weekly selection workflow.

The weekly selection is limited to ten articles and
uses stored summaries instead of automatically including
raw RSS content.
