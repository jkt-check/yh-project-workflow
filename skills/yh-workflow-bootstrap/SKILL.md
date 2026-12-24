---
name: yh-workflow-bootstrap
description: Bootstrap a new or existing Git repository, or perform a lossless hot-upgrade of an existing v2.x/v3.x repository, to the latest yh-project-workflow multi-agent PR and release governance harness (Pure-CLI Worktrunk v3.3 or Orca Fleet v2.3). Use whenever the user invokes /yh-workflow-bootstrap or asks to initialize, install, or upgrade multi-agent PR governance, local-peer-review.sh, release-preflight.sh, /ship-stack, or /ship-release in a project.
---

# yh-workflow-bootstrap

Deterministically inspect, bootstrap, or hot-upgrade a target repository with the `yh-project-workflow` multi-agent PR governance and release verification harness (`Pure-CLI v3.3` or `Orca Fleet v2.3`) using the bundled `yh-wf.py` compiler instead of manually transcribing 4,500+ lines of shell scripts.

## When to Use

- Initialize a brand-new repository or onboard an existing legacy repository to multi-agent Worktree isolation, local heterogeneous peer review (`scripts/local-peer-review.sh`), and 4D release verification (`scripts/release-preflight.sh`).
- Losslessly hot-upgrade a repository already running `v2.x`, `v3.0`, `v3.1`, or `v3.2` (or Orca `v1.x` - `v2.2`) to the latest `v3.3` / `v2.3` while preserving custom verify/build commands, `Gate 5` ratchet scripts, `docs/PROJECT_CONTEXT.md`, and `CODEOWNERS`.
- Audit a repository's current multi-agent governance posture (`AGENTS.md` line budget, dynamic versioning, and `docs/solutions/` discoverability).

## Steps

### Step 1: Locate the Bundled `yh-wf.py` Compiler and Run Read-Only Inspection

Do not write or modify any files in the target repository before the user confirms the Stage 1 inspection summary.

1. Locate `yh-wf.py` using the first path that exists on disk:

   - `<this_skill_dir>/scripts/yh-wf.py` (standard plugin and `npx skills add` location)
   - `~/.agents/skills/yh-workflow-bootstrap/scripts/yh-wf.py` (fallback when invoked from flat `~/.claude/commands/yh-workflow-bootstrap.md`)
   - `<yh-project-workflow_repo_root>/scripts/yh-wf.py` (local Git checkout location)

2. Run read-only inspection against the target repository directory (`--flavor auto` selects `orca` when `orca.yaml` exists and `cli` otherwise; pass `--flavor orca` or `--flavor cli` if the user requested a specific flavor):

```bash
python3 "<yh_wf_py_path>" inspect --target "<target_repo_dir>" --flavor auto
```

3. Verify the candidate test and build commands in the target repository (read `package.json`, `Cargo.toml`, `Makefile`, or existing CI workflows as needed so `DEFAULT_VERIFY_CMD` and `DEFAULT_RELEASE_BUILD_CMD` are real, working commands rather than guesses).

4. Present a concise confirmation summary (8 to 15 lines) to the user and wait for explicit confirmation (`确认` / `yes`):

   - **Mode and Flavor**: `fresh`, `legacy`, or `hot-upgrade` (showing `installed_version -> target_playbook_version`, e.g. `v3.2 -> v3.3`), plus `Pure-CLI (Worktrunk)` or `Orca Fleet`.
   - **Commands**: `DEFAULT_VERIFY_CMD`, `DEFAULT_RELEASE_BUILD_CMD`, and whether an existing custom `Gate 5` CI block will be preserved verbatim.
   - **Lossless `AGENTS.md` Plan**: How existing business rules in `AGENTS.md` / `CLAUDE.md` will be preserved in `docs/PROJECT_CONTEXT.md` while keeping root `AGENTS.md` under 85 lines with dynamic versioning and 3-element `docs/solutions/` discoverability (`problem_type`, `module`, `tags`).
   - **Release Mode**: Active version manifests detected and whether existing CI workflows already create GitHub Releases (`CI_CREATES_RELEASE`).

### Step 2: Run Deterministic Harness Compilation (`yh-wf.py apply`)

Once the user confirms:

1. If the target repository is on `main` or `master` and already has commits, create a clean bootstrap or hot-upgrade branch first (`git checkout -b chore/agent-governance-bootstrap` or `git checkout -b chore/agent-governance-upgrade-v3.3`).

2. If host tools (`wt`, `gh-stack`) are missing on a `cli` machine, check or install non-intrusively only as needed without overwriting existing user configs.

