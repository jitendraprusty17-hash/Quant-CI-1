import json
import posixpath
import re
from collections import defaultdict, deque
from pathlib import PurePosixPath

import yaml

from backend.app.intelligence.commit_diff import (
    CommitDiffError,
    acquire_commit_diff,
    run_git,
    verify_commit,
)
from backend.app.intelligence.git_blob_store import GitBlobStore
from backend.app.intelligence.module_graph import EXCLUDED

POLICY = ".github/quantci-pages.json"
ROUTER = "quantci-pages.yml"
WORKFLOW = re.compile(r"\.github/workflows/([^/]+\.ya?ml)")
SAFE_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,120}\.ya?ml")
CODE = (".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".html")
SOURCES = (*CODE, ".css", ".scss", ".less", ".mjs")
IMPORT = re.compile(
    r"""(?:\bfrom\s*|\b(?:import|require)\s*(?:\(\s*)?|@import\s*)["']([^"'\n]+)["']"""
)
LINK = re.compile(
    r"""(?:\b(?:href|to)\s*=\s*\{?|\b(?:navigate|push|replace)\(\s*)["'](/[^"'\n]*)["']"""
)
DYNAMIC = re.compile(
    r"""(?:\b(?:import|require)\s*\(\s*(?![\s'"])|\bimport\.meta\.glob|\brequire\.context|\b(?:href|to)\s*=\s*\{\s*(?![\s'"]))"""
)


def workflow_info(name, content):
    item = {"file": name, "name": name, "events": [], "jobs": [], "reusable": False}
    try:
        if content is None or len(content) > 128_000:
            raise ValueError
        if any(
            isinstance(token, (yaml.tokens.AnchorToken, yaml.tokens.AliasToken))
            for token in yaml.scan(content)
        ):
            raise ValueError
        value = yaml.load(content, Loader=yaml.BaseLoader)
        triggers = value["on"]
        events = [triggers] if isinstance(triggers, str) else list(triggers)
        jobs = value["jobs"]
        if (
            not events
            or not isinstance(jobs, dict)
            or not all(isinstance(s, str) for s in events)
        ):
            raise ValueError
        title = value.get("name")
        item.update(
            name=title[:160] if isinstance(title, str) else name,
            events=events,
            jobs=list(jobs),
        )
        if "workflow_call" in events and "push" not in events:
            call = triggers.get("workflow_call") if isinstance(triggers, dict) else None
            item["reusable"] = (
                not call
                or isinstance(call, dict)
                and not any(
                    str(spec.get("required", "")).lower() == "true"
                    for field in ("inputs", "secrets")
                    for spec in (call.get(field) or {}).values()
                )
            )
    except (
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        RecursionError,
        yaml.YAMLError,
    ):
        item["error"] = "Workflow could not be fully read"
    return item


def page_route(path):
    p = PurePosixPath(path)
    if p.suffix not in CODE or p.stem.endswith((".test", ".spec", ".d")):
        return None
    parts = list(p.with_suffix("").parts)
    for index, part in enumerate(parts[:-1]):
        if (
            part in {"pages", "views"}
            or (part == "app" and parts[-1] == "page")
            or (part == "routes" and parts[-1] == "+page")
        ):
            route = parts[index + 1 :]
            if route[-1].lower() in {"page", "+page", "index", "home"}:
                route.pop()
            return "/" + "/".join(route).lower()
    return None


def tree(root, sha):
    records = run_git(root, "ls-tree", "-rz", sha).split(b"\0")
    if len(records) > 100001:
        raise CommitDiffError("Repository tree exceeds scan limit")
    files = {}
    for record in records:
        if record:
            meta, path = record.split(b"\t", 1)
            mode, _, oid = meta.decode("ascii").split()
            files[path.decode("utf-8")] = (mode, oid)
    return files


def snapshot(root, files, store, problems):
    workflows = {
        path: match[1] for path in files if (match := WORKFLOW.fullmatch(path))
    }
    sources = [
        path
        for path in files
        if path.endswith(SOURCES)
        and not EXCLUDED.intersection(PurePosixPath(path).parts)
    ]
    if len(sources) > 1500 or len(workflows) > 200:
        problems.add("Source or workflow scan limit reached")
    wanted = [POLICY, *list(workflows)[:200], *sources[:1500]]
    store.prefetch(
        files[path][1]
        for path in wanted
        if path in files and files[path][0].startswith("100")
    )

    def read(path):
        if path not in files:
            return None
        mode, oid = files[path]
        raw = store.get(root, oid) if mode.startswith("100") else None
        if raw is None:
            problems.add("Unreadable, oversized or linked source")
        return raw

    policy = {}
    if POLICY in files:
        try:
            policy = json.loads(read(POLICY))
            validate_policy(policy)
        except ValueError, TypeError, RecursionError:
            policy = {}
            problems.add("Invalid page ownership configuration")
    inventory = [workflow_info(name, read(path)) for path, name in workflows.items()]
    pages = {p: route for p in sources if (route := page_route(p)) is not None}
    routes = defaultdict(set)
    for page, route in pages.items():
        routes[route].add(page)
        routes["/" + PurePosixPath(page).stem.lower()].add(page)
    edges = defaultdict(set)
    links = []
    for path in sources[:1500]:
        raw = read(path)
        if raw is None:
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            problems.add("Non-UTF-8 source")
            continue
        if DYNAMIC.search(text):
            problems.add("Dynamic imports or navigation require full coverage")
        for spec in IMPORT.findall(text):
            if not spec.startswith((".", "/", "@/", "~/")):
                continue
            spec = spec.split("?")[0]
            if spec.startswith("."):
                target = posixpath.normpath(
                    posixpath.join(posixpath.dirname(path), spec)
                )
            elif spec.startswith("/"):
                target = spec[1:]
            else:
                prefix = path.split("src/")[0] if "src/" in path else ""
                target = prefix + "src/" + spec[2:]
                problems.add("Import alias requires verification")
            options = [
                target,
                *(target + ext for ext in SOURCES),
                *(target + "/index" + ext for ext in CODE),
            ]
            matches = [option for option in options if option in files]
            if len(matches) != 1:
                problems.add("Unresolved or ambiguous local import")
            for match in matches:
                edges[match].add(path)
        for link in LINK.findall(text):
            route = re.split("[?#]", link)[0].rstrip("/").lower() or "/"
            links.append((path, route))
    for path, route in links:
        if not routes.get(route):
            problems.add("Unresolved navigation target")
        for target in routes.get(route, ()):
            edges[path].add(target)
            edges[target].add(path)
    return inventory, pages, edges, policy


def validate_policy(policy):
    if not isinstance(policy, dict) or not 1 <= len(policy) <= 20:
        raise ValueError("Map between one and twenty reusable workflows")
    if not all(
        isinstance(k, str) and SAFE_NAME.fullmatch(k) and k.lower() != ROUTER
        for k in policy
    ):
        raise ValueError("Invalid workflow file name")
    if len({k.lower() for k in policy}) != len(policy):
        raise ValueError("Workflow names must be distinct")
    for values in policy.values():
        if (
            not isinstance(values, list)
            or not 1 <= len(values) <= 500
            or not all(
                isinstance(p, str)
                and 0 < len(p) <= 512
                and not p.startswith("/")
                and ".." not in p.split("/")
                and page_route(p) is not None
                for p in values
            )
        ):
            raise ValueError("Each workflow needs explicit page paths")


def analyze_workflows(root, base, head):
    verify_commit(root, head)
    problems = set()
    changes = []
    store = GitBlobStore(root)
    files = tree(root, head)
    inventory, pages, edges, policy = snapshot(root, files, store, problems)
    known = set(pages)
    if base and base != head:
        try:
            diff = acquire_commit_diff(root, base, head)
            changes = [
                {
                    "path": c.path,
                    "previous_path": c.previous_path,
                    "status": c.change_type,
                }
                for c in diff.changed_files
            ]
            old_files = tree(root, base)
            _, old_pages, old_edges, _ = snapshot(root, old_files, store, problems)
            known.update(old_pages)
            for key, values in old_edges.items():
                edges[key].update(values)
        except ValueError, OSError:
            problems.add("Base snapshot could not be verified")
    if not changes:
        problems.add("No verified changes to compare")
    if not policy:
        problems.add("No approved workflow-to-page mapping")
    eligible = {w["file"] for w in inventory if w["reusable"]}
    if policy.keys() - eligible:
        problems.add(
            "Mapped workflows must accept workflow_call without a push trigger or required inputs"
        )
    if any(w.get("error") for w in inventory):
        problems.add("Incomplete workflow inventory")
    covered = {p for values in policy.values() for p in values}
    if covered - known:
        problems.add("A mapped page is missing")
    paths = {
        p for change in changes for p in (change["path"], change["previous_path"]) if p
    }
    if any(
        not p.endswith(SOURCES) or EXCLUDED.intersection(PurePosixPath(p).parts)
        for p in paths
    ):
        problems.add("Changes outside the page graph need full coverage")
    if any(c["status"] == "type_changed" for c in changes):
        problems.add("File type changed")
    parents = dict.fromkeys(sorted(paths))
    queue = deque(parents)
    while queue:
        current = queue.popleft()
        for dst in sorted(edges[current]):
            if dst not in parents:
                parents[dst] = current
                queue.append(dst)
    affected = known.intersection(parents)
    reverse = defaultdict(set)
    for src in list(edges):
        for dst in edges[src]:
            reverse[dst].add(src)
    reaches = set(affected)
    queue = deque(affected)
    while queue:
        for src in reverse[queue.popleft()]:
            if src not in reaches:
                reaches.add(src)
                queue.append(src)
    if paths - reaches or affected - covered:
        problems.add(
            "Some changes or affected pages have no verified workflow coverage"
        )

    def chain(page):
        result = [page]
        while parents[result[-1]] is not None and len(result) < 24:
            result.append(parents[result[-1]])
        return result[::-1]

    for item in inventory:
        owned = policy.get(item["file"], [])
        hits = sorted(affected.intersection(owned))
        item.update(
            pages=hits,
            decision=("native" if not owned else "run" if problems or hits else "skip"),
        )
    return {
        "head": head,
        "base": base,
        "changes": changes,
        "workflows": inventory,
        "pages": sorted(pages),
        "affected": [{"page": p, "chain": chain(p)} for p in sorted(affected)],
        "policy": policy,
        "fallback": sorted(problems),
    }
