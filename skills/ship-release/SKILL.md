---
name: ship-release
description: Execute an autonomous, snapshot-isolated software release in a transient release/vX.Y.Z Worktree or Orca Workspace, covering multi-manifest SemVer synchronization, real production/DMG build verification, 4D one-screenshot-one-test real-environment evidence & stateless multimodal judging (default self mode or optional cross mode across agy, claude, codex, opencode), up to 3 self-healing rounds, and adaptive dual-path Git tagging + GitHub Release publishing. Use whenever the user invokes /ship-release or asks to cut, verify, tag, and publish a release.
---

# ship-release

Run a zero-downtime, snapshot-isolated release (`release/vX.Y.Z`) anchored at `FREEZE_SHA` without blocking parallel feature development on `main`/`master`, enforced by `scripts/release-preflight.sh` 4D completeness verification and independent stateless multimodal screenshot judging (`self` default or `cross` mode across `agy`, `claude`, `codex`, and `opencode`).

## When to Use

- The user invokes `/ship-release vX.Y.Z` (or `/ship-release patch|minor|major`, optionally with `--freeze-main`).
- Cutting a desktop (`.dmg` / Tauri / Electron), CLI binary, web, or service release that requires multi-manifest version alignment, zero orphan changed files since the SemVer diff baseline tag, real UI/CLI verification screenshots, persistence reload checks, and immutable `SHA256SUMS.txt` GitHub Release assets.

## Steps

### Step 1: Verify Transient `release/vX.Y.Z` Snapshot Isolation

1. Confirm `scripts/release-preflight.sh` exists at the repository root (if missing, stop and instruct the user to run `/yh-workflow-bootstrap` first). If `.agents/skills/ship-release/SKILL.md` exists in the repository, read it first so repo-specific flavor instructions (`Worktrunk` vs `Orca`) apply.

2. Source `.wt-meta/env.sh` if present. If the user passed `patch`, `minor`, or `major`, resolve the latest stable `vX.Y.Z` tag via `git -c versionsort.suffix=- tag -l 'v*' --sort=-v:refname | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' | head -n 1` and compute target `vX.Y.Z`.

3. Verify the current branch is `release/vX.Y.Z`:

   - Never run a release directly on `main` or `master`. If on trunk, stop and print the exact command to fetch `origin` and create `release/vX.Y.Z` explicitly based on `origin/<trunk>` (`git fetch origin && wt switch -c release/vX.Y.Z --base origin/<trunk> ...` or Orca `New Workspace` from `origin/<trunk>`).
   - If `--freeze-main` was requested, set `gh variable set RELEASE_FREEZE_TAG --body "vX.Y.Z"` and ensure cleanup on exit.

### Step 2: Synchronize Version Manifests First, Then Build Real Artifacts

1. Run `scripts/release-preflight.sh sync-version vX.Y.Z`:

   - Automatically aligns active project manifests (`package.json`, `package-lock.json`, `Cargo.toml` skipping decoupled virtual workspace versions, `Cargo.lock`, `src-tauri/Cargo.toml`, `tauri.conf.json`, `tauri.*.conf.json`, `pyproject.toml`, or `tag_only` mode for manifest-free Go/script repos).
   - If manifests changed, commit `chore(release): bump version to vX.Y.Z` immediately before building so compiled binaries and `.dmg` `Info.plist` embed the exact target version.

2. Generate `init-matrix`, build real production artifacts, and record the build stamp:

   - Run `scripts/release-preflight.sh init-matrix vX.Y.Z` (supporting `--full-since-stable`, `--base-tag vA.B.C`, `--default-base`, or `--allow-historical-sha` if requested) to verify SemVer monotonicity, zero residual `TODO(stub)` / `unimplemented!()` markers across `LAST_STABLE_TAG..HEAD`, and generate `.wt-meta/release-qa/vX.Y.Z/scope.json` and `.wt-meta/release-qa/vX.Y.Z/matrix.json` with 0 orphan production files across `DIFF_BASE_TAG..HEAD`.
   - Run `scripts/release-preflight.sh record-build vX.Y.Z` to execute `DEFAULT_RELEASE_BUILD_CMD` and stamp `.wt-meta/release-qa/vX.Y.Z/build.json` (mandatory so all evidence PNG timestamps post-date the verified build). For macOS `.dmg` artifacts, run `scripts/release-preflight.sh verify-dmg vX.Y.Z <path/to/app.dmg>` (and mount read-only via `hdiutil attach -nobrowse -readonly` to launch the packaged binary rather than a dev server).

### Step 3: Execute 4D Real-Environment "One-Screenshot-One-Test" Verification

