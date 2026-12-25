# ChangeProof AI | Three-minute demo

## 0:00-0:25 | The release question

Open the dashboard. Ask "If Users renames a field, which checkouts break, and what proof would you need before shipping a fix?" Explain that this is a synthetic FastAPI shop with two consumers. Start New analysis and choose Users API field rename.

## 0:25-1:10 | Show the failure

Open Orders on the map and expand the failure in Test evidence. Show that five baseline checks passed, then three failed. Trace the 502 to the missing user_id. The map is declared in a manifest. The tests show observed failures.

## 1:10-1:50 | Show the correction

Open Patch review. The local classifier chooses a strategy, and a fixed template preserves the old response while adding a v2 route. Show the unchanged original tests and three additional checks. Export the patch. No code was merged.

## 1:50-2:30 | Show a limit

Run Unexpected response value. The name is still a string but its value changed. Show the exact assertion failure. There is no approved repair template. The release stays blocked for a person to investigate. This is a controlled value change, not an arbitrary live repository.

## 2:30-3:00 | Explain the evidence

Open Benchmarks. The comparator initially got 28/32, then 32/32 after tuning on those cases. The classifier with a context filter scored 12/15 on development messages. These measure different tasks. The numbers do not predict general repair success. Mention the moved endpoint and required parameter demos if asked.

## Before presenting

- Verify your invitation's submission rules, including prebuilt work, and disclose what was built before the live session.
- Rehearse on the demo laptop using the README. Use only these reviewed local fixtures.
- Describe Codex's role in building the analyzer, test runner, dashboard and regression tests. The runtime classifier is a separate Colab-trained model.
- Keep an exported report for backup and label it as recorded evidence if shown.

## Optional live challenge

Use Contract playground. Ask a reviewer to choose an edit to a response type
or add a required query parameter. Show the location and old/new values.
Copy baseline to candidate and compare again to clear the finding.
Explain that this works on new JSON contracts and provides static predictions.
The separate four service scenarios demonstrate what executed evidence adds.

For a field rename, inspect the downloaded JSON Patch. Ask whether old clients
would accept an additional field. Show the exact-response assertion in the
Users fixture and why the tested repair instead keeps two versioned routes.