3. Execute `yh-wf.py apply` to deterministically extract and write all scripts, built-in `/ship-stack` and `/ship-release` skills, tactical playbooks (`01..05`), PR/release templates, `CODEOWNERS`, and `agent-pr-gate.yml` directly from the authoritative Playbook:

```bash
python3 "<yh_wf_py_path>" apply \
  --target "<target_repo_dir>" \
  --flavor auto \
  --git-config \
  --owner "<github_owner>" \
  --verify-cmd "<confirmed_fast_verify_cmd>" \
  --full-verify-cmd "<confirmed_full_verify_cmd>" \
  --release-build-cmd "<confirmed_release_build_cmd>"
```

Note: During a `hot-upgrade`, omit `--verify-cmd` and `--release-build-cmd` unless the user asked to change them; `yh-wf.py apply` automatically preserves the existing `DEFAULT_VERIFY_CMD`, `DEFAULT_RELEASE_BUILD_CMD`, `.config/wt.toml` / `orca.yaml`, `.github/release.yml`, existing custom `CODEOWNERS` team rules, and the custom `Gate 5` steps in `.github/workflows/agent-pr-gate.yml`.

### Step 3: Losslessly Merge Root `AGENTS.md` and `CLAUDE.md`

`yh-wf.py apply` intentionally never overwrites `AGENTS.md`, `CLAUDE.md`, or `docs/PROJECT_CONTEXT.md`.

1. Print the authoritative `< 85`-line `AGENTS.md` skeleton for the active flavor:

```bash
python3 "<yh_wf_py_path>" render-agents-template --target "<target_repo_dir>" --flavor auto
```

2. Perform a lossless 3-step merge:

   - Move detailed domain architecture, directory conventions, and business invariants from any long legacy `AGENTS.md` / `CLAUDE.md` into `docs/PROJECT_CONTEXT.md` (zero business rules deleted).
   - Keep root `AGENTS.md` strictly under **85 lines**, fill in real commands, never hardcode a static project version string (instruct agents to read `package.json`, `Cargo.toml`, or `git describe --tags` dynamically), and include the 3-element `docs/solutions/` YAML frontmatter index rule (`problem_type`, `module`, `tags`) plus the prohibition on creating root `CONCEPTS.md` or opening standalone post-merge `AGENTS.md` PRs.
   - Replace `CLAUDE.md` (if used) with a concise `@AGENTS.md` pointer so rules never diverge across tools.

### Step 4: Initialize Labels, Land the Governance PR, and Lock Dual Rulesets

1. Print the Stage 4.3 reference automation script from the Playbook to verify the exact label set, PR body `Declared File Bounds`, and branch/tag Ruleset JSON payloads:

```bash
python3 "<yh_wf_py_path>" render-stage4-script --target "<target_repo_dir>" --flavor auto
```

2. Ensure all 10 governance labels exist idempotently (`contract-spine`, `breaking-change`, `refactor-pure`, `mechanical-codemod`, `allow-test-edit`, `allow-large-pr`, `allow-governance-edit`, `release-train`, `hotfix`, `escalate:human`).

3. Stage only the governance files, run `/bin/bash -n scripts/local-peer-review.sh scripts/release-preflight.sh`, commit, push the bootstrap/upgrade branch, and open a formal PR carrying `--label "allow-governance-edit"` and an explicit `### Declared File Bounds` list covering every touched file.

4. Wait for CI (`governance-and-verify` and any existing project checks) to pass green, merge the PR cleanly into trunk, pull trunk locally, run `wt config approvals add --yes` (when `wt` is installed), and apply the idempotent branch + `v*` tag GitHub Rulesets (gracefully noting if GitHub Personal Free private repo tier skips server-side Rulesets).

## Gotchas

- **Never transcribe `local-peer-review.sh` or `release-preflight.sh` manually by LLM generation**: Both scripts exceed 2,000 lines of hardened Bash + Python AST logic; always compile them via `yh-wf.py apply` so SHA-verified Playbook parity is preserved 100%.
- **Preserve custom `Gate 5` steps on hot-upgrades**: Existing repositories often insert `actions/setup-node` or `rust-toolchain` steps between `Gate 4b` and `Gate 5` and use diff-ratchet test runners inside `Gate 5`. Let `yh-wf.py apply` preserve them automatically rather than passing `--gate5-cmd` unless explicitly replacing `Gate 5`.
- **Never touch in-flight sibling Worktrees during a hot-upgrade**: Upgrading `main`/`master` via an `allow-governance-edit` PR leaves running feature Worktrees undisturbed.
