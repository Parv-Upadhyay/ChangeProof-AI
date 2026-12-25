"""Suggest and verify one bounded compatibility repair on the pinned demo."""
import argparse
import difflib
import hashlib
import json
import math
import re
import tempfile
from pathlib import Path

from verify import ROOT, REVISIONS, TEST, blob, execute, run

SERVICE = "demo/services.py"
LABELS = ["manual_review", "relax_request_requirement", "restore_endpoint",
          "restore_response_field", "restore_response_type"]


def predict(model, message):
    words = model["vocabulary"]
    weights, bias = model["weights"], model["bias"]
    if not (model["format"] == "changeproof.repair_strategy.v1"
            and model["features"] == "lowercase_binary_unigrams"
            and model["token_pattern"] == "[a-z0-9_]+"
            and model["labels"] == LABELS
            and isinstance(words, list) and 0 < len(words) <= 10000
            and all(isinstance(w, str) and re.fullmatch("[a-z0-9_]+", w) for w in words)
            and len(set(words)) == len(words)
            and len(weights) == len(bias) == len(LABELS)
            and all(len(row) == len(words) for row in weights)
            and all(type(x) in (int, float) and abs(x) < 1e6 and math.isfinite(x)
                    for row in [bias, *weights] for x in row)):
        raise ValueError("Invalid model")
    tokens = set(re.findall("[a-z0-9_]+", message.lower()))
    active = [i for i, word in enumerate(words) if word in tokens]
    # Context words alone do not identify a repair strategy.
    if not any(words[i] not in {"a", "the", "from", "for", "in", "to", "on", "as", "of", "by"} for i in active):
        return "manual_review"
    scores = [b + sum(row[i] for i in active) for row, b in zip(weights, bias)]
    return LABELS[scores.index(max(scores))]


def proposal(source):
    return {"path": SERVICE, "edits": [
        ["    customer_id: str", "    user_id: str\n    name: str\n\n\nclass Customer(BaseModel):\n    customer_id: str"],
        ["    return User(customer_id=uid, name=\"Demo User\")",
         '    return User(user_id=uid, name="Demo User")\n\n\n@users.get("/v2/users/{uid}")\n'
         'def lookup_v2(uid: str) -> Customer:\n    user = lookup(uid)\n'
         '    return Customer(customer_id=user.user_id, name=user.name)']
    ], "source_sha256": hashlib.sha256(source.encode()).hexdigest()}


def apply(source, plan):
    if plan != proposal(source):
        raise ValueError("Only the reviewed service template is permitted")
    for old, new in plan["edits"]:
        if source.count(old) != 1:
            raise ValueError("Unexpected candidate")
        source = source.replace(old, new)
    return source


def repair(result, local):
    if result["decision"] != "Blocked" or "candidate" not in result["runs"]:
        return
    checks = result["runs"]["candidate"]["checks"]
    messages = [m for log in checks.values() if log
                for m in re.findall(r'"detail"\s*:\s*"([^"]+)"', log)]
    findings = result["analysis"]["potential_incompatibilities"]
    if (messages != ["Users response missing user_id"] * 2
            or not checks.get("test_users_contract")
            or not any(c["rule"] == "required_response_field_removed"
                       and c["location"].endswith(".user_id") for c in findings)):
        result["reason"] = "Failure outside reviewed scope"
        return
    raw = (ROOT / "changeproof_model.json").read_bytes()
    strategy = predict(json.loads(raw), messages[0])
    result["model"] = dict(sha256=hashlib.sha256(raw).hexdigest(), input=messages[0],
                           strategy=strategy, calls=1)
    if strategy != "restore_response_field":
        result["reason"] = "Strategy requires manual review"
        return
    source = blob(REVISIONS["candidate"], SERVICE).decode()
    plan = proposal(source)
    patched = apply(source, plan)
    result["proposal"] = plan
    result["patch"] = "".join(difflib.unified_diff(
        source.splitlines(True), patched.splitlines(True), "a/" + SERVICE, "b/" + SERVICE))
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        files = {SERVICE: patched.encode(), TEST: blob(REVISIONS["baseline"], TEST),
                 "test_versioned.py": (ROOT / "test_versioned.fixture").read_bytes()}
        for name in ("baseline", "candidate"):
            files[name + ".json"] = (ROOT / "demo" / (name + ".json")).read_bytes()
        for path, data in files.items():
            dest = folder / path
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(data)
        if not local:
            folder.chmod(0o755)
            for item in folder.rglob("*"):
                item.chmod(0o755 if item.is_dir() else 0o644)
        rerun = execute(folder, local, versioned=True)
    result["runs"]["repaired"] = rerun
    expected = set(checks) | {"test_contracts", "test_customer", "test_unknown_customer"}
    if set(rerun.get("checks", {})) != expected:
        result["decision"] = "Inconclusive"
    elif rerun["exit_code"] == 0:
        result["decision"] = "Repaired, ready for review"


def main(local):
    result = run(local)
    result["candidate_decision"] = result["decision"]
    try:
        repair(result, local)
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        result["decision"] = "Inconclusive"
        result["error"] = f"Repair unavailable ({type(exc).__name__})"
    (ROOT / "repair_evidence.json").write_bytes(json.dumps(result, indent=2).encode())
    print(result["decision"], result.get("reason", result.get("error", "")))
    return {"Repaired, ready for review": 0, "Blocked": 1}.get(result["decision"], 2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--local-reviewed", action="store_true")
    raise SystemExit(main(parser.parse_args().local_reviewed))
