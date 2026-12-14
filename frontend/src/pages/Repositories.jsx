import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  GitBranch,
  KeyRound,
  RefreshCw,
} from "lucide-react";
import EmptyRepository from "../components/EmptyRepository";
import ConfirmAction from "../components/ConfirmAction";
import CollectionPanel from "../components/CollectionPanel";
import RepositoryOptimize from "../components/RepositoryOptimize";
import SourceEvidence from "../components/SourceEvidence";
import WorkflowImpact from "../components/WorkflowImpact";
import { requestJson } from "../lib/api";
import "./repositories.css";

const percent = (value) =>
  value == null ? "Not measured" : `${(value * 100).toFixed(1)}%`;
const date = (value) =>
  value ? new Date(value).toLocaleString() : "No reports yet";
const title = (value) => value.replaceAll("_", " ");

function Access({ model }) {
  const [credential, setCredential] = useState("");
  const [githubEnabled, setGithubEnabled] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    requestJson("/api/v1/auth/status", { signal: controller.signal })
      .then((status) => {
        if (!controller.signal.aborted)
          setGithubEnabled(status.github_enabled === true);
      })
      .catch(() => {});
    return () => controller.abort();
  }, []);

  const loginFailed =
    new URLSearchParams(window.location.search).get("auth") === "error";

  return (
    <div className="access-layout">
      <EmptyRepository />

      <section className="panel repository-access">
        <KeyRound aria-hidden="true" size={28} />

        <p className="eyebrow">QUANTCI WORKSPACE</p>

        <h2>Welcome to QuantCI</h2>

        <p>
          {githubEnabled
            ? "Connect GitHub or enter your owner credential."
            : "Enter your owner credential to connect your workspace."}
        </p>

        {loginFailed && (
          <p className="repository-error" role="alert">
            GitHub sign-in failed. Please try again.
          </p>
        )}

        {githubEnabled && (
          <button
            type="button"
            className="button primary github-login-button"
            disabled={model.busy}
            onClick={() => window.location.assign("/api/v1/auth/github")}
          >
            <svg
              width="22"
              height="22"
              viewBox="0 0 24 24"
              fill="currentColor"
              aria-hidden="true"
            >
              <path d="M12 .75a11.25 11.25 0 0 0-3.56 21.92c.56.1.77-.24.77-.54v-2.1c-3.13.68-3.79-1.33-3.79-1.33-.51-1.3-1.25-1.65-1.25-1.65-1.02-.7.08-.69.08-.69 1.13.08 1.72 1.16 1.72 1.16 1 1.72 2.63 1.22 3.27.93.1-.73.39-1.22.71-1.5-2.5-.29-5.13-1.25-5.13-5.56 0-1.23.44-2.23 1.16-3.02-.12-.29-.5-1.43.11-2.98 0 0 .95-.3 3.09 1.15a10.77 10.77 0 0 1 5.63 0c2.14-1.45 3.08-1.15 3.08-1.15.62 1.55.24 2.69.12 2.98.72.79 1.16 1.79 1.16 3.02 0 4.32-2.63 5.27-5.14 5.55.4.35.76 1.03.76 2.08v3.09c0 .3.2.65.77.54A11.25 11.25 0 0 0 12 .75Z" />
            </svg>
            Continue with GitHub
          </button>
        )}

        {githubEnabled && (
          <div className="auth-divider">
            <span>OR</span>
          </div>
        )}

        <form
          onSubmit={async (event) => {
            event.preventDefault();

            await model.connect(credential.trim());

            setCredential("");
          }}
        >
          <label>
            Owner credential
            <input
              required
              type="password"
              autoComplete="off"
              placeholder="Enter your owner credential"
              value={credential}
              onChange={(event) => setCredential(event.target.value)}
            />
          </label>

          <button className="button secondary" disabled={model.busy}>
            Connect workspace
            <ArrowRight size={16} aria-hidden="true" />
          </button>
        </form>

        <p className="repository-note">
          Your workspace is isolated from other users. GitHub login does not
          automatically grant access to your private repositories.
        </p>

        <details>
          <summary>First time setting up QuantCI?</summary>

          <p>
            Administrators can still provision owner credentials for self-hosted
            installations.
          </p>

          <code>python -m alembic upgrade head</code>

          <code>
            python -m backend.app.continuous.provision --name "My workspace"
          </code>
        </details>
      </section>
    </div>
  );
}

