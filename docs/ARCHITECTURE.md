# QuantCI System Architecture

## Architecture Overview

QuantCI separates repository decisions from offline experiments. The [repository map](../README.md#repository-structure) links to the entry points for each workflow.

## Live CI decision path

1. The [CI client](../integrations/quantci_ci/client.py) scans the checkout and validates commit-impact evidence before running pytest. Missing or uncertain evidence keeps the full-suite veto in place.
2. The [selection service](../backend/app/continuous/selection.py) checks repository access, uses eligible past observations, reserves mandatory tests and ranks optional tests within the remaining budget.
3. The client runs pytest and reports observations. A recommendation alone supplies no execution evidence.
4. [Shadow analytics](../backend/app/continuous/analytics.py) matches a recommendation to its full-suite outcome. [Readiness](../backend/app/continuous/statistics.py) applies repository policy to eligible evidence. The UI shows missing evidence separately from missed failures.

## Application layout

The React/FastAPI application is separate from the research pipeline. FastAPI serves the built frontend at `/` and `/app`; Vite provides the frontend development server. PostgreSQL stores the application's historical dataset.

| Directory                  | Responsibility                                                                                            |
| -------------------------- | --------------------------------------------------------------------------------------------------------- |
| `frontend/src/pages`       | Route-level landing, dashboard, projects, and optimizer views, with page styles                           |
| `frontend/src/components`  | Brand, historical evaluation, and source review presentation                                              |
| `frontend/src/hooks`       | Request lifecycle, optimizer state, in-memory review session, and motion                                  |
| `frontend/src/lib`         | HTTP handling, number formatting, and candidate validation                                                |
| `frontend/src/data`        | Published historical evidence consumed by the UI                                                          |
| `backend/app/api`          | HTTP validation, status codes, and response handling                                                      |
| `backend/app/history`      | CSV processing, history scoring, selection, and migration utilities                                       |
| `backend/app/intelligence` | Repository inspection, ML evidence, model validation guidance, ordered test planning, and impact analysis |
| `backend/app/uploads`      | Archive validation and temporary upload storage                                                           |
| `backend/app/database.py`  | Database connections and pooling                                                                          |
| `backend/migrations`       | Versioned Alembic schema migrations                                                                       |
| `backend/tests`, `tests`   | Backend and research regression suites                                                                    |
| `frontend/e2e`             | Browser workflows and accessibility assertions                                                            |
| `scripts/validation`       | Independent verification of API results and published evidence                                            |
| `src`                      | Research, model training, optimization experiments, and legacy Streamlit demo                             |
| `results`                  | Versioned research outputs; no credentials or database files                                              |

The historical API accepts only candidates in the selected repository's training history. The published held-out evaluation is a research protocol: it includes observed held-out test groups, with a smoothed prior and training-median duration for unseen tests. Its failure counts describe that historical experiment, not predictions for a new repository.

CSV previews are session-only. Earlier versions of the impact and dependency analyzers are available in Git history.

## Source review flow

`Projects` imports a public GitHub repository, ZIP, Python file, or notebook, then requests a token-protected review. `useProjectReview` retains the report and upload capability in memory while navigating the workspace; browser refresh ends that UI session. Export contains the report, never the upload token.

The `api/project_review.py` router owns HTTP validation and upload limits. `intelligence/ml_review.py` inspects Python ASTs and notebook code cells without executing imports, code, or weights. `model_validation.py` supplies task-specific suggested metrics. `project_review.py` composes findings and existing inventory/discovery results. `test_plan.py` orders checks and schedules an estimated-duration prefix using decimal arithmetic.

The default stages are source, security, data, preprocessing, unit/inference, training, evaluation, integration, and performance. ML-specific stages are omitted for projects without supported ML evidence unless discovered test names suggest them. Existing Python cases get suggested pytest argument lists; other supported test files are listed at file level. Missing stages become explicit recommended checks. These are not executed tests or verified dependencies.

Source review never certifies model safety, accuracy, domain suitability, runtime savings, or financial cost. It reports missing evidence and parsing coverage. See [ML project review](ML_PROJECT_REVIEW.md).

## Research pipeline

```mermaid
flowchart TB
    subgraph Data Layer
        A[LRTS Dataset]
        B[Test Execution Records]
        C[Commit Metadata]
    end

    subgraph Processing Layer
        D[Dataset Validation]
        E[Normalization]
        F[Temporal Splitting]
        G[Feature Engineering]
    end

    subgraph Intelligence Layer
        H[Logistic Regression]
        I[Random Forest]
        J[Risk Prediction]
    end

    subgraph Optimization Layer
        K[Candidate Selection]
        L[Greedy Solver]
        M[CP-SAT Solver]
        N[QUBO Formulation]
        O[Ising Conversion]
        P[QAOA Simulator]
        Q[Slack Repair]
    end

    subgraph Presentation Layer
        R[Evaluation Engine]
        S[Streamlit Dashboard]
        T[Research Reports]
    end

    A --> B
    A --> C
    B --> D
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    G --> I
    H --> J
    I --> J
    J --> K
    K --> L
    K --> M
    K --> N
    N --> O
    O --> P
    P --> Q
    L --> R
    M --> R
    Q --> R
    R --> S
    R --> T
```

## Design Principles

- Modular implementation
- Local-first execution
- Reproducible experimentation
- Temporal data separation
- Conservative execution constraints
- Independent solution verification
- Transparent research limitations

## Data Storage

Raw data, processed datasets, trained models and experiment artifacts are stored locally.

The API uses PostgreSQL configured through `.env`. SQLite remains available to research tools and is retained as the migration source. No paid cloud service is required.

## Deployment

Follow the [engineering harness](ENGINEERING_HARNESS.md) to run the complete workspace locally and the [deployment guide](DEPLOYMENT.md) to verify a release.

The legacy Streamlit research dashboard and research pipeline use the Python environment separately from the React workspace.
