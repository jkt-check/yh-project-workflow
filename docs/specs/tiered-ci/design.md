# Tiered CI Dual-Workflow Protocol, Attestation & Expand-Contract Lifecycle Spec (`NS-2`)

## 1. Problem Statement & Non-Negotiable Invariants

Prior workflow governance (`v3.4`) placed both fast metadata gates (`Gate 0–4b`) and heavy build/test verification (`Gate 5`) inside a single workflow `.github/workflows/agent-pr-gate.yml` subscribed to `pull_request: [opened, synchronize, reopened, ready_for_review, edited, labeled, unlabeled]`. This caused:
1. **Metadata-edit CI thrashing**: Updating a PR body (`Declared File Bounds`) or toggling a label re-ran the entire heavy `Gate 5` test suite.
2. **Flat PR verification**: Every small Ready PR targeting `main` ran full heavy CI instead of defaulting to fast Light CI and reserving Heavy CI for high-risk PRs, `merge_group`, and `push: main`.
3. **Un-audited legacy PR workflows**: Target repositories often retain separate `.github/workflows/*.yml` workflows firing full heavy suites on every `pull_request`.

**Non-negotiable GitHub Actions safety invariants**:
- A required verification workflow (`agent-pr-verify.yml`) MUST NEVER subscribe to `edited`, `labeled`, or `unlabeled` (a skipped run on the same `HEAD_SHA` overwrites a prior failure in GitHub Checks).
- Zero silent downgrades: neither stale webhook metadata, nor unconfigured/no-op/fast-only Heavy commands, nor unverified `Pending` runs, nor premature `Gate 5` removal before verified active per-repo dual-check enforcement may ever mint a passing verification token.

---

## 2. Dual-Workflow Event & Permission Contract

| Workflow File | Required Check Context | Triggers | Concurrency | Permissions |
|---|---|---|---|---|
| `.github/workflows/agent-pr-gate.yml` | `governance-and-verify` | `pull_request: [opened, synchronize, reopened, ready_for_review, edited, labeled, unlabeled]`, `merge_group` | `agent-pr-gate-${{ github.event_name }}-${{ github.event.pull_request.number \|\| github.ref }}` (`cancel-in-progress: true`) | `contents: read`, `pull-requests: read`, `actions: read` |
| `.github/workflows/agent-pr-verify.yml` | `tiered-verify` | `pull_request: [opened, synchronize, reopened, ready_for_review]`, `merge_group`, `push: { branches: [<trunk>] }` | `agent-pr-verify-${{ github.event_name }}-${{ github.event.pull_request.number \|\| github.ref }}` (`cancel-in-progress: true`) | `contents: read`, `pull-requests: read` |

All token scopes remain strictly **read-only** (compatible with fork PRs and least-privilege policies).

---

## 3. Shared Controlled GitHub API Client & Error Contract (`[C3]`)

Both `agent-pr-gate.yml` (`Gate 4c`) and `agent-pr-verify.yml` (`Resolve Verification Tier`) MUST invoke the **exact same single-source GitHub REST client & error classifier** compiled by `scripts/yh-wf.py` (embedded verbatim in both workflows; verified byte-identical by `scripts/verify-playbooks.py`).

### 3.1 Covered Read-Only Endpoints & Strict Response Schemas
1. **Live PR Metadata** (used by both `agent-pr-verify.yml` and `Gate 4c`):
   `GET /repos/${GITHUB_REPOSITORY}/pulls/${PR_NUMBER}`
   Required strict JSON fields (missing, null, or wrong-type fails closed):
   - `head.sha`: 40-char lowercase hex string
   - `base.ref`: non-empty string
   - `base.sha`: 40-char lowercase hex string
   - `draft`: strict JSON boolean (`true` / `false`)
   - `labels`: JSON array where every element is an object with non-empty string `name`
2. **Candidate Verify Workflow Runs** (used by `Gate 4c`):
   `GET /repos/${GITHUB_REPOSITORY}/actions/runs?head_sha=${LIVE_HEAD_SHA}&event=pull_request&per_page=100`
   - Required strict JSON fields: non-negative integer `total_count`, array `workflow_runs` where each entry has integer `id`, integer `run_attempt >= 1`, string `path`, string `status`, nullable string `conclusion`, string `head_sha`.
   - **Pagination contract**: If `total_count > len(workflow_runs)`, paginate up to `3` pages (`300` runs max). If `total_count > 300` and no matching `agent-pr-verify.yml` run for `(repo, pr, head)` was resolved in pages 1–3, emit `PAGINATION_TRUNCATED` and **fail closed (`exit 1`)** (never treat truncated listing as "no run" or silently fall back).
3. **Attempt-Scoped Jobs & Steps** (used by `Gate 4c`):
   `GET /repos/${GITHUB_REPOSITORY}/actions/runs/${RUN_ID}/attempts/${RUN_ATTEMPT}/jobs?per_page=100`
   - Required strict JSON fields: non-negative integer `total_count`, array `jobs` where each entry has string `name`, string `status`, nullable string `conclusion`, array `steps` (each having string `name`, string `status`, nullable string `conclusion`).
   - Paginate up to `3` pages if `total_count > len(jobs)`; fail closed on truncation (`PAGINATION_TRUNCATED`).

### 3.2 Unified Timeout, Retry, Cancellation & Error Classification Table
Applied identically to **all 3 endpoints** (`pulls/{N}`, `actions/runs`, `actions/runs/{id}/attempts/{attempt}/jobs`):
- Per-request connect timeout `5s`, max request timeout `10s`.
- Maximum `3` attempts with bounded backoff (`2s`, `4s`); total budget `<= 35s` per API operation.
- Signal handling: `SIGTERM` / `SIGINT` immediately abort in-flight waits/retries and propagate cancellation exit code (`143` / `130`).

| Outcome Code | Applicable Endpoints & Trigger Condition | Retry Policy | Final Action & Exit Code |
|---|---|---|---|
| `OK_LIVE` | `pulls/{N}`: HTTP 200, valid schema, `live.head.sha == event.head.sha` | None | Emit normalized live metadata -> `exit 0` |
| `OK_DATA` | `actions/runs` or `attempts/{attempt}/jobs`: HTTP 200, valid schema, un-truncated | None | Proceed to state evaluation -> `exit 0` |
| `SUPERSEDED` | `pulls/{N}`: HTTP 200, valid schema, `live.head.sha != event.head.sha` | None | Emit diagnostic warning -> **fail closed `exit 1`** so obsolete SHA never mints a fresh pass |
| `AUTH_FORBIDDEN` | Any endpoint: missing `GITHUB_TOKEN`, HTTP `401`, or HTTP `403` (non-ratelimit) | None | Emit explicit permission error -> **fail closed `exit 1`** |
| `RATE_LIMITED` | Any endpoint: HTTP `429` or HTTP `403` with `x-ratelimit-remaining: 0` | Retry within `35s` budget honoring capped `Retry-After` | Budget exhausted -> **fail closed `exit 1`** |
| `TRANSIENT_ERROR` | Any endpoint: HTTP `5xx`, DNS/TCP error, timeout | Up to `3` attempts within `35s` budget | Retries exhausted -> **fail closed `exit 1`** |
| `ATTEMPT_JOBS_MISSING` | `attempts/{attempt}/jobs`: HTTP `404`, OR `tiered-verify` job absent on a `completed` run | Retry once after `2s` ONLY if `run.status != "completed"` (eventual consistency); no retry if `completed` | Persist -> **fail closed `exit 1`** |
| `PAGINATION_TRUNCATED` | `actions/runs` or `attempts/{attempt}/jobs`: `total_count` exceeds 3-page cap without resolution | None | Emit truncation error -> **fail closed `exit 1`** |
| `MALFORMED_RESPONSE` | Any endpoint: invalid JSON, missing/null/wrong-type required fields | None | Emit schema validation error -> **fail closed `exit 1`** |

