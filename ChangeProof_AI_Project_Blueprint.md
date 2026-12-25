# ChangeProof AI
## Project blueprint and engineering specification

**Tagline:** Discover, reproduce and repair software integration failures before deployment.

**Project owner:** Parv Upadhyay  
**Context:** GeeksforGeeks × OpenAI — Build with Codex  
**Version:** 1.0 · December 23, 2026  
**Status:** Proposed design; implementation and evaluation are pending.

---

## 1. Vision and mission

Modern applications are assembled from interconnected services, APIs and dependencies. A developer can make a locally correct change that unintentionally breaks another part of the system. Automated tests, code review and deployment pipelines help, but developers still need to investigate dependencies, understand failures and coordinate fixes.

ChangeProof AI aims to make the consequences of a software change visible **before it reaches users**. It turns a proposed code change into an evidence-backed release decision: identify potentially affected services, reproduce failures, recommend and generate a correction, then verify the result in an isolated environment.

The mission is to help teams ship dependable software with less manual investigation, fewer avoidable integration failures and greater confidence in release decisions. The system supports engineers rather than replacing their judgment; production deployments and repository merges remain under human control.

### Problem statement

Build an AI-assisted software release validation platform that analyzes a Git change or pull request in a microservice application, detects changes to API contracts and dependent consumers, runs relevant integration tests against the proposed revision, and produces a reviewable corrective patch and a verification report.

### Intended users

- Developers making changes to service APIs.
- Platform engineers responsible for CI/CD and release quality.
- QA and SRE teams investigating cross-service failures.
- Small engineering teams that need understandable release-impact evidence.

### Potential impact

- Reduce the risk of preventable API compatibility regressions.
- Make it easier to locate failures across service boundaries.
- Reduce repetitive investigation, test-writing and repair work.
- Improve transparency and collaboration during release reviews.
- Give teams an auditable record of what was tested, what failed and why a release is blocked or ready for review.

These are intended outcomes, not measured benefits. They must be validated with reproducible experiments before being claimed in a submission.

---

## 2. Product definition

**One-sentence pitch:** ChangeProof AI is an evidence-first, agentic release validation platform that finds the downstream impact of software changes and demonstrates corrective behavior before engineers approve a release.

### Core workflow

1. Select an authorized repository and baseline/candidate commits.
2. Inspect changed files, routes, request schemas and response schemas.
3. Compare baseline and candidate API contracts using deterministic checks.
4. Construct a service dependency graph and identify potentially impacted consumers.
5. Execute targeted integration tests in a preconfigured isolated sandbox.
6. Capture the actual failing tests, logs and relevant code locations.
7. Ask the repair agent to propose a minimal, compatible patch.
8. Apply that patch only to an isolated working copy; run the original checks and regression tests again.
9. Present changes, affected services, before/after evidence and limitations.
10. Request human review of the patch. Optionally export a patch or create a draft pull request after explicit authorization.

**Key design principle:** An AI explanation is not proof. A change is considered verified only when the relevant deterministic checks and tests actually execute and succeed. An untested dependency remains unverified, not safe.

### Distinctive capability

ChangeProof combines API contract comparison, dependency graph traversal, targeted failure reproduction, AI-assisted repair and executable regression evidence in one workflow. Existing tools already solve parts of these problems; the innovation to demonstrate is the integration of these capabilities into a practical, transparent release review process, not a claim that contract testing or automated debugging is new.

---

## 3. Flagship demonstration: e-commerce API regression

### Sandbox application

Create a reproducible demo ecosystem of five logical services:

| Service | Purpose |
|---|---|
| API Gateway | Routes requests to the demo application |
| User Service | Returns user identity and account details |
| Orders Service | Consumes the User Service to create and retrieve orders |
| Payments Service | Consumes user identity when preparing a mock payment |
| Inventory Service | Tracks product availability; independent of user response in this example |

Use synthetic records, mocked payment behavior and local containers. No actual payment processing or production data is required.

### Example dependency graph

Arrows point from **consumer to provider**.

```
API Gateway ─────► Orders Service ──────► User Service
          ├──────► Payments Service ────► User Service
          └──────► Inventory Service
```

The example candidate changes the User Service response from:

```json
{"user_id": "U123", "name": "Demo User"}
```

to:

```json
{"customer_id": "U123", "name": "Demo User"}
```

### Expected demonstration

