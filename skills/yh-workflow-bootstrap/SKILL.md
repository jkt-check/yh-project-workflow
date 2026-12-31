---
name: yh-workflow-bootstrap
description: Bootstrap a new or existing Git repository on a bare or configured machine, or perform a lossless hot-upgrade of an existing v2.x/v3.x repository, to the latest yh-project-workflow multi-agent PR and release governance harness (Pure-CLI Worktrunk v3.4 or Orca Fleet v2.4). Use whenever the user invokes /yh-workflow-bootstrap or asks to initialize, install, configure reviewer agent/model/effort, or upgrade multi-agent PR governance, local-peer-review.sh, release-preflight.sh, /ship-stack, or /ship-release in a project.
---

# yh-workflow-bootstrap

Deterministically inspect, install missing host dependencies, configure reviewer models and thinking effort, bootstrap, or hot-upgrade a target repository with the `yh-project-workflow` multi-agent PR governance and release verification harness (`Pure-CLI v3.4` or `Orca Fleet v2.4`) using the bundled `yh-wf.py` compiler.

## When to Use

- Initialize a brand-new repository or onboard an existing legacy repository (including on a bare machine missing `wt`, `gh`, `gh-stack`, `Superpowers`, or `Compound Engineering`) to multi-agent Worktree isolation, local stateless peer review (`scripts/local-peer-review.sh`), and 4D release verification (`scripts/release-preflight.sh`).
- Losslessly hot-upgrade a repository already running `v2.x`, `v3.0`, `v3.1`, `v3.2`, or `v3.3` (or Orca `v1.x` to `v2.3`) to the latest `v3.4` / `v2.4` while preserving custom verify/build commands, `Gate 5` ratchet scripts, `docs/PROJECT_CONTEXT.md`, and `CODEOWNERS`.
- Configure or inspect the reviewer CLI (`agy`, `claude`, `codex`, `opencode`), review mode (`self` default vs `cross`; `off` is prohibited), per-CLI models, and 3-tier thinking effort (`FAST`, `STANDARD`, `DEEP`) via `yh-wf.py configure-reviewer`.

## Steps

### Step 1: Locate the Bundled `yh-wf.py` Compiler and Run Read-Only Inspection

Do not write or modify any files in the target repository or install global dependencies before the user confirms the Stage 1 inspection summary.

1. Locate `yh-wf.py` using the first path that exists on disk:

   - `<this_skill_dir>/scripts/yh-wf.py` (standard plugin and `npx skills add` location)
   - `~/.agents/skills/yh-workflow-bootstrap/scripts/yh-wf.py` (fallback when invoked from flat `~/.claude/commands/yh-workflow-bootstrap.md`)
   - `<yh-project-workflow_repo_root>/scripts/yh-wf.py` (local Git checkout location)

2. Run read-only inspection against the target repository directory (`--flavor auto` selects `orca` when `orca.yaml` exists and `cli` otherwise):

```bash
python3 "<yh_wf_py_path>" inspect --target "<target_repo_dir>" --flavor auto
```

3. Verify the candidate test and build commands in the target repository (read `package.json`, `Cargo.toml`, `Makefile`, or existing CI workflows as needed so `DEFAULT_VERIFY_CMD` and `DEFAULT_RELEASE_BUILD_CMD` are real, working commands rather than guesses).

