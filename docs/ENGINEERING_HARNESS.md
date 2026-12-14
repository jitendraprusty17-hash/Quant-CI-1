# QuantCI engineering harness

Updated 14 December 2026. This is the current local runbook. Older dated validation reports describe earlier revisions.

This repository applies the short navigation map, repository-owned knowledge, and executable feedback loop described in [OpenAI's harness engineering article](https://openai.com/index/harness-engineering/). It is not an OpenAI certification or a new runtime dependency.

## Local application

From the repository root, run `powershell -NoProfile -File .\Start-QuantCI.ps1`.
The Windows launcher uses the existing PostgreSQL 19 cluster on port 55433, builds the frontend, and serves the complete app at `http://127.0.0.1:8000`.
It enables the source worker and migrates a dedicated persistent `quantci_local` schema. It never drops the schema or inserts demonstration repositories/history.
The existing database data directory and Python/Node dependencies must already be installed.

Owner access is stored in ignored `.quantci/local-access.json`. To connect the repository workspace, copy its `token` value into the Owner credential field; do not publish this file. Local startup disables hosted GitHub OAuth client IDs so localhost does not reuse a hosted callback configuration. Public source review and manual optimization require no owner credential.

## Repeatable checks

### Trusted checkout cache

The CI artifact `.quantci/code_findings.json` stores measurements under `shadow_analysis`, separate from `transitive_core_impact`. The elapsed time covers worker startup, commit analysis and evidence validation. A missing commit range produces null timing. An unsuccessful attempt can have a duration but no cache counters. The GitHub summary omits unavailable measurements. Blob, core and dependency hit and miss counts measure reuse within this worker only.

Trusted checkout returns its own `elapsed_seconds` alongside `report` and `cache`, including cache setup and writes. Compare the same commit pair with an empty cache and a second invocation using the same cache directory and key. Compare only the deterministic `report` for equality. Neither measurement establishes test runtime savings or authorizes skipping tests.

Run `.venv/Scripts/python.exe -m pytest backend/tests/test_trusted_checkout.py backend/tests/test_cache_identity.py backend/tests/test_dynamic_uncertainty.py backend/tests/test_persistent_evidence.py -q` to check authenticated reuse and fallback. Use `integrations.quantci_ci.trusted_checkout` only from a trusted analyzer with the cache and signing key outside the target checkout. The standard CI client does not need a signing key.

The dynamic cache binds records to the local repository root, Python runtime, analyzer fingerprint, path, blob and mode. Its 1,500-byte record cap keeps 4,096 normal records within the shared 8 MB file limit. Larger findings are analyzed without persistence. A null save status means there were no new records to write. A failed write leaves the analysis usable.

An empty `.guard` file is normal. Windows byte-range locks and POSIX advisory locks release when the writer closes or exits. Avoid mixing writer versions. A legacy `.lock` marker blocks writes. If one persists after all older writers have stopped, use a fresh cache directory. Cache files are local to this checkout.

To verify the CI checkout veto, run `.venv/Scripts/python.exe -m pytest backend/tests/test_transitive_impact.py backend/tests/test_ci_client.py`. The PostgreSQL scope below also exercises a selective API recommendation followed by full pytest execution and shadow ingestion. See [CI setup](CONTINUOUS_INTELLIGENCE_DELIVERY.md#github-actions-setup) for commit-range inputs and evidence.

Use `.venv/Scripts/python.exe -m scripts.validate_local --scope frontend` for frontend lint, formatting, tests, and build.
Use `.venv/Scripts/python.exe -m scripts.validate_local --scope backend --postgres` with `DATABASE_URL` configured for real database integration tests in temporary schemas.
Omit `--postgres` only when database tests are intentionally skipped. `--dry-run` prints the exact commands without executing them. The runner stops at the first failing command.

For browser checks, set `QUANTCI_TEST_URL` and run `npm run test:e2e` from `frontend`. Repository-writing tests require `QUANTCI_BROWSER_SESSION` from `scripts.validation.serve_continuous_preview`; keep these on that isolated API, not the persistent presentation workspace.
Hosted checks in `tests/production` are deliberately separate. The existing Verify public deployment workflow compares actual frontend/backend revisions; do not hide mismatches or rewrite revision values to pass it.

### Verify optimizer accuracy

Run the following in a fresh PowerShell session with the local research database at `data/processed/history/quantci_history.sqlite3`. The commands select the read-only SQLite dataset for the historical routes and write the report under ignored local state.

```powershell
$env:DATABASE_URL = ''
$env:QUANTCI_ENV = 'test'
.\.venv\Scripts\python.exe -m scripts.validation.verify_results
```

The verifier checks 200 generated manual requests, six historical API selections and 423 held-out requests across 141 execution groups. The API receives only test IDs and training-derived estimates. Labels stay outside the request. The verifier compares ordered IDs, counts, duration and utilization with an independent rational-arithmetic implementation and checks the published failure counts. See [the measured recall](QUALITY_REVIEW.md#optimizer-replay-on-14-december-2026).

For a connected repository, use **Shadow → Run review**. Only complete, matched executions support failure recall. The replay cannot establish live recall, optimality or elapsed CI time savings.

### Checkout acquisition benchmark

Run this from QuantCI using the full development environment. The target checkout must be at the requested head. An isolated clone lets the main workspace stay on its development revision.

```powershell
$bench = '.validation/phase61-b21e189-50a32b8'
$base = 'b21e1890e16ecd9c3aca7a76feb88334ec5c579a'
$head = '50a32b8438e4438bc42a7bdf9d1fe84b91808395'
if (-not (Test-Path -LiteralPath $bench)) {
    git clone --local --no-checkout . $bench
    if ($LASTEXITCODE) { throw 'Benchmark clone failed' }
    git -C $bench switch --detach $head
    if ($LASTEXITCODE) { throw 'Benchmark checkout failed' }
}
.\.venv\Scripts\python.exe -m scripts.validation.benchmark_checkout $bench $base $head
```

Each sample starts a fresh analyzer process with empty evidence caches. The four samples run in legacy, batched, batched, legacy order. Operating-system file caches can remain warm. The legacy comparison disables prefetch and measures the per-object reader on cache misses. Output includes Git process starts, source bytes, blob store counters, elapsed analysis time and peak resident memory of the Python process. The benchmark checks the complete serialized evidence digest across all four runs. Git child memory, pytest execution and hosted runner billing are outside the measurement.

## Verified and remaining gaps

- Existing full regression run: 987 passed; one hosted revision mismatch failed. Four new authentication tests passed separately, including real PostgreSQL browser-session validation.
- Frontend: 72 tests, lint, formatting, and build passed. The existing deferred Three.js bundle-size advisory remains.
- Final persistent-app browser run: 23 passed. Repository registration, policy, recommendation, and credential revocation passed separately against the isolated API with mocked external discovery.
- Real public GitHub analysis produced a visible report with 42 files and 14 recommended checks. No fake repository history was inserted.
- Persistent startup reused the same owner credential; authenticated repository access and the empty workspace were verified.
- On 11 December 2026 the public deployment smoke check passed with both services at `e15e8e1` and database readiness reported as ready. Authenticated GitHub artifact backfill and live GitHub OAuth sign-in remain unverified.

## Maintenance

Presentation follow-up: [Jury walkthrough](JURY_DEMO.md) documents opt-in labeled example inputs and their limitations. Fixed discovered-test newline handling, stale source reports after failed replacement, and old repository details remaining after a different repository fails to load. 79 frontend tests passed; source and optimizer API behavior was manually verified in the browser. The latest full backend run was blocked by automatic approval review's account usage limit. These examples do not seed repository history or shadow evaluations.

History and Shadow navigation follow-up (8 December): History now has a desktop/mobile sidebar entry. Both sections remain visible before workspace connection or repository selection, with setup guidance instead of placeholder results. Selecting a repository preserves the current section. Source review does not create CI history or shadow evidence. Frontend validation: 75 unit tests, lint, formatting, and build passed. Browser coverage: 25 scenarios passed on the full run; the remaining mobile navigation scenario passed after correcting the test's page-load wait. Real authenticated repository navigation was checked on the isolated PostgreSQL API; no reports were added to the persistent workspace.

Keep fixes tied to reproducible failures. Preserve test isolation, update this runbook with changed commands, and retain explicit distinction between local verification and deployment. Architecture rules are recorded in AGENTS.md; broad automated architecture enforcement is not yet implemented.
