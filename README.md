# ChangeProof AI

The first fixture uses three in-process FastAPI apps and synthetic data.
No ports, external services, payments or model training are required.

Run from the repository root with Python 3.12 and uv in PowerShell.
Start with a clean working tree.

```powershell
uv pip install --python 3.12 --target .deps -r requirements.txt
$env:PYTHONPATH="$PWD\.deps"
$pythonPath = uv python find 3.12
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
Review the fixture before adding contract analysis. If model training is needed,
provide a Colab notebook and pause until the user returns the trained model
and explicitly says to continue. Never train locally.
