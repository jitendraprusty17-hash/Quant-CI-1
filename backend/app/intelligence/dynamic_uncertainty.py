import ast
from dataclasses import dataclass, replace
from pathlib import Path

from backend.app.intelligence.commit_diff import (
    CommitDiffError,
    run_git,
    validate_path,
    verify_commit,
)
from backend.app.intelligence.commit_semantics import read_blob
from backend.app.intelligence.nonimpact import assess_static_nonimpact
from backend.app.intelligence.semantic_diff import parse_source

DYNAMIC_VERSION = "quantci-dynamic-uncertainty-v1"

MAX_DYNAMIC_FILES = 1000
MAX_DYNAMIC_BYTES = 16_000_000
MAX_DYNAMIC_FINDINGS = 4096

DYNAMIC_MODULES = frozenset(
    {
        "importlib",
        "pkgutil",
        "runpy",
        "pluggy",
        "stevedore",
        "zipimport",
    }
)

RUNTIME_NAMES = {
    "__import__": "dynamic_import",
    "import_module": "dynamic_import",
    "spec_from_file_location": "dynamic_module_loading",
    "module_from_spec": "dynamic_module_loading",
    "exec_module": "dynamic_module_loading",
    "load_module": "dynamic_module_loading",
    "find_spec": "dynamic_module_resolution",
    "entry_points": "plugin_discovery",
    "load_entry_point": "plugin_loading",
    "iter_modules": "plugin_discovery",
    "walk_packages": "plugin_discovery",
    "getattr": "runtime_reflection",
    "setattr": "runtime_reflection",
    "delattr": "runtime_reflection",
    "hasattr": "runtime_reflection",
    "globals": "runtime_namespace_access",
    "locals": "runtime_namespace_access",
    "vars": "runtime_namespace_access",
    "eval": "runtime_code_execution",
    "exec": "runtime_code_execution",
    "compile": "runtime_code_execution",
    "run_module": "runtime_module_execution",
    "run_path": "runtime_module_execution",
    "__getattr__": "dynamic_attribute_resolution",
    "__getattribute__": "dynamic_attribute_resolution",
    "__setattr__": "dynamic_attribute_mutation",
    "__path__": "runtime_package_resolution",
    "__subclasses__": "runtime_reflection",
}


@dataclass(frozen=True, order=True)
class DynamicFinding:
    path: str
    line: int
    kind: str
    symbol: str


@dataclass(frozen=True)
class DynamicSnapshot:
    commit_sha: str
    analyzer_version: str
    scanned_files: int
    findings: tuple[DynamicFinding, ...]
    unresolved: tuple[str, ...]

    @property
    def complete(self):
        return self.scanned_files > 0 and not self.unresolved

    @property
    def uncertainty_present(self):
        return bool(self.findings) or not self.complete


def inspect_dynamic_source(path, source):
    tree = parse_source(source)
    findings = set()

    def record(node, kind, symbol):
        findings.add(
            DynamicFinding(
                path=path,
                line=getattr(node, "lineno", 0),
                kind=kind,
                symbol=symbol,
            )
        )

    def check_name(node, name):
        kind = RUNTIME_NAMES.get(name)

        if kind is not None:
            record(node, kind, name)

    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            check_name(node, node.id)

        elif isinstance(node, ast.Attribute):
            check_name(node, node.attr)

            if (
                isinstance(node.value, ast.Name)
                and node.value.id == "sys"
                and node.attr
                in {
                    "path",
                    "modules",
                    "meta_path",
                    "path_hooks",
                }
            ):
                record(
                    node,
                    "runtime_module_resolution",
                    f"sys.{node.attr}",
                )

        elif isinstance(node, ast.Import):
            for alias in node.names:
                module = alias.name.split(".")[0]

                if module in DYNAMIC_MODULES:
                    record(
                        node,
                        "dynamic_dependency_module",
                        alias.name,
                    )

        elif isinstance(node, ast.ImportFrom):
            module = (node.module or "").split(".")[0]

            if not node.level and module in DYNAMIC_MODULES:
                record(
                    node,
                    "dynamic_dependency_module",
                    node.module,
                )

            for alias in node.names:
                check_name(node, alias.name)

                if alias.name == "*":
                    record(
                        node,
                        "wildcard_import",
                        node.module or "",
                    )

        elif isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef),
        ) and node.name.startswith("__"):
            check_name(node, node.name)

    return tuple(sorted(findings))


