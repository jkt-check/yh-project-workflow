---
name: ship-stack
description: Execute an autonomous multi-agent feature, bugfix, refactoring, or contract-spine delivery pipeline from an isolated Worktree or Orca Workspace through tiered plan/contract-spec review, 4-point left-shift TDD, pre-seal headless compound knowledge capture, R1-R2-R3 monotonic local stateless peer review (default self mode or optional cross mode across agy, claude, codex, opencode with 3-tier thinking effort), and CI green merge. Use whenever the user invokes /ship-stack or asks to implement and land a PR or stacked PRs end-to-end.
---

# ship-stack

Deliver a feature, bugfix, refactoring wave, or `contract-spine` change end-to-end from an isolated Worktree or Orca Workspace to trunk with local stateless peer review (`scripts/local-peer-review.sh`, supporting default `self` single-client stateless review and opt-in `cross` heterogeneous review across `agy`, `claude`, `codex`, and `opencode` with `FAST` / `STANDARD` / `DEEP` effort tiers) and automated CI landing.

## When to Use

- The user invokes `/ship-stack <requirement>` to build, review, and merge a single PR (`<= 250` net core LOC) or a stacked PR chain (`>= 2` layers via `gh stack`).
- Implementing a shared interface, schema, migration, or IPC boundary (`contract-spine`) requiring 6-dimensional deep audit (`contract-spec` and `contract-r1` at `DEEP` effort) and human final sign-off (`posture:stack-ready`).
- Fixing bugs via Red-Test-First TDD and capturing non-trivial root-cause learnings in `docs/solutions/` inside the same PR before local review sealing.

## Steps

### Step 0: Preflight Check and Repo-Local Flavor Delegation

1. Verify `scripts/local-peer-review.sh` exists at the repository root:

   - If `scripts/local-peer-review.sh` is missing, stop immediately and tell the user to run `/yh-workflow-bootstrap` on the trunk directory first.
   - If `.agents/skills/ship-stack/SKILL.md` exists in the current repository, read it first and honor any workspace-specific commands (`Pure-CLI Worktrunk` vs `Orca Fleet`).

2. Verify workspace isolation:

   - Never code directly on `main` or `master` in the primary checkout. If currently on `main` or `master`, stop and print the exact external Worktree command (`wt switch -c feat/<slug> ...` for Pure-CLI, or `New Workspace` in Orca).
   - **Reusing an existing Worktree after its previous PR or Stack squash-merged**: Never keep committing on the old squash-merged branch name (causes squash divergence, stale `plan-state.json` Plan-to-Diff collision, stale `sticky.env` parent/contract stickiness, and stale `gh-stack` metadata). First detach old local stack metadata and cut a clean branch from latest trunk: `gh stack unstack --local 2>/dev/null || true && git fetch origin && git checkout -b fix/<bug-slug> origin/<trunk>`.
   - Source `.wt-meta/env.sh` if present, and record `BASE_BRANCH="$(git rev-parse --abbrev-ref HEAD)"`.

### Step 1: Context Loading and Tiered Pre-Implementation Review

1. Read root `AGENTS.md` (plus `docs/PROJECT_CONTEXT.md` if referenced) and scan matching `docs/solutions/` YAML frontmatter (`problem_type`, `module`, `tags`).

