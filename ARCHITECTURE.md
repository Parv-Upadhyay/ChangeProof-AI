# ChangeProof AI | System architecture

A release reviewer needs to know which callers fail and whether a proposed
change preserves both old and new behavior. The two paths below answer
different questions.

```mermaid
flowchart TD
    D[Loopback dashboard] --> S{Reviewed scenario}
    S --> F[Read pinned fixtures and verify digests]
    F --> B[Baseline checks in temporary folder]
    B -->|Incomplete or failed| I[Inconclusive]
    B -->|Passed| C[Run identical checks on candidate]
    C -->|Known failure| M[Local classifier suggests strategy]
    C -->|Unexpected value| X[Block for manual investigation]
    M -->|Outside scope| X
    M -->|Supported| T[Apply fixed template in disposable copy]
    T --> V[Original five plus three extra checks]
    V -->|All pass| R[Proposed repair ready for review]
    V -->|Failure| X
    V -->|Incomplete| I
    R --> E[Export evidence and proposed diff]
    P[OpenAPI playground] --> J[Local JSON worker]
    J --> A[Static compatibility comparison]
    A --> Q[Findings and optional contract preview]
```

## Trust boundaries

- The dashboard binds to 127.0.0.1. It is a single-user development tool.
  Never expose it as a public code runner. A browser review changes local
  history only. Reports can include code fragments and schema values.
- All four scenarios use temporary host directories. Only the rename CLI
  offers Docker mode. The container policy requires a read-only fixture,
  unprivileged user and disabled external networking. A real Linux container
  run is still needed to verify that policy in this environment.
- The model consumes diagnostic text. The two extra scenarios construct
  the diagnostic from a known change and the observed HTTP status. No model
  output becomes executable code. Passing checks support the specific cases
  tested. Approval, merge and deployment remain separate human actions.
- The contract worker accepts JSON up to 2 MiB and uses a time limit.
  Submitted patterns are compared as strings. Changes to pattern constraints
  are conservative review signals. Semantic equivalence is unresolved.
  Runtime evidence cannot be inferred from the playground.

## What counts as evidence

| Question | Artifact | Interpretation |
| --- | --- | --- |
| Which services might be affected? | demo/service-manifest.json | Declared relationships |
| Which assertions failed? | Exported report, runs.candidate.checks | Observed behavior |
| What did the model select? | Exported report, model | Suggested strategy |
| What changed? | Proposed unified diff | Reviewable text |
| Did the repair work? | runs.repaired.checks | Eight checks for one fixture |
| Does this generalize? | evaluation/external.json and external_recheck.json | Six edits across 20 external GET operations |

## Reproduce

See START.md for the portable release and README.md for the repository.
The dashboard and playground require no third-party AI service.