1. The baseline revision passes its agreed compatibility tests.
2. The candidate removes a field expected by existing consumers.
3. The contract analyzer reports the incompatible response change.
4. The graph highlights the User Service and its dependent Orders and Payments services. The gateway is transitively at risk; Inventory is not known to depend on that field.
5. Existing consumer integration tests fail against the candidate. The actual error output is displayed.
6. The repair agent proposes a backward-compatible response, preserving the original field and optionally adding the new field where intended.
7. After isolated execution, demonstrate that existing consumer tests pass and new behavior remains available.
8. The interface shows a verified patch diff, actual before/after checks, and a review-required report.

Do not hard-code these outcomes into the UI. The test results, patch and graph must reflect genuine analysis and execution. If a patch fails, show that failure honestly.

---

## 4. Scope and priorities

### P0 — Required for the hackathon MVP

- Local selection/import of an explicitly authorized, supported repository or Git revision pair.
- Git diff ingestion and changed-file/route inventory.
- Python/FastAPI service support and OpenAPI schema comparison.
- Dependency graph from declared service relationships and resolvable HTTP call sites.
- Direct/transitive impact analysis with evidence and unknowns.
- Baseline and candidate test execution using the controlled demo sandbox.
- AI-assisted root-cause explanation and one minimal patch proposal.
- Patch application to an isolated candidate worktree, followed by repeat verification.
- Results dashboard: changes, dependencies, failures, patch, test report, review status.
- Human approval checkpoint and downloadable verification report or patch.
- Reproducible benchmark scenarios, README and demonstration.

### P1 — Add only after P0 is reliable

- Read-only GitHub pull request import and status integration.
- Additional regression cases: type mismatch, removed route, required parameter, status-code or behavior change.
- Optional generation of additional regression tests; validate them with the original failing case.
- Draft pull request creation with explicit human authorization.
- Persistent analysis history, configurable service manifest, and export formats.

### P2 — Future product roadmap (not hackathon commitments)

- Other languages and frameworks; large distributed repositories.
- Distributed tracing, service discovery and runtime dependency enrichment.
- Database schema migrations, asynchronous event contracts and message queues.
- Enterprise authentication, access controls and self-hosted execution workers.
- CI/CD policy configuration, staged release simulation and rollback planning.

### Explicit exclusions

- No autonomous production deployment, auto-merge or unreviewed edits to the original repository.
- No arbitrary untrusted repository execution in the hosted demo.
- No comprehensive assurance that software is bug-free.
- No training a custom foundation model.
- No requirement to support every framework, protocol or repository layout in the MVP.

---

## 5. System architecture

```mermaid
flowchart TD
  A[Authorized repository and Git revisions] --> B[Change ingestion and contract analyzer]
  B --> C[Dependency graph and impact engine]
  C --> D[Agentic workflow planner]
  D --> E[Controlled sandbox: baseline and candidate tests]
  E --> F[Evidence store: diffs, logs, test results]
  F --> G[Repair agent: structured patch proposal]
  G --> H[Patch validation and isolated application]
  H --> I[Deterministic regression tests]
  I --> J{Checks passed?}
  J -->|No; within bounded retry budget| G
  J -->|Yes or retry exhausted| K[Verification report and dashboard]
  K --> L[Human review]
  K --> M[Export report and optional patch]
```

### Modules and responsibilities

| Module | Responsibility | Evidence/output |
|---|---|---|
| Repository ingestion | Resolve authorized revisions, compare files, identify service manifests | Commit IDs, changed files and diff |
| Contract analyzer | Parse baseline/candidate OpenAPI; detect supported compatibility rules | Structured contract differences |
| Impact engine | Build graph; map endpoints and consumers; traverse reverse edges | Direct/transitive impact and call-site evidence |
| Test runner | Run approved test commands against controlled revision environments | Exit code, test results, bounded logs, durations |
| Analysis agent | Interpret contract changes and actual failures | Structured hypotheses with evidence IDs |
| Repair agent | Produce a minimal reviewable code patch | Unified diff, rationale, affected paths |
| Validator | Enforce patch limits; reexecute original and regression tests | Pass/fail/unknown outcomes and before/after results |
| Orchestrator | Manage state, budgets, retries, timeouts and approval steps | Execution trace and final decision |
| Dashboard/API | Display progress, findings, graph, patch and report | Human-readable and machine-readable records |