2. Size the change and run the matching pre-review gate (streaming small-batch delivery):

   - **1-PR immediate-land default (`<= 250` net core LOC)**: prefer finishing and immediately landing **1 independently green PR** to trunk (`git push && gh pr create` -> `/ce-babysit-pr` -> `gh pr merge --squash`) before starting the next PR; never hoard multiple independent PRs locally before submitting.
   - **Streaming mini-stacks (`2-3` layers preferred, hard cap `<= 5` layers)**: use stacked PRs strictly for inseparable coupled dependencies (150-250 core LOC per layer, hard cap 400 core LOC; `tests/`, `*.test.*`, `*_test.*` are exempt from Gate 4 LOC budget). Never hoard `> 5` unmerged local layers before submitting: land each mini-stack via `posture:stack-land` immediately before starting the next wave. Keep `contract-spine` PRs thin (`50-150` LOC) and land 1 thin contract PR first (with shared contract directories declared in `.contract-paths`) rather than bundling multiple `contract-spine` layers plus large implementations into one 4-5 layer stack. For large feature-flagged new crates or isolated subdomains that have passed local per-module review, consolidate into domain milestone PRs (`allow-large-pr`) rather than 30+ serial CI fragments.
   - **Autonomous North Star plan cross-review (`plan` -> sealed `r1` traceability)**: write `<plan.md>` recording the user's verbatim North Star requirements and concrete executable deliverables (code/scripts/CI/tests), then run `scripts/local-peer-review.sh plan <plan.md>` autonomously (never pause to ask the human to review the plan; exempt only for unambiguous `< 30` LOC hotfixes). Once `PLAN_APPROVED`, the sealed snapshot in `plan-state.json` is automatically injected into `r1` for Plan-to-Diff P1 fidelity checking (`>= 30` LOC changes cannot bypass `plan` via `reset`).
   - **Cross-module contract, shared schema, IPC capability, or Wave 0 design (`docs/specs/<module>/design.md`)**: never use the 30s `plan` check; run `scripts/local-peer-review.sh contract-spec <design.md>` (`DEEP` effort, plus `contract-spec-r2` / `contract-spec-r3` if needed) until `SPEC_APPROVED` is issued.

### Step 2: 4-Point Left-Shift TDD, Pre-Seal Knowledge Capture, and Monotonic Review (`r1 -> r2 -> r3`)

Zero-prompt autonomy rule: Adding missing unit/regression tests, covering boolean/`null` branches, fixing lint/type/build failures, and splitting layers to fit Gate 4 LOC budgets are deterministic engineering duties. Never pause to ask the user multiple-choice questions for deterministic fixes; fix them silently and continue. Only stop for human input on: (1) exit code `42` hard circuit-breaker (never run `reset` or `continue-sealed --human-approved` yourself), (2) breaking an already-merged `contract-spine` API or production DB schema, or (3) a rejected `rebuttal.md` on a genuine product requirement conflict.

1. Enforce the **4-Point Left-Shift Test Self-Check** before invoking `r1`:

   - **Dual-state coverage**: test both enabled/disabled and non-null/`null` paths for every new flag, enum, or optional parameter.
   - **Deterministic concurrency assertions**: assert exact call counts before releasing blocking gates on locks, busy slots, or deduplicated pollers (never rely on `sleep` timing guesses).
   - **Contract golden tests**: any DTO, IPC command, Proto/OpenAPI schema, Newtype invariant, or DB migration must ship in the same commit with round-trip serialization golden tests and missing-field backward-compatibility tests, and run `scripts/local-peer-review.sh contract-r1` (`DEEP` effort).
   - **Review-fix test coupling**: every logic or boundary fix in `r2`/`r3` must include its corresponding regression test in the same incremental commit.

2. **Pre-seal in-PR knowledge capture (only for non-trivial root causes)**:

   - When the change solved a non-trivial root cause (race condition, protocol/encoding trap, subtle framework bug, or deep architectural pitfall), run `/ce-compound mode:headless` **before** final local review approval so `docs/solutions/<category>/<slug>.md` rides in the same PR (for multi-layer stacks, run before branching child layers or on the top layer; never mutate a parent branch after child layers exist).
   - Immediately run the root-anchored protected-file guard so `AGENTS.md`, `CLAUDE.md`, `REVIEW.md`, and root `CONCEPTS.md` remain untouched:

```bash
_root="$(git rev-parse --show-toplevel)" && [[ -n "$_root" ]] && for _gf in AGENTS.md CLAUDE.md REVIEW.md CONCEPTS.md; do
  if git -C "$_root" cat-file -e "HEAD:${_gf}" 2>/dev/null; then
    git -C "$_root" checkout -f HEAD -- "${_gf}" >/dev/null 2>&1 || true
  else
    git -C "$_root" rm -f --ignore-unmatch -- "${_gf}" >/dev/null 2>&1 || true
    rm -f "${_root}/${_gf}"
  fi
done
```

   - Skip `/ce-compound` for routine CRUD, UI copy, or mechanical config edits. Never run `/ce-compound` after PR merge and never open a standalone PR just to edit `AGENTS.md`.

