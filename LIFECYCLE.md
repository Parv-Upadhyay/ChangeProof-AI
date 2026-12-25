## Lifecycle evidence

The project asks whether changing a Users API breaks Orders and Payments,
and whether a proposed compatibility patch restores the original checks.
The developer should add their own first-hand motivation before submission.

| Stage | Codex work and evidence | Limits |
| --- | --- | --- |
| Understand | Read the project blueprint and examined the Users response and two consumers. See 4c9d9e2 and demo/service-manifest.json. | Controlled demo dependencies only. |
| Plan | Used the blueprint to sequence failure reproduction, comparison, repair and verification. | The original blueprint was supplied in the workspace. |
| Build | Implemented OpenAPI comparison in 4c100b2, classifier integration in 374efc2 and interactive comparison in f3effdd. | Model training was performed by the owner in Colab. |
| Test | Ran pytest and compared real candidate failures with the pinned baseline. See cd6bd59, test_verify.py and evaluation/additional.json. | The live playground performs static checks only. |
| Review | Examined comparator errors and corrected input constraints and numeric widening in b44c512. Compare evaluation/before.json with evaluation/results.json. | Development cases were reused. No independent review claimed. |
| Document | Wrote README.md, demo steps in DEMO.md, evaluation notes and AGENTS.md. | AGENTS.md was added after the initial build. |
| Ship | A loopback dashboard was exercised locally. | Public repository and reproducible release link pending. |
| Automate | Added fixed regression replay and a GitHub Actions workflow in .github/workflows/verify.yml. | Hosted run pending publication. |

## Capabilities and model decisions

Codex assisted with repository inspection, code editing, terminal execution,
test diagnosis, browser smoke checks and documentation. Git history and test
artifacts support these claims. The project uses deterministic rules for
contract checks and a separate lightweight classifier to suggest repair
strategies. Model suggestions are restricted to known templates and verified
against unchanged tests. Local execution is limited to reviewed fixtures.
The reported model settings below come from the selected Codex logs.
The transcript does not establish that different effort levels were tried.

## External evaluation and release review

The first external-schema run is recorded in commit 616a30b. It detected
40 of 60 simulated breaking edits without false alarms on 60 compatible
edits. A rule for new query patterns fixed the repeated miss. The repeat
run on those same cases is regression evidence. The portable release was
tested without Git using installed dependencies. See ARCHITECTURE.md for
the decision flow and SUBMISSION.md for owner-controlled release steps.

## Submission checks still open

Verify the public repository and release links, confirm the separate
candidate revision is reachable from a clean clone, check the hosted
workflow, review privacy and regenerate this draft after the final work.
