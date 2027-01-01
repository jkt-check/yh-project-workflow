---
problem_type: workflow_governance_drift
module: scripts/release-preflight.sh, scripts/local-peer-review.sh
tags: [anti-drift, release-judge, minor-ledger, continue-sealed, incremental-review, isomorphic-stop-loss]
---

# Preventing Release Judge Drift Loops and Full-Diff Re-Reviews After Local Approval

## Root Causes

During real-world `/ship-release` runs, four coupled structural gaps allowed stateless release judging and post-approval hotfix reviews to drift into multi-round whack-a-mole loops even when `local-peer-review.sh` already enforced P0/P1-only discipline:

1. **Unbounded `release-preflight.sh judge` prompt**: Unlike `local-peer-review.sh`, `judge` had no P0/P1 QA-only boundary, no non-security anti-overgeneralization floor, no `NON_BLOCKING_MINORS (P2/P3)` ledger protocol, no sealed Round 2+ previous-verdict verification, and no `ESCALATION_REASON: ISOMORPHIC_STOP_LOSS` circuit-breaker. Every retry re-evaluated the entire branch from scratch and could re-escalate non-blocking static-code edge cases already triaged as P2.
2. **Missing bridge from code review to release judge**: `release-preflight.sh judge` did not surface whether `local-peer-review.sh` had already issued `APPROVED` at `HEAD`, nor did it inject the persistent Git-common-dir `<git-common-dir>/yh-workflow/minor-ledger.md` backlog into the judge prompt.
3. **Destructive `reset`-only recovery on release QA**: `release-preflight.sh` had no `continue-sealed --human-approved [--decision | --decision-file]` path matching `local-peer-review.sh`, forcing human rulings either to wipe round history via `reset` or to fail same-HEAD re-judging.
4. **Full-branch re-review after `local-peer-review.sh APPROVED`**: Adding a small follow-up hotfix commit on top of an already-`APPROVED` commit deleted `APPROVED`, `state.env`, and `human-decisions.md` and re-submitted `MERGE_BASE..HEAD` to `r1`, re-exposing previously approved code to fresh corner-case fuzzing.

## Closed-Form Structural Fixes

1. **Post-`APPROVED` Incremental `r1` Anchoring (`scripts/local-peer-review.sh`)**:
   - When `APPROVED` and a matching `state.env` exist, `OLD_APPROVED_SHA` is an ancestor of `HEAD`, `OLD_APP_MERGE_BASE` is an ancestor of (or equal to) `MERGE_BASE`, `MERGE_BASE` is an ancestor of `OLD_APPROVED_SHA`, the bound plan was not rebased, and `REVIEW_MODE` did not upgrade from `standard` to `contract`, `r1` narrows `write_filtered_diff` to `OLD_APPROVED_SHA..HEAD` while keeping full-branch `check_diff_hygiene_and_secrets "$MERGE_BASE" "HEAD"` intact.
   - Verified `human-decisions.md` matching `APPROVED_DECISION_CKSUM` is preserved, injected into the incremental `r1` prompt, and carried forward into `state.env`; tampered or missing `human-decisions.md` fails closed immediately, and any full-diff fallback (rebase/amend, parent `MERGE_BASE` regression, missing/mismatched `state.env`, plan rebase, or `standard -> contract` upgrade) falls back to full `MERGE_BASE..HEAD` and clears `human-decisions.md`.
2. **4-Layer Anti-Drift Hardening in `scripts/release-preflight.sh judge`**:
   - Injects explicit P0/P1 QA-only & non-security anti-overgeneralization boundaries into `judge-prompt.txt`.
   - Bridges `CODE_REVIEW_STATUS=APPROVED (<sha>)` (using the exact `tr '/:@ ' '----'` branch slug and symlink checks) and the tail of `<git-common-dir>/yh-workflow/minor-ledger.md`.
   - Isolates judge verdict history (`LAST_JUDGE_VERDICT`, `LAST_JUDGE_SHA`, and immutable `last-judge-verdict.md`) from transient `verify-evidence` failures and writes CLI output to `judge-verdict.tmp` before atomic replacement upon valid verdict (preserving the prior sealed verdict across exit-3 CLI retries and cross-commit evidence failures); injects the prior verdict literally via `printf '%s\n'` (zero shell expansion) on Round 2+ sealed verification; triggers immediate `exit 42` on `ESCALATION_REASON: ISOMORPHIC_STOP_LOSS` or `ARCH_CONTRACT_CONFLICT`.
   - Atomically archives `NON_BLOCKING_MINORS (P2/P3)` entries under `flock` + `O_NOFOLLOW` into `<git-common-dir>/yh-workflow/minor-ledger.md`.
3. **Tamper-Protected `release-preflight.sh continue-sealed`**:
   - Adds `continue-sealed <vX.Y.Z> --human-approved [--decision "<text>" | --decision-file <path>]` with unified 64 KiB byte-size enforcement across inline and file forms, strict non-zero rejection when already `QA_APPROVED` or not yet halted, SHA-256 tamper verification (`QA_APPROVED_DECISION_CKSUM`), symlink rejection, ambient env isolation (`qa_reset_state_vars`), a physical 5-round cap, and same-HEAD re-judge unlocking upon fresh human decision.
4. **Automated Regression Gate (`tests/test_anti_drift_gates.py`)**:
   - Wired directly into `scripts/verify-playbooks.py` so every `--fast` and full verification run validates both scripts end-to-end.