3. Run local sealed convergence (always invoke `scripts/local-peer-review.sh`; never bypass it with ad-hoc subagent prompts):

   - **P0/P1 blocking only + auto Minor Ledger**: Only `P0` and `P1` defects block approval. Non-blocking `P2` / `P3` items emitted under `NON_BLOCKING_MINORS` are atomically deduplicated under `flock` into the persistent Git common-dir ledger `<git-common-dir>/yh-workflow/minor-ledger.md` (survives linked worktree removal and stays isolated from `.wt-meta` read-only fingerprints; inspect via `scripts/local-peer-review.sh minors`) and must NOT be fixed during the landing gate; batch-clean them later in a single `chore/minor-cleanup` PR.
   - **2-round isomorphic stop-loss (`ISOMORPHIC_STOP_LOSS`) and non-security P1 floor**: If the same module or ad-hoc regex/heuristic security check receives isomorphic corner-case findings across 2 consecutive rounds, `r2` halts immediately with exit code `42` (`ISOMORPHIC_STOP_LOSS`). For non-security convenience tools, scaffolds, or hot-upgraders with intact mainstream handling and lossless/fail-closed fallback, synthetic exotic syntax edge cases must be downgraded to `NON_BLOCKING_MINORS (P2/P3)` rather than blocking as P1. When a human explicitly resolves an exit `42` halt by narrowing scope or downgrading a corner case, run `scripts/local-peer-review.sh continue-sealed --human-approved --decision "<ruling>"` (or `--decision-file <path>`) so the ruling persists in `human-decisions.md` and is injected directly into the next stateless `r3` / `contract-spec-r3` prompt (allowing same-HEAD re-review without dummy commits).
   - **Single-layer**: commit and run `scripts/local-peer-review.sh r1` (`STANDARD` effort, or `DEEP` under `contract-r1`). On exit code `1`, commit incremental fixes (never `--amend`) and run `scripts/local-peer-review.sh r2`. If `r2` unlocks monotonic `r3` (exit code `1`), fix remaining tail items in a new commit and run `scripts/local-peer-review.sh r3` (`FAST` effort) to earn `APPROVED`. Retry directly on exit code `3` (CLI rate limit/transient error). Stop immediately on exit code `42`.
   - **Streaming mini-stack (`2-5` layers max)**: run `gh stack init "$BASE_BRANCH"` on layer 1 and converge `r1 -> r2 (-> r3)`. For layer 2+ (up to layer 5 max), run `gh stack add "${BASE_BRANCH}-l2"`, commit, and pass the immediate parent branch to `scripts/local-peer-review.sh r1 <parent_branch>` (subsequent `r2`/`r3` take no branch arg), then submit and land immediately before opening the next wave.

### Step 3: Submit Open PRs with Declared File Bounds (Tiered CI Avalanche Prevention)

- **Single-layer**: `git push -u origin HEAD` and `gh pr create` (never `--draft`), populating `### Declared File Bounds` (including `docs/solutions/` if generated) and the approved `HEAD` SHA at creation time; attach `--label "contract-spine"` whenever shared contracts or `Gate 4b` paths are touched, or `--label "full-ci"` to force full Heavy verification in `agent-pr-verify.yml`.
- **Streaming mini-stack (`2-5` layers)**: run `gh stack submit --auto --open`, inspect PR numbers via `gh stack view --json`, and populate `### Declared File Bounds` on each PR via `gh pr edit` (adding `--add-label "contract-spine"` on contract layers or `--add-label "full-ci"` when Heavy CI is desired). Keep upstack layers Open (not Draft): `agent-pr-gate.yml` (`governance-and-verify` with `Gate 4c`) decouples fast metadata gates from `agent-pr-verify.yml` (`tiered-verify`, zero `edited`/`labeled`/`unlabeled` triggers), so `gh pr edit` never re-runs tests and non-bottom / Draft PRs route to `tier=skip` while normal bottom PRs default to fast `tier=light` and high-risk / `full-ci` / `push: main` runs route to `tier=heavy`.

