"""Refresh public synthetic evidence locally. Never called by the web app."""
import json
import re
from pathlib import Path
import dashboard


def record():
    runs = {}
    for key in ("rename", "moved_route", "required_query", "changed_value"):
        data = dashboard.replay() if key == "rename" else dashboard.scenario_run(key)
        report = data["report"]
        expected = "Blocked" if key == "changed_value" else "Repaired, ready for review"
        if report["decision"] != expected:
            raise RuntimeError(f"Unexpected result for {key}")
        report["mode"] = "Recorded local verification"
        runs[key] = data
    output = json.dumps({"runs": runs, "metrics": dashboard.metrics()}, indent=2)
    if re.search(r"(?i)[A-Z]:\\\\|/home/|/Users/[^/ {}]+/|github_pat_|ghp_", output.replace("/users/{uid}", "")):
        raise ValueError("Check output for private data")
    Path(__file__).with_name("hosted_reports.json").write_text(output, encoding="utf-8")


if __name__ == "__main__":
    record()