### Agent workflow state

Use LangGraph if it simplifies the implementation. A small explicit Python state machine is also acceptable for the MVP; the important property is that transitions are observable and bounded.

Suggested state fields:

- analysis_id, repository_id, base_sha, candidate_sha
- changed_files, contract_findings, graph, impacted_nodes
- baseline_results, candidate_results, evidence_ids
- patch_attempts, proposed_patch, repaired_results
- risk_status, limitations, errors, model_usage, approval_state

Suggested phases: queued → analyzing → testing → proposing_patch → verifying → review_required → completed / blocked / failed. An analysis that cannot execute or lacks evidence must display an incomplete state, not claim successful verification.

### Role separation

- **Impact Agent:** Explains relevant dependencies and prioritizes test candidates using graph evidence.
- **Testing Agent:** Selects approved tests and can propose additional regressions; execution is performed by deterministic tooling.
- **Repair Agent:** Produces constrained patch proposals based on actual failure evidence.
- **Validator Agent:** Summarizes verification outcomes but cannot override failed tests or sandbox policy.

Limit repair attempts (for example, two per analysis). Maintain a visible audit trail and end gracefully when a budget is reached. These limits are initial design choices and may be tuned through evaluation.

---

## 6. Suggested technology stack

| Layer | Recommended implementation |
|---|---|
| User interface | Next.js, React, TypeScript, Tailwind CSS |
| Graph visualization | React Flow |
| Server/API | Python, FastAPI, Pydantic |
| Agent workflow | LangGraph or a small explicit state machine |
| Model integration | OpenAI API, with structured model outputs and a configurable model |
| Code and contract analysis | Git, Python AST, OpenAPI parser; optionally oasdiff |
| Graph algorithms | NetworkX, reverse graph reachability |
| Persistence | SQLite during local development; PostgreSQL if multi-user deployment requires it |
| Test execution | Pytest, Docker/Docker Compose, approved fixture commands |
| CI/CD | GitHub Actions |
| Development | Codex, GitHub, VS Code |

Use Codex throughout development for planning, code implementation, tests, review, documentation and refactoring. Keep architectural decisions and acceptance criteria under the project owner's control.

The runtime AI model and development-time Codex are distinct. Confirm API access, model availability, cost and any contest-provided tooling before choosing a runtime model. Do not assume ChatGPT access includes API credits.

---

## 7. Data model and interfaces

### Core records

| Record | Important fields |
|---|---|
| Repository | id, display_name, authorized source, allowed services, manifest path |
| Analysis | id, base_sha, candidate_sha, status, timestamps, current phase, decision |
| Service | id, name, source path, endpoints, test command identifier |
| Dependency | consumer_id, provider_id, endpoint, source reference, discovery method, status |
| Finding | id, category, severity, old/new behavior, location, evidence IDs |
| TestResult | stage, service, test identifier, result, exit code, duration, log reference |
| Patch | attempt, diff, allowed paths, explanation, status, verification results |
| Evidence | source type, revision, path or test ID, bounded content, timestamp |
| Review | analysis_id, decision, reviewer, timestamp, notes |

### Proposed endpoints

| Method and route | Purpose |
|---|---|
| POST /api/analyses | Start analysis for a supported repo and revision pair |
| GET /api/analyses/{id} | Current state, report summary and errors |
| GET /api/analyses/{id}/graph | Services, edges and impact classifications |
| GET /api/analyses/{id}/findings | Contract and integration findings |
| GET /api/analyses/{id}/tests | Baseline, candidate and repaired results |
| GET /api/analyses/{id}/patch | Proposed patch and verification status |
| GET /api/analyses/{id}/report | Export verification report |
| POST /api/analyses/{id}/review | Record an authorized human decision |

For the first build, resolve repository identifiers from an allowlisted configuration instead of accepting arbitrary filesystem paths or remote URLs. Use stable IDs to tie UI findings back to evidence.

### Release decision semantics

| Status | Meaning |
|---|---|
| Blocked | A relevant test or mandatory rule failed, or a safety policy blocked execution |
| Inconclusive | Evidence is missing, execution failed, or a dependency could not be evaluated |
| Ready for review | All required checks for the supported scope passed; human approval is still required |
| Repaired, ready for review | A candidate patch passed predeclared required checks; it has not been merged or deployed |