**Zero fallback invariants**:
1. Neither `agent-pr-verify.yml` nor `Gate 4c` may fall back to stale webhook `github.event.pull_request.*` when live metadata freshness cannot be proven.
2. When evaluating the newest candidate `agent-pr-verify.yml` run for `(repo, pr, head_sha)`, if its `attempts/{run_attempt}/jobs` call returns `ATTEMPT_JOBS_MISSING` (`404`), `AUTH_FORBIDDEN`, `RATE_LIMITED`, `TRANSIENT_ERROR`, `PAGINATION_TRUNCATED`, or `MALFORMED_RESPONSE`, `Gate 4c` **MUST FAIL CLOSED (`exit 1`)** and is **STRICTLY FORBIDDEN** from silently falling back to an older completed successful run!
3. Offline unit tests MUST exercise the exact HTTP client against a local mock HTTP server / injected test transport inside temporary test harnesses only — **zero** production bypass/mock environment variables are permitted in workflow files.

---

## 4. Single-Source Tier Classification Engine (`[C4]`, `[N1]`)

### 4.1 Closed `Tier` Enum & Strict Total Order
```
skip (0) < docs-skip (1) < light (2) < heavy (3)
```
Any unrecognized tier string anywhere in router or `Gate 4c` fails closed (`exit 1`).

