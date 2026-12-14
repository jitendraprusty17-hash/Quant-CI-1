import json
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import yaml

from backend.app.intelligence.workflow_impact import POLICY, ROUTER, validate_policy


def router_bundle(policy):
    validate_policy(policy)
    files = sorted(policy)
    jobs = {
        "impact": {
            "if": "github.ref == format('refs/heads/{0}', github.event.repository.default_branch)",
            "runs-on": "ubuntu-latest",
            "timeout-minutes": 5,
            "outputs": {"skip": "${{ steps.plan.outputs.skip }}"},
            "steps": [
                {
                    "uses": "actions/checkout@11d5960a326750d5838078e36cf38b85af677262",
                    "with": {"fetch-depth": 0, "persist-credentials": False},
                },
                {
                    "uses": "actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065",
                    "with": {"python-version": "3.14"},
                },
                {"run": "python -I -m pip install --only-binary=:all: PyYAML==6.0.4"},
                {
                    "id": "plan",
                    "run": "python -I .github/quantci",
                    "env": {
                        "BEFORE": "${{ github.event.before }}",
                        "MANAGED": json.dumps(files),
                    },
                },
            ],
        }
    }
    for index, name in enumerate(files):
        jobs[f"check_{index + 1}"] = {
            "needs": "impact",
            "if": "always() && !cancelled() && needs.impact.result != 'skipped' && "
            "(needs.impact.result != 'success' || "
            f"!contains(fromJSON(needs.impact.outputs.skip || '[]'), '{name}'))",
            "uses": "./.github/workflows/" + name,
        }
    workflow = {
        "name": "QuantCI page checks",
        "on": {"push": None},
        "permissions": {"contents": "read"},
        "jobs": jobs,
    }
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        archive.writestr(POLICY, json.dumps(policy, indent=2) + "\n")
        archive.writestr(
            ".github/workflows/" + ROUTER,
            yaml.safe_dump(workflow, sort_keys=False, width=500),
        )
        directory = Path(__file__).resolve().parent
        archive.write(
            directory.parents[2] / "integrations/quantci_ci/page_router.py",
            ".github/quantci/__main__.py",
        )
        for folder in ("backend", "backend/app", "backend/app/intelligence"):
            archive.writestr(".github/quantci/" + folder + "/__init__.py", "")
        for module in (
            "workflow_impact",
            "commit_diff",
            "git_blob_store",
            "semantic_diff",
            "module_graph",
        ):
            archive.write(
                directory / (module + ".py"),
                ".github/quantci/backend/app/intelligence/" + module + ".py",
            )
    return output.getvalue()