Avoid a made-up percentage "AI confidence" score. If desired, present rule-based severity, direct versus indirect reachability and the observed pass/fail outcomes separately.

---

## 8. Analysis and verification design

### Deterministic API contract analysis

For the initial FastAPI target, obtain trusted baseline and candidate OpenAPI specifications from the controlled test environment. Compare paths, HTTP methods, request parameters, required properties, response fields and declared types. Start with a defined rule set:

- Removed route or method.
- Removed required response field.
- Incompatible response field type change.
- Newly required request field.
- Incompatible status code or response schema change.

Record the precise location and old/new values. Distinguish changes that are potentially incompatible from failures reproduced by tests. Not every schema change will break every consumer.

### Dependency graph and impact

- Nodes: services; optionally API endpoints.
- Directed edge: consumer → provider, attributed to a manifest or resolvable call site.
- Traverse reverse edges from changed providers to find dependent services.
- Mark direct and transitive candidates separately.
- Keep declared dependencies and observed/tested behavior distinguishable.
- Do not label a service unaffected solely because analysis could not resolve its dynamic calls.

Graph construction and breadth-first traversal are deterministic. Model assistance may classify ambiguous references, but uncertain edges should be marked as such.

### Evidence-driven patch workflow

1. Verify the baseline's predeclared checks pass.
2. Run the same checks against candidate revision.
3. Preserve the actual failed results before attempting a repair.
4. Provide relevant bounded diff, code snippets, findings and test results to the agent.
5. Require a structured patch proposal and reject it if it modifies prohibited paths or exceeds configured limits.
6. Apply it to a disposable working copy.
7. Re-run the baseline contracts and relevant regression tests, including the new behavior required by the change.
8. Export the patch, actual results and limitations. Do not substitute a model-generated assertion for a real test.

The repair must not "pass" by skipping, weakening or deleting required tests. Keep the trusted tests outside the writable patch surface.

### Test suite

Create fixture scenarios for compatible and incompatible changes, for example field rename/removal, type change, route removal, new required input, additive optional field, internal refactor with unchanged contract, and a case whose dependency cannot be resolved. Record independent expected labels before evaluation.

---

## 9. Security, reliability and responsible AI

Repository code and content are untrusted input, including README text, comments, logs and instructions embedded in source files. Never treat them as system instructions or authorization.

- MVP execution runs only against the project's controlled, synthetic demo repository and preapproved fixtures.
- Execute approved test commands through a fixed runner; never evaluate model-provided shell commands.
- Use disposable isolated containers, unprivileged workers, resource and time limits, restricted filesystem mounts, no Docker socket access, and no unnecessary network access.
- Do not run arbitrary external PR code on a shared or publicly accessible worker. Future support requires a stronger isolated execution design, review and appropriate operational controls.
- Keep secrets server-side; exclude credentials and environment files from model input, logs and patches.
- Reject path traversal, disallowed file changes and unsafe patch operations; keep trusted tests immutable.
- Retain minimal logs and sanitize sensitive information before storing or sharing them.
- Set model-call, token and retry budgets; handle unavailable models and test failures gracefully.
- Require developer approval before changes to a remote repository; never merge or deploy automatically.
- Record all checks, omissions and errors, especially when test coverage is incomplete.

Passing tests establish only the tested behavior under the controlled conditions. The report is not a security certification or guarantee of production reliability.

---

## 10. User interface

Use a focused, professional engineering dashboard. Each view must help a reviewer understand a release decision.

1. **New analysis:** choose demo scenario or authorized repository; select baseline and candidate revisions.
2. **Overview:** current phase, commit summary, status, findings and test outcomes.
3. **Dependency map:** interactive service graph; distinguish changed, impacted, tested and unresolved services.
4. **Findings:** exact compatibility rule, affected endpoint, old/new values, source references and observed consequences.
5. **Execution evidence:** baseline, candidate and repaired results; expand logs; show execution duration and errors.
6. **Patch review:** syntax-highlighted unified diff, rationale, affected files, policy status, verification results.
7. **Report and history:** final decision, remaining limitations, downloadable evidence report, human review state.

Design for the reviewer's primary questions: What changed? Who is affected? Can we reproduce the failure? What correction was tried? What actually passed? What remains unknown?

---

## 11. Evaluation plan

