# Automatic AI analysis - TechWatch AI

## 1. Objective

Automatically analyze pending RSS articles after
a successful scheduled RSS collection.

## 2. Configuration

| Variable | Default |
|---|---|
| AI_AUTO_ANALYSIS_ENABLED | false |
| AI_ANALYSIS_LIMIT | 3 |
| RSS_COLLECTION_INTERVAL_MINUTES | 60 |
| GEMINI_DAILY_GENERATION_BUDGET | 100 |
| GEMINI_DAILY_EMBEDDING_BUDGET | 100 |
| GEMINI_QUOTA_COOLDOWN_MINUTES | 60 |

Accepted activation values:

- true, 1, yes.
- false, 0, no.

Invalid values raise a configuration error.

## 3. Components

| Module | Responsibility |
|---|---|
| backend/automation/scheduler.py | Scheduled orchestration |
| backend/integration/automatic_analysis.py | AI activation and cycle protection |
| backend/integration/pipeline.py | Article analysis and indexing |
| backend/ai/quota_budget.py | Persistent daily budgets |
| backend/ai/quota_guard.py | Persistent Gemini cooldown |

## 4. Execution flow

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant C as RSS ingestion
    participant DB as SQLite
    participant A as Automatic analysis
    participant Q as Gemini protection
    participant P as Article pipeline

    S->>C: Collect configured RSS feeds
    C->>DB: Save and deduplicate
    C-->>S: Collection results

    alt Automatic AI enabled
        S->>A: run_automatic_analysis()
        A->>Q: Check cooldown and daily budgets

        alt AI operations available
            A->>P: run(limit)
            P->>DB: Persist analysis
            P-->>A: Processing results
        else Active protection
            Q-->>A: Skip cycle
        end

        A-->>S: AI cycle results
    end
```

## 5. Failure handling

- Ingestion failure prevents automatic AI execution.
- AI failure preserves successful ingestion results.
- Active cooldown prevents creation of the pipeline.
- Exhausted daily budget prevents automatic processing.
- Existing pending articles can be processed even
  when no new article has been collected.
- The next scheduled cycle can attempt processing
  again when the protection conditions allow it.

## 6. Weekly reporting

Weekly reporting remains independently scheduled.

The automatic AI cycle does not directly generate
a PDF or send an email.

SMTP scheduling is controlled separately by
REPORT_SCHEDULE_ENABLED.

## 7. Resource consumption

A complete article analysis and indexation
normally requires four text-generation calls
and one embedding call.

For three new articles, nominal consumption is
twelve generation calls and three embedding calls.

Retries may increase local budget consumption.

Persistent local budgets are not official
Google Gemini account quotas.

## 8. Concurrency limitations

The RSS job uses max_instances=1 and coalesce=True.

The application should run with one FastAPI
worker and one scheduler instance.

Process-local protections do not constitute
a distributed scheduling system.

Weekly reporting can run concurrently with
the automatic AI cycle.

## 9. Automated tests

| Test file | Tests |
|---|---|
| tests/test_auto_analysis_config.py | 18 |
| tests/test_scheduled_ai.py | 12 |
| Total new tests | 30 |

Run targeted tests:

```powershell
python -m pytest tests/test_auto_analysis_config.py tests/test_scheduled_ai.py -v
```

Run the complete suite:

```powershell
python -m pytest -q
```

## 10. Windows validation

Date: 2026-12-10.

- Python: 3.11.9.
- Tests collected: 393.
- Tests passed: 393.
- Tests failed: 0.
- Duration: 44.13 seconds.

Docker Linux validation and real scheduled
execution remain pending.

## 11. Safe activation

Automatic AI is disabled by default.

Do not enable real scheduled analysis until
Gemini configuration and local budgets have
been reviewed.

Never commit API keys or SMTP credentials.

## 12. Related documentation

- [Architecture](architecture.md)
- [AI pipeline](ai_pipeline.md)
- [Gemini quota management](quota_management.md)
- [Weekly reporting](weekly-reporting.md)
- [Docker deployment](docker_deployment.md)
- [Testing](testing.md)
