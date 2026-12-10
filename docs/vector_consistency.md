# Vector Consistency and Runtime Hardening

## 1. Purpose

TechWatch AI uses an embedded persistent ChromaDB collection
to store and retrieve article embeddings.

This document describes the supported deployment architecture,
an observed cross-process consistency issue, experimental
validation results, and regression tests.

## 2. Supported runtime architecture

The supported deployment uses one Uvicorn worker.

FastAPI, APScheduler, the AI pipeline, semantic search,
and the RAG engine execute within the same backend process.

Streamlit communicates with the backend through HTTP.

```mermaid
flowchart TD
    UI[Streamlit] --> API

    subgraph Backend[Single Uvicorn worker]
        API[FastAPI]
        SCH[APScheduler]
        PIPE[ArticlePipeline]
        RAG[RAG Engine]
        VS[VectorStore]

        API --> PIPE
        API --> RAG
        SCH --> PIPE
        PIPE --> VS
        RAG --> VS
    end

    PIPE --> SQL[(SQLite)]
    VS --> CHR[(Persistent ChromaDB)]
    PIPE --> GEM[Gemini API]
    VS --> GEM
    RAG --> GEM
```

APScheduler executes background jobs using threads inside
the backend process.

The application pipeline lock coordinates analysis cycles
within that process. It is not a distributed lock.

## 3. Observed consistency issue

During integration testing on December 10, 2026, a temporary
external Python process executed a scheduled analysis cycle
against the persistent application storage.

The cycle successfully analyzed and indexed a second article.

SQLite and direct ChromaDB inspection reported two indexed
articles, but semantic search through the existing FastAPI
process returned only the previously indexed article.

The observed behavior was consistent with a stale vector
search state following a cross-process write.

This experiment does not establish the internal root cause
of the ChromaDB behavior.

## 4. Recovery and verification

The backend and frontend containers were stopped gracefully
and recreated without removing persistent volumes.

Both stored embeddings remained available.

Direct self-search tests returned the correct document
for each stored embedding.

Semantic search through FastAPI subsequently returned
both articles in the expected order.

The RAG engine retrieved the correct source and produced
a relevant answer in French.

No embedding regeneration or database reconstruction
was necessary.

## 5. Same-process experimental validation

A third article was analyzed through:

    POST /api/ai/process?limit=1

The application then immediately executed semantic search
and a RAG request through FastAPI.

All three articles were visible without restarting
the backend.

| Indicator | Before | After |
|---|---:|---:|
| Collected articles | 97 | 97 |
| Analyzed articles | 2 | 3 |
| Indexed articles | 2 | 3 |
| Pending articles | 95 | 94 |
| Failed analyses in the tested cycle | 0 | 0 |

The new article was identified as rss-3.

Its title was:

Muse now integrates with Adobe, HubSpot, and more business platforms

The semantic search results were:

| Rank | Document | Cosine distance |
|---:|---|---:|
| 1 | rss-3 | 0.055564880 |
| 2 | rss-1 | 0.433819473 |
| 3 | rss-2 | 0.476041436 |

The RAG engine also retrieved rss-3 as its first source.

The backend container start timestamp remained unchanged
throughout the experiment.

## 6. Gemini budget validation

The same-process experiment consumed five additional text
generation calls and three additional embedding calls.

| Operation | Before | After | Local daily limit |
|---|---:|---:|---:|
| Text generation | 12 | 17 | 100 |
| Embeddings | 11 | 14 | 100 |

No active cooldown or exhausted local budget was reported.

These counters represent application-level reservations,
not the official quotas of the Gemini provider.

## 7. Deployment constraints

Both Dockerfile and compose.yaml explicitly configure:

    --workers 1

Operational requirements:

- Keep one backend worker and one backend replica.
- Do not run independent analysis processes against the
  same active ChromaDB directory.
- Use the FastAPI endpoints for application operations.
- Stop the backend before offline vector database
  maintenance.
- Preserve persistent volumes during container replacement.
- Do not use docker compose down -v for ordinary restarts.

The single-worker setting prevents accidental worker
multiplication in the supplied Docker configuration.

It does not physically prevent external processes from
opening the same ChromaDB directory.

A future distributed deployment should evaluate a separate
ChromaDB server and an appropriate coordination strategy.

## 8. Scheduler observability

The FastAPI lifespan configures the scheduler logger at
INFO level before starting APScheduler.

When Uvicorn logging handlers are available, scheduler
messages can propagate through the Uvicorn logging hierarchy.

The scheduler is stopped during application shutdown.

The Gemini dashboard describes budget availability without
implying that scheduled AI analysis is enabled.

Docker log delivery was verified using an isolated
validation container on December 10, 2026.

Scheduler startup and shutdown messages were visible
in the Uvicorn logs. The container exited with code 0.

The existing application containers and persistent
volumes were not replaced during this validation.

## 9. Regression tests

The following test files cover the hardening changes:

### tests/test_vector_consistency.py

Five tests verify:

- Immediate visibility of newly indexed articles.
- Visibility through an existing VectorStore instance.
- Visibility of writes performed from another thread.
- Visibility of vector updates.
- Visibility of vector deletions.

These tests use deterministic embeddings and temporary
ChromaDB directories.

### tests/test_scheduler_lifespan.py

Three tests verify:

- Real APScheduler startup and shutdown through FastAPI.
- Execution of a real scheduled job in the API process.
- Scheduler INFO logging configuration.

External RSS, Gemini, and SMTP operations are mocked.

### Targeted validation

On December 10, 2026, the targeted regression suite
completed successfully on Windows:

    35 passed in 12.95s

The complete regression suite was also validated:

| Environment | Python | Tests passed | Duration |
|---|---|---:|---:|
| Windows | 3.11.9 | 401 | 40.60 seconds |
| Docker Linux | 3.11.18 | 401 | 57.51 seconds |

Both environments passed pip check.

The Docker test suite ran without external network
access, production volumes, or injected credentials.

## 10. Remaining limitations

The observed multiprocess issue is avoided by the supported
single-process deployment model.

The current implementation does not guarantee consistency
for independent processes writing to the same ChromaDB
directory.

The real semantic-search experiment used a small corpus
of three indexed articles. It is a functional validation,
not a large-scale retrieval benchmark.

The scheduler lifecycle tests use mocked external services.
They do not independently demonstrate a live scheduled
Gemini cycle inside the deployed FastAPI process.

The real weekly SMTP delivery workflow is validated
separately from these vector consistency experiments.
