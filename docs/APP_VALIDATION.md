# App validation

This is a historical report. Use the [engineering harness](ENGINEERING_HARNESS.md) for current commands and the [accuracy review](QUALITY_REVIEW.md#optimizer-replay-on-14-december-2026) for the latest replay.

Validated on December 1, 2026 from PowerShell in `E:\QuantCI`.

## Behavior

- `/` serves the responsive cream/navy/violet landing page with short staggered entrances, a sticky process illustration, and an interactive historical evaluation. Evidence counts remain static. Reduced-motion preferences disable motion. The results come from `results/evaluation/heldout_summary_v2.json`.
- `/app`, `/app/projects`, and `/app/optimize` support direct navigation and reloads through FastAPI after a frontend build.
- Manual selection preserves fractional budgets. Editing candidates, budgets, or repositories clears results and cancels outdated requests.
- Historical discovery and scoring use the selected repository's training partition. `POST /api/optimization/select-from-history` returns 422 for unknown, foreign, or held-out-only candidate IDs; such IDs previously received an uninformed fallback score.
- CSV preview validates UTF-8, headers, rows, identifiers, outcomes, durations, duplicates, and size limits. Candidate lists remain separated by project.
- GitHub, ZIP, Python, and notebook imports automatically open an evidence-linked review with source findings, model families/applications, task-specific validation guidance, and a numbered test plan. It does not execute repository code or model artifacts.
- Review budgets use user estimates and preserve stage order. Missing or over-budget durations stop scheduling. Exported reports omit upload tokens and credential literal values. See [source review](ML_PROJECT_REVIEW.md).

## Repeat the checks

Start Docker Desktop, then run:

```powershell
Set-Location E:\QuantCI
$env:PATH = 'E:\QuantCI\.tools\DockerDesktop\resources\bin;' + $env:PATH
docker compose up -d --wait postgres
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '2'
New-Item -ItemType Directory -Path .temp -Force | Out-Null
$env:TEMP = 'E:\QuantCI\.temp'
$env:TMP = 'E:\QuantCI\.temp'
.\.venv\Scripts\python.exe -m pytest backend/tests tests -q --postgres --tb=short
.\.venv\Scripts\python.exe -m ruff check backend src tests
.\.venv\Scripts\python.exe -m ruff format --check backend src tests scripts/validation
.\.venv\Scripts\python.exe -m scripts.validation.verify_results
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
Set-Location .\frontend
npm run lint
npm run format:check
npm test
npm run build
```

Expected: 724 Python tests with no skips, clean Ruff and ESLint, 20 frontend tests, a successful build, revision `0001_history (head)`, and no pending schema changes. The locally bundled Docker path is optional if `docker` is already on PATH.

After building, start the API in that terminal:

```powershell
Set-Location E:\QuantCI
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8002
```

In a second PowerShell terminal:

```powershell
Set-Location E:\QuantCI\frontend
$env:QUANTCI_TEST_URL = 'http://127.0.0.1:8002'
Remove-Item Env:NO_COLOR -ErrorAction SilentlyContinue
npm run test:e2e
```

Expected: 14 browser tests pass using installed Microsoft Edge. The suite covers desktop and 320/768/1024/1440-pixel layouts, accessibility, reduced motion, manual budgets, PostgreSQL history, CSV project separation, invalid GitHub URLs, route reloads, source/ZIP/notebook review, model guidance, ordered budgets, export, and displayed totals against a hand-calculated example. It captures images under `.validation` and an HTML report under `frontend/playwright-report`.

The independent verifier checks 200 generated manual API cases, six historical selections, training-data isolation, and the published held-out failure counts. It writes `.validation/accuracy-report.json`. See [the review report](QUALITY_REVIEW.md) for results and interpretation.

## Failures to diagnose

- A 503 on historical data: check `docker compose ps`; start Docker Desktop and the existing container. Do not remove its volume or rerun the data import against populated tables.
- Port in use: choose a free port and set `QUANTCI_TEST_URL` to match it.
- Browser launch failure: Edge must be installed and the runner must be permitted to launch it. Restricted execution sandboxes may block the browser before any app code runs.
- `/` or `/app` returns 404: build the frontend, then restart FastAPI.

## Scope and remaining work

The latest checks establish local regression coverage, not full production certification. CSV previews and review reports are session-only; persistent project CRUD and database-linked imports remain unfinished. GitHub success paths are covered with backend fixtures and a live public import of `scikit-learn-contrib/project-template` (42 files, 14 ordered checks). CI runs both Python suites plus Ruff and frontend lint, unit tests, and build. PostgreSQL integration and browser tests currently run locally; CI skips database tests without `--postgres`.

## Review and commit

Changes are left uncommitted for review. Keep `.env`, databases, Docker storage, `.tools`, and `.validation` out of commits. Inspect changes before staging named paths:

```powershell
Set-Location E:\QuantCI
git status --short
git diff --check
git diff --stat
git diff
# Stage the reviewed paths, then:
git diff --cached --check
git diff --cached --stat
git commit -m "Finish landing page and harden app validation"
git push
```