function RepositoryList({ model }) {
  const [url, setUrl] = useState("");
  const [githubToken, setGithubToken] = useState("");
  return (
    <div className="continuous-grid">
      <section className="panel">
        <h2>Your repositories</h2>
        <p>
          Each repository has its own history, credentials, and selection
          policy.
        </p>
        {model.repositories.length === 0 ? (
          <div className="repository-empty">
            <GitBranch size={32} aria-hidden="true" />
            <h3>Start with one repository</h3>
            <p>
              Register your GitHub repository, connect CI, and let full-suite
              runs build the evidence.
            </p>
          </div>
        ) : (
          <ul className="repository-list">
            {model.repositories.map((repo) => (
              <li key={repo.id}>
                <button
                  disabled={model.busy}
                  onClick={() => model.open(repo.id)}
                >
                  <span>
                    <strong>
                      {repo.repository_owner}/{repo.name}
                    </strong>
                    <small>
                      {repo.status} · {repo.mode} mode
                    </small>
                    <small>Last report: {date(repo.last_ingested_at)}</small>
                  </span>
                  <ArrowRight aria-hidden="true" size={18} />
                </button>
              </li>
            ))}
          </ul>
        )}
        {model.repositories.length === 100 && (
          <p>
            The first 100 repositories are shown. Use the paginated API for
            additional repositories.
          </p>
        )}
      </section>
      <section className="panel">
        <p className="eyebrow">CONNECT CI</p>
        <h2>Register a repository</h2>
        <p>
          Start in shadow mode: run the full suite while measuring what the
          recommendation would catch.
        </p>
        <form
          onSubmit={(event) => {
            event.preventDefault();
            model.register({
              url,
              ...(githubToken.trim()
                ? { github_token: githubToken.trim() }
                : {}),
            });
            setGithubToken("");
          }}
        >
          <label>
            GitHub repository URL
            <input
              type="url"
              required
              placeholder="https://github.com/your-team/your-repository"
              value={url}
              onChange={(event) => setUrl(event.target.value)}
            />
          </label>
          <label>
            GitHub read-only token (optional for public repositories)
            <input
              type="password"
              autoComplete="off"
              value={githubToken}
              onChange={(event) => setGithubToken(event.target.value)}
              maxLength={500}
            />
          </label>
          <button disabled={model.busy} className="button primary">
            Register repository
          </button>
        </form>
        <p className="repository-note">
          GitHub metadata and read access are verified before connection. Public
          analysis does not grant GitHub ownership or write access. Private
          repositories require an authorized token with Actions read access.
        </p>
      </section>
    </div>
  );
}

