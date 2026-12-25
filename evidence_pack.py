"""Create a private Markdown draft from explicitly selected local Codex sessions."""
import argparse
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SESSIONS = Path.home() / ".codex" / "sessions"


def clean(text):
    text = re.sub(r"https?://[^\s)>\]]+", "[link omitted]", text)
    text = re.sub(r"[\w.+-]+@[\w.-]+\.\w+", "[email omitted]", text)
    text = re.sub(r"(?i)[a-z]:[\\/]+users[\\/]+[^\\/\s]+", "[home]", text)
    text = re.sub(r"(?i)\b(?:sk-|ghp_|github_pat_)[\w-]{8,}", "[secret omitted]", text)
    text = re.sub(r"(?i)\b(password|api_key|authorization|access_token)\s*[:=].*", "[credential omitted]", text)
    return text.replace("\x00", "").strip()


def turns(path):
    with path.open(encoding="utf-8-sig") as stream:
        meta = json.loads(next(stream))
        if meta["type"] != "session_meta" or Path(meta["payload"]["cwd"]).resolve() != ROOT:
            raise ValueError("Session belongs to another workspace")
        turn = None
        for line in stream:
            if not line.endswith("\n"):
                continue
            event = json.loads(line)
            p = event["payload"]
            if event["type"] == "turn_context" and turn:
                turn.update(model=p.get("model"), effort=p.get("effort"))
            if (turn and event["type"] == "response_item"
                    and p.get("type") == "message"):
                role, phase = p.get("role"), p.get("phase")
                if role == "user":
                    who, field = "User", "input_text"
                elif role == "assistant" and phase in ("commentary", "final_answer"):
                    who, field = "Codex " + phase, "output_text"
                else:
                    continue
                for item in p.get("content", []):
                    if item.get("type") != field:
                        continue
                    text = item.get("text", "").strip()
                    if not text or text.startswith(("<environment_context", "<external_ide_context",
                                                    "<turn_aborted", "# AGENTS.md instructions",
                                                    "<ide_context", "<permissions instructions")):
                        continue
                    fallback.append((event["timestamp"], who, clean(text)))
            if event["type"] != "event_msg":
                continue
            kind = p["type"]
            if kind == "task_started":
                if turn and not turn["messages"]:
                    turn["messages"] = fallback
                if turn and turn["messages"]:
                    yield turn
                fallback = []
                turn = dict(start=event["timestamp"], messages=[], usage=None)
            elif turn and kind in ("user_message", "agent_message"):
                who = "User" if kind == "user_message" else "Codex " + (p.get("phase") or "response")
                turn["messages"].append((event["timestamp"], who, clean(p["message"])))
            elif turn and kind == "token_count":
                usage = (p.get("info") or {}).get("total_token_usage")
                if usage:
                    turn["usage"] = {k: usage[k] for k in (
                        "input_tokens", "cached_input_tokens", "output_tokens",
                        "reasoning_output_tokens", "total_tokens") if k in usage}
            elif turn and kind == "task_complete":
                if not turn["messages"]:
                    turn["messages"] = fallback
                turn["duration"] = p.get("duration_ms")
                yield turn
                turn = None
        if turn and not turn["messages"]:
            turn["messages"] = fallback
        if turn and turn["messages"]:
            yield turn


def draft(paths):
    lines = ["# ChangeProof AI | Codex Evidence Pack", "",
             "Private working draft generated " + datetime.now(timezone.utc).isoformat(), "",
             (ROOT / "LIFECYCLE.md").read_text(encoding="utf-8-sig"), "## Local Git timeline", ""]
    log = subprocess.check_output(["git", "log", "--reverse", "--format=%aI %h %s",
                                   "main", "candidate/rename"], cwd=ROOT, encoding="utf-8")
    lines.extend("    " + clean(line) for line in log.splitlines())
    lines += ["", "## Project conversation", "",
              "Only visible messages from selected sessions are included. Attachments, URLs, "
              "tool payloads and internal instructions are omitted. Historical messages can "
              "contain superseded claims. Times use the recorded timestamps. Usage is the "
              "latest cumulative session snapshot in each turn. Do not add the rows together. "
              "Effort refers to the recorded setting. No intentional model switching is claimed.", ""]
    count = 0
    for number, path in enumerate(paths, 1):
        for t in turns(path):
            count += 1
            lines += [f"### Session {number} / Turn {count} / {t['start']}", "",
                      f"Model {t.get('model') or 'unknown'} | Effort {t.get('effort') or 'unknown'} | "
                      + (f"{t['duration']} ms" if t.get("duration") is not None else "Completion unavailable"),
                      "", "    " + json.dumps(t["usage"] or "Usage unavailable"), ""]
            for stamp, who, text in t["messages"]:
                lines += [f"**{who}** {stamp}", ""]
                lines.extend("    " + row for row in text.splitlines())
                lines.append("")
    if not count or not any(row.startswith("**User**") for row in lines):
        raise ValueError("No project turns found")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("session", nargs="+", type=Path)
    args = parser.parse_args()
    paths = list(dict.fromkeys(p.resolve() for p in args.session))
    if any(not p.is_relative_to(SESSIONS.resolve()) or p.suffix != ".jsonl" for p in paths):
        parser.error("Select project .jsonl sessions under the local Codex sessions directory")
    data = draft(paths).encode("utf-8")
    if len(data) >= 10_000_000:
        raise ValueError("Draft exceeds upload limit")
    folder = ROOT / "private-evidence"
    folder.mkdir(exist_ok=True)
    output = folder / "ChangeProof-Evidence-DRAFT.md"
    output.write_bytes(data)
    print(output.name, len(data), "bytes. Review before sharing.")
