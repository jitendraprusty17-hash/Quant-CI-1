# Application, accuracy, and code review

## Optimizer replay on 14 December 2026

The [independent replay](ENGINEERING_HARNESS.md#verify-optimizer-accuracy) matched all 629 API responses against the specified greedy selection rule across generated and historical cases. The two historical datasets contain 706,691 execution records. The held-out comparison uses 59 ActiveMQ and 82 HBase groups. Each budget replays the same groups, so the three rows share the same 73 failure observations.

| Estimated time budget | ActiveMQ caught | HBase caught | Combined recall | Missed |
|---|---:|---:|---:|---:|
| 10% | 36/48 | 10/25 | 46/73 (63.0%) | 27 |
| 25% | 44/48 | 14/25 | 58/73 (79.5%) | 15 |
| 100% | 48/48 | 25/25 | 73/73 (100%) | 0 |

At 25% of the estimated time, HBase missed 11 of 25 failures. Keep the conservative full-suite gate. These figures measure historical failure recall under a fixed ordering rule. They do not measure model calibration, real CI time saved or performance on a newly connected repository.

## Historical review

Local verification on December 1, 2026. The latest source-review and redesign changes remain uncommitted. Earlier database/dependency checks below are retained from the preceding verification pass.

## App tests

| Check                                                   | Result                                 |
| ------------------------------------------------------- | -------------------------------------- |
| Python backend and research suite, including PostgreSQL | 724 passed, zero skips; 15.08 seconds  |
| Frontend unit suite                                     | 20 passed across three files           |
| Browser workflows                                       | 14 passed; 37.4 seconds                |
| Python lint                                             | Passed                                 |
| Python formatting                                       | 216 files passed across the repository |
| Frontend lint and formatting                            | Passed, zero lint warnings             |
| Production frontend build                               | Passed                                 |
| Alembic schema comparison                               | No pending changes                     |
| Python dependency consistency                           | No broken requirements                 |
| Git whitespace check                                    | Passed                                 |

Browser coverage includes accessibility audits, 320/768/1024/1440-pixel layouts, reduced motion, landing-page interaction, manual and historical optimization, CSV project separation, invalid GitHub URLs, direct page reloads, and JSON 404s. The landing workflow checks browser console warnings and errors. This is automated accessibility coverage, not a complete manual assistive-technology audit.

## Source-review accuracy

Twenty-three new backend cases verify model aliases/checkpoint calls, notebook imports across cells, syntax locations, redacted credential literals, no source execution, ZIP discovery, unsupported-language handling, stage ordering, exact decimal budgets, access-token/expiry rules, upload limits, and invalid filenames/budgets. Tests first exposed missed cross-cell imports and Transformers checkpoint calls; both were corrected and retested.

Browser checks cover Python, ZIP, and notebook upload flows; model-specific guidance; source findings; keyboard tabs; JSON export without tokens or credential values; in-memory navigation persistence; and budget changes. A 10-second first check and 20-second second check schedule only the first under a 25-second budget and both under a 30-second budget. Static findings never become fabricated passing test results.

A live public GitHub import of `scikit-learn-contrib/project-template` reviewed 42 files, generated 3 findings and 14 checks, and correctly reported no recognized model constructor. No imported code was executed. These deterministic fixtures and checks establish covered behavior, not universal detection precision or a security certification.

Python lint and formatting pass across the repository. The broader style scan also normalized existing evaluation/audit scripts and `verify_env.py`; the duration validation script now uses Python 3.14's native ISO timestamp parsing instead of replacing the UTC `Z` suffix.

## Independent accuracy verification

`scripts/validation/verify_results.py` reads the SQLite source in read-only mode and calculates scores and durations independently. Its reference selector uses rational arithmetic and does not call the production optimizer. It compares exact selected IDs, counts, returned duration, budget use, and feasibility for 200 deterministic generated manual API requests and six historical API requests.

Historical risk scores and execution counts matched independently aggregated training records for 50 discovered tests from each repository. Duration means matched to relative tolerance `1e-12`, allowing normal differences in database floating-point aggregation. Discovery ties may have different alphabetical order under PostgreSQL and SQLite collations; the verifier checks execution-count order, candidate membership, and each candidate's values.

All training, validation, and test commit sets were disjoint. The checksum migration verifier separately compared every stored row and both import-provenance records between PostgreSQL and SQLite:

| Repository | Verified execution records |
| ---------- | -------------------------: |
| ActiveMQ   |                    159,402 |
| HBase      |                    547,289 |
| Total      |                    706,691 |

The published held-out failure counts were independently reproduced from 59 ActiveMQ and 82 HBase execution groups:

| Estimated time budget | ActiveMQ | HBase | Combined | Failure recall |
| --------------------- | -------: | ----: | -------: | -------------: |
| 10%                   |    36/48 | 10/25 |    46/73 |          63.0% |
| 25%                   |    44/48 | 14/25 |    58/73 |          79.5% |
| 100%                  |    48/48 | 25/25 |    73/73 |         100.0% |

The report's duration-source metadata was incorrect: it said `10s_fallback`. Both the evaluation code and report now correctly say `training_only_mean_or_training_median_fallback`. The published failure counts were already correct and were not changed.

For the current 50-test lists, the API returned these independently verified selections:

| Repository | Budget | Available seconds | Selected tests | Estimated selected seconds |
| ---------- | -----: | ----------------: | -------------: | -------------------------: |
| ActiveMQ   |    10% |         18.783729 |             28 |                  18.061771 |
| ActiveMQ   |    25% |         46.959323 |             42 |                  42.538896 |
| ActiveMQ   |   100% |        187.837290 |             50 |                 187.837290 |
| HBase      |    10% |          8.088537 |             27 |                   7.302094 |
| HBase      |    25% |         20.221342 |             34 |                  19.427998 |
| HBase      |   100% |         80.885369 |             50 |                  80.885369 |

Numbers in this table are rounded for reading; checks use the full API values. These are current candidate-list selections, distinct from the held-out evaluation above.

The new browser accuracy test uses risks `0.9, 0.8, 0.5` and durations `2, 3, 5` seconds. At a 50% budget, the expected selection is the first two tests: 5 seconds from a 10-second suite, 100% budget use, and 50% estimated savings. Both API values and displayed UI values matched.

## Code and organization

- Moved the project route from `components/MyProjects.jsx` to `pages/Projects.jsx`, with its stylesheet alongside it. Reusable components remain under `components`.
- Renamed the production selection module from `history/test_optimizer.py` to `history/optimizer.py` and updated all code references.
- Extracted CSV parsing and aggregation into `history/preview.py`. The API module now handles transport limits, status codes, and errors.
- Removed a shadowed variable name in CSV candidate construction.
- Applied Ruff formatting consistently across backend and research code and tests, and Prettier across frontend code and browser tests.
- Added `.editorconfig`, a frontend formatting command, and CI formatting checks.
- Updated the architecture guide and added `CONTRIBUTING.md` with file responsibilities and repeatable commands.
- Moved the obsolete root-level `main_for_review.txt` into ignored `.validation`, preserving its contents. Archived backend backups remain explicitly excluded from runtime checks.

Most Python changes in this pass are formatting. The module moves preserve behavior. Review functional moves separately from the broad formatting diff.

## Limits of the conclusion

The tested calculations and recorded evidence are consistent. Greedy selection is a heuristic; it does not guarantee the globally optimal subset. Risk scores are smoothed historical estimates, not verified probabilities for future failures. Estimated runtimes are not measured CI wall-clock performance.

The research evaluation includes observed held-out candidate groups and applies a prior and training-median duration to unseen tests. The live historical API restricts candidates to known training-history IDs. The historical recall figures therefore describe that research protocol, not a promise for arbitrary new projects.

Persistent project registration, listing, deletion, and database-linked imports remain unfinished. CSV previews last only for the current session. GitHub success behavior is covered by backend fixtures; this pass did not clone a live external repository. CI configuration was updated but not pushed or executed remotely.

## Evidence and reproduction

- `.validation/recheck-tests.xml`: final Python test report.
- `.validation/accuracy-report.json`: independent numeric checks.
- `frontend/playwright-report/index.html`: browser results and artifacts.
- `.validation/landing-desktop.png`, `.validation/landing-mobile.png`: browser captures.
- [App validation](APP_VALIDATION.md): PowerShell commands.
- [Contribution guide](../README.md#contributing) covers the current workflow.

Local reports under `.validation` and the Playwright output directory are ignored by Git.
