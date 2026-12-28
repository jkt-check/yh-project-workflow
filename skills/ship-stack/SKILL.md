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
   - Source `.wt-meta/env.sh` if present, and record `BASE_BRANCH="$(git rev-parse --abbrev-ref HEAD)"`.

### Step 1: Context Loading and Tiered Pre-Implementation Review

1. Read root `AGENTS.md` (plus `docs/PROJECT_CONTEXT.md` if referenced) and scan matching `docs/solutions/` YAML frontmatter (`problem_type`, `module`, `tags`).

2. Size the change and run the matching pre-review gate:

   - **Single-layer PR** (`<= 250` net core LOC): keep as 1 PR; do not split cohesive logic into artificial micro-layers.
   - **Stacked PRs** (`> 250` net core LOC): decompose into `>= 2` independently green layers (150-250 core LOC per layer, hard cap 400 core LOC; `tests/`, `*.test.*`, `*_test.*` are exempt from Gate 4 LOC budget).
   - **Single-domain change**: write `<plan.md>` and run `scripts/local-peer-review.sh plan <plan.md>` (`FAST` effort 30s check; exempt for unambiguous `< 30` LOC hotfixes).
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

3. Run local sealed convergence:

   - **Single-layer**: commit and run `scripts/local-peer-review.sh r1` (`STANDARD` effort, or `DEEP` under `contract-r1`). On exit code `1`, commit incremental fixes (never `--amend`) and run `scripts/local-peer-review.sh r2`. If `r2` unlocks monotonic `r3` (exit code `1`), fix remaining tail items in a new commit and run `scripts/local-peer-review.sh r3` (`FAST` effort) to earn `APPROVED`. Retry directly on exit code `3` (CLI rate limit/transient error). Stop immediately on exit code `42`.
   - **Multi-layer stack (`>= 2` layers)**: run `gh stack init "$BASE_BRANCH"` on layer 1 and converge `r1 -> r2 (-> r3)`. For layer 2+, run `gh stack add "${BASE_BRANCH}-l2"`, commit, and pass the immediate parent branch to `scripts/local-peer-review.sh r1 <parent_branch>` (subsequent `r2`/`r3` take no branch arg).

### Step 3: Submit Open PRs with Declared File Bounds

- **Single-layer**: `git push -u origin HEAD` and `gh pr create` (never `--draft`), populating `### Declared File Bounds` (including `docs/solutions/` if generated) and the approved `HEAD` SHA; attach `--label "contract-spine"` whenever shared contracts or `Gate 4b` paths are touched.
- **Multi-layer stack**: run `gh stack submit --auto --open`, inspect PR numbers via `gh stack view --json`, and populate `### Declared File Bounds` on each PR via `gh pr edit` (adding `--add-label "contract-spine"` on contract layers).

### Step 4: Dual-Gear CI Green Landing

- **Contract / Breaking / Auth-Billing Gear**: ensure `--add-label "contract-spine"` is applied, run `/ce-babysit-pr #<bottom_pr> posture:stack-ready mode:pipeline` until CI is green, and stop cleanly for human final approval (never auto-merge a `contract-spine` PR).
- **Standard Feature / Bugfix Gear**:
  - Multi-layer stack: run `gh stack bottom`, then `/ce-babysit-pr #<bottom_pr> posture:stack-land mode:pipeline` to auto-merge bottom-up with `gh stack sync` cascading rebases until the entire stack lands.
  - Single-layer PR: run `/ce-babysit-pr #<pr> mode:pipeline` until `governance-and-verify` is green, then `gh pr merge <pr> --squash` (omit `#` before `<pr>` in Bash and omit `--delete-branch` inside external Worktrees).

### Step 5: Clean Handoff

Run `gh stack sync --prune` for multi-layer stacks, leave the working tree clean (never create post-merge files or extra PRs), and report the merged PR summary plus the one-line Worktree cleanup command for the primary checkout.

## Gotchas

- **Never `--amend` between `r1`, `r2`, and `r3`**: `local-peer-review.sh` verifies incremental commit progression against the sealed `r1` SHA; amending breaks incremental diff verification.
- **Never attempt `PEER_REVIEW_MODE=off`**: Peer review defaults to `self` (fresh stateless subprocess of the installed client) so single-subscription machines always close the loop; configure `cross` or custom models/efforts in `~/.config/yh-workflow/reviewer.env` or `.wt-meta/reviewer.env` (never edit tracked governance scripts to hardcode personal preferences).
- **Include every touched path in `Declared File Bounds`**: CI `Gate 2` performs byte-exact UTF-8 path checking against `BASE_SHA..HEAD_SHA`; forgetting a test file or `docs/solutions/...` entry will fail `Gate 2`.