Use a versioned benchmark set of at least 30 controlled change scenarios if time permits. Include compatible changes and incompatible changes; do not evaluate only easy failures. Set the expected labels, impacted services and expected behavior independently before running the analysis. Reserve some scenarios that weren't used for developing prompts and repair logic.

| Metric | Definition |
|---|---|
| Breaking-change precision | Correct breaking predictions / all breaking predictions |
| Breaking-change recall | Correct breaking predictions / all actual breaking scenarios |
| Dependency identification | Compare predicted impacted services against labeled ground truth; report precision and recall |
| Failure reproduction rate | Reproduced known regressions / scenarios with a reproducible regression |
| Verified repair rate | Repairs passing required original and regression checks / eligible failing scenarios |
| False positive rate | Compatible scenarios flagged as breaking / actual compatible scenarios |
| Latency | Wall-clock analysis length; report median and p95 when sample size permits |
| Runtime cost | Record model calls and observed model/API usage; report actual or clearly estimated cost |

### Required reporting

- Compare a basic deterministic contract-diff baseline with the end-to-end pipeline on the same scenarios, noting the different outputs each provides.
- Distinguish actual results from target goals and hypothetical examples.
- Include conditions, scenario counts, environment and failed/inconclusive examples.
- Retain machine-readable run reports, tests and revision IDs so reviewers can reproduce results.

Suggested internal goal: a reliable end-to-end flagship scenario and several independently tested variations first, then broader benchmark coverage. Never guarantee or invent an accuracy, latency or repair percentage.

---

## 12. Implementation roadmap

The participant reported a 30-day window beginning December 20, 2026. The plan below starts on December 23. A 30-day window would end around January 18–19, 2027 depending on counting and exact submission time. Confirm the official deadline, eligibility and submission rules in the event invitation.

| Date | Focus | Exit criterion |
|---|---|---|
| Dec 23–27 | Scope freeze, Git repo, architecture, FastAPI demo services, known regression | One reproducible baseline and candidate with test evidence |
| Dec 28–Jan 2 | Git diff, contract analysis, dependency graph, deterministic impact engine | Changed endpoint and downstream candidates identified with evidence |
| Jan 3–7 | Orchestrator, structured outputs, sandbox and test reporting | Baseline and candidate tests execute from workflow |
| Jan 8–11 | Repair agent, patch constraints, isolated patch application, validator | A real candidate failure is corrected and verified without changing required tests |
| Jan 12–14 | Engineering dashboard, report, optional read-only GitHub input | Complete analysis is usable from UI; P0 runs end to end |
| Jan 15–16 | Benchmark scenarios, security review, reliability, deployment | Reproducible evaluation; stable live demo or runnable local setup |
| Jan 17–18 | Final README, screenshots, demo recording, submission | Deliverables checked against verified rules; submit before deadline |

**Critical path:** reproducible regression → deterministic change detection → actual test execution → constrained correction → verification → dashboard.

If schedule slips, defer expanded GitHub integration, optional agents, history features and multi-language support. Keep the end-to-end proof workflow intact.

---

## 13. Repository layout (proposed)

```text
changeproof-ai/
  README.md
  PROJECT_SPEC.md
  .env.example
  .gitignore
  docker-compose.yml
  frontend/
    app/
    components/
      graph/
      findings/
      test-results/
      patch-review/
    lib/
    tests/
  backend/
    app/
      main.py
      config.py
      api/
      models/
      analysis/
        git_diff.py
        contract_diff.py
        dependency_graph.py
        impact.py
      agents/
        workflow.py
        analyze.py
        repair.py
        schemas.py
      execution/
        runner.py
        patch_policy.py
      evidence/
      reports/
    tests/
  demo/
    services/
      gateway/
      users/
      orders/
      payments/
      inventory/
    scenarios/
    trusted_tests/
    service-manifest.yaml
  evaluation/
    scenario_manifest.json
    run_benchmark.py
    reports/
  docs/
    architecture.md
    security.md
    demo-script.md
  .github/
    workflows/
      ci.yml
```

This is a proposed layout, not an existing codebase. Adapt it as the implementation evolves; keep architecture decisions in the repository.

---

## 14. Start building today

### Day-one checklist

