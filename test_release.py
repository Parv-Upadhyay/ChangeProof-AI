import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import pytest

import verify
from build_release import build


def test_portable_demo(tmp_path):
    archive = tmp_path / "demo.zip"
    build(archive)
    with zipfile.ZipFile(archive) as package:
        assert not any("private-evidence" in n or n.startswith(".") for n in package.namelist())
        package.extractall(tmp_path)
    shutil.copytree(verify.ROOT / ".deps", tmp_path / ".deps", ignore=shutil.ignore_patterns("__pycache__"))
    env = dict(os.environ, PYTHONPATH="", GIT_DIR=str(tmp_path / "missing"))
    subprocess.run([sys.executable, "repair.py", "--local-reviewed"], check=True,
                   cwd=tmp_path, env=env, timeout=150)
    data = json.loads((tmp_path / "repair_evidence.json").read_bytes())
    assert data["runs"]["repaired"]["passed"] == 8


def test_reject_changed_fixture(tmp_path, monkeypatch):
    monkeypatch.setattr(verify, "ROOT", tmp_path)
    revision = verify.REVISIONS["baseline"]
    file = tmp_path / "fixtures" / revision / verify.TEST
    file.parent.mkdir(parents=True)
    file.write_bytes(b"changed")
    with pytest.raises(ValueError, match="checksum"):
        verify.blob(revision, verify.TEST)
    with pytest.raises(ValueError, match="Unknown"):
        verify.blob(revision, "../outside")


def test_container_policy(tmp_path, monkeypatch):
    def simulate(cmd, **kwargs):
        for option in ("--network=none", "--read-only", "--cap-drop=ALL", "--user=65534:65534",
                       "--security-opt=no-new-privileges", "--memory=384m", "--pids-limit=64",
                       "--cpus=1", "--pull=never", "/worker.py"):
            assert option in cmd
        assert cmd[cmd.index("--mount")+1].endswith("dst=/fixture,readonly")
        return subprocess.CompletedProcess(cmd, 78)

    monkeypatch.setattr(subprocess, "run", simulate)
    assert "78" in verify.execute(tmp_path, False)["error"]


def test_checkout_line_endings(tmp_path, monkeypatch):
    import build_release
    monkeypatch.setattr(build_release, "ROOT", tmp_path)
    monkeypatch.setattr(build_release, "FILES", ["example.md"])
    archives = []
    for i, newline in enumerate((b"\r\n", b"\n")):
        (tmp_path / "example.md").write_bytes(b"example" + newline)
        target = tmp_path / f"release{i}.zip"
        build(target)
        with zipfile.ZipFile(target) as package:
            for revision, name in verify.DIGESTS:
                assert package.read(f"fixtures/{revision}/{name}") == verify.blob(revision, name)
        archives.append(target.read_bytes())
    assert archives[0] == archives[1]