def scan_dynamic_snapshot(root, commit_sha, *, blob_store=None, cache=None):
    root = Path(root).resolve()
    if cache is not None and cache.root != root:
        raise CommitDiffError("Dynamic cache repository mismatch")
    sha = verify_commit(root, commit_sha)

    raw = run_git(
        root,
        "ls-tree",
        "-r",
        "-z",
        "--full-tree",
        sha,
    )

    if raw and not raw.endswith(b"\x00"):
        raise CommitDiffError("Incomplete Git tree")

    findings = set()
    unresolved = set()
    scanned = 0
    attempted = 0
    remaining = MAX_DYNAMIC_BYTES

    for item in raw.split(b"\x00"):
        if not item:
            continue

        try:
            metadata, raw_path = item.split(b"\t", 1)
            mode, kind, blob = metadata.decode("ascii").split()
            path = validate_path(raw_path.decode("utf-8"))

        except ValueError:
            unresolved.add("invalid_tree_entry")
            continue

        if not path.endswith(".py"):
            continue

        if attempted >= MAX_DYNAMIC_FILES:
            unresolved.add("dynamic_file_limit")
            break

        attempted += 1

        if kind != "blob" or mode not in {"100644", "100755"}:
            unresolved.add(f"{path}:unsupported_file_type")
            continue

        try:
            cached = cache.lookup(path, blob, mode) if cache is not None else None
            if cached is None:
                source = read_blob(root, blob, mode, remaining, blob_store=blob_store)
                if source is None:
                    unresolved.add(f"{path}:missing_source")
                    continue
                remaining -= len(source)
                detected = inspect_dynamic_source(path, source)
                if cache is not None:
                    cache.remember(path, blob, mode, len(source), detected)
            else:
                size, detected = cached
                if size > remaining:
                    raise CommitDiffError("Source acquisition limit exceeded")
                remaining -= size

        except (
            ValueError,
            SyntaxError,
            OSError,
            RecursionError,
            OverflowError,
        ):
            unresolved.add(f"{path}:dynamic_analysis_failed")
            continue

        if len(findings) + len(detected) > MAX_DYNAMIC_FINDINGS:
            unresolved.add("dynamic_findings_limit")
            break

        findings.update(detected)
        scanned += 1

    return DynamicSnapshot(
        commit_sha=sha,
        analyzer_version=DYNAMIC_VERSION,
        scanned_files=scanned,
        findings=tuple(sorted(findings)),
        unresolved=tuple(sorted(unresolved)),
    )


def assess_dynamic_nonimpact(
    root,
    classification,
    base_graph,
    head_graph,
    base_inventory,
    head_inventory,
    *,
    blob_store=None,
):
    assessment = assess_static_nonimpact(
        classification,
        base_graph,
        head_graph,
        base_inventory,
        head_inventory,
    )
    return refine_dynamic_nonimpact(root, assessment, blob_store=blob_store)


def refine_dynamic_nonimpact(root, assessment, *, blob_store=None, cache=None):
    assessment = replace(
        assessment,
        analyzer_version=DYNAMIC_VERSION,
    )

    if assessment.state != "static_nonimpact_candidate":
        return assessment

    reasons = set(assessment.reasons)

    try:
        base = scan_dynamic_snapshot(
            root,
            assessment.base_sha,
            blob_store=blob_store,
            cache=cache,
        )

        head = scan_dynamic_snapshot(
            root,
            assessment.head_sha,
            blob_store=blob_store,
            cache=cache,
        )

    except OSError, ValueError:
        reasons.add("dynamic_snapshot_acquisition_failed")

        return replace(
            assessment,
            state="unknown",
            reasons=tuple(sorted(reasons)),
        )

    if not base.complete or not head.complete:
        reasons.add("dynamic_scan_incomplete")

    findings = base.findings + head.findings

    if findings:
        reasons.add("dynamic_dependency_detected")

        reasons.update(f"dynamic_dependency:{item.kind}" for item in findings)

    if base.uncertainty_present or head.uncertainty_present:
        return replace(
            assessment,
            state="unknown",
            reasons=tuple(sorted(reasons)),
        )

    reasons.add("no_recognized_dynamic_dependency_signals")

    return replace(
        assessment,
        reasons=tuple(sorted(reasons)),
    )
