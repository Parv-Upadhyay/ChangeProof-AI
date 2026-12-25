"""Build a portable demo archive using only explicit runtime files."""
import hashlib
import zipfile

from verify import ROOT, DIGESTS, blob

FILES = """
START.md DEMO.md analyze.py verify.py repair.py dashboard.py dashboard.html dashboard.js
playground.py playground.js playground.html response_preview.py changeproof_model.json
requirements.txt test_versioned.fixture demo/baseline.json demo/candidate.json
demo/service-manifest.json evaluation/additional.py evaluation/before.json evaluation/results.json
Dockerfile Dockerfile.dockerignore container_worker.py
""".split()


def build(output):
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in FILES:
            archive.writestr(name, (ROOT / name).read_bytes())
        for revision, name in DIGESTS:
            archive.writestr(f"fixtures/{revision}/{name}", blob(revision, name))


if __name__ == "__main__":
    folder = ROOT / "dist"
    folder.mkdir(exist_ok=True)
    output = folder / "ChangeProof-demo.zip"
    build(output)
    print(output.name, hashlib.sha256(output.read_bytes()).hexdigest())
