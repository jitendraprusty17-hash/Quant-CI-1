import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { FileSpreadsheet, Github, FileCode2 } from "lucide-react";
import { requestJson } from "../lib/api";
import ProjectReport from "../components/ProjectReport";
import WorkflowImpact from "../components/WorkflowImpact";
import { exampleSource } from "../lib/presentationExamples";
import "./projects.css";

const columns =
  "project,run_id,timestamp,commit_sha,changed_files_text,test_id,failed,duration_seconds";
const template = `${columns}\n`;

export default function Projects({ optimizer, review }) {
  const [url, setUrl] = useState("");
  const [watchUrl, setWatchUrl] = useState("");
  const [file, setFile] = useState(null);
  const [source, setSource] = useState(null);
  const [preview, setPreview] = useState(null);
  const [projectIndex, setProjectIndex] = useState(0);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const pending = useRef(null);
  const navigate = useNavigate();
  useEffect(
    () => () => {
      pending.current?.abort();
      pending.current = null;
    },
    [],
  );

  async function run(kind, task, apply) {
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    setBusy(kind);
    setError("");
    try {
      const data = await task(controller.signal);
      if (pending.current === controller) apply(data);
    } catch (failure) {
      if (pending.current === controller && !controller.signal.aborted)
        setError(failure.message);
    } finally {
      if (pending.current === controller) {
        pending.current = null;
        setBusy("");
      }
    }
  }

  async function importGithub(event) {
    event.preventDefault();
    setWatchUrl("");
    review.clear();
    await run(
      "github",
      async (signal) => {
        const upload = await requestJson("/api/v1/intelligence/github", {
          method: "POST",
          signal,
          timeout: 195000,
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url: url.trim() }),
        });
        return review.reviewUpload({ ...upload, label: url.trim() }, signal);
      },
      review.accept,
    );
  }

  async function importFile(event, input = source) {
    event?.preventDefault();
    if (!input) return;
    review.clear();
    const zipped = input.name.toLowerCase().endsWith(".zip");
    if (
      !/\.(zip|py|ipynb)$/i.test(input.name) ||
      input.size > (zipped ? 500000000 : 2000000)
    ) {
      setError(
        "Choose a Python or notebook file up to 2 MB, or a project ZIP up to 500 MB.",
      );
      return;
    }
    await run(
      "source",
      async (signal) => {
        const upload = await requestJson(
          zipped ? "/api/v1/uploads" : "/api/v1/intelligence/source-file",
          {
            method: "POST",
            signal,
            timeout: 195000,
            headers: zipped
              ? { "Content-Type": "application/zip" }
              : {
                  "Content-Type": "application/octet-stream",
                  "X-Filename": input.name,
                },
            body: input,
          },
        );
        return review.reviewUpload({ ...upload, label: input.name }, signal);
      },
      review.accept,
    );
  }

  function updateBudget(budget, estimates) {
    return run(
      "budget",
      (signal) =>
        review.reviewUpload(review.session, signal, budget, estimates),
      review.accept,
    );
  }

  async function previewCsv(event) {
    event.preventDefault();
    setPreview(null);
    if (!file || !file.name.toLowerCase().endsWith(".csv")) {
      setError("Choose a CSV file to continue.");
      return;
    }
    if (file.size > 10000000) {
      setError("CSV files must be 10 MB or smaller.");
      return;
    }
    await run(
      "csv",
      (signal) =>
        requestJson("/api/v1/history/preview-csv", {
          method: "POST",
          signal,
          headers: { "Content-Type": "text/csv" },
          body: file,
        }),
      (data) => {
        setPreview(data);
        setProjectIndex(0);
      },
    );
  }

  function useProject() {
    optimizer.loadCsv(preview.projects[projectIndex]);
    navigate("/app/optimize");
  }

  return (
    <div className="workspace-content">
      <header className="page-heading">
        <p className="eyebrow">PROJECT INTELLIGENCE / 01</p>
        <h1>Bring your own test context.</h1>
        <p>
          Paste a public GitHub link to track changed files, linked pages and
          the workflows that cover them.
        </p>
      </header>
      {error && (
        <div className="error-message" role="alert">
          {error}
        </div>
      )}
      <div className="project-grid">
        <section
          className="panel import-panel"
          aria-labelledby="github-heading"
          aria-busy={busy === "github"}
        >
          <Github size={26} aria-hidden="true" />
          <h2 id="github-heading">Inspect a repository</h2>
          <p>
            Inspect GitHub Actions and the latest default-branch changes without
            running repository code.
          </p>
          <form
            onSubmit={(event) => {
              event.preventDefault();
              review.clear();
              setError("");
              setWatchUrl(url.trim());
            }}
          >
            <label htmlFor="github-url">Public GitHub URL</label>
            <input
              id="github-url"
              type="url"
              required
              maxLength={300}
              placeholder="https://github.com/owner/repository"
              value={url}
              disabled={Boolean(busy)}
              onPaste={(event) => {
                const pasted = event.clipboardData.getData("text").trim();
                if (
                  /^https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/?$/i.test(pasted)
                ) {
                  event.preventDefault();
                  setUrl(pasted);
                  setError("");
                  review.clear();
                  setWatchUrl(pasted);
                }
              }}
              onChange={(event) => {
                setWatchUrl("");
                setUrl(event.target.value);
                setError("");
              }}
            />
            <button
              className="button primary"
              disabled={Boolean(busy)}
              type="submit"
            >
              Inspect repository
            </button>
            <button
              type="button"
              className="button secondary"
              disabled={Boolean(busy) || !url.trim()}
              onClick={importGithub}
            >
              {busy === "github"
                ? "Reviewing source…"
                : "Review source separately"}
            </button>
          </form>
          <p className="fine-print">
            Monitoring runs while this page is open. Installing the router
            requires repository access.
          </p>
        </section>
        <section
          className="panel import-panel"
          aria-labelledby="source-heading"
          aria-busy={busy === "source"}
        >
          <FileCode2 size={26} aria-hidden="true" />
          <h2 id="source-heading">Analyze project files</h2>
          <p>
            Start with one Python file, a notebook, or a complete project ZIP.
            Get findings, model evidence, and the checks to perform next.
          </p>
          <form onSubmit={importFile}>
            <label htmlFor="source-file">
              Project ZIP, Python file, or notebook
            </label>
            <input
              id="source-file"
              type="file"
              accept=".zip,.py,.ipynb"
              required
              disabled={Boolean(busy)}
              onChange={(event) => {
                setSource(event.target.files?.[0] || null);
                setError("");
              }}
              aria-describedby="source-help"
            />
            <button
              className="button primary"
              disabled={Boolean(busy) || !source}
            >
              {busy === "source" ? "Analyzing source…" : "Analyze files"}
            </button>
          </form>
          <p className="fine-print" id="source-help">
            Python and notebooks: 2 MB. ZIP: 500 MB maximum, subject to archive
            safety limits. Temporary uploads expire after one hour.
          </p>
          <button
            type="button"
            className="button secondary"
            disabled={Boolean(busy)}
            onClick={() =>
              importFile(
                null,
                new File([exampleSource], "demo_model.py", {
                  type: "text/x-python",
                }),
              )
            }
          >
            Try example analysis
          </button>
          <p className="fine-print">
            Demo Python input. Analyzed by the same API; no model or tests are
            executed.
          </p>
        </section>
      </div>
      {watchUrl && <WorkflowImpact key={watchUrl} url={watchUrl} />}
      {busy && (
        <p className="review-progress" role="status">
          {busy === "budget"
            ? "Updating your ordered plan…"
            : "Processing your input. Keep this page open…"}
        </p>
      )}
      {review.report && (
        <ProjectReport
          key={review.session.upload_id}
          report={review.report}
          sourceName={review.session.label}
          onBudget={updateBudget}
          busy={Boolean(busy)}
        />
      )}
      <div className="history-import">
        <section
          className="panel import-panel"
          aria-labelledby="csv-heading"
          aria-busy={busy === "csv"}
        >
          <FileSpreadsheet size={26} aria-hidden="true" />
          <h2 id="csv-heading">Use CI history</h2>
          <p>
            Upload execution records to estimate each test’s failure risk and
            duration. Choose one project from the file.
          </p>
          <form onSubmit={previewCsv}>
            <label htmlFor="history-file">History CSV</label>
            <input
              id="history-file"
              type="file"
              accept=".csv,text/csv"
              required
              disabled={Boolean(busy)}
              onChange={(event) => {
                setFile(event.target.files?.[0] || null);
                setPreview(null);
                setError("");
              }}
              aria-describedby="csv-help"
            />
            <p id="csv-help" className="fine-print">
              UTF-8 CSV, up to 10 MB and 50,000 rows. Used for this session; not
              saved to the database.
            </p>
            <button
              className="button primary"
              disabled={Boolean(busy) || !file}
              type="submit"
            >
              {busy === "csv" ? "Reading history…" : "Preview history"}
            </button>
          </form>
          <details className="csv-format">
            <summary>CSV format and blank template</summary>
            <p>Required columns:</p>
            <code>{columns}</code>
            <p>
              Use a timezone-aware timestamp, a hexadecimal commit SHA (7–64
              characters), and 0 or 1 for failed. Duration is in seconds. Each
              project, run, and test combination must be unique.
            </p>
            <a
              className="text-link"
              download="quantci-history-template.csv"
              href={`data:text/csv;charset=utf-8,${encodeURIComponent(template)}`}
            >
              Download blank CSV template
            </a>
          </details>
          <div aria-live="polite">
            {preview && (
              <div className="import-result">
                <h3>History ready</h3>
                <p>
                  {preview.execution_count.toLocaleString()} execution records
                  across {preview.projects.length} project
                  {preview.projects.length === 1 ? "" : "s"}.
                </p>
                <label htmlFor="csv-project">Project to optimize</label>
                <select
                  id="csv-project"
                  value={projectIndex}
                  onChange={(event) =>
                    setProjectIndex(Number(event.target.value))
                  }
                >
                  {preview.projects.map((project, index) => (
                    <option value={index} key={project.name}>
                      {project.name} ({project.candidates.length} tests)
                    </option>
                  ))}
                </select>
                <p className="fine-print">
                  Risk uses smoothed historical failure frequency. Duration uses
                  the test’s positive-duration mean, falling back to the project
                  median.
                </p>
                <button className="button secondary" onClick={useProject}>
                  Use project in optimizer
                </button>
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
