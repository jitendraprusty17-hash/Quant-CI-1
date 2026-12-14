import { useEffect, useRef, useState } from "react";
import { GitBranch, RefreshCw } from "lucide-react";
import { downloadRouter, scanWorkflowImpact } from "../lib/workflowImpact";
import "./workflowImpact.css";

function RouterSetup({ report }) {
  const [policy, setPolicy] = useState(report.policy);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const workflows = report.workflows.filter(
    (item) => item.file !== "quantci-pages.yml" && !item.error,
  );
  if (!report.pages.length || !workflows.length) return null;
  function assign(file, page, checked) {
    const next = { ...policy };
    const pages = new Set(next[file]);
    if (checked) pages.add(page);
    else pages.delete(page);
    if (pages.size) next[file] = [...pages];
    else delete next[file];
    setPolicy(next);
  }
  async function download() {
    setSaving(true);
    setError("");
    try {
      await downloadRouter(policy);
    } catch (failure) {
      setError(failure.message);
    } finally {
      setSaving(false);
    }
  }
  return (
    <details className="workflow-setup">
      <summary>Set up selective checks on GitHub</summary>
      <p>
        Assign pages only to independent checks. Keep repository-wide, security
        and release workflows outside this list.
      </p>
      {workflows.map((item) => (
        <details key={item.file}>
          <summary>
            {item.file} · {policy[item.file]?.length || 0} assigned
          </summary>
          <div className="workflow-list">
            {[...new Set([...report.pages, ...(policy[item.file] || [])])].map(
              (page) => (
                <label key={page}>
                  <input
                    type="checkbox"
                    checked={policy[item.file]?.includes(page) || false}
                    onChange={(event) =>
                      assign(item.file, page, event.target.checked)
                    }
                  />
                  {page}
                </label>
              ),
            )}
          </div>
        </details>
      ))}
      <ol>
        <li>
          Download and review the files. Merge the .github folder into your
          repository without overwriting existing work.
        </li>
        <li>
          In each assigned workflow, replace the default-branch push trigger
          with <code>workflow_call</code>. Keep any pull request or other
          triggers you need. Use checks that require only read access and no
          required inputs or secrets.
        </li>
        <li>
          Commit the router and trigger changes together. Check required branch
          rules before merging. GitHub runs the router on default-branch pushes
          even when this page is closed.
        </li>
      </ol>
      <button
        className="button secondary"
        disabled={saving || !Object.keys(policy).length}
        onClick={download}
      >
        Download GitHub router
      </button>
      {error && <p role="alert">{error}</p>}
    </details>
  );
}

function WorkflowReport({ report }) {
  return (
    <>
      <div className="workflow-stats">
        <strong>{report.changes.length} changed files</strong>
        <strong>{report.affected.length} affected pages</strong>
        <strong>{report.workflows.length} workflows</strong>
      </div>
      <p className="workflow-sha">
        {report.base?.slice(0, 9) || "No base"} → {report.head.slice(0, 9)} ·
        Default branch
      </p>
      <details open={report.changes.length > 0 && report.changes.length <= 8}>
        <summary>File changes</summary>
        <ul className="workflow-list">
          {report.changes.map((item) => (
            <li key={item.path}>
              <b>{item.status}</b>{" "}
              {item.previous_path && item.previous_path + " → "}
              {item.path}
            </li>
          ))}
        </ul>
      </details>
      <h3>Page impact</h3>
      {report.affected.length ? (
        <ul className="workflow-list">
          {report.affected.map((item) => (
            <li key={item.page}>
              <strong>{item.page}</strong>
              <small>
                {item.chain.length === 1
                  ? "Direct change"
                  : item.chain.join(" → ")}
              </small>
            </li>
          ))}
        </ul>
      ) : (
        <p>No page dependency confirmed for this comparison.</p>
      )}
      <h3>Workflow plan</h3>
      {report.fallback.length > 0 && (
        <div className="workflow-notice">
          <strong>Keep all managed checks enabled</strong>
          <ul>
            {report.fallback.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        </div>
      )}
      <p>
        This is a plan. GitHub controls execution. Native workflows follow their
        own triggers.
      </p>
      {report.workflows.length ? (
        <ul className="workflow-list">
          {report.workflows.map((item) => (
            <li className="workflow-item" key={item.file}>
              <span>
                <strong>{item.name}</strong>
                <small>
                  {item.file} · {item.error || item.events.join(", ")}
                </small>
                {item.jobs.length > 0 && (
                  <small>Jobs · {item.jobs.join(", ")}</small>
                )}
                {item.pages.length > 0 && (
                  <small>{item.pages.join(", ")}</small>
                )}
              </span>
              <b>
                {{ native: "Native", run: "Run", skip: "Skip" }[item.decision]}
              </b>
            </li>
          ))}
        </ul>
      ) : (
        <p>No GitHub Actions workflows found in this commit.</p>
      )}
      <RouterSetup key={report.head} report={report} />
    </>
  );
}

export default function WorkflowImpact({ url }) {
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");
  const [checking, setChecking] = useState(true);
  const [checked, setChecked] = useState(null);
  const [version, setVersion] = useState(0);
  const [watch, setWatch] = useState(true);
  const head = useRef();
  useEffect(() => {
    const controller = new AbortController();
    let timer;
    async function check() {
      setChecking(true);
      try {
        const next = await scanWorkflowImpact(
          url,
          head.current,
          controller.signal,
        );
        if (controller.signal.aborted) return;
        if (!next.unchanged) {
          head.current = next.head;
          setReport(next);
        }
        setError("");
        setChecked(new Date().toLocaleTimeString());
      } catch (failure) {
        if (!controller.signal.aborted) setError(failure.message);
      } finally {
        if (!controller.signal.aborted) {
          setChecking(false);
          if (watch) timer = setTimeout(check, 30000);
        }
      }
    }
    if (watch) timer = setTimeout(check, 0);
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [url, version, watch]);
  return (
    <section
      className="panel workflow-impact"
      aria-label="GitHub workflow impact"
    >
      <header>
        <div>
          <p className="eyebrow">
            <GitBranch size={14} aria-hidden="true" /> GITHUB ACTIONS
          </p>
          <h2>Workflow impact</h2>
        </div>
        <div>
          <button
            className="button secondary"
            onClick={() => {
              setChecking(false);
              setWatch(!watch);
            }}
          >
            {watch ? "Pause updates" : "Resume updates"}
          </button>
          <button
            className="button secondary"
            disabled={checking || !watch}
            onClick={() => setVersion(version + 1)}
          >
            <RefreshCw size={15} aria-hidden="true" /> Refresh impact
          </button>
        </div>
      </header>
      <p aria-live="polite">
        {checking
          ? "Checking GitHub…"
          : watch
            ? "Checks every 30 seconds"
            : "Updates paused"}
        {checked && " · Last verified " + checked}
      </p>
      {error && (
        <p role="alert">
          {error}
          {report && " The previous plan is stale. Do not skip checks."}
        </p>
      )}
      {report && !error && <WorkflowReport report={report} />}
    </section>
  );
}