function Overview({ detail }) {
  const { readiness, analytics } = detail;
  return (
    <>
      <section className="panel">
        <h2>Repository evidence</h2>

        {readiness.history.executions === 0 && (
          <p className="repository-note">
            No historical execution reports have been imported. Run source
            analysis above for immediate static results, or collect CI reports
            using the Collection tab.
          </p>
        )}
        <p>{detail.repository.url}</p>
        <p>
          Branch: {detail.repository.default_branch} ·{" "}
          {detail.repository.github_metadata?.visibility ||
            "Visibility not verified"}{" "}
          ·{" "}
          {detail.repository.github_metadata?.language ||
            "Language unavailable"}
        </p>
        <div className="repository-metrics">
          <div>
            <strong>{readiness.history.observed_tests}</strong>
            <span>Unique observed tests</span>
          </div>
          <div>
            <strong>{readiness.history.executions}</strong>
            <span>Execution observations</span>
          </div>
          <div>
            <strong>{readiness.history.failures}</strong>
            <span>Failed observations</span>
          </div>
          <div>
            <strong>{date(readiness.history.last_execution_at)}</strong>
            <span>Latest execution</span>
          </div>
        </div>
        <p>
          Collection:{" "}
          {detail.collections.items[0]
            ? title(detail.collections.items[0].status)
            : "Waiting for historical collection"}
        </p>
        {detail.repository.github_metadata?.workflows?.length > 0 && (
          <details>
            <summary>Discovered workflows</summary>
            <ul>
              {detail.repository.github_metadata.workflows.map((workflow) => (
                <li key={workflow.id}>
                  {workflow.name} · {workflow.state}
                </li>
              ))}
            </ul>
          </details>
        )}
      </section>
      <section className="panel repository-readiness">
        <p className="eyebrow">EXECUTION READINESS</p>
        <h2>{title(readiness.state)}</h2>
        <p>
          Shadow mode keeps the full suite running. Selective execution needs
          measured evidence and an explicit owner decision.
        </p>
        {readiness.reasons.length > 0 && (
          <ul>
            {readiness.reasons.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        )}
        <div className="repository-metrics">
          <div>
            <strong>
              {readiness.history.full_runs} /{" "}
              {readiness.policy.minimum_full_runs}
            </strong>
            <span>Full-suite runs</span>
          </div>
          <div>
            <strong>
              {readiness.history.eligible_executions} /{" "}
              {readiness.policy.minimum_observations}
            </strong>
            <span>Eligible observations</span>
          </div>
          <div>
            <strong>{percent(readiness.history.duration_coverage)}</strong>
            <span>Duration coverage</span>
          </div>
          <div>
            <strong>
              {analytics.evaluated_runs} /{" "}
              {readiness.policy.minimum_shadow_runs}
            </strong>
            <span>Evaluated shadow runs</span>
          </div>
        </div>
      </section>
      <section className="panel">
        <h2>Measured failure coverage</h2>
        <div className="repository-metrics">
          <div>
            <strong>{percent(analytics.failure_recall)}</strong>
            <span>Failure recall</span>
          </div>
          <div>
            <strong>
              {analytics.evaluated_runs
                ? analytics.caught_failures
                : "Not measured"}
            </strong>
            <span>Failures caught</span>
          </div>
          <div>
            <strong>
              {analytics.evaluated_runs
                ? analytics.missed_failures
                : "Not measured"}
            </strong>
            <span>Failures missed</span>
          </div>
        </div>
        <p>
          Only complete full-suite outcomes matched to a prior recommendation
          count. Skipped, unknown, and error outcomes do not become passing
          labels. No failures means recall is not measured.
        </p>
        <p className="repository-note">
          Latest {analytics.window_limit} linked runs. Actual CI time savings
          have not been measured. Duration estimates exclude setup, parallel
          scheduling, and runner overhead.
        </p>
      </section>
    </>
  );
}

function Readiness({ detail, setTab }) {
  const { readiness, analytics } = detail;

  const requiredFailures = Math.max(
    20,
    readiness.policy.minimum_failure_observations,
  );

  const requirements = [
    {
      name: "Verified full-suite runs",
      value: readiness.history.full_runs,
      target: readiness.policy.minimum_full_runs,
    },
    {
      name: "Eligible test observations",
      value: readiness.history.eligible_executions,
      target: readiness.policy.minimum_observations,
    },
    {
      name: "Duration coverage (%)",
      value:
        readiness.history.duration_coverage == null
          ? null
          : readiness.history.duration_coverage * 100,
      target: 100,
    },
    {
      name: "Evaluated shadow runs",
      value: analytics.evaluated_runs,
      target: readiness.policy.minimum_shadow_runs,
    },
    {
      name: "Matched failure observations",
      value: analytics.observed_failures,
      target: requiredFailures,
    },
    {
      name: "Failure recall (%)",
      value:
        analytics.failure_recall == null
          ? null
          : analytics.failure_recall * 100,
      target: readiness.policy.minimum_shadow_recall * 100,
    },
  ];

  const completed = requirements.filter(
    (item) => item.value != null && item.value >= item.target,
  ).length;

  return (
    <section className="panel readiness-focus">
      <span
        className={`readiness-label ${readiness.selective_ready ? "ready" : "pending"}`}
      >
        {readiness.selective_ready
          ? "Backend readiness confirmed"
          : "More evidence required"}
      </span>
      <h2>{title(readiness.state)}</h2>
      <p>
        Recommendations and execution are different decisions. Keep running the
        full suite until the backend confirms the evidence and you explicitly
        opt in.
      </p>
      <h3>Evidence requirements</h3>

      <p>
        {completed} of {requirements.length} numerical evidence requirements
        satisfied. The backend remains authoritative.
      </p>

      <div className="readiness-evidence">
        {requirements.map((item) => {
          const value = item.value;
          const percentage =
            value == null ? 0 : Math.min(100, (value / item.target) * 100);

          return (
            <div key={item.name}>
              <span>{item.name}</span>
              <strong>
                {value == null
                  ? "Awaiting evidence"
                  : Number(value.toFixed(2)).toLocaleString()}
                {" / "}
                {Number(item.target.toFixed(2)).toLocaleString()}
              </strong>

              <progress
                aria-label={item.name}
                value={percentage}
                max={100}
                style={{ width: "100%" }}
              />

              <small>
                {value == null
                  ? "Not measured"
                  : value >= item.target
                    ? "Requirement met"
                    : "More evidence required"}
              </small>
            </div>
          );
        })}
      </div>

      <p className="repository-note">
        Historical GitHub artifacts can establish past test outcomes, but do not
        prove complete full-suite execution.
      </p>

      {readiness.reasons.length > 0 && (
        <div className="readiness-reasons">
          <h3>Missing prerequisites</h3>
          <ul>
            {readiness.reasons.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        </div>
      )}
      <div className="repository-toolbar">
        <button className="button primary" onClick={() => setTab("Collection")}>
          Collect more evidence
        </button>
        <button className="button secondary" onClick={() => setTab("Settings")}>
          Review execution policy
        </button>
      </div>
      <p className="repository-note">
        Readiness thresholds are operator policy, not a guarantee that no
        failure will be missed.
      </p>
    </section>
  );
}

function Shadow({ detail, setTab }) {
  const { analytics } = detail;
  const [filter, setFilter] = useState("All runs");

  const evaluated = analytics.items.filter((item) => item.evaluable);
  const failing = evaluated.filter((item) => item.observed_failures > 0);
  const missed = failing.filter((item) => item.missed_failures > 0);
  const groups = {
    "All runs": analytics.items,
    "Missed failures": missed,
    "Incomplete evidence": analytics.items.filter((item) => !item.evaluable),
  };
  const rows = groups[filter];

  const reductions = evaluated
    .map((item) => item.estimated_runtime_reduction)
    .filter((value) => Number.isFinite(value));

  const estimatedReduction = reductions.length
    ? reductions.reduce((sum, value) => sum + value, 0) / reductions.length
    : null;
  return (
    <section className="panel">
      <p className="eyebrow">MEASURE BEFORE YOU SELECT</p>
      <h2>Shadow evaluation</h2>
      <p>
        Compare prior recommendations against complete full-suite outcomes.
        Unexecuted tests and incomplete reports cannot supply ground truth.
      </p>
      <div className="repository-metrics">
        <div>
          <strong>{analytics.evaluated_runs}</strong>
          <span>Evaluated runs</span>
        </div>

        <div>
          <strong>{analytics.linked_runs}</strong>
          <span>Linked CI runs</span>
        </div>

        <div>
          <strong>{analytics.linked_runs - analytics.evaluated_runs}</strong>
          <span>Runs awaiting valid evidence</span>
        </div>

        <div>
          <strong>{analytics.observed_failures ?? "Not measured"}</strong>
          <span>Matched failures</span>
        </div>

        <div>
          <strong>{analytics.caught_failures ?? "Not measured"}</strong>
          <span>Failures covered by recommendations</span>
        </div>

        <div>
          <strong>{percent(estimatedReduction)}</strong>
          <span>Mean estimated runtime reduction</span>
        </div>
        <div>
          <strong>{percent(analytics.failure_recall)}</strong>
          <span>Observed failure recall</span>
        </div>
        <div>
          <strong>{analytics.missed_failures ?? "Not measured"}</strong>
          <span>Missed failures</span>
        </div>
        <div>
          <strong>
            {analytics.actual_ci_runtime_savings == null
              ? "Not measured"
              : analytics.actual_ci_runtime_savings}
          </strong>
          <span>Actual CI time savings</span>
        </div>
      </div>
      <p className="repository-note">
        Estimated runtime reduction is based on test-duration estimates. Actual
        CI wall-clock savings are not measured by shadow execution.
      </p>

      <div className="repository-toolbar">
        <button
          className="button primary"
          onClick={() => setTab("Integration")}
        >
          Connect CI workflow
        </button>

        <button
          className="button secondary"
          onClick={() => setTab("Recommendations")}
        >
          Review recommendations
        </button>
      </div>

      {analytics.items.length ? (
        <>
          <h3>Run review</h3>
          <p>
            {failing.length
              ? `Recommendations would have missed at least one failure in ${missed.length} of ${failing.length} evaluated runs with failures.`
              : "No evaluated runs contain failures yet. Failure recall is unavailable."}
          </p>
          <div
            className="repository-toolbar"
            role="group"
            aria-label="Filter shadow runs"
          >
            {Object.entries(groups).map(([label, items]) => (
              <button
                key={label}
                className={
                  filter === label ? "button primary" : "button secondary"
                }
                aria-pressed={filter === label}
                onClick={() => setFilter(label)}
              >
                {label} ({items.length})
              </button>
            ))}
          </div>
          {rows.length ? (
            <div
              className="repository-table"
              tabIndex={0}
              role="region"
              aria-label="Shadow evaluations"
            >
              <table>
                <thead>
                  <tr>
                    <th>Evidence time</th>
                    <th>Selected / total</th>
                    <th>Observed failures</th>
                    <th>Missed failures</th>
                    <th>Failure recall</th>
                    <th>Estimated reduction</th>
                    <th>Evidence</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((item) => (
                    <tr key={item.run_id}>
                      <td>
                        {date(item.completed_at)}
                        <small>Run {item.run_id}</small>
                      </td>
                      <td>
                        {item.selected_count} / {item.candidate_count}
                      </td>
                      <td>
                        {item.evaluable
                          ? item.observed_failures
                          : "Unavailable"}
                      </td>
                      <td>
                        {item.evaluable ? item.missed_failures : "Unavailable"}
                      </td>
                      <td>
                        {percent(item.evaluable ? item.failure_recall : null)}
                      </td>
                      <td>
                        {percent(
                          item.evaluable
                            ? item.estimated_runtime_reduction
                            : null,
                        )}
                      </td>
                      <td>
                        {item.evaluable
                          ? "Matched full-suite evidence"
                          : item.limitation || "Incomplete evidence"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p role="status">No matching runs in this evidence window.</p>
          )}
        </>
      ) : (
        <div className="repository-empty">
          <h3>Waiting for matched outcomes.</h3>
          <p>
            Run the trusted CI workflow in shadow mode. Imported historical
            reports and static source analysis cannot substitute for matched
            execution evidence.
          </p>
        </div>
      )}
    </section>
  );
}

function History({ detail }) {
  return (
    <>
      <section className="panel">
        <h2>Execution outcomes and data quality</h2>
        <p>{detail.quality.completeness_note}</p>
        <div className="repository-metrics">
          <div>
            <strong>{detail.quality.passed}</strong>
            <span>Passed observations</span>
          </div>
          <div>
            <strong>{detail.quality.failed}</strong>
            <span>Failed observations</span>
          </div>
          <div>
            <strong>{detail.quality.error}</strong>
            <span>Error observations</span>
          </div>
          <div>
            <strong>{detail.quality.skipped}</strong>
            <span>Skipped observations</span>
          </div>
          <div>
            <strong>{detail.quality.unknown}</strong>
            <span>Unknown observations</span>
          </div>
          <div>
            <strong>{percent(detail.quality.duration_coverage)}</strong>
            <span>Observed duration coverage</span>
          </div>
          <div>
            <strong>{percent(detail.quality.historical_failure_rate)}</strong>
            <span>Failure rate among passed / failed outcomes</span>
          </div>
        </div>
        {detail.quality.daily_outcomes.length > 0 ? (
          <div
            className="repository-table"
            tabIndex={0}
            role="region"
            aria-label="Daily execution outcomes"
          >
            <table>
              <caption>Daily execution outcomes · past 30 days (UTC)</caption>
              <thead>
                <tr>
                  <th>Day</th>
                  <th>Observations</th>
                  <th>Failures</th>
                  <th>Errors</th>
                </tr>
              </thead>
              <tbody>
                {detail.quality.daily_outcomes.map((day) => (
                  <tr key={day.day}>
                    <td>{day.day}</td>
                    <td>{day.observations}</td>
                    <td>{day.failed}</td>
                    <td>{day.errors}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p>No execution outcomes in the past 30 days.</p>
        )}
      </section>
      <section className="panel">
        <h2>Recent CI runs</h2>
        <p>
          Latest 50 report runs. Historical artifacts have unverified execution
          mode and job identity. Their evidence time is the workflow update
          time, not a verified test completion time.
        </p>
        <div
          className="repository-table"
          tabIndex={0}
          role="region"
          aria-label="CI run history"
        >
          <table>
            <thead>
              <tr>
                <th>Run / job</th>
                <th>Commit</th>
                <th>Mode</th>
                <th>Report</th>
                <th>Completion / evidence time</th>
              </tr>
            </thead>
            <tbody>
              {detail.runs.items.map((run) => (
                <tr key={run.id}>
                  <td>
                    {run.external_id}
                    <small>
                      {run.source_type === "historical_github_artifact"
                        ? "Historical artifact · job unverified"
                        : run.job}{" "}
                      · attempt {run.workflow_attempt}
                    </small>
                  </td>
                  <td>
                    <code>{run.commit_sha.slice(0, 10)}</code>
                  </td>
                  <td>{run.mode}</td>
                  <td>{run.complete ? "Complete" : "Incomplete"}</td>
                  <td>{date(run.completed_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!detail.runs.items.length && (
          <p>No CI reports yet. Connect the workflow in Integration.</p>
        )}
      </section>
      <section className="panel">
        <h2>Observed tests</h2>
        <p>
          First 100 test identities. Probabilities use eligible outcomes
          available before the estimate.
        </p>
        <div
          className="repository-table"
          tabIndex={0}
          role="region"
          aria-label="Test statistics"
        >
          <table>
            <thead>
              <tr>
                <th>Test</th>
                <th>Pass / fail</th>
                <th>Other outcomes</th>
                <th>Failure estimate</th>
                <th>Duration estimate</th>
              </tr>
            </thead>
            <tbody>
              {detail.tests.items.map((test) => (
                <tr key={test.canonical_id}>
                  <td>
                    <code>{test.canonical_id}</code>
                    {test.critical && <small>Mandatory · critical</small>}
                    {test.limited_history && <small>Limited history</small>}
                  </td>
                  <td>
                    {test.passed} / {test.failed}
                  </td>
                  <td>{test.skipped + test.error + test.unknown}</td>
                  <td>{percent(test.failure_probability)}</td>
                  <td>
                    {test.estimated_duration == null
                      ? "Unknown"
                      : `${test.estimated_duration.toFixed(3)} s`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!detail.tests.items.length && (
          <p>Test history appears after the first report.</p>
        )}
      </section>
    </>
  );
}

function Recommendations({ detail }) {
  return (
    <section className="panel">
      <h2>Recommendation history</h2>
      <p>
        Latest 20 recommendations from CI discovery. The selected subset is a
        proposal; the execution mode determines what actually runs.
      </p>
      {!detail.optimizations.items.length && (
        <p>
          No recommendations yet. The CI client collects exact pytest node IDs
          before asking for a selection.
        </p>
      )}
      {detail.optimizations.items.map((item) => (
        <details className="repository-recommendation" key={item.id}>
          <summary>
            {date(item.selected_at)} · {item.selected_count}/
            {item.candidate_count} selected · {title(item.status)}
          </summary>
          <p>
            Execution: <strong>{item.execution_mode}</strong> · Budget:{" "}
            {item.budget_seconds} s · Estimated selection:{" "}
            {item.estimated_duration == null
              ? "unknown"
              : `${item.estimated_duration.toFixed(3)} s`}
          </p>
          <p>
            Algorithm: {item.algorithm} · Expected failed tests:{" "}
            {item.expected_failed_tests.toFixed(2)}. This is a model estimate,
            not observed failures.
          </p>
          {item.warnings.map((warning) => (
            <p key={warning}>{warning}</p>
          ))}
          <div
            className="repository-table"
            tabIndex={0}
            role="region"
            aria-label="Recommendation candidates"
          >
            <table>
              <thead>
                <tr>
                  <th>Test</th>
                  <th>Selected</th>
                  <th>Mandatory</th>
                  <th>Reason</th>
                </tr>
              </thead>
              <tbody>
                {item.candidates.map((candidate) => (
                  <tr key={candidate.canonical_id}>
                    <td>
                      <code>{candidate.canonical_id}</code>
                    </td>
                    <td>{candidate.selected ? "Yes" : "No"}</td>
                    <td>{candidate.mandatory ? "Yes" : "No"}</td>
                    <td>{candidate.reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      ))}
    </section>
  );
}

function Integration({ model }) {
  const [issued, setIssued] = useState(null);
  const [name, setName] = useState("GitHub Actions");
  const [days, setDays] = useState(90);
  const { repository, integrations } = model.detail;
  return (
    <>
      <section className="panel">
        <h2>Connect GitHub Actions</h2>
        <ol className="integration-steps">
          <li>
            Copy the <code>integrations/quantci_ci</code> client package into
            your repository. Install pytest and defusedxml alongside your test
            dependencies.
          </li>
          <li>
            Download the workflow and save it as{" "}
            <code>.github/workflows/quantci.yml</code>. Adjust the Python
            version, branch, dependency install, and test paths for your
            project.
          </li>
          <li>
            Add repository secrets: <code>QUANTCI_API_URL</code> (your reachable
            HTTPS server origin), <code>QUANTCI_REPOSITORY_ID</code> (below),
            and <code>QUANTCI_API_TOKEN</code> (a new integration credential).
          </li>
          <li>
            Run on the trusted default branch. Pull requests run the full suite
            without integration credentials. Keep the default shadow behavior
            until you have evidence.
          </li>
        </ol>
        <label>
          Repository ID
          <input
            readOnly
            value={repository.id}
            onFocus={(event) => event.target.select()}
          />
        </label>
        <button
          className="button secondary"
          disabled={model.busy}
          onClick={model.workflow}
        >
          Download workflow
        </button>
        <p className="repository-note">
          The template is not installed automatically. GitHub runners cannot
          reach a localhost-only server. Enabling selective execution also
          requires adding <code>--allow-selective</code> to the CI command.
        </p>
      </section>
      <section className="panel">
        <h2>Integration credentials</h2>
        <p>
          Create a replacement before revoking an old credential. The secret is
          shown once.
        </p>
        <form
          onSubmit={async (event) => {
            event.preventDefault();
            setIssued(await model.issue({ name, expires_days: Number(days) }));
          }}
        >
          <div className="repository-form-row">
            <label>
              Credential name
              <input
                value={name}
                onChange={(event) => setName(event.target.value)}
                required
                maxLength={100}
              />
            </label>
            <label>
              Expires in days
              <input
                type="number"
                min={1}
                max={365}
                required
                value={days}
                onChange={(event) => setDays(event.target.value)}
              />
            </label>
          </div>
          <button
            className="button primary"
            disabled={model.busy || repository.status !== "active"}
          >
            Create integration credential
          </button>
        </form>
        {issued && (
          <div className="repository-secret" role="status">
            <label>
              Copy this secret now
              <input
                readOnly
                value={issued.token}
                onFocus={(event) => event.target.select()}
              />
            </label>
            <p>
              Save it as the QUANTCI_API_TOKEN GitHub secret. It will not appear
              again.
            </p>
            <button
              className="button secondary"
              onClick={() => setIssued(null)}
            >
              I saved it · hide secret
            </button>
          </div>
        )}
        <ul className="repository-list">
          {integrations.map((item) => (
            <li key={item.id}>
              <div className="repository-credential">
                <span>
                  <strong>{item.name}</strong>
                  <small>
                    {item.revoked_at
                      ? "Revoked"
                      : `Expires ${date(item.expires_at)}`}
                  </small>
                  <small>{item.scopes.join(", ")}</small>
                </span>
                {!item.revoked_at && (
                  <ConfirmAction
                    label="Revoke"
                    title="Revoke integration credential?"
                    disabled={model.busy}
                    onConfirm={() => model.revoke(item.id)}
                  >
                    Workflows using this credential will need a new credential
                    to connect.
                  </ConfirmAction>
                )}
              </div>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}

function Settings({ model }) {
  const { repository, readiness } = model.detail;
  const [mode, setMode] = useState(repository.mode);
  const [mandatory, setMandatory] = useState(
    repository.policy.mandatory_test_ids.join("\n"),
  );
  const [interval, setInterval] = useState(repository.policy.full_suite_every);
  const supportsDocumentation = Array.isArray(
    repository.policy.approved_documentation_paths,
  );
  const [docPaths, setDocPaths] = useState(
    repository.policy.approved_documentation_paths?.join("\n") ?? "",
  );
  return (
    <section className="panel">
      <h2>Execution policy</h2>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          model.change({
            mode,
            policy: {
              ...(supportsDocumentation
                ? {
                    approved_documentation_paths: docPaths
                      .split("\n")
                      .filter(Boolean),
                  }
                : repository.policy),
              full_suite_every: Number(interval),
              mandatory_test_ids: mandatory
                .split("\n")
                .map((value) => value.trim())
                .filter(Boolean),
            },
          });
        }}
      >
        <label>
          Operating mode
          <select
            value={mode}
            onChange={(event) => setMode(event.target.value)}
          >
            <option value="full">Full suite</option>
            <option value="shadow">Shadow evaluation</option>
            <option value="selective" disabled={!readiness.selective_ready}>
              Selective execution{" "}
              {readiness.selective_ready ? "" : "— evidence required"}
            </option>
          </select>
        </label>
        <label>
          Maximum recommendations between full suites
          <input
            type="number"
            min={1}
            max={100}
            required
            value={interval}
            onChange={(event) => setInterval(event.target.value)}
          />
        </label>
        <label>
          Mandatory pytest node IDs, one per line
          <textarea
            rows={5}
            value={mandatory}
            onChange={(event) => setMandatory(event.target.value)}
            placeholder="tests/test_auth.py::test_login"
          />
        </label>
        <p>
          New, changed, and under-observed tests remain mandatory under the
          current policy. Unresolved mandatory tests or unknown durations
          trigger full-suite fallback.
        </p>
        {supportsDocumentation && (
          <label>
            Approved Markdown paths for shadow analysis, one per line
            <textarea
              rows={3}
              value={docPaths}
              onChange={(event) => setDocPaths(event.target.value)}
              placeholder="docs/guide.md"
            />
            <span>
              Use exact repository paths. CI still runs the full suite.
            </span>
          </label>
        )}
        <button className="button primary" disabled={model.busy}>
          Save execution policy
        </button>
      </form>
      <details>
        <summary>Current policy and readiness thresholds</summary>
        <pre>{JSON.stringify(repository.policy, null, 2)}</pre>
        <p>
          Thresholds are operator policy, not a statistical guarantee.
          Additional policy fields can be updated through the authenticated API.
        </p>
      </details>
      <hr />
      <h3>
        {repository.status === "archived"
          ? "Restore repository"
          : "Archive repository"}
      </h3>
      <p>
        Archiving retains history and revokes integration credentials. Restoring
        requires creating new credentials.
      </p>
      <ConfirmAction
        label={
          repository.status === "archived"
            ? "Restore repository"
            : "Archive and revoke credentials"
        }
        title={
          repository.status === "archived"
            ? "Restore repository?"
            : "Archive repository?"
        }
        disabled={model.busy}
        onConfirm={() =>
          model.change({
            status: repository.status === "archived" ? "active" : "archived",
          })
        }
      >
        {repository.status === "archived"
          ? "Restore access to this repository. Create new integration credentials before using CI."
          : "History will be retained. All integration credentials will be revoked."}
      </ConfirmAction>
    </section>
  );
}

export default function Repositories({ model }) {
  const [params, setParams] = useSearchParams();
  const sections = [
    "Overview",
    "Collection",
    "History",
    "Recommendations",
    "Readiness",
    "Shadow",
    "Integration",
    "Settings",
  ];
  const tab = sections.includes(params.get("tab"))
    ? params.get("tab")
    : "Overview";
  const setTab = (value) => setParams({ tab: value });
  const detail = model.detail;
  const evidenceView = ["History", "Shadow"].includes(tab);
  const sectionTitle = tab === "Shadow" ? "Shadow evaluation" : tab;
  const attemptedAnalysis = useRef(new Set());
  const latest = detail?.collections.items[0];
  const active = latest && ["queued", "collecting"].includes(latest.status);

  useEffect(() => {
    if (!active || latest.interrupted || model.busy) return;

    const timer = setTimeout(() => {
      model.open(detail.repository.id);
    }, 5000);

    return () => clearTimeout(timer);
  }, [active, detail, latest, model]);

  useEffect(() => {
    if (
      !detail ||
      model.busy ||
      detail.sourceAnalysis ||
      detail.sourceAnalysisError ||
      detail.repository.status !== "active" ||
      detail.repository.github_metadata?.visibility !== "public" ||
      attemptedAnalysis.current.has(detail.repository.id)
    ) {
      return;
    }

    const timer = setTimeout(() => {
      attemptedAnalysis.current.add(detail.repository.id);
      model.analyzeSource();
    }, 500);

    return () => clearTimeout(timer);
  }, [detail, model]);

  return (
    <div className="workspace-content repository-workspace">
      <div className="page-heading">
        <p className="eyebrow">CONTINUOUS TEST INTELLIGENCE</p>
        <h1>
          {detail
            ? `${detail.repository.repository_owner}/${detail.repository.name}`
            : evidenceView
              ? sectionTitle
              : "Repositories"}
        </h1>
        <p>
          Learn from every run. Measure recommendations before changing what CI
          executes.
        </p>
      </div>
      {model.connected && (
        <div className="repository-toolbar">
          {detail && (
            <button
              className="button secondary"
              disabled={model.busy}
              onClick={model.back}
            >
              <ArrowLeft size={16} aria-hidden="true" />
              All repositories
            </button>
          )}
          <span>
            {detail
              ? `${detail.repository.status} · ${detail.repository.mode} mode`
              : "Owner workspace connected"}
          </span>
          {detail && (
            <button
              className="button secondary"
              disabled={model.busy}
              onClick={() => model.open(detail.repository.id)}
            >
              <RefreshCw size={16} aria-hidden="true" />
              Refresh
            </button>
          )}
          <button className="button secondary" onClick={model.disconnect}>
            Disconnect
          </button>
        </div>
      )}
      {model.error && (
        <div className="repository-error" role="alert">
          {model.error}
        </div>
      )}
      {model.busy && (
        <div className="repository-loading" role="status">
          <span>Updating repository data…</span>
          <div className="skeleton-stack" aria-hidden="true">
            <span />
            <span />
            <span />
          </div>
        </div>
      )}
      {model.notice && (
        <p className="status-message" role="status">
          {model.notice}
        </p>
      )}
      <nav className="repository-tabs" aria-label="Repository sections">
        {(detail ? sections : ["History", "Shadow"]).map((name) => (
          <button
            key={name}
            aria-current={tab === name ? "page" : undefined}
            onClick={() => setTab(name)}
          >
            {name}
          </button>
        ))}
      </nav>
      {!detail && evidenceView && (
        <section className="panel" aria-label={`${sectionTitle} setup`}>
          <h2>
            {!model.connected
              ? "Connect your workspace"
              : model.repositories.length
                ? "Choose a repository"
                : "Register your first repository"}
          </h2>
          <p>
            {tab === "History"
              ? "CI runs and test outcomes appear here after reports are collected or received from your workflow."
              : "Compare recommendations with matching full-suite CI results. Source analysis alone does not produce shadow evaluations."}
          </p>
          <p>
            {!model.connected
              ? "Sign in below, then select a repository."
              : model.repositories.length
                ? "Select a repository below or use the repository selector above."
                : "Register a repository below, then connect its CI workflow."}
          </p>
        </section>
      )}
      {!model.connected ? (
        <Access model={model} />
      ) : !detail ? (
        <RepositoryList model={model} />
      ) : (
        <>
          <div className="repository-sections" key={detail.repository.id}>
            {tab === "Overview" &&
              detail.repository.status === "active" &&
              detail.repository.github_metadata?.visibility === "public" &&
              detail.repository.url && (
                <WorkflowImpact
                  key={detail.repository.url}
                  url={detail.repository.url}
                />
              )}
            {["Overview", "Recommendations", "Readiness"].includes(tab) && (
              <SourceEvidence model={model} tab={tab} />
            )}

            {tab === "Overview" && <Overview detail={detail} />}
            {tab === "Readiness" && (
              <Readiness detail={detail} setTab={setTab} />
            )}
            {tab === "Shadow" && <Shadow detail={detail} setTab={setTab} />}
            {tab === "Collection" && <CollectionPanel model={model} />}
            {tab === "History" && <History detail={detail} />}
            {tab === "Recommendations" && (
              <>
                <RepositoryOptimize model={model} />
                <Recommendations detail={detail} />
              </>
            )}
            {tab === "Integration" && <Integration model={model} />}
            {tab === "Settings" && <Settings model={model} />}
          </div>
        </>
      )}
    </div>
  );
}
