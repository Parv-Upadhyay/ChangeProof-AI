# ChangeProof AI | Run the demo

Extract the entire archive into a new folder. Use Python 3.12 with pip.
Open a terminal in that folder. Internet is needed to install packages once.
Use python3.12 instead of python if that is your Python 3.12 command.

    python -m pip install --target .deps -r requirements.txt
    python dashboard.py

Open http://127.0.0.1:8765/ and choose New analysis. Select the field rename
and run locally. The baseline passes five checks, the candidate fails three,
and the proposed repair passes eight. Try Unexpected response value to see
a blocked case. See DEMO.md for the walkthrough. Stop with Ctrl+C.

The four approved demos run in temporary directories on the host with your
user permissions. Never substitute untrusted code. The playground reads JSON
contracts only. The release includes pinned fixtures checked against their
expected hashes. Git, API keys, a GPU and model training are unnecessary.

Optional Linux Docker mode for the rename scenario only, from this folder

    docker build -t changeproof-fixture:local .
    python repair.py

This CLI mode requires Docker running locally and does not switch to host
execution if Docker is absent. Inspect repair_evidence.json for the result.
The dashboard always uses local reviewed mode.