4. Present a concise confirmation summary (8 to 15 lines) to the user and wait for explicit confirmation (`确认` / `yes`):

   - **Mode, Flavor, and Source-Repo Guard**: `fresh`, `legacy`, or `hot-upgrade` (showing `installed_version -> target_playbook_version`, e.g. `v3.3 -> v3.4`), plus `Pure-CLI (Worktrunk)` or `Orca Fleet`. If `is_source_repository` is `true` (targeting the `yh-project-workflow` source repository itself), explicitly inform the user in Stage 1: bare `apply` refuses by default to prevent accidental pollution, and requires either pointing `--target` at a consumer repository or explicitly confirming `--allow-self-dogfood` (which installs governance scripts, playbooks, and CI gates while skipping duplicate `.agents/skills/` and `.claude/commands/`).
   - **Host Dependencies, Auth Boundary & Skill Deduplication**: Missing tools/plugins (`wt`, `gh`, `gh-stack`, `Superpowers`, `Compound Engineering`) that Stage 2.0 will auto-install after confirmation, and whether `gh_authenticated` is true. Strictly honor the install-only boundary: install missing packages automatically after confirmation, but never invoke `gh auth login` or client login flows on the user's behalf. Also report `duplicate_skills_detected`, `duplicate_skill_surfaces`, and `recommended_skills_mode`: when `host_plugins.yh_project_workflow` is `true`, explicitly ask whether to pass `--skills-mode plugin` (skips/prunes redundant repo copies ONLY on client surfaces with a verified global plugin replacement; e.g., deduplicating `.agents/skills/ship-{stack,release}` in Antigravity while keeping `.claude/commands/` intact if Claude Code lacks the plugin) or keep `--skills-mode repo` (for collaborators without global plugins installed).
   - **Reviewer Configuration**: Active review mode (`effective_mode`, defaulting to `self` single-client stateless review; optional `cross` heterogeneous review across `agy`, `claude`, `codex`, `opencode`; never `off`) and 3-tier effort (`FAST` / `STANDARD` / `DEEP`).
   - **Commands, Distribution Policy & Lossless `AGENTS.md` Plan**: `DEFAULT_VERIFY_CMD`, `DEFAULT_RELEASE_BUILD_CMD`, `DEFAULT_RELEASE_ASSET_PUBLISHER` (`external-deploy` / `ci-workflow` / `source-only` / `local-explicit`, defaulting fail-closed with local uploads forbidden), custom `Gate 5` preservation, and how existing business rules in `AGENTS.md` / `CLAUDE.md` will be preserved in `docs/PROJECT_CONTEXT.md` while keeping root `AGENTS.md` under 85 lines.
   - **Existing CI Audit (`legacy_ci_audit`) & `.contract-paths` Opt-In Remediation (Option A)**: Always inspect `legacy_ci_audit.workflows` and `suggested_contract_paths` from `yh-wf.py inspect`. For every existing workflow with non-empty `findings` (`missing_bottom_stack_guard`, `triggers_metadata_events`, `main_cancel_disabled`, `unfiltered_pr_ci`, `self_hosted_contention_risk`, `overlaps_tiered_verify`, or `parse_error`), report the exact file, findings, and concrete 3-principle recommendations (non-bottom/draft PR guard, path split and deduplication against `agent-pr-verify.yml`, and trunk push `cancel-in-progress: true` preserving `refs/tags/`). Never silently edit user-owned CI workflows: explicitly ask whether to apply the proposed `ci.yml` refactor and write `.contract-paths` (when `suggested_contract_paths` is non-empty and `.contract-paths` is absent) inside the same governance PR (`yes` / `skip for now`).

### Step 2: Bare-Machine Dependency Auto-Install, Optional Reviewer Config, and `yh-wf.py apply`

Once the user confirms:

1. If `inspect` showed missing host tools or global skills (`wt`, `gh`, `gh-stack`, `Superpowers`, or `Compound Engineering`), render and execute the idempotent Stage 2.0 installer script:

```bash
python3 "<yh_wf_py_path>" render-stage2-script --target "<target_repo_dir>" --flavor auto | bash
```

   Note: Stage 2.0 installs `wt`, `gh`, `gh-stack` (only when `gh auth status` is already authenticated), and `Superpowers` + `Compound Engineering` (across `agy`, `claude`, `codex`, plus a zero-login HTTPS Git fallback into `~/.agents/skills/`). Never run `gh auth login` or interactive OAuth prompts.

