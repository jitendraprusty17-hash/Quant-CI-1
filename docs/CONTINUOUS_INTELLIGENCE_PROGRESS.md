# Continuous intelligence implementation

## Phase 0 — Audit

Inspected repository structure, README, dependencies, database schema/migration, routes, upload authorization, optimizers, deployment files, CI workflows, configuration, and tests. See `CONTINUOUS_INTELLIGENCE_AUDIT.md` for findings and design.

Observed baseline: 713 Python tests passed and 11 PostgreSQL tests initially failed to connect because Docker was stopped. Started the existing Docker installation and existing PostgreSQL container; reran all 11 database tests successfully. Frontend: 20 passed. Python 3.14.10; dependency consistency and Ruff checks passed. No deployment was performed.

## Phase 1 — Persistence and ownership

Added `continuous/tables.py`, `auth.py`, `schemas.py`, `provision.py`, `api/repositories.py`, migration `0002_ownership.py`, and ownership tests. Modified migration metadata, app router/CORS/error registration, and test fixtures.

The operator provisions owners locally. Bearer secrets contain 256 random bits and are stored only as SHA-256 hashes. Owner and repository integration credentials expire and can be revoked. Repository authorization uses internal owner IDs; supplied GitHub metadata grants no privileges. Integration credentials cannot manage repositories or create credentials. Archiving preserves data and revokes integrations. The new composite foreign key also prevents cross-owner credential associations at the database level.

