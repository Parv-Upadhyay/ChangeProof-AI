"""Export only the two reviewed demo revisions. Never accept arbitrary refs."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for label, commit in [("baseline", "4c9d9e279ab658eea16eb74896583c27604b4fd2"), ("candidate", "cf6a606af6df2334d785137415be58552605102c")]:
    revision = subprocess.check_output(["git", "rev-parse", "--verify", commit + "^{commit}"],
                                       cwd=ROOT, text=True).strip()
    source = subprocess.check_output(["git", "show", revision + ":demo/services.py"], cwd=ROOT)
    with tempfile.TemporaryDirectory() as folder:
        script = Path(folder) / "snapshot.py"
        script.write_bytes(source + b"\nimport json\nprint(json.dumps(users.openapi()))\n")
        raw = subprocess.check_output([sys.executable, str(script)], cwd=folder)
    snapshot = dict(revision=revision, openapi=json.loads(raw))
    (ROOT / "demo" / (label + ".json")).write_text(
        json.dumps(snapshot, sort_keys=True, indent=2) + "\n", encoding="utf-8")