2. If the user asked to customize review mode (`self` or `cross`), preferred reviewer CLI (`agy`, `claude`, `codex`, `opencode`), per-CLI models, or 3-tier thinking effort (`FAST` / `STANDARD` / `DEEP`), persist it cleanly without touching Git-tracked files (`--local` writes `<repo>/.wt-meta/reviewer.env`, which linked worktrees automatically inherit live from the primary checkout; omitting `--local` writes `${XDG_CONFIG_HOME:-~/.config}/yh-workflow/reviewer.env`):

```bash
python3 "<yh_wf_py_path>" configure-reviewer \
  --mode self \
  --fast-effort medium \
  --standard-effort high \
  --deep-effort xhigh
```

3. If the target repository is on `main` or `master` and already has commits, create a clean bootstrap or hot-upgrade branch first (`git checkout -b chore/agent-governance-bootstrap` or `git checkout -b chore/agent-governance-upgrade-v3.4`).

4. Execute `yh-wf.py apply` to deterministically extract and write all scripts, built-in `/ship-stack` and `/ship-release` skills (or deduplicated per confirmed `--skills-mode`), tactical playbooks (`01..05`), PR/release templates, `CODEOWNERS`, and tiered CI workflows (`agent-pr-gate.yml` + `agent-pr-verify.yml`):

```bash
python3 "<yh_wf_py_path>" apply \
  --target "<target_repo_dir>" \
  --flavor auto \
  --git-config \
  --owner "<github_owner>" \
  --skills-mode "<repo|plugin>" \
  --verify-cmd "<confirmed_fast_verify_cmd>" \
  --full-verify-cmd "<confirmed_full_verify_cmd>" \
  --release-build-cmd "<confirmed_release_build_cmd>" \
  --release-asset-publisher "<external-deploy|ci-workflow|source-only|local-explicit>"
```

Note: Default `--skills-mode repo` writes repo-local `.agents/skills/` and `.claude/commands/` copies for full collaborator compatibility; pass `--skills-mode plugin` only when the user explicitly confirms plugin-mode deduplication (each client surface is skipped/pruned only after verifying its global replacement on host). Omit `--release-asset-publisher` to keep the fail-closed default (local upload disabled) or to preserve an existing repository policy on `hot-upgrade`. During a `hot-upgrade`, omit `--verify-cmd`, `--release-build-cmd`, and `--release-asset-publisher` unless the user asked to change them; `yh-wf.py apply` automatically preserves existing commands, `DEFAULT_RELEASE_ASSET_PUBLISHER`, `.config/wt.toml` / `orca.yaml`, `.github/release.yml`, custom `CODEOWNERS`, and custom `Gate 5` steps while attaching the non-bottom-stack/draft `run_gate5` guard and clearing any retired legacy `DEFAULT_PEER_CMD`. When explicitly dogfooding the `yh-project-workflow` source repository itself (`is_source_repository: true`), pass `--allow-self-dogfood` after user confirmation.

5. **Optional User-Approved Legacy CI Refactor & `.contract-paths` (Option A)**:

   - Only if the user explicitly approved the Stage 1 legacy CI remediation proposal, refactor the approved project CI workflow(s) (e.g., `.github/workflows/ci.yml`) following the 3 principles in `docs/agent-playbooks/04-pr-governance-and-rework.md`: restrict `pull_request.types` to `[opened, synchronize, reopened, ready_for_review]`, gate heavy PR jobs to bottom-of-stack non-draft PRs (`if: github.event_name != 'pull_request' || (github.base_ref == github.event.repository.default_branch && !github.event.pull_request.draft)`) with frontend/backend path split and deduplication against `agent-pr-verify.yml`, and enable trunk push cancellation (`cancel-in-progress: ${{ github.event_name != 'push' || !startsWith(github.ref, 'refs/tags/') }}`) while preserving existing required status check job names for branch protection / Rulesets.
   - If the user also approved creating `.contract-paths`, write the confirmed shared contract/schema/protocol directory prefixes so future `contract-spine` PRs route directly to `tier=heavy` on `opened` without a wasted `light` run and `Gate 4c` rerun. Validate all edited workflow YAML files before committing. If the user declined or skipped remediation, leave existing CI files untouched.