### Step 4: Dual-Gear CI Green Landing (P0/P1-Only Cloud Review & Post-Merge Sync Override)

- **Cloud PR review boundary**: During `/ce-babysit-pr` / `ce-resolve-pr-feedback`, honor the repository `AGENTS.md` / `REVIEW.md` landing gate: only `P0` and `P1` findings authorize code commits and pushes (converge all fixes locally before a single push). Defer all `P2` / `P3` / nitpick comments to `<git-common-dir>/yh-workflow/minor-ledger.md` (or the rolling `[Ledger] Minor Review Backlog` GitHub Issue), reply `Deferred to minor backlog (non-blocking P2/P3)`, and resolve without pushing or retriggering CI.
- **Post-merge pre-sync remote check (override redundant `gh stack sync` SHA rewrites)**: Before running `gh stack merge <bottom_pr> --yes --squash`, capture the pre-merge remote OID baseline via `python3 scripts/yh-wf.py post-merge-sync-check --snapshot-baseline .wt-meta/pre-merge-oids.json` (or from `gh stack view --json`). Immediately after `pr_state == MERGED`, run `python3 scripts/yh-wf.py post-merge-sync-check --pre-merge-baseline .wt-meta/pre-merge-oids.json --align-local` (or verify `git fetch origin`, `needsRebase == false`, `local_oid == pre_merge_oid`, and `local_tree == remote_tree`): when GitHub's server-side `gh stack merge` already cascaded upstack branches with matching tree and verified zero local edits, safely align the non-FF local branches to `origin/<branch>` and **skip `gh stack sync`** so freshly triggered GitHub CI is never cancelled by a redundant local committer-timestamp force-push. Run `gh stack sync` only when `action == run_stack_sync` (`needsRebase == true` or server cascade incomplete), and fail closed (`abort_unverified_local` / `abort_dirty`) if pre-merge OIDs are missing or local work cannot be proven unmodified.
- **Contract / Breaking / Auth-Billing Gear**: ensure `--add-label "contract-spine"` is applied, run `/ce-babysit-pr #<bottom_pr> posture:stack-ready mode:pipeline` until CI is green, and stop cleanly for human final approval (never auto-merge a `contract-spine` PR).
- **Standard Feature / Bugfix Gear**:

  - Streaming mini-stack: run `gh stack bottom`, snapshot pre-merge remote OIDs, then `/ce-babysit-pr #<bottom_pr> posture:stack-land mode:pipeline` to auto-merge bottom-up while applying the post-merge pre-sync check above (align locally and skip redundant `gh stack sync` push whenever server cascade already succeeded with verified pre-merge OID + identical tree) until the entire mini-stack lands.
  - Single-layer PR: run `/ce-babysit-pr #<pr> mode:pipeline` until `governance-and-verify` is green, then `gh pr merge <pr> --squash` (omit `#` before `<pr>` in Bash and omit `--delete-branch` inside external Worktrees).

### Step 5: Clean Handoff

Run `gh stack sync --prune` once after the final layer of a multi-layer stack has landed (never re-pushing already-synced open upstack layers mid-stack), leave the working tree clean (never create post-merge files or extra PRs), and report the merged PR summary plus the one-line Worktree cleanup command for the primary checkout.

## Gotchas

- **Never `--amend` between `r1`, `r2`, and `r3`**: `local-peer-review.sh` verifies incremental commit progression against the sealed `r1` SHA; amending breaks incremental diff verification.
- **Never attempt `PEER_REVIEW_MODE=off`**: Peer review defaults to `self` (fresh stateless subprocess of the installed client) so single-subscription machines always close the loop; configure `cross` or custom models/efforts in `~/.config/yh-workflow/reviewer.env` or `.wt-meta/reviewer.env` (never edit tracked governance scripts to hardcode personal preferences).
- **Include every touched path in `Declared File Bounds`**: CI `Gate 2` performs byte-exact UTF-8 path checking against `BASE_SHA..HEAD_SHA`; forgetting a test file or `docs/solutions/...` entry will fail `Gate 2`.
