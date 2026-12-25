import json

import pytest

from evidence_pack import ROOT, clean, turns


def test_private_values():
    text = clean(r"hello user@example.org C:\Users\private\code https://example.org/?token=something")
    assert all(s not in text for s in ("example.org", "private", "something"))


def test_visible_records_only(tmp_path):
    file = tmp_path / "events.jsonl"
    events = [
        ("session_meta", {"cwd": str(ROOT)}),
        ("event_msg", {"type": "task_started"}),
        ("turn_context", {"model": "sample", "effort": "low"}),
        ("event_msg", {"type": "user_message", "message": "question", "images": ["hidden"]}),
        ("response_item", {"type": "message", "role": "developer", "content": "hidden"}),
        ("event_msg", {"type": "token_count", "info": {"total_token_usage": {"total_tokens": 7}}}),
        ("event_msg", {"type": "agent_message", "message": "answer"}),
        ("event_msg", {"type": "task_complete", "duration_ms": 45}),
    ]
    file.write_text("".join(json.dumps(dict(type=t, payload=p, timestamp="sample")) + "\n"
                            for t, p in events), encoding="utf-8")
    row, = turns(file)
    assert len(row["messages"]) == 2 and "hidden" not in str(row)
    assert row["duration"] == 45 and row["usage"]["total_tokens"] == 7
    assert row["model"] == "sample" and row["effort"] == "low"


def test_unrelated_session(tmp_path):
    file = tmp_path / "events.jsonl"
    file.write_text(json.dumps(dict(type="session_meta", payload={"cwd": str(tmp_path)})))
    with pytest.raises(ValueError):
        list(turns(file))


def test_response_only_log(tmp_path):
    path = tmp_path / "visible.jsonl"
    rows = [("session_meta", {"cwd": str(ROOT)}), ("event_msg", {"type": "task_started"})]
    for role, phase, text in [("user", None, "<environment_context>hidden"),
                              ("user", None, "question"), ("developer", None, "hidden"),
                              ("assistant", "analysis", "hidden"), ("assistant", "final_answer", "answer")]:
        kind = "output_text" if role == "assistant" else "input_text"
        rows.append(("response_item", dict(type="message", role=role, phase=phase,
                                           content=[dict(type=kind, text=text)])))
    path.write_text("".join(json.dumps(dict(type=k, payload=v, timestamp="t")) + "\n"
                            for k, v in rows), encoding="utf8")
    turn, = turns(path)
    assert [row[2] for row in turn["messages"]] == ["question", "answer"]
