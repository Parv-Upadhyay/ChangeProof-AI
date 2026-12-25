# ChangeProof AI

[Download the runnable demo](https://github.com/Parv-Upadhyay/ChangeProof-AI/releases/download/v1.0.0/ChangeProof-demo.zip) ? [Release notes](https://github.com/Parv-Upadhyay/ChangeProof-AI/releases/tag/v1.0.0) ? [Verified Linux build](https://github.com/Parv-Upadhyay/ChangeProof-AI/actions/runs/51761521291)

Extract **ChangeProof-demo.zip** and follow START.md. The automatically
generated GitHub source archives omit the historical fixture files.

Detect breaking API changes, reproduce checkout failures and inspect a proposed
fix with the original test results. For a quick start, use the portable
release with [START.md](START.md). See [system architecture](ARCHITECTURE.md),
[demo script](DEMO.md) and [submission worksheet](SUBMISSION.md).

## Repository setup

The first fixture uses three in-process FastAPI apps and synthetic data.
No ports, external services, payments or model training are required.

Run from the repository root with Python 3.12 and uv in PowerShell.
Start with a clean working tree.

```powershell
uv pip install --python 3.12 --target .deps -r requirements.txt
$env:PYTHONPATH="$PWD\.deps"
$pythonPath = uv python find --system 3.12
git switch main
& $pythonPath -m pytest -q trusted_tests
git switch candidate/rename
& $pythonPath -m pytest -q trusted_tests
git switch main
```

At tag fixture-baseline all five cases should pass. On candidate/rename,
Users returns customer_id instead of user_id. Expect the contract assertion
and both consumer happy paths to fail (HTTP 502). Both unknown-user checks
should still pass. Compare with git diff fixture-baseline candidate/rename.

The project specification is ChangeProof_AI_Project_Blueprint.md.
If model training is needed,
provide a Colab notebook and pause until the user returns the trained model
and explicitly says to continue. Never train locally.

## Contract analysis

From main, run `python analyze.py` with Python 3.12. The JSON report uses
checked-in Users OpenAPI snapshots and the service manifest. No packages
or running services are needed for this comparison. With the PowerShell
environment above, use these commands to refresh and verify the fixture.

```powershell
$pythonPath = uv python find --system 3.12
& $pythonPath export_demo.py
& $pythonPath analyze.py
& $pythonPath -m pytest -q trusted_tests test_analysis.py
```

The exporter runs only the two reviewed historical service files and needs
local Git history. Keep it restricted to trusted fixtures. The analyzer
does not execute tests. A removal signals a risk even if another field
appears with the same type. It cannot prove a rename. The rules cover
ordinary JSON object and array schemas, local schema references, required
inputs, types and removed routes, methods, status codes and media types.
String pattern changes are flagged conservatively. Composed schemas and dynamic calls remain outside scope.
Edges point from consumer to provider. Reverse traversal uses shortest
distance. A missing declared path leaves runtime impact unknown.

## Regression replay

Run from main with both historical commits available. The default mode
requires Docker with Linux containers and a local daemon.

```powershell
docker build -f Dockerfile -t changeproof-fixture:local .
& $pythonPath verify.py
```

The build needs package access. Each test container runs unprivileged with
no network, a read-only fixture mount, temporary storage and resource limits.
Missing Docker yields Inconclusive. There is no automatic fallback.

For the reviewed synthetic pair only, use the Python setup above and run
`& $pythonPath verify.py --local-reviewed`. This uses separate temporary
directories and host processes with ordinary host privileges. It provides
no security boundary. Never use this mode for external code or model patches.
Run `& $pythonPath -m pytest -q` to include the local replay integration test.

Each CLI run replaces evidence.json. Exit 0 means Ready for review, 1 means
Blocked and 2 means Inconclusive. Both runs use the baseline test file.
The candidate is skipped if the baseline is incomplete or fails. Each null
check passed. Failure entries contain bounded pytest excerpts. Contract
findings come from the checked-in Users snapshots. No patch is applied.
The expected rename case fails three checks and exits 1.

## Model-assisted repair

With the environment above run `& $pythonPath repair.py --local-reviewed`
for the pinned synthetic demo, or omit the flag for Docker. The local
mode executes a fixed reviewed template in a temporary folder. The Colab
classifier only chooses a strategy. The runner accepts one narrowly defined
response-field repair and never interprets model output as code. Training
and evaluation examples are synthetic. No retraining or API key is needed.

The legacy route keeps its exact response. Clients wanting customer_id
would migrate to /v2/users/{uid}. Review this routing choice before adoption.
The original five checks and three additional checks must pass.
repair_evidence.json contains both initial runs, the model input and strategy,
a unified diff against the candidate revision in the patch field and the
verification run when available. The checkout remains unchanged.
Exit codes are 0 for verified repair, 1 for blocked and 2 for inconclusive.

## Review dashboard

After setting up Python above, run `& $pythonPath dashboard.py` and open
http://127.0.0.1:8765/ in your browser. Stop the server with Ctrl+C.
New analysis offers a field rename, endpoint move, required query and unexpected name value. The last three use generated fixtures based on the pinned baseline. See [DEMO.md](DEMO.md) for the presentation walkthrough.
This mode requires .deps and both Git revisions. It has no container isolation.
The rename run replaces repair_evidence.json. Only dashboard-initiated runs record
total duration in browser history. Up to 15 reports and local review choices
are kept in this browser. Export a report to keep the evidence and review
together. A decision in the UI does not apply a patch or authorize a release.

## Contract playground

Open http://127.0.0.1:8765/playground after starting dashboard.py.
Choose a sample and click Load sample, or paste two OpenAPI 3.0 or 3.1 JSON
documents. For a FastAPI app you control, save its /openapi.json response
from each revision. The app never connects to those services itself.
The project files demo/baseline.json and demo/candidate.json also work.

Compare contracts sends up to 2 MiB combined to a loopback worker. It reads
local references only and limits runtime, nesting, traversal and report size.
Use JSON, not YAML. This is a partial comparator, not an OpenAPI validator.
Composed schemas, security rules, undocumented behavior and actual consumer
impact require separate investigation. No tests or patches run on imports.

Export findings downloads JSON with fingerprints, operation counts, warnings
and old/new values. These can include private schema examples. Inspect before
sharing. The playground does not save inputs in dashboard history.

## Challenge evidence and automation

See AGENTS.md for contribution instructions and LIFECYCLE.md for the evidence
map. The private draft is generated with Python 3.12 using
`python evidence_pack.py <project-session.jsonl>` with the actual local
session path. Additional project session paths may follow in chronological
order. The script checks the recorded working directory and writes
private-evidence/ChangeProof-Evidence-DRAFT.md. The path is ignored by Git.
Review every entry for personal or confidential details. Automated filtering
is incomplete. Regenerate after the final session and confirm the form accepts
the chosen file format. Never publish the raw session logs.

Before release, preserve both main and candidate/rename and the
fixture-baseline tag. A source-only ZIP lacks the Git objects used for
replay. The workflow requires a full checkout. It runs tests and the
three supported repair examples on pushes and pull requests to main.

### Response repair preview

Choose Rename a response field and Compare contracts in the playground.
For a single removed required scalar and one matching addition on a top-level
JSON success response, the local classifier evaluates a generated diagnostic.
If it selects field restoration, deterministic code proposes a JSON Patch
against the raw candidate OpenAPI document, keeping the new field. The
comparator checks an in-memory copy. Shared components are guarded with
a test operation and expanded for that response only. Review the patch
against the original input before use. It can contain schema examples.

This is a design proposal. Verify field semantics and strict clients before
implementation. The pinned Users test requires an exact response, so adding
both keys would fail that test. The executable demo uses a separate v2 route.
No imported code runs, and no source file is changed by the preview.

## Portable judge demo

Run `python build_release.py` in the full repository to produce
`dist/ChangeProof-demo.zip`. This custom archive contains the reviewed
fixture bytes for both revisions. It needs no Git installation at runtime.
Follow START.md inside the archive. Install dependencies once with Python 3.12.
The built-in GitHub source ZIP does not include the generated fixture folder.

Docker mode uses a separate worker that checks the effective user, capabilities,
no-new-privileges, read-only mounts, network interfaces and absence of the
Docker socket before testing. Policy failure exits with code 78. Hosted Linux
verification is configured in the workflow. Check its actual result before
claiming container verification. Dashboard scenarios still run on the host.

The builder writes ChangeProof-demo.zip.sha256 next to the ZIP. Compare the
digest with Get-FileHash in PowerShell before sharing. Text files are packaged
with LF endings. Historical fixture bytes are preserved exactly.

## Hosted demo

Vercel serves the FastAPI application in app.py with Python 3.12.
The dashboard presents recorded results for the four synthetic scenarios.
The hosted playground sends JSON to the server for a live static comparison
with a combined limit of 512 KiB. Use public or synthetic contracts only.
For fresh test execution or local-only comparisons, use the downloadable
release. The public app does not expose the test runner.