### Step 3: Losslessly Merge Root `AGENTS.md` and `CLAUDE.md`

`yh-wf.py apply` intentionally never overwrites `AGENTS.md`, `CLAUDE.md`, or `docs/PROJECT_CONTEXT.md`.

1. Print the authoritative `< 85`-line `AGENTS.md` skeleton for the active flavor:

```bash
python3 "<yh_wf_py_path>" render-agents-template --target "<target_repo_dir>" --flavor auto
```

2. Perform a lossless 3-step merge:

   - Move detailed domain architecture, directory conventions, and business invariants from any long legacy `AGENTS.md` / `CLAUDE.md` into `docs/PROJECT_CONTEXT.md` (zero business rules deleted).
   - Keep root `AGENTS.md` strictly under **85 lines**, fill in real commands, never hardcode a static project version string, and include the 3-element `docs/solutions/` YAML frontmatter index rule (`problem_type`, `module`, `tags`) plus the prohibition on creating root `CONCEPTS.md` or opening standalone post-merge `AGENTS.md` PRs.
   - Replace `CLAUDE.md` (if used) with a concise `@AGENTS.md` pointer so rules never diverge across `agy`, `claude`, `codex`, and `opencode`. When self-dogfooding a dual-format plugin repository (`plugin.json` + `.claude-plugin/`), skip plugin-root `AGENTS.md` and `CLAUDE.md` (store maintainer context in `docs/PROJECT_CONTEXT.md` + `REVIEW.md`) so `claude plugin validate` and `agy plugin validate --strict` stay warning-free without leaking maintainer rules into plugin `rules/`.

### Step 4: Commit Locally, and (When `gh` Is Authenticated) Land PR and Lock Rulesets

1. Print the Stage 4.3 reference automation script from the Playbook:

```bash
python3 "<yh_wf_py_path>" render-stage4-script --target "<target_repo_dir>" --flavor auto
```

2. Run `/bin/bash -n scripts/local-peer-review.sh && /bin/bash -n scripts/release-preflight.sh` and `scripts/local-peer-review.sh status`, stage only the governance files (plus the exact user-approved legacy workflow paths passed via `APPROVED_LEGACY_CI_FILES` when Option A remediation was explicitly approved in Stage 1; never stage unapproved workflows), and commit them cleanly to the bootstrap/upgrade branch.

3. Check `gh auth status`:

   - **If authenticated**: create the 11 governance labels idempotently (including `full-ci`), push the branch, open the `allow-governance-edit` PR with exact `Declared File Bounds`, wait for BOTH `governance-and-verify` and `tiered-verify` CI green (bound to `HEAD`), merge into trunk with `--match-head-commit`, run `wt config approvals add --yes` (when `wt` is installed), and apply + read back the dual-check branch + `v*` tag GitHub Rulesets (unlocking `--contract-gate5` once active dual enforcement is confirmed).
   - **If not authenticated**: never invoke `gh auth login`. Report that 100% of local governance files are compiled and committed on the branch, and print the single post-login command for the user to run after authenticating `gh` themselves.

## Gotchas

- **Never transcribe `local-peer-review.sh` or `release-preflight.sh` manually**: Always compile them via `yh-wf.py apply` so SHA-verified Playbook parity is preserved 100%.
- **Never disable peer review (`off` is rejected)**: Keep `PEER_REVIEW_MODE="self"` as the default out-of-the-box single-client stateless loop, and switch to `PEER_REVIEW_MODE="cross"` only when cross-family heterogeneous CLI review is desired.
- **Strict non-intervention on login**: Install CLIs and extensions automatically after Stage 1 confirmation, but always leave `gh auth login` and agent account sign-in to the user.
