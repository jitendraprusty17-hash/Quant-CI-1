import json
import os
import sys
from pathlib import Path


def main():
    from backend.app.intelligence.workflow_impact import analyze_workflows

    result = analyze_workflows(
        Path.cwd(), os.environ["BEFORE"], os.environ["GITHUB_SHA"]
    )
    if sorted(result["policy"]) != json.loads(os.environ["MANAGED"]):
        raise ValueError("Router inventory changed")
    skip = [item["file"] for item in result["workflows"] if item["decision"] == "skip"]
    print(
        f"Changed files: {len(result['changes'])}. Affected pages: {len(result['affected'])}. Skipped workflows: {len(skip)}."
    )
    for reason in result["fallback"]:
        print(reason)
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        output.write("skip=" + json.dumps(skip) + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception as failure:  # noqa: BLE001
        print(
            f"::warning::QuantCI could not verify impact "
            f"({type(failure).__name__}). Run all managed workflows."
        )
        sys.exit(1)
