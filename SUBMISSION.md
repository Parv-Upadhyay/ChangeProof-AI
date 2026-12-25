# Build with Codex | Submission worksheet

## Project title

ChangeProof AI — API regression detection and repair verification

## Short description

A field rename can break checkout even when the API still returns HTTP 200.
ChangeProof shows which consumers failed, suggests a bounded compatibility
fix and reruns the original checks alongside tests for the new behavior.
A separate playground lets reviewers compare their own OpenAPI JSON without
executing their code.

## Demonstration

Use DEMO.md. Start with the broken checkout. Show the real assertion logs,
the proposed diff, then the eight checks. End on the wrong-name case where
one assertion blocks release despite the unchanged response shape.

## Results to present accurately

- Three controlled repairs passed eight checks each. A fourth controlled
  regression remains blocked. These results concern the included fixtures.
- External evaluation used six synthetic edits per operation from the public
  GitHub REST schema. The initial run classified 100 of 120 correctly. All
  20 misses concerned one restriction. The corrected run scored 120 of 120
  on the same data. No independent post-fix estimate is available.
- The local classifier plus context filter classified 12 of 15 development
  messages correctly. Codex was used to build and review the project.
- Local tests and browser checks do not establish a hosted CI or Docker pass.

## Before submitting

1. Add the owner's genuine personal motivation to the evidence pack and
   confirm the registered account and actual attendance date privately.
2. Review the working tree, Git history, commit author email and notebook
   metadata before making anything public. Keep private-evidence out of Git.
3. Publish main, candidate/rename and fixture-baseline under the owner's
   GitHub account. Preserve history. Confirm both pinned revisions from a
   fresh full clone. Review the Linux workflow result.
4. Attach dist/ChangeProof-demo.zip to a GitHub release, and verify that
   the public release link opens without signing in. Use the packaged ZIP
   with fixtures, not an automatically generated source archive.
5. Update LIFECYCLE.md with actual links and verified results. Refresh the
   private pack and review the text for sensitive details and incomplete
   turns. Confirm the accepted format and keep the single file below 10 MB.
6. Submit via the [project form](https://docs.google.com/forms/d/e/1FAIpQLScmhNGybHj5MBDIqfYy_u_bZWBR7xec9_VbiInaSVbRYESVjg/viewform)
   after checking the deadline with the organizer. The invitation date
   suggests 19 January 2027. The exact cutoff remains unconfirmed.
