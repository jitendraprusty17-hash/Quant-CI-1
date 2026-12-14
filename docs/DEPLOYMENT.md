# Deploy Quant Ci from GitHub

The repository supports a Vercel frontend and a Render Docker API. Commit and push all changed and new source files together. Local `.env` files, databases, tools, dependencies, and generated build folders stay ignored. A successful local build does not update either public service.

## Hosting settings

Confirm these settings once in the existing hosting projects. Files in this repository cannot change settings on a Render service that is not managed by its Blueprint, or select Vercel's project root.

| Setting | Vercel frontend | Render API |
| --- | --- | --- |
| Git repository | `karthikkb0580-cmd/Quant-CI` | Same repository |
| Production branch | `main` | `main` |
| Root directory | `frontend` | Repository root |
| Runtime | Node.js 22, Vite | Docker |
| Install/build | `npm ci` / `npm run build` | `Dockerfile`, context `.` |
| Output directory | `dist` | Not applicable |
| Start command override | Not applicable | Leave empty to use the Docker CMD |
| Health check | Not applicable | `/api/v1/readiness` |
| Automatic deployment | Git integration enabled | After CI Checks Pass |

Vercel's project root and build settings are described in its [build configuration documentation](https://vercel.com/docs/builds/configure-a-build). `frontend/vercel.json` supplies build commands, SPA route fallback, and the `/api` proxy to `https://quantci-api.onrender.com`. If the API hostname changes, update that proxy and the public verification workflow together.

Enable Vercel's **Automatically expose System Environment Variables** setting so the build can use `VERCEL_GIT_COMMIT_SHA`. See [Vercel system environment variables](https://vercel.com/docs/environment-variables/system-environment-variables). The build publishes this revision in `/build.json`; it does not appear in frontend branding.

`render.yaml` specifies the Docker service and its readiness check. A Blueprint-managed service can apply those settings from the file; manually configured services need the equivalent dashboard settings. [Render Blueprint specification](https://render.com/docs/blueprint-spec)

Set these Render environment variables:

| Variable | Value |
| --- | --- |
| `QUANTCI_ENV` | `production` |
| `DATABASE_URL` | The private PostgreSQL connection URL supplied by your database provider |
| `QUANTCI_MAX_UPLOAD_BYTES` | `20000000` |
| `QUANTCI_MAX_CONCURRENT_JOBS` | `1` |
| `OMP_NUM_THREADS`, `MKL_NUM_THREADS`, `OPENBLAS_NUM_THREADS` | `1` each |

`postgres://`, `postgresql://`, and `postgresql+psycopg://` URLs are accepted. Keep provider-required SSL query parameters. Use persistent PostgreSQL; the database account must be allowed to apply the migrations. Never commit the URL or access tokens. Render supplies `PORT` and `RENDER_GIT_COMMIT`; do not hard-code a commit value in its dashboard. [Render environment variables](https://render.com/docs/environment-variables)

## What happens after a push

1. GitHub Actions checks Python, frontend formatting/lint/tests, the production frontend build, and consistency of the frontend's checked-in evaluation snapshot. The full Python job includes optional research dependencies.
2. A separate Linux job tests the production dependencies against PostgreSQL, excluding the two offline ML experiment test files covered by the full job. It builds the actual production Docker image, starts it against an empty disposable database, verifies the frontend and API, restarts it, and checks it again.
3. Render's **After CI Checks Pass** setting waits for successful CI before deploying the commit. The service must have its Git integration connected for that behavior. [Render deploys](https://render.com/docs/deploys)
4. The container runs `python -m backend.app.start`. It obtains a PostgreSQL migration lock, upgrades the schema, and starts the server only after migration succeeds. Restarts safely recheck the schema. Production readiness returns 503 when PostgreSQL is unavailable or its schema is incomplete; liveness remains a separate endpoint.
5. Vercel and Render deploy independently. Wait for both to finish before checking that their revisions match. A successful frontend deployment alone does not certify that the API has updated.

The frontend evaluation snapshot lives inside `frontend/src/data`, so Vercel does not need access outside its project root. If the canonical report `results/evaluation/heldout_summary_v2.json` changes, copy the updated report into `frontend/src/data/heldout_summary_v2.json` in the same commit; CI checks that they match.

## Verify the public deployment

After both services report a successful deployment, run **Verify public deployment** from the repository's GitHub Actions tab and enter the full pushed commit SHA. Alternatively, with Python 3.14:

```powershell
python -m scripts.validation.smoke_deployment --frontend-url https://quant-ci-tawny.vercel.app --api-url https://quantci-api.onrender.com --expected-revision <FULL_COMMIT_SHA>
```

The check compares frontend and API revisions, verifies production database readiness, opens application deep links, checks workspace security headers and authentication on repository routes, and exercises stateless optimization. It does not create repositories, credentials, or persistent CI history. Run it after both services finish deploying. A missing header fails verification even when the page loads.

Keep the browser policies in `frontend/vercel.json` and `backend/app/main.py` aligned. The UI loads scripts and API requests from its own origin through the existing proxy. Embedded fonts and inline styles support the built interface. The workspace disallows framing, camera, microphone and geolocation. Recheck browser behavior before adding external assets or integrations.

The image defaults to production mode. The deployment entry point uses application request logs with route templates, status, duration and request IDs. Uvicorn access logging is disabled to avoid recording OAuth callback query strings. Review hosting and proxy log settings independently.

For a local production-image check with Docker running:

```powershell
$revision = git rev-parse HEAD
docker build --build-arg "QUANTCI_BUILD_REVISION=$revision" -t quantci-check .
python -m scripts.validation.docker_smoke --image quantci-check --expected-revision $revision
```

This creates and removes its own temporary PostgreSQL container, application container, and Docker network. After the restart check, it creates a disposable owner, makes a custom-format backup and verifies the owner and Alembic revision in a second database. It never connects to production. Verify actual provider backup recovery separately. A local image includes uncommitted files. Only a GitHub build represents the exact pushed commit.

## Troubleshooting and operations

- **Render startup fails:** confirm `DATABASE_URL`, database availability and migration permissions, and that no old start-command override bypasses `backend.app.start`.
- **The homepage works but repository routes return 404:** check `/build.json` and `/api/v1/health`; compare both revisions to the pushed commit. Verify the Vercel API rewrite and wait for the API deployment.
- **Revision is `unknown`:** enable Vercel system environment variables; on Render use its supplied `RENDER_GIT_COMMIT`. Manually built images require `QUANTCI_BUILD_REVISION` at build time.
- **CI fails:** open the failing job before retrying a deployment. A frontend snapshot mismatch requires updating both copies of the evaluation report.
- **Repository access returns 401:** this is expected without a credential. Provision the operator owner credential and scoped integration credentials using the [continuous intelligence guide](CONTINUOUS_INTELLIGENCE_DELIVERY.md).

Keep PostgreSQL backups and test restoration before a production rollout. Review future schema changes for compatibility with old application instances during a deployment. The current migration check covers schema version and connectivity, not backup quality, traffic capacity, or future test-selection accuracy.

## Verification recorded on 2026-12-03

The clean source export passed 780 Python tests, including PostgreSQL integration tests. A separate production-dependency environment passed all 289 applicable backend tests with PostgreSQL; the two offline ML test files remain covered by the full suite. The frontend passed 20 tests, lint, formatting, and its production build. The final Linux production image passed empty-database startup, migrations, frontend/API smoke checks, and restart checks; its temporary containers and network were removed. These are local verification results; the public deployment workflow must still be run for the new pushed revision.