No new dependency was required. Existing API routes and research tables remain unchanged. In isolated PostgreSQL schemas, all 16 ownership and migration regression tests passed. Credentials are returned once on creation; list responses exclude both secrets and hashes.

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests/test_repository_ownership.py backend/tests/test_postgres_migration.py -q --postgres
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m backend.app.continuous.provision --name "Local owner"
```

The provisioning command prints a secret once; run it privately and save the credential securely. No owner credential has been generated for the user's live database during development. Provisioning another credential for an existing owner uses `--owner-id`; revocation uses `--revoke CREDENTIAL_ID`. Operator access to the database is the trust boundary. This is not GitHub OAuth or proof of GitHub repository ownership.

## Phase 2 — Authenticated JUnit ingestion

Objective: extend the existing FastAPI application with transactional repository history. Added `continuous/junit.py`, `ingestion.py`, `limits.py`, migration `0003_ingestion.py`, and parser/ingestion tests. Extended models, schemas, and repository routes. Added `defusedxml==0.7.1` to reject DTDs, entities, and external references. Existing upload/review endpoints are preserved.

The parser bounds bytes, nodes, depth, identities, and records. Exact pytest node IDs are retained; ambiguous duplicate identities are rejected. Runs distinguish workflow attempts, jobs, and test retry attempts. Receipts deduplicate by report identity/content, and a per-repository transaction lock serializes concurrent ingestion. No raw XML, logs, or failure stack traces are stored in PostgreSQL. A failed transaction leaves no partial observations. Missing duration stays unknown.

Command: `python -m pytest backend/tests/test_junit.py backend/tests/test_live_ingestion.py backend/tests/test_repository_ownership.py backend/tests/test_postgres_migration.py --postgres -q`. Observed initial phase verification: 35 passed. Later regression verifies identical XML with a distinct retry attempt adds an observation. Limits: bounded synchronous ingestion, no artifact queue, no automatic ingestion from untrusted PRs. Next: temporal statistics.

## Phase 3 — Historical statistics and readiness

Added `continuous/statistics.py` and `test_live_statistics.py`; extended schemas and read endpoints. SQL computes repository-specific counts, eligible pass/fail denominators, positive duration estimates, recent failures, and Beta-binomial estimates. Both execution time and server availability must precede a selection cutoff. Estimates are not claimed to be calibrated probabilities. Statistics are computed from stored observations, avoiding mutable training-cache leakage.

Readiness distinguishes collecting, insufficient history, stale history, shadow evaluation, and readiness for selective execution. Default thresholds are disclosed operator policy. Skips/errors/unknowns are not converted to passes. No dependency changes. Command: `python -m pytest backend/tests/test_live_statistics.py backend/tests/test_live_ingestion.py --postgres -q`. Observed: 8 passed. Limits: no learned cross-repository model; renamed test IDs start new history. Next: selection.

## Phase 4 — Mandatory-aware recommendations

Added `continuous/selection.py`, migration `0004_selection.py`, and `test_live_selection.py`. Reused the existing Decimal-aware greedy optimizer and preserved its public research endpoints. Added persistent recommendation/candidate snapshots and critical-test management. Explicit IDs, critical tests, markers, categories, new/changed tests, and under-observed/stale tests can be mandatory. Unknown durations, unresolved mandatory tests, and over-budget mandatory sets are explicit fallback conditions. Recommendations remain inspectable when no selective execution is safe.

No dependency changes. Command: `python -m pytest backend/tests/test_live_selection.py backend/tests/test_postgres_migration.py --postgres -q`. Observed: 16 passed. Limits: estimates describe sequential test time, greedy is not an optimality guarantee, source-to-test mapping is not inferred automatically. Next: CI execution/reporting.

## Phase 5 — Real pytest CI integration

Added `integrations/quantci_ci/client.py`, `pytest_plugin.py`, the GitHub Actions template, and `test_ci_client.py`. The client collects exact node IDs, requests a recommendation, executes pytest, strips logs/failure details from the retained JUnit report, and posts outcomes. Failed pytest results retain their exit status. Required ingestion failures also fail an otherwise passing command. The integration token is removed from pytest subprocess environments. Remote submission requires HTTPS; redirects are rejected.

The workflow uses verified immutable checkout/setup-python/upload-artifact revisions and `contents: read`. Only trusted default-branch contexts receive integration credentials. PRs run without them. No `pull_request_target` is used. Template installation is explicit and no workflow was deployed or dispatched remotely. pytest and defusedxml are required in the target project. Command: `python -m pytest backend/tests/test_ci_client.py -q`. Initial 7 passed; malformed-selection coverage later raised this to 8. Next: matched shadow outcomes.

## Phase 6 — Temporal shadow evaluation

Added `continuous/analytics.py` and `test_live_analytics.py`; connected readiness and owner mode changes to measured evidence. Migration `0005_run_reference.py` adds the composite recommendation/run foreign key. Ingestion validates repository, commit, and selection-before-execution linkage. Complete full-suite outcomes must match every candidate identity. Partial, selective, skipped/error/unknown, or retrospective outcomes cannot certify recall. No-failure recall is null. Metrics include missed/caught failures, precision, recall, selection rate, estimated sequential runtime reduction, and estimated budget compliance. Actual CI savings remain null.

No dependency changes. Command: `python -m pytest backend/tests/test_live_analytics.py backend/tests/test_live_selection.py backend/tests/test_ci_client.py --postgres -q`. Observed: 16 passed before later added malformed-file coverage. Subsequent analytics/ingestion regression: 9 passed. Limits: latest 100 linked runs, one evaluation per recommendation, no confidence guarantee for policy thresholds. Next: frontend.

## Phase 7 — Repository workspace and landing page

Added `frontend/src/pages/Repositories.jsx`, `repositories.css`, `hooks/useRepositories.js`, and `e2e/repositories.spec.js`. Updated workspace navigation, responsive navigation CSS, and the scrollable landing page. Reused existing typography, colors, buttons, and page structure. Added owner session access, registration, observed tests/runs, readiness, recommendation explanations, credential creation/revocation, downloadable workflow, mandatory IDs, execution mode, and archive/restore. Credentials remain in memory; empty states contain no invented analytics. Branding stays Quant Ci with no visible version suffix.

No npm dependency changes. `npm run lint`, `npm test`, `npm run build`, and Edge/axe tests verify the change. 20 frontend tests passed. Browser checks found a 320px navigation overflow introduced by the additional link; a two-column mobile navigation fixed it. A CSS class shared with the old dashboard was scoped to avoid changing that view. All four initially affected browser scenarios then passed. Limits: bounded dashboard lists; the API supports pagination. Next: selective execution proof.

## Phase 8 — Explicit selective execution

Added `test_ci_end_to_end.py`. Hardened the pytest plugin against malformed selections and unresolved identities; incomplete discovery falls back to full execution. Filtered `-k`/`-m` collections are not represented as complete suites. Both owner opt-in and the client's `--allow-selective` flag are required. Readiness is rechecked on every recommendation. Periodic full suites and stale-history fallback remain enforced. An empty proposal never enables selective mode.

The end-to-end test starts a real HTTP server with an isolated PostgreSQL schema and launches the CI client three times. Two full runs generate evidence; the third selects the mandatory failing test. Five observations and three failures are persisted. pytest returns failure each time, and raw failure details are absent from retained XML. Command: `python -m pytest backend/tests/test_ci_end_to_end.py backend/tests/test_ci_client.py backend/tests/test_postgres_migration.py --postgres -q`. Observed: 20 passed. No new dependencies. Limits: pytest identity resolution only; collection executes inside the repository's trusted CI environment. Next: research compatibility.

## Phase 9 — Optional research compatibility

Preserved classical, temporal-split, ML, QUBO, Ising, QAOA, and research modules. Their regression tests ran in the full suite. Added `scripts/validation/research_smoke.py` and the separately labeled `results/validation/continuous_research_smoke.json`. This bounded experiment uses two candidates and four QUBO variables, seed 42, 512 shots, and 20 optimizer evaluations. Greedy, OR-Tools, and the best feasible QAOA sample all reached the exact 0.9 objective; QAOA did not demonstrate an advantage. Existing held-out multi-repository reports remain separate and were not relabeled as live results.

Added pinned `requirements-runtime.txt` and changed the Docker runtime installation to use it. Installed this file in a clean environment: dependency checks passed and the app imported without NumPy, pandas, OR-Tools, or Qiskit. Research still uses the existing full requirements. Command: `$env:OMP_NUM_THREADS='2'; python -m scripts.validation.research_smoke`. Limits: a small compatibility experiment, not a new large research evaluation or hardware execution. Next: final verification.

## Phase 10 — Integrated verification and delivery

Added a 1,000-test ingestion/selection regression and a real PostgreSQL CI job. Added `scripts/validation/serve_continuous_preview.py` to serve the built app against an isolated schema; it deletes its temporary credential file and schema on shutdown. Updated README and the delivery report with setup, API surface, actual measurements, and limitations.

The full Python regression before the final bulk test addition passed 769 tests in 53.67 seconds, including PostgreSQL and research. The bulk test then passed with actual timings recorded in `results/validation/continuous_performance.json`. Local migrations advanced from `0001_history` to `0005_run_reference`; the existing 706,691 historical rows remained unchanged. No live owner credential was generated, and no deployment, push, or public GitHub workflow execution occurred.

Final recheck: **773 Python tests passed in 37.83 seconds**, **20 frontend tests passed**, and **17 Edge browser tests passed in 42.3 seconds**. Ruff/ESLint, formatting, dependency checks, and frontend production build passed. Final inspection also corrected invalid candidate/change paths to return validation errors, rather than server errors, and bounded malformed CI-response handling. Temporary test credentials/schema/server were removed. Machine-readable results are in `results/validation/continuous_verification.json`.

Final commands and current observed totals are in `CONTINUOUS_INTELLIGENCE_DELIVERY.md`. Remaining operational work is private owner provisioning, trusted workflow installation, HTTPS hosting, and organization-specific acceptance of readiness policy. These are setup/rollout steps; the local implemented paths are verified rather than represented as an already deployed service.
## Phase 63.7 — Locally validated on 13 December 2026

GitHub main reached `298199c` after `f72234a`. Trusted checkout now reuses authenticated, bounded dynamic findings through `persistent_dynamic_cache.py`, `dynamic_uncertainty.py` and `trusted_checkout.py`. The shared evidence store uses OS writer locks. A missing or corrupt dynamic cache triggers one batch prefetch when lazy analysis needs dynamic evidence. The full-suite veto applies to every candidate.

The backend harness passed 1,265 tests and skipped 128 without PostgreSQL. The focused cache suite passed 71 tests. Both final dynamic regressions passed separately, including budget parity, identity isolation, invalid records and batch recovery. Ruff passed across 222 files. The trusted documentation preflight passed on GitHub. Hosted deployment and end-to-end savings remain unverified. See the [cache runbook](ENGINEERING_HARNESS.md#trusted-checkout-cache) for legacy lock handling.

Next, record cache and latency measurements in the shadow CI artifact outside deterministic evidence. Keep signing credentials isolated from the target checkout. Verify cold and warm results on identical commits before claiming a speedup.

## Phase 63.8 — Shadow CI measurements verified on 13 December 2026

At `ba41336`, CI records worker duration and validated cache counters separately from commit evidence. A malformed counter or invalid report keeps the full-suite veto. The trusted analyzer measures its own elapsed time. For `298199c` through `c450856`, cold and warm trusted reports matched and their unified impact agreed with the ordinary worker. This single comparison does not establish a speedup.

The first regression run exposed a tuple versus JSON array comparison. Edge also found an ambiguous optimizer status locator. After corrections, the local backend harness passed 1,399 tests with PostgreSQL and no skips. All 80 frontend unit tests and 28 Edge scenarios passed. Browser checks used an isolated schema and mocked GitHub discovery. Ruff, dependency checks, frontend lint, formatting and build passed. Vite warned about a chunk over 500 kB. Hosted Python tests reported a FastAPI OpenTelemetry deprecation.

[GitHub CI](https://github.com/karthikkb0580-cmd/Quant-CI/actions/runs/49085758955) passed with 1,271 tests and 128 skips in the standard job and 893 passes in the PostgreSQL job. The [intelligence workflow](https://github.com/karthikkb0580-cmd/Quant-CI/actions/runs/49085758941) required the full suite for unresolved impact, reported 1,289 passes and 128 skips, and ingested 1,417 observations. The documentation preflight passed. Vercel and Render both reported `ba41336` and passed the deployment smoke checks. See the [measurement guide](ENGINEERING_HARNESS.md#trusted-checkout-cache).

## Production review — 14 December 2026

The deployed baseline `081f758` passed 18 hosted tests and all three GitHub workflows. Its workspace lacked the five browser headers now required by [deployment verification](DEPLOYMENT.md). The updated check correctly failed against that release. The local image passed the stricter checks, restart, migrations and a disposable PostgreSQL backup and restore. The image used the baseline revision label and included local changes.

The local PostgreSQL regression run passed 1,400 tests. The final focused run passed 28 API, deployment and authentication tests after the logging changes. Frontend checks passed 82 unit tests and the build. The first Edge run caught a blocked embedded font. All 28 scenarios passed after the font policy correction. The Vite bundle warning remains. Both Python dependency audits and the npm audit reported no known advisories after updating the development dependency minimatch. Production provider backups, traffic capacity and real external OAuth login remain unverified.