Drive the real packaged app, service, or CLI against every `must_verify` scenario in `matrix.json` (`S01..` permanent golden journeys from `docs/GOLDEN_JOURNEYS.md` plus `F01..` delta feature clusters ensuring 100% `covered_files` attribution):

1. Capture primary visual evidence (`primary_evidence`: real UI window screenshot or rendered terminal PNG output) after exercising the real interaction.
2. For UI and stateful scenarios (`kind` in `web_ui`, `desktop_gui`, or `api_stateful`), perform a hard page reload, app restart, or fresh DB read and capture an independent `persistence_evidence` PNG (must not be byte-identical to `primary_evidence`), plus record at least one `boundary_check` (empty, invalid, or rapid-click input).
3. Populate each verified item in `matrix.json` with inline zero-error runtime `"telemetry": {"console_errors": 0, "uncaught_exceptions": 0, "unexpected_5xx": 0, "process_panics": 0}` and flip `"status": "PASS"`.

### Step 4: Deterministic Evidence Audit, Multimodal Judging, and 3-Round Self-Healing

1. Stop any running packaged `.app`, WebDriver session, or temporary verification server and unmount any temporary `.dmg` mount before invoking gates, `local-peer-review.sh`, or rebuilds.
2. Run `scripts/release-preflight.sh verify-evidence vX.Y.Z` followed by `scripts/release-preflight.sh judge vX.Y.Z` (`STANDARD` effort tier across `agy`, `claude`, `codex`, or `opencode`; retry directly on exit code `3`).
3. If `verify-evidence` or `judge` returns exit code `1` (defect found, max 3 rounds):
   - Write a failing regression test first, implement the minimal fix on `release/vX.Y.Z`, and commit.
   - Run `scripts/local-peer-review.sh r1` (`r2`/`r3`) on the fix commit so release hotfixes never bypass stateless code review.
   - Re-run `scripts/release-preflight.sh init-matrix vX.Y.Z` and `scripts/release-preflight.sh record-build vX.Y.Z` (plus `verify-dmg` if `.dmg`), refresh evidence for impacted scenarios in `matrix.json`, and re-run `verify-evidence` + `judge`.
   - Stop immediately and escalate to the user with full diagnostic paths if exit code `42` triggers after 3 rounds.

### Step 5: Adaptive Dual-Path Tagging and Immutable GitHub Release Publishing

1. Read `tag_policy` (`TAG_POLICY`) and `ci_creates_release` (`CI_CREATES_RELEASE`) from `.wt-meta/release-qa/vX.Y.Z/scope.json` (computed by `init-matrix`):

   - **Path A (`origin/<trunk>` has not advanced past `FREEZE_SHA`, or `TAG_POLICY=trunk-first` requires tagging on trunk)**: push `release/vX.Y.Z`, open the `release-train` PR with exact `Declared File Bounds`, wait for CI green, merge via `gh pr merge --merge` (fallback `--squash`), fetch trunk, verify no unverified code slipped in (if trunk advanced under restricted tags, sync trunk into `release/vX.Y.Z` and re-run Steps 2-4 delta verification first), and push annotated tag `git tag -a vX.Y.Z "$RELEASE_COMMIT" -m "Release vX.Y.Z" && git push origin refs/tags/vX.Y.Z`.
   - **Path B (`origin/<trunk>` already advanced with next-version commits and `TAG_POLICY=adaptive`)**: tag the verified `release/vX.Y.Z` `HEAD` directly (`git tag -a vX.Y.Z HEAD -m "Release vX.Y.Z" && git push origin refs/tags/vX.Y.Z`) so zero unverified trunk commits enter `vX.Y.Z`, then open a `release-train` backmerge PR to return version bumps and any self-healing fixes to trunk (stop for human resolution only on merge conflicts).

2. Generate `SHA256SUMS.txt` (`shasum -a 256`), and either wait for the existing tag-triggered CI release workflow (`CI_CREATES_RELEASE=true`) to publish and upload checksums, or create a `--draft` GitHub Release (`--verify-tag --generate-notes`), verify all assets are attached, and publish with `gh release edit vX.Y.Z --draft=false` (`--latest=false` for `-alpha`/`-beta`/`-rc` prereleases).

3. Clear `RELEASE_FREEZE_TAG` if `--freeze-main` was used, and report the live GitHub Release summary plus the one-line command to prune the transient `release/vX.Y.Z` Worktree.

## Gotchas

- **Sync version manifests before compiling `.dmg` or binaries**: `verify-dmg` mounts `.dmg` bundles and inspects `Info.plist` `CFBundleShortVersionString`; building before `sync-version` will fail version parity checks.
- **Never duplicate screenshots across scenarios**: `verify-evidence` checks PNG pixel entropy (anti-blank-screen) and SHA-256 uniqueness across all primary and persistence screenshots.
