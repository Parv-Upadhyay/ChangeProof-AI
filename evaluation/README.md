# Evaluation v1

Run from the repository root with the project's Python interpreter using
`python -m evaluation.benchmark --local-reviewed`. Omit the flag for schema
and classifier checks alone. The flag runs the fixed Users demo locally
without container isolation. The script replaces results.json.

before.json captures the first comparator run at a4ad783. The revision field
identifies Git HEAD only. Working tree edits are included in results.json.
The revised comparator was developed against these same cases. Treat the
second run as regression coverage, not independent validation.

The contract suite labels 32 changes including the pinned Users rename.
The other 31 are schema comparisons only. For synthetic schemas, unknown
response keys are tolerated. Timings cover one comparison per case.
The classifier probes use 15 hand-written messages, separate from Colab.
Only the Users case has a full service replay and a verified repair.
No general repair rate can be inferred from a single eligible scenario.

## Additional service replays

Run `python -m evaluation.additional --local-reviewed` for two separate
controlled FastAPI regressions beyond the 32 schema cases. This writes
additional.json. Both use temporary local directories without container
isolation. The moved route retains /members and restores /users. The
required region parameter becomes optional. The same five pinned tests
run before and after. Three extra checks exercise the added behavior.
The model receives a diagnostic built from the observed status and known
fixture change. Only fixed templates can run. The dashboard can also run each case separately.

The classifier includes a context-word guard tuned after inspecting the
15 probes. The results describe development performance on this set.

## External schema evaluation

Use the [GitHub REST description](https://github.com/github/rest-api-description)
as data only. Download the source URL in external.json and compare SHA-256
with the recorded digest before reproducing the run. The main branch can change.
Run python -m evaluation.external PATH_TO_JSON from the repository root.
The runner selects 20 GET operations by deterministic path hash and uses six
synthetic changes per operation. A synthetic query parameter is present in
both versions for the pattern case. No live requests to these APIs are made.
The results measure six repeated edits on external operations. They do not
establish production accuracy or end-to-end repair rates. Initial results
are preserved in external.json. Later reruns belong in external_recheck.json.