### 4.2 Single-Source Implementation & Parity
`scripts/yh-wf.py` contains ONE canonical tier-decision implementation (`classify_pr_tier` + its compiled inline snippet) that is generated verbatim into:
1. `.github/workflows/agent-pr-verify.yml` (`Resolve Verification Tier`),
2. `.github/workflows/agent-pr-gate.yml` (`Gate 4c`), and
3. `.github/workflows/verify.yml` (this repository's own matrix tier router, contracted in PR B2).

`scripts/verify-playbooks.py` verifies exact byte-for-byte parity of the embedded classifier block across all consumers and both root playbooks.

### 4.3 Deterministic Decision Table (First Match Wins)
Inputs: `{event_name, default_branch, base_ref, draft, labels[], changed_files[], custom_contract_bounds[], heavy_path_regex, docs_skip_exclude_regex}`.

1. **`event_name in ("push", "merge_group")`** -> **`heavy (3)`**.
2. **`base_ref != default_branch` OR `draft == true`** -> **`skip (0)`**.
3. **High-Risk PR Escalation** -> **`heavy (3)`** if ANY of:
   - Any label in `labels` matches `^(contract-spine|breaking-change|release-train|full-ci)$`; OR
   - Any file `p` in `changed_files` matches:
     - **Protected executable governance/CI paths**: `.github/**`, `scripts/local-peer-review.sh`, `scripts/release-preflight.sh`, `.contract-paths`, `.agents/skills/ship-stack/**`, `.agents/skills/ship-release/**`, `.claude/commands/ship-stack.md`, `.claude/commands/ship-release.md`; OR
     - **Exact Gate 4b contract/schema/IDL/IPC patterns** (100% shared table with Gate 4b: excluding docs/tests, matching `migrations/`, `alembic/versions/`, `schema.prisma`, `schema.sql`, `drizzle/*schema.(ts|js)`, `(db|database|sql)/schema.(sql|rb|ts|go|rs)`, `*.proto`, `proto/`, `*.graphql`, `*.gql`, `openapi.(yml|yaml|json)`, `swagger.(yml|yaml|json)`, `openapi/`, `(contracts|api-contracts|shared-types|ipc-contracts)/`, `src-tauri/(capabilities|permissions)/`, plus every valid custom path entry parsed from `.contract-paths`); OR
     - **`HEAVY_PATH_REGEX`** (optional compiled ERE regex, validated non-empty and free of control chars/newlines).
4. **Pure Documentation Fast Skip (`[N1]` narrowed — zero `*.txt` or arbitrary `docs/*` script leak)** -> **`docs-skip (1)`** if ALL hold:
   - `len(changed_files) > 0` (empty diff fails safe to `light`); AND
   - Every `p` in `changed_files` matches strictly:
     `(^|/)(LICENSE|COPYING|NOTICE)(\.(md|rst|txt))?$|\.(md|mdx|rst)$|^\.(gitignore|editorconfig|gitattributes)$`
     (**Explicitly excluded from `docs-skip`**: `*.txt` build/dependency manifests such as `CMakeLists.txt`, `requirements.txt`, `requirements-dev.txt`, `constraints.txt`, and any non-doc executable/config file placed inside `docs/` such as `docs/build.sh` or `docs/schema.json` — all route to `light` or `heavy`!); AND
   - **No** `p` in `changed_files` matches `DOCS_SKIP_EXCLUDE_REGEX` (when non-empty).
5. **Default Normal Ready PR** -> **`light (2)`**.

### 4.4 Source-Repository Executable Markdown & Compiler Protection
When `yh-wf.py` targets the `yh-project-workflow` source repository (`--allow-self-dogfood`):
- `HEAVY_PATH_REGEX` MUST forcibly include:
  - `MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md`
  - `ORCA_FLEET_GOVERNANCE_PLAYBOOK.md`
  - `skills/yh-workflow-bootstrap/references/MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md`
  - `skills/yh-workflow-bootstrap/references/ORCA_FLEET_GOVERNANCE_PLAYBOOK.md`
  - `scripts/yh-wf.py`
  - `skills/yh-workflow-bootstrap/scripts/yh-wf.py`
  - `scripts/verify-playbooks.py`
- `DOCS_SKIP_EXCLUDE_REGEX` MUST exclude `skills/.*\.md$` and `.claude-plugin/.*` / `plugins/.*` so skill & plugin edits run at least `light` (`--fast`), while pure non-executable docs (`README.md`, `docs/agent-playbooks/*.md`) safely route to `docs-skip`.

---

## 5. Verification Attestation Credential, Strict Parent Identity & `steps.tier.outputs` Contract (`[C1]`, `[C6]`)

### 5.1 Strict Tested-Tree / Parent Identity Verification (`agent-pr-verify.yml`)
On `pull_request`, GitHub Actions checks out a synthetic merge commit `refs/pull/<N>/merge`. Loose ancestry checks (`git merge-base --is-ancestor`) are **FORBIDDEN** because if old stack parent `P` and PR head `H` both forked from trunk `B`, the stale merge commit `M = merge(P, H)` still has both `B` and `H` as ancestors while secretly containing `P`'s unmerged changes!

Therefore, after `Resolve Verification Tier` obtains `OK_LIVE` (`LIVE_HEAD_SHA`, `LIVE_BASE_REF`, `LIVE_BASE_SHA`):
1. Fetch `origin "${LIVE_BASE_SHA}"` (fallback `origin "${LIVE_BASE_REF}"`) and `origin "${LIVE_HEAD_SHA}"`.
2. Inspect exact checked-out commit identity:
   `TESTED_SHA="$(git rev-parse HEAD)"`
   `read -r _ P1 P2 P_EXTRA <<< "$(git rev-list --parents -n 1 HEAD)"`
3. Enforce **strict closed-form tree identity** (when `tier != 'skip'`):
   - **Mode `merge` (2-parent synthetic merge commit: `-n "$P1" && -n "$P2" && -z "$P_EXTRA"`)**:
     Valid **IFF `P1 == LIVE_BASE_SHA` AND `P2 == LIVE_HEAD_SHA`**! (Any mismatch — such as `P1 == P != LIVE_BASE_SHA` after retargeting from `P` to `B` — **FAILS CLOSED `exit 1`** immediately!)
   - **Mode `head` (direct PR head checkout: `TESTED_SHA == LIVE_HEAD_SHA` and `TESTED_SHA` is NOT a foreign synthetic merge)**:
     Valid **IFF `TESTED_SHA == LIVE_HEAD_SHA` AND `git merge-base --is-ancestor "${LIVE_BASE_SHA}" "${LIVE_HEAD_SHA}"`**! (When `LIVE_HEAD_SHA` itself already descends from `LIVE_BASE_SHA`, testing `LIVE_HEAD_SHA` directly contains zero foreign branch commits.)
   - **Any other shape** (octopus merge, stale base parent, detached unrelated commit): **FAIL CLOSED (`exit 1`)** instructing operator to sync/update branch (`gh pr update-branch` / `gh stack sync`).
4. Compute exact diff range outputs on step `id: tier`:
   - `base`: `git merge-base "${LIVE_BASE_SHA}" "${LIVE_HEAD_SHA}"` on `pull_request`; `merge_group.base_sha` on `merge_group`; `github.event.before` (fallback `HEAD~1`) on `push` (100% semantically identical to legacy `steps.shas.outputs.base`).
   - `head`: `LIVE_HEAD_SHA` on `pull_request`; `merge_group.head_sha` on `merge_group`; `github.sha` on `push` (100% semantically identical to legacy `steps.shas.outputs.head`).
   - `tier`: `skip | docs-skip | light | heavy`
   - `pr_number`, `base_ref`, `base_sha`, `head_sha`, `tested_sha`, `tested_mode` (`merge` | `head`), `p1` (`$P1` in `merge` mode else `none`), `p2` (`$P2` in `merge` mode else `none`).

### 5.2 Machine-Readable Verification Attestation Step (Bound to Exact Attempt)
Right after `Resolve Verification Tier` succeeds (and BEFORE optional migrated User Setup steps and `Tier: *` steps), `agent-pr-verify.yml` executes a 0-second attestation step encoding the complete binding credential:
```yaml
- name: "Verify Attestation [repo=${{ github.repository }} pr=${{ steps.tier.outputs.pr_number }} head=${{ steps.tier.outputs.head_sha }} base=${{ steps.tier.outputs.base_ref }} basesha=${{ steps.tier.outputs.base_sha }} tested=${{ steps.tier.outputs.tested_sha }} mode=${{ steps.tier.outputs.tested_mode }} p1=${{ steps.tier.outputs.p1 }} p2=${{ steps.tier.outputs.p2 }} wf=.github/workflows/agent-pr-verify.yml run=${{ github.run_id }} attempt=${{ github.run_attempt }} tier=${{ steps.tier.outputs.tier }}]"
  if: steps.tier.outputs.tier != ''
  run: echo "Attested tier=${{ steps.tier.outputs.tier }}"
```
Followed by (optional migrated User Setup steps, guarded by `steps.tier.outputs.tier == 'light' || steps.tier.outputs.tier == 'heavy'`) and the 4 mutually exclusive execution steps with exact canonical names:
- `Tier: skip — Non-bottom Stack or Draft PR (Deferred)` (`if: steps.tier.outputs.tier == 'skip'`)
- `Tier: docs-skip — Pure Documentation Change` (`if: steps.tier.outputs.tier == 'docs-skip'`)
- `Tier: light — Fast Lint, Typecheck and Affected Unit Tests` (`if: steps.tier.outputs.tier == 'light'`)
- `Tier: heavy — Full Build, Integration and E2E Suite` (`if: steps.tier.outputs.tier == 'heavy'`)

---

## 6. `Gate 4c` Anti-Bypass State Machine & Recovery Protocol (`[C1]`, `[C2]`, `[C3]`)

`Gate 4c` runs inside `agent-pr-gate.yml` on `github.event_name == 'pull_request'` immediately after `Gate 4b`:

### 6.1 Exact Attempt-Scoped Verification Procedure
1. Resolve live PR metadata via shared `[C3]` client (`OK_LIVE` required; `SUPERSEDED` or API error -> `exit 1`).
2. Compute `REQUIRED_TIER` (`skip|docs-skip|light|heavy`) via shared `[C4]` classifier.
3. If `REQUIRED_TIER == 'skip'` (`live.base_ref != default_branch` or `live.draft == true`): emit `Satisfied (skip)` and `exit 0`.
4. Query candidate runs via shared `[C3]` `actions/runs` client, filtered strictly to `path == ".github/workflows/agent-pr-verify.yml"` and sorted newest-first (`id` descending).
5. Inspect the **newest** matching run for this PR/head via the attempt-specific endpoint `GET .../actions/runs/${RUN_ID}/attempts/${RUN_ATTEMPT}/jobs` (shared `[C3]` client — **strictly forbidden** from falling back to an older successful run on API error or attempt failure!).
   - Note on cross-PR same-SHA isolation (`[C1]`): Because `actions/runs?head_sha=...` can return runs belonging to a DIFFERENT PR sharing the same commit SHA, `Gate 4c` inspects candidate runs (newest first, up to 10) and **skips only runs whose completed `Verify Attestation` explicitly proves `pr != PR_NUMBER`** (different PR); for the newest run belonging to `PR_NUMBER` (or an active un-attested run whose `pull_requests` array references `PR_NUMBER`), any attempt failure or API error terminates evaluation immediately (no fallback to older runs of `PR_NUMBER`!).
6. Verify EVERY bound field on `Verify Attestation [...]` (must have `conclusion == "success"`):
   - `repo == GITHUB_REPOSITORY`
   - `pr == PR_NUMBER`
   - `head == LIVE_HEAD_SHA`
   - `base == LIVE_BASE_REF`
   - `basesha == LIVE_BASE_SHA`
   - `wf == ".github/workflows/agent-pr-verify.yml"`
   - `run == str(run.id)` AND `attempt == str(run.run_attempt)`
   - **Strict tree identity cross-check (`[C1]`)**:
     - If `mode == "merge"`: MUST satisfy `p1 == LIVE_BASE_SHA` AND `p2 == LIVE_HEAD_SHA` AND (`tested` resolved locally or via `git fetch origin "+refs/pull/${PR_NUMBER}/merge:refs/remotes/origin/pr-merge"` has exact `git rev-list --parents -n 1 "${tested}"` == `"${tested} ${LIVE_BASE_SHA} ${LIVE_HEAD_SHA}"` — failing closed if `tested` cannot be verified!).
     - If `mode == "head"`: MUST satisfy `tested == LIVE_HEAD_SHA` AND `p1 == "none"` AND `p2 == "none"` AND `git merge-base --is-ancestor "${LIVE_BASE_SHA}" "${LIVE_HEAD_SHA}"`.
     - Any other `mode` or mismatch -> **`Insufficient` (fail closed `exit 1`)**!

### 6.2 Exhaustive Five-State Machine (`Pending | Satisfied | Insufficient | Failed | Superseded`)
Every possible job/step snapshot maps to **exactly one** state (zero unmapped windows!):

| State | Exact Condition (Mutually Exclusive & Collectively Exhaustive) | `Gate 4c` Behavior |
|---|---|---|
| **`Superseded`** | Live PR API returns `live.head.sha != event.head.sha` | **FAIL CLOSED (`exit 1`)** |
| **`Failed`** | Newest matching run/attempt for `(PR, head)` has `run.conclusion in ("failure", "cancelled", "timed_out", "action_required")`, OR `run.status == "completed"` with missing/malformed `Verify Attestation` or failed/cancelled/skipped matching `Tier: <attested_tier>` step, OR `in_progress` with matching `Tier: <attested_tier>` step already `failure`/`cancelled`/`timed_out`/`skipped` | **FAIL CLOSED (`exit 1`)** (blocks old-attempt-success / new-attempt-failure bypass!) |
| **`Insufficient`** | Newest matching run/attempt stamped valid `Verify Attestation` (`conclusion == "success"`), AND EITHER `tier_rank < required_rank` OR bound `(base, basesha, mode, p1, p2, tested)` fails strict Section 6.1 match (e.g., stack retargeted `P -> B`, `main` moved, or `full-ci`/`contract-spine` added) | **FAIL CLOSED (`exit 1`)** with exact recovery command |
| **`Satisfied`** | Newest matching run/attempt passes ALL Section 6.1 binding + tree-identity checks with `tier_rank >= required_rank` AND matching `Tier: <attested_tier> — ...` step satisfies EITHER: (a) `run.status == "completed" && run.conclusion == "success" && tier_step.conclusion == "success"`; **OR** (b) `run.status == "in_progress" && tier_step.status == "in_progress"` (and no other `Tier:*` step ran — Ruleset enforces final `tiered-verify` job completion before merge!) | **PASS (`exit 0`)**! Pure PR body edits (`gh pr edit`) immediately hit (a) and pass in ~15s with zero test re-runs! |
| **`Pending`** | All remaining non-terminal states: (i) no run registered yet immediately after a verify-triggering event; (ii) run is `queued`/`in_progress` and `Verify Attestation` has NOT succeeded yet; **OR (iii) `[C2]` setup window**: `Verify Attestation` succeeded with `tier_rank >= required_rank` and valid tree identity, while migrated User Setup steps are still executing so the matching `Tier: <attested_tier>` step is still `status == "queued"`! | **NEVER pass on `Pending`!** On verify-triggering events (`opened`, `synchronize`, `reopened`, `ready_for_review`), poll every `5s` up to `120s` until transitioning into `Satisfied`, `Insufficient`, or `Failed`; timeout -> **FAIL CLOSED (`exit 1`)**. On non-verify-triggering events (`edited`, `labeled`, `unlabeled`): if state is `Pending` (iii) (valid attested setup window already in progress), poll boundedly up to `60s` for `Tier: <attested_tier>` to enter `in_progress`/`success`; for `Pending` (i)/(ii) or timeout -> **FAIL CLOSED (`exit 1`)**! |

### 6.3 Deterministic Recovery & `.github/workflows/verify.yml` Dual-Version Matrix Escalation (`[C2]`)
1. **Standard single-step recovery (recommended for retarget & label escalation)**: Run `gh pr update-branch` / `gh stack sync` (or `git commit --allow-empty -m "ci: escalate to full-ci" && git push`). Fires `synchronize` with a fresh merge commit across `agent-pr-verify.yml`, `agent-pr-gate.yml`, AND `.github/workflows/verify.yml` -> all checks converge to green.
2. **Commit-free rerun recovery (only when `LIVE_BASE_SHA` has not moved)**: Run `gh run rerun <VERIFY_RUN_ID>` (re-runs with `run_attempt + 1`, reads live labels, upgrades to `tier=heavy`), wait for `Tier: heavy` start/completion, then run `gh run rerun <GATE_RUN_ID>` (re-verifies `run_attempt + 1` -> `Satisfied` green); on `yh-project-workflow`, also rerun `verify.yml` if escalated to `heavy`. `Gate 4c` prints exact `<VERIFY_RUN_ID>` and `<GATE_RUN_ID>` commands on failure (keeping tokens read-only `actions: read`).
3. **`.github/workflows/verify.yml` Dual-Version Matrix Escalation Path (PR B2)**:
   - Explicit trigger contract:
     ```yaml
     on:
       push:
         branches: [main]
         tags: ['v*']
       merge_group:
       pull_request:
         types: [opened, synchronize, reopened, ready_for_review]
     ```
     (`ready_for_review` explicitly included so Draft -> Ready transitions NEVER retain a stale `skip` result!)
   - Fast `tier` pre-job invokes the **exact same `[C3]` live metadata + `[C4]` canonical tier classifier**:
     - `push: main`, `tags: v*`, `merge_group`, OR `pull_request` `tier=heavy` (including `full-ci`, root playbooks/mirrors, `scripts/yh-wf.py`, `scripts/verify-playbooks.py`, `.github/`) -> runs full `(ubuntu-24.04 Py3.9 + ubuntu-latest Py3.12)` matrix (`python3 scripts/verify-playbooks.py`).
     - `pull_request` `tier=light` -> runs single fast job (`Py3.12`, `python3 scripts/verify-playbooks.py --fast`).
     - `pull_request` `tier=skip` / `docs-skip` -> exits `0` immediately (0 matrix minutes).
   - Concurrency: `group: verify-${{ github.event_name }}-${{ github.event.pull_request.number || github.ref }}`, `cancel-in-progress: ${{ github.event_name != 'push' || !startsWith(github.ref, 'refs/tags/') }}`.

---

## 7. Compiler Command Resolution, Lossless YAML Migration & Atomic Persistence (`[C5]`, `[C6]`)

### 7.1 Unified Command & Regex Resolution Rules (`[C5]`)
All CLI command overrides (`--verify-cmd`, `--full-verify-cmd`, `--light-verify-cmd`, `--heavy-verify-cmd`, `--gate5-cmd`) and persisted command candidates undergo:
1. **Empty/whitespace rejection**: Passing `""` or whitespace-only to ANY command flag fails closed (`exit 1`).
2. **Explicit flag conflict rules**:
   - `--heavy-verify-cmd` and `--gate5-cmd` are aliases: passing BOTH with different non-empty values **FAILS CLOSED (`exit 1`)**.
   - Precedence among explicit heavy flags: `--heavy-verify-cmd` (== `--gate5-cmd` alias) > `--full-verify-cmd`.
3. **Unified Heavy Candidate Validator `validate_heavy_verify_cmd(cmd, source)`** applied to **ALL** Heavy candidate sources (CLI flags, existing `Tier: heavy`, legacy `Gate 5`, existing `DEFAULT_VERIFY_CMD`, auto-inferred command):
   - Must pass `check_bash_command_syntax_err()` (valid Bash syntax + executable tokens).
   - Must NOT be a no-op / placeholder (`is_noop_verify_cmd`: rejects bare `true`, `:`, `exit 0`, bare `echo ...` without any real build/test command, or uninitialized playbook template stub).
   - Must NOT be a fast-only command (`is_fast_only_verify_cmd`: detects explicit fast-only invocations such as `--fast`, `FAST_ONLY=1`, `test:fast`, `verify:fast`, `lint-only` without a full suite command!). **Applies uniformly regardless of source** — including when a repo only has a fast `DEFAULT_VERIFY_CMD` (e.g. `python3 scripts/verify-playbooks.py --fast`) OR a legacy `Gate 5` block running only `--fast`! Any rejected Heavy candidate fails closed (`exit 1`) instructing the user to supply a real full command via `--heavy-verify-cmd` or `--full-verify-cmd`.
4. **Complete `heavy_verify_cmd` Precedence Chain** (first present candidate is validated; an explicit CLI flag that fails validation aborts immediately without silently falling back!):
   1. `--heavy-verify-cmd` / `--gate5-cmd`
   2. `--full-verify-cmd`
   3. Existing customized (non-stub) `Tier: heavy` `run:` block in `.github/workflows/agent-pr-verify.yml`
   4. Existing customized (non-stub) `Gate 5` `run:` block in `.github/workflows/agent-pr-gate.yml`
   5. Existing `DEFAULT_VERIFY_CMD` / `--verify-cmd` / auto-inferred full verify command (ONLY if passing `validate_heavy_verify_cmd()`)
   6. If NO valid Heavy command exists: **FAIL CLOSED (`exit 1`)** refusing to mint a fake passing Heavy Verify step! (With explicit `--allow-unconfigured-verify` for brand-new empty repos before tests exist, emits an explicit fail-closed stub `echo "ERROR: configure Heavy Verify command" >&2; exit 1` — NEVER `true`!).
5. **Complete `light_verify_cmd` Precedence Chain**:
   1. `--light-verify-cmd` (validated non-empty, valid Bash, non-noop)
   2. Existing customized (non-stub) `Tier: light` `run:` block in `.github/workflows/agent-pr-verify.yml`
   3. `--verify-cmd` / existing `DEFAULT_VERIFY_CMD` (if valid non-noop)
   4. Safe fallback to resolved `heavy_verify_cmd` (never empty, never `true`).
6. **`DOCS_SKIP_EXCLUDE_REGEX` & `HEAVY_PATH_REGEX` Persistence**:
   - Validated via Python `re.compile()` and rejected if containing NUL/CR/LF or unsafe control characters.
   - When CLI flag is omitted (`None`), existing configured values in `.github/workflows/agent-pr-verify.yml` (or `agent-pr-gate.yml`) are extracted and preserved identically across repeated `apply` runs. Explicit `--docs-skip-exclude ""` or `--heavy-path-regex ""` clears the regex (except source-repo mandatory `HEAVY_PATH_REGEX` under `--allow-self-dogfood`).

### 7.2 Five-Bucket YAML Ownership, Lossless Gate 5 Attribute Migration & Atomic Rollback (`[C6]`)
Implemented as a clean, unit-tested subsystem BEFORE `apply` cutover:

1. **Five-Bucket Step Ownership Classification** in `agent-pr-gate.yml` (`governance-and-verify` job), parsed via YAML AST (`PyYAML` with Ruby `YAML` fallback; if neither parser can safely parse flow/malformed YAML, **fail-closed verbatim preservation** of the existing workflow + explicit warning, NEVER silently dropping steps or duplicating gates!):
   - **Bucket 1 — Managed Governance Steps**: Checkout, `Resolve True Merge-Base and Head SHAs`, `Gate 0`, `Gate 1`, `Gate 2`, `Gate 3`, `Gate 4`, `Gate 4b`, **`Gate 4c`** (explicitly recognized by canonical `Gate 4c` prefix so repeated B1 `apply` NEVER treats `Gate 4c` as user setup and NEVER duplicates `Gate 4c`!).
   - **Bucket 2 — User Setup Steps**: Non-managed steps positioned between managed gates (`Gate 4b`/`Gate 4c`) and `Gate 5` (e.g., `actions/setup-node`, `actions/setup-python`, `actions/cache`).
   - **Bucket 3 — Legacy Gate 5 Step**: Recognized by canonical `Gate 5` step name pattern.
   - **Bucket 4 — User Post-Verify Steps**: Non-managed steps positioned after `Gate 5`.
   - **Bucket 5 — Independent Sibling Jobs**: Any job under `jobs:` other than `governance-and-verify` (always preserved intact!).
2. **Lossless Migration of Bucket 2, Bucket 3 (`Gate 5`), and Bucket 4 into `agent-pr-verify.yml`**:
   - **Bucket 2 (User Setup) & Bucket 4 (User Post-Verify)**: Copied into `agent-pr-verify.yml` (Bucket 2 before `Tier: light`/`Tier: heavy`, Bucket 4 after `Tier: heavy`), rewriting:
     - `steps.shas.outputs.run_gate5 == 'true'` -> `(steps.tier.outputs.tier == 'light' || steps.tier.outputs.tier == 'heavy')`
     - `steps.shas.outputs.base` -> `steps.tier.outputs.base`
     - `steps.shas.outputs.head` -> `steps.tier.outputs.head`
     preserving all user `if:`, `env:`, `with:`, `id:`, `working-directory:`, `shell:`, `timeout-minutes:`, `continue-on-error:` attributes!
   - **Bucket 3 (`Gate 5` -> `Tier: heavy` full-attribute preservation with fail-closed `continue-on-error` guard)**:
     - Preserves `Gate 5`'s own user `if:` (stripping `steps.shas.outputs.run_gate5 == 'true'` and merging with `steps.tier.outputs.tier == 'heavy' && (<user_if>)` via YAML AST), `env:` (including YAML anchors `&anchor`!), `working-directory:`, `shell:`, `timeout-minutes:`, `id:`, `uses:`/`with:` (if composite action), and `run:` (remapping `steps.shas.outputs.base/head` -> `steps.tier.outputs.base/head` and keeping `BASE_SHA` / `HEAD_SHA` env vars populated!).
     - **`continue-on-error` fail-closed guard (`[C6]`)**: Because `Gate 4c` permits `Satisfied` while `Tier: heavy` executes and relies on `tiered-verify` job failure when tests fail, a `Tier: heavy` (or `Tier: light`) step carrying `continue-on-error: true` or any non-literal-`false` expression would allow failing tests to exit with `conclusion == "success"` (creating a false double-green). Therefore, if legacy `Gate 5` declares `continue-on-error` with any value other than literal `false`, **`yh-wf.py` FAILS CLOSED** — refusing migration/contraction, preserving the existing workflow verbatim, and instructing the operator to remove `continue-on-error` before adopting Tiered Verify!
     - **Anchor & non-canonical safety check**: If a YAML anchor `&a` is defined on `Gate 5` or Bucket 2 and referenced via `*a` inside Bucket 4, all steps sharing that anchor scope migrate together intact; if an anchor is shared between Bucket 1 (managed gates) and Bucket 2/3/4, or if `Gate 5`'s custom `if:` / flow syntax cannot be merged losslessly by AST, **`yh-wf.py` FAILS CLOSED** (refuses cutover/mutation, preserves existing workflow verbatim, and emits an explicit diagnostic warning!).
   - On repeated `apply`, existing user setup/post steps and customized `Tier: light`/`Tier: heavy` blocks in `agent-pr-verify.yml` are preserved idempotently (zero duplication!).
3. **Atomic Multi-File Preflight, Write & Rollback**:
   - All target files (`agent-pr-gate.yml`, `agent-pr-verify.yml`, and all other managed files) are rendered and preflight-validated (YAML syntax + symlink-escape checks) in memory BEFORE writing ANY byte to disk.
   - Before replacing any file, `yh-wf.py` snapshots `(path, existed, original_bytes, original_mode)`. Writes use atomic temp-file + `os.replace` in the target directory. If ANY write fails mid-flight (e.g., `OSError`), a rollback handler restores every previously modified file to its exact pre-apply bytes/mode and unlinks newly created files.

### 7.3 `yh-wf.py inspect` `legacy_ci_audit` Schema
Top-level key `"legacy_ci_audit"` added to `inspect` JSON output (excluding `agent-pr-gate.yml` and `agent-pr-verify.yml`):
```json
{
  "workflows": [
    {
      "file": ".github/workflows/ci.yml",
      "triggers_pull_request": true,
      "has_paths_filter": false,
      "has_cancel_in_progress": false,
      "parse_status": "ok",
      "risk_flag": "unfiltered_pr_ci"
    }
  ],
  "unfiltered_pr_ci_count": 1
}
```
- `risk_flag` enum: `"none"` | `"unfiltered_pr_ci"` | `"parse_error"` (unparseable YAML surfaces explicitly instead of silently marked safe).
- Consumer compatibility helper `summarize_legacy_ci_audit(payload)` handles missing `legacy_ci_audit` key, missing optional fields per workflow entry, and unknown future `risk_flag` / `parse_status` enum strings gracefully (treating unknown `risk_flag` values as conservative non-safe `"unknown_risk"` rather than crashing or silently marking `"none"`!).

---

## 8. Per-Repository Expand-Contract Lifecycle Barrier (`[C7]`)

Every repository transitions strictly monotonically through 4 verifiable states with **ZERO downgrade exemptions**:

`Legacy` -> `Expanded` -> `DualEnforced` -> `Contracted`

1. **`Legacy`**: Only `agent-pr-gate.yml` (with `Gate 5`) exists; `agent-pr-verify.yml` absent.
2. **`Expanded` (default safe state of `yh-wf.py apply`)**:
   - Writes `agent-pr-verify.yml` (`tiered-verify`) AND updates `agent-pr-gate.yml` with `Gate 4c` **while retaining legacy `Gate 5`**.
   - Direct upgrade from v3.x -> latest ALWAYS lands in `Expanded` first (zero protection gap!).
3. **`DualEnforced` (enforced in Section `4.3` bootstrap/upgrade script)**:
   - Adds label `full-ci` (`d93f0b`) alongside the 10 existing labels (11 total).
   - Stages `.github/workflows/agent-pr-verify.yml` alongside `.github/workflows/agent-pr-gate.yml`.
   - Polls `statusCheckRollup` strictly bound to `EXPECTED_HEAD_SHA` until **BOTH** `governance-and-verify` AND `tiered-verify` conclude `SUCCESS` (ignoring checks from older SHAs or cancelled runs!).
   - Merges the PR via **`gh pr merge "$PR_URL" --squash --match-head-commit "$EXPECTED_HEAD_SHA"`** so a concurrent push cannot slip past verified checks.
   - Updates `main-solo-rolling-stack-protection` Ruleset to require BOTH `[{"context": "governance-and-verify"}, {"context": "tiered-verify"}]`, then **reads back `GET repos/{nwo}/rulesets/{id}`** (or classic branch protection `repos/{nwo}/branches/{trunk}/protection/required_status_checks`) verifying BOTH contexts are actively enforced on `~DEFAULT_BRANCH`!
   - **No weakening exemption**: If Rulesets API returns HTTP 403 (e.g., GitHub Free private repository without branch-protection/Ruleset support) or readback does not confirm BOTH checks actively enforced, the repository **MUST REMAIN IN `Expanded`** (retaining `Gate 5` inside `agent-pr-gate.yml`). No CLI override flag exists to waive dual-check enforcement!
4. **`Contracted` (removing legacy `Gate 5` from `agent-pr-gate.yml`)**:
   - `yh-wf.py apply --contract-gate5` transitions `Expanded -> Contracted` **ONLY WHEN ALL hold**:
     1. Valid non-noop, non-fast-only `agent-pr-verify.yml` exists on trunk (already deployed, not a direct v3.x jump!) AND is valid in the current apply transaction; AND
     2. Lossless YAML migration succeeds (zero unmergeable anchors/flow syntax and zero `continue-on-error` on `Gate 5`); AND
     3. Active remote dual-check enforcement (`governance-and-verify` + `tiered-verify` required on `trunk`) is verified via live readback (`gh api` Rulesets / branch-protection API — or deterministic read-only JSON fixture `--enforcement-snapshot <path>` strictly inside isolated unit tests!).
   - **Clear Boundary Between Read-Only Offline `--dry-run` vs Real Mutating `apply` on an Already-`Contracted` Repo (`[C7]`)**:
     - Detects current `Contracted` state on disk (`agent-pr-verify.yml` present + `agent-pr-gate.yml` has no `Gate 5`).
     - **Read-only zero-drift check (`apply --dry-run` without `--contract-gate5`)**: Never writes to disk; supports offline execution (such as `scripts/verify-playbooks.py:594-615, 8223-8228` running in sandboxed/unauthenticated local pre-commit or CI environments) by preserving the already-`Contracted` render shape for deterministic zero-drift verification and emitting an advisory notice `"offline dry-run: live dual-enforcement readback skipped (mutating apply still enforces live readback)"`. (If `--dry-run --contract-gate5` is invoked on a `Legacy`/`Expanded` repo, live readback or `--enforcement-snapshot` is STILL strictly required!)
     - **Real mutating `apply` (without `--dry-run`)**: MUST ALWAYS execute live `gh api` dual-enforcement readback (or test `--enforcement-snapshot`):
       - If active dual enforcement confirmed -> **preserves `Contracted`** cleanly (does NOT re-introduce `Gate 5`).
       - If readback proves dual enforcement was disabled/removed or returns HTTP 403 -> **auto-heals back to `Expanded`** (restores `Gate 5` with explicit warning) so protection is never silently lost!
       - If offline / `gh` unauthenticated so readback cannot execute -> **FAILS CLOSED (`exit 1`)** refusing unverified mutating overwrite of a `Contracted` repository.

---

## 9. Independently Mergeable PR Slices, Ownership & Wave-1 Golden Tests (`[C8]`)

### 9.1 Executable Slice Plan, File Ownership & Gate 4 LOC Budget
Gate 4 (`.github/workflows/agent-pr-gate.yml:244-250`) excludes `(^|/)tests?/` and `(^|/)test_[^/]+\.py$`, while counting BOTH `scripts/yh-wf.py` AND its byte-identical synced mirror `skills/yh-workflow-bootstrap/scripts/yh-wf.py` (which is a mandatory standalone plugin bundle copy checked by `scripts/verify-playbooks.py`). Each slice keeps **unique handwritten core logic `<= 250 LOC`** (or `<= 320 LOC` for Wave-1's isolated new subsystem; governance/compiler PRs touching `scripts/yh-wf.py` + synced mirror carry `allow-governance-edit` / `allow-large-pr` when the byte-identical mirror doubles raw git numstat, while unique core logic remains strictly bounded):

| Slice / PR | Exclusive File Ownership | Unique Core Logic Budget | Delivered & Tested Scope |
|---|---|---|---|
| **PR B1-1 (`feat/tiered-ci-contract-and-audit`)** | `docs/specs/tiered-ci/design.md`, `scripts/yh-wf.py`, `skills/yh-workflow-bootstrap/scripts/yh-wf.py`, `tests/test_tiered_ci.py`, `scripts/verify-playbooks.py` (only invoking `tests/test_tiered_ci.py`) | `<= 260` unique LOC (isolated new subsystem; `tests/test_tiered_ci.py` excluded by Gate 4) | **Wave-1 Contract, Core Library & Complete 5-Part Golden Suite**: Canonical `Tier` enum + `classify_pr_tier()` (`[C4]`, `[N1]`), shared `[C3]` GitHub REST client & error classifier + `[C1]`/`[C2]` `Gate 4c` attempt-scoped attestation evaluator, `legacy_ci_audit` in `inspect` + consumer compatibility helper, **5-bucket YAML ownership & lossless `Gate 5` migration helper (with `continue-on-error` fail-closed guard `[C6]`)**, plus runnable Wave-1 golden tests in `tests/test_tiered_ci.py` covering ALL 5 required suites (**Tier**, **REST/Attestation/Gate4c**, **`legacy_ci_audit` missing/unknown-enum**, **dual-playbook isomorphism**, and **5-bucket YAML migration/repeat-apply single-`Gate 4c` regression**). **Zero behavior change to `apply` or playbooks yet.** |
| **PR B1-2 (`feat/tiered-ci-compiler-migration`)** | `scripts/yh-wf.py`, `skills/yh-workflow-bootstrap/scripts/yh-wf.py`, `tests/test_tiered_ci.py`, `scripts/verify-playbooks.py` (synchronous legacy fixture migration!) | `<= 200` unique LOC | **Unified Command Validator (`[C5]`), Atomic Multi-File Rollback (`[C6]`) & Lifecycle Barrier (`[C7]`)**: Implements unified Heavy/Light command & regex validator (`validate_heavy_verify_cmd`, `is_noop_verify_cmd`, `is_fast_only_verify_cmd`), atomic multi-file snapshot/rollback helper, and `Legacy -> Expanded -> DualEnforced -> Contracted` verifier (including offline `--dry-run` vs mutating `apply` boundary). **Synchronously migrates legacy dummy/empty-repo fixtures in `scripts/verify-playbooks.py` (lines `3816–3827` `--verify-cmd "echo ok"`, lines `7354–7360` `--gate5-cmd "  echo step1\n  echo step2"`, line `7368` bare `r5_orca_fresh` apply, and any other bare-`echo`/empty-repo apply fixture) in this EXACT same PR** to realistic non-noop test commands (or `--allow-unconfigured-verify` for bare bootstrap checks) while retaining 100% of original migration/YAML assertions and adding explicit negative rejection assertions! |
| **PR B1-3 (`feat/tiered-ci-expand-workflows`)** | `MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md`, `ORCA_FLEET_GOVERNANCE_PLAYBOOK.md`, `skills/yh-workflow-bootstrap/references/*`, `scripts/yh-wf.py`, `skills/yh-workflow-bootstrap/scripts/yh-wf.py`, `scripts/verify-playbooks.py`, `tests/test_tiered_ci.py`, `.github/workflows/agent-pr-gate.yml`, `.github/workflows/agent-pr-verify.yml`, `skills/ship-stack/SKILL.md`, `docs/agent-playbooks/04-pr-governance-and-rework.md`, `README.md` | `<= 190` unique LOC | **Dual-Workflow Playbook Templates, `apply` Expand Wiring & Live Repo Dogfooding**: Add Section `4.2` `Gate 4c` (retaining `Gate 5`), Section `4.2b` `agent-pr-verify.yml`, Section `4.3` dual-check polling + `--match-head-commit` + Ruleset readback in both playbooks; wire `yh-wf.py apply` Expand rendering & CLI flags; evolve `scripts/verify-playbooks.py` Gate 4b/4c/5 extractors (supporting both Expanded & Contracted workflows) + end-to-end `apply` repeat-apply & rollback tests; live-dogfood `.github/workflows/agent-pr-gate.yml` (`Gate 4c` + `Gate 5`) and `.github/workflows/agent-pr-verify.yml` on THIS repo and prove `tiered-verify` GREEN on GitHub Actions! |
| **PR B2 (`feat/tiered-ci-contract-gate5`)** | `.github/workflows/agent-pr-gate.yml`, `.github/workflows/verify.yml`, `tests/test_tiered_ci.py`, `scripts/verify-playbooks.py` | `<= 150` unique LOC | **Contract Cutover, `verify.yml` Matrix Tiering, Live GitHub Actions Experiments & `NS-5` Sync**: Confirm live `DualEnforced` Ruleset readback on `jkt-check/yh-project-workflow`; transition `.github/workflows/agent-pr-gate.yml` to `Contracted` (pure ~15s Tier-0, removing legacy `Gate 5`); tier `.github/workflows/verify.yml` (with explicit `ready_for_review` trigger + Py3.9/Py3.12 heavy escalation); execute live GitHub Actions experiments (`gh pr edit` zero re-test, light/heavy/skip tiers, `push: main` heavy + cancel-in-progress); sync local `main` & global installed plugin (`NS-5`). |

### 9.2 Wave-1 Runnable Golden Test Matrix (`tests/test_tiered_ci.py`, Delivered in PR B1-1)
1. **Tier Classifier Golden Suite (`[C4]`, `[N1]`)**:
   - Positive & negative cases for `push: main`, `merge_group`, non-bottom stack (`base != main`), `draft=true`, empty diff (`light`), `README.md` (`docs-skip`), **`CMakeLists.txt` (`light`)**, **`requirements.txt` (`light`)**, **`docs/build.sh` (`light`)**, root playbooks & offline mirrors (`heavy` under source-repo `HEAVY_PATH_REGEX`), `skills/*.md` (`light` under `DOCS_SKIP_EXCLUDE_REGEX`), every Gate 4b pattern (`migrations/`, `drizzle/`, `db/schema.sql`, `*.proto`, `openapi.yaml`, `src-tauri/capabilities/`, `.contract-paths` custom bounds -> differential parity check against Gate 4b), `full-ci`/`contract-spine`/`breaking-change`/`release-train` labels (`heavy`), and unknown tier string (fail-closed `exit 1`).
2. **GitHub REST Client & `Gate 4c` Attestation Golden Suite (`[C1]`, `[C2]`, `[C3]`)**:
   - Local mock HTTP server testing all 3 endpoints (`pulls/{N}`, `actions/runs`, `actions/runs/{id}/attempts/{attempt}/jobs`) against: `200 OK_LIVE`/`OK_DATA`, `SUPERSEDED` (head drift), `401`/`403 AUTH_FORBIDDEN`, `404 ATTEMPT_JOBS_MISSING`, `429 RATE_LIMITED` (retry + budget exhaustion), `503 TRANSIENT_ERROR` (retry recovery & exhaustion), timeout, malformed JSON / null fields, pagination truncation, and **strict anti-fallback** (newest run attempt fails/404s while older run succeeded -> MUST fail closed!).
   - Attempt-scoped Jobs API golden snapshots verifying exact `Verify Attestation [...]` & `Tier: *` step names: `Satisfied` (completed & in-progress `Tier: <X>`), **`Pending` setup-window** (`Verify Attestation` succeeded while user setup runs & `Tier: <X>` is still `queued` -> never passes as `Satisfied`!), same-SHA cross-PR isolation, **strict parent identity `[C1]`** rejecting `M = merge(P, H)` when retargeted `P -> B` even though `B` and `H` are ancestors of `M`, old-attempt-success + new-attempt-failure (`Failed`), cancelled-superseded (`Failed`), `full-ci` escalation (`Insufficient`), rerun recovery (`Satisfied`), and pure PR body edit reusing completed `Satisfied` run.
3. **`legacy_ci_audit` & Consumer Compatibility Golden Suite (`[C8]`)**:
   - Missing `.github/workflows/`, filtered vs unfiltered PR workflows, string/list/dict `on:` forms, unknown trigger keys, unparseable YAML (`risk_flag="parse_error"`), plus consumer compatibility tests for missing `legacy_ci_audit` key, missing optional workflow fields, and unknown future `risk_flag` / `parse_status` enum strings.
4. **Dual-Playbook Isomorphism Golden Suite (`[C8]`)**:
   - Verifies structural & Gate-order isomorphism between `MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md` and `ORCA_FLEET_GOVERNANCE_PLAYBOOK.md` across Section `4.2` (`agent-pr-gate.yml`) and Section `4.3` (labels & Ruleset definitions), establishing the continuous dual-playbook guard from Wave-1 onward.
5. **5-Bucket YAML Migration & Idempotency Golden Suite (`[C6]`, `[C8]`)**:
   - Verifies Bucket 1–5 ownership classification, single-`Gate 4c` idempotency across repeated upgrades (explicitly proving `Gate 4c` is never duplicated into 2 copies!), lossless `Gate 5` `if:`/`env:`/`&anchor`/`working-directory:`/`shell:`/`timeout-minutes:` migration + `steps.shas.outputs` remapping, cross-bucket anchor fail-closed refusal, **`continue-on-error: true` (and non-false expression) fail-closed refusal**, and unparseable flow YAML verbatim preservation.

### 9.3 Wave-2 Runnable Golden Test Matrix (`tests/test_tiered_ci.py`, Delivered in PR B1-2 & E2E Wired in PR B1-3)
- **In PR B1-2**: Unified command & regex resolver matrix (`[C5]` — `--heavy-verify-cmd`, `--gate5-cmd`, `--full-verify-cmd`, `--light-verify-cmd`, `--verify-cmd`, conflicting aliases, empty strings, bare `true`/`:`/`echo` no-op rejection, fast-only rejection across ALL sources including `DEFAULT_VERIFY_CMD` and legacy `Gate 5`, repeated-apply regex preservation), synchronous migration of legacy `scripts/verify-playbooks.py` fixtures (`3816–3827`, `7354–7368`, etc.); atomic multi-file rollback on simulated mid-write `OSError` (`[C6]`); `Legacy -> Expanded -> DualEnforced -> Contracted` transition verifier including Ruleset 403 refusal, direct v3.x -> Contracted refusal, offline `--dry-run` vs mutating `apply` boundary, and repeated-`apply` auto-heal (`[C7]`).
- **In PR B1-3**: Playbook Gate 4b/4c/5 extractor evolution (supporting both Expanded & Contracted workflows), full `yh-wf.py apply` E2E (legacy v3.x upgrade, B1 repeat-apply producing **exactly 1** `Gate 4c`, B1 -> B2 contract transition, unparseable flow YAML verbatim preservation, mid-write rollback).
