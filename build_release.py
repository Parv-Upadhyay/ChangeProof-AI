"""Build a portable demo archive using only explicit runtime files."""
import hashlib
import zipfile

from verify import ROOT, DIGESTS, blob

FILES = """
START.md DEMO.md ARCHITECTURE.md analyze.py verify.py repair.py dashboard.py dashboard.html dashboard.js
playground.py playground.js playground.html response_preview.py changeproof_model.json
requirements.txt test_versioned.fixture demo/baseline.json demo/candidate.json
demo/service-manifest.json evaluation/additional.py evaluation/before.json evaluation/results.json
evaluation/external.json evaluation/external_recheck.json
Dockerfile Dockerfile.dockerignore container_worker.py
""".split()


def write_entry(archive, name, data):
    entry = zipfile.ZipInfo(name, date_time=(2026, 12, 25, 0, 0, 0))
    entry.create_system = 3
    entry.external_attr = 0o100644 << 16
    archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)


def build(output):
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in FILES:
            # Normalize checkout text only. Pinned Git objects must stay byte-exact.
            data = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
            write_entry(archive, name, data)
        for revision, name in DIGESTS:
            write_entry(archive, f"fixtures/{revision}/{name}", blob(revision, name))


if __name__ == "__main__":
    folder = ROOT / "dist"
    folder.mkdir(exist_ok=True)
    output = folder / "ChangeProof-demo.zip"
    build(output)
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    output.with_suffix(".zip.sha256").write_bytes(f"{digest}  {output.name}\n".encode("ascii"))
    print(output.name, digest)