- [ ] Create a new GitHub repository for ChangeProof AI; place this specification at its root as PROJECT_SPEC.md.
- [ ] Confirm the event's exact eligibility, deadline, allowed tooling and submission deliverables.
- [ ] Check that Git, Python, Node.js and Docker are installed and usable on the laptop.
- [ ] Establish the scope: Python/FastAPI demo, controlled execution only, single flagship workflow.
- [ ] Create the backend, demo and trusted test directories.
- [ ] Build User, Orders and Payments services first; add Gateway and Inventory after the core regression works.
- [ ] Write a trusted test that passes against the baseline and fails against the renamed field.
- [ ] Commit both baseline and candidate states with a clear Git history.
- [ ] Document the reproducible steps for running test fixtures.
- [ ] Begin the contract comparison and dependency graph only after that test is repeatable.

### Initial Codex task

Use this document as the repository specification, then give Codex a narrowly scoped first task:

> Read PROJECT_SPEC.md. Implement only the first P0 milestone: a minimal reproducible FastAPI microservice fixture with Users, Orders and Payments, synthetic data, a service manifest, and trusted integration tests. Provide a baseline revision and a controlled candidate scenario where user_id is renamed to customer_id. Demonstrate baseline tests passing and candidate tests failing. Keep all scripts local, deterministic and safe; do not alter required tests to make the candidate pass. Document setup, execution and expected outcomes. Do not build the AI agents or UI yet. Report actual test results and remaining blockers.

After the first task succeeds, review the produced code personally before moving to the next milestone. Work in small commits; ask Codex to explain changes and include tests instead of generating the entire application at once.

---

## 15. Hackathon submission and demonstration

### Submission package to prepare

- Working application or repeatable local setup.
- Source repository with installation instructions, sample configuration and synthetic fixture data.
- Architecture documentation, problem statement and clear description of intended impact.
- Short demo recording, screenshots and visible before/after evidence.
- Benchmark results with reproducible scenarios and limitations.
- Notes explaining use of Codex and the runtime AI model.
- License, credits and acknowledgments for reused tools and assets.
- Any official submission fields or file format requirements from the invitation.

### Suggested 3-minute demonstration

| Time | Content |
|---|---|
| 0:00–0:25 | Explain the cascading failure problem and vision |
| 0:25–0:45 | Introduce the sandbox microservices and one API change |
| 0:45–1:25 | Show detected incompatibility, dependency graph and actual failing tests |
| 1:25–2:05 | Show proposed patch and real verification results |
| 2:05–2:35 | Present evidence report, review controls and benchmark outcomes |
| 2:35–3:00 | Explain practical impact, limitations and future direction |

Aim for a demonstration that is understandable to a non-specialist and credible to an engineer. Never present pre-recorded or illustrative values as live evidence; identify demonstration fixtures clearly.

### Definition of done

- [ ] Required workflow works from baseline/candidate selection through final report.
- [ ] Graph reflects actual supported dependencies and marks uncertainty.
- [ ] A known regression is genuinely reproduced.
- [ ] A proposed patch is applied only inside the controlled environment.
- [ ] Original and additional required tests are run and results are visible.
- [ ] Errors, incomplete evidence and unsuccessful repair attempts are represented accurately.
- [ ] No secrets, production connections or automatic remote mutations.
- [ ] Instructions are reproducible on a clean development environment.
- [ ] Measured results and project limitations are documented.
- [ ] Submission is completed according to the event's official instructions.

---

## 16. References and open decisions

- [GeeksforGeeks × OpenAI: Build with Codex](https://www.geeksforgeeks.org/build-with-codex) — official event description, month-long contest, prizes, interview opportunities and published eligibility. The public page states a first prize of ₹3 lakh, a ₹6 lakh prize pool and up to 50,000 invite seats. It does not establish the number of final submissions, guarantee hiring or provide a verified detailed judging rubric.
- [OpenAI Codex](https://openai.com/codex/) — development-time coding assistant.
- [Pact documentation](https://docs.pact.io/) — consumer/provider contract testing background.
- [oasdiff documentation](https://www.oasdiff.com/docs/breaking-changes) — OpenAPI compatibility checking background.

**Open decisions before implementation:** confirm the event invitation's exact eligibility (the public page mentions at least one year of full-time experience), precise submission deadline, judging rubric, allowed pre-existing code and services, and runtime API budget. The suggested stack, architecture, benchmark size and scope are working recommendations, not event requirements. Verify integration and deployment assumptions when implementing them.

**Final guiding principle:** Build something that helps engineers prevent avoidable failures and makes the evidence easy to trust. Prioritize usefulness, explainability and working software over the number of features.
