# Golden Smoke Journeys (`yh-project-workflow`)

Permanent release-gate golden smoke journeys exercised in real CLI environments before every tag release.

### S01 — Multi-Client Plugin Manifest & Skill Spec Validation
- **Scope**: `plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `skills/*/SKILL.md`
- **Real Environment Check**: Execute `agy plugin validate --strict --json .`, `claude plugin validate .`, and `claude plugin validate .claude-plugin/plugin.json` against the exact candidate commit, verifying zero warnings, 3 skills discovered, and unified SemVer across all three manifests.
- **Boundary Check**: Verify `agy plugin validate --strict` fails closed cleanly (non-zero exit, zero panic) against a non-existent plugin path.

### S02 — Deterministic Compiler (`scripts/yh-wf.py`) Inspect, Per-Surface Skill Dedupe & Fail-Closed Guards
- **Scope**: `scripts/yh-wf.py`
- **Real Environment Check**: Execute `python3 scripts/yh-wf.py inspect --target . --flavor auto` and run `python3 scripts/yh-wf.py apply --skills-mode plugin` against an isolated temporary consumer repository under simulated Antigravity-only host plugin state, verifying `.agents/skills/` deduplication while preserving `.claude/commands/`.
- **Boundary Check**: Verify bare `apply --target .` (without `--allow-self-dogfood`) and `--skills-mode plugin` with no host plugin installed both fail closed cleanly (exit code 1, zero files written).

### S03 — Bundled Standalone Skill Compiler Parity & Tiered CI Contract Matrix
- **Scope**: `skills/yh-workflow-bootstrap/scripts/yh-wf.py`
- **Real Environment Check**: Verify byte-exact parity (`diff -q scripts/yh-wf.py skills/yh-workflow-bootstrap/scripts/yh-wf.py`), run bundled compiler `inspect`, and execute `python3 -m unittest -v tests.test_tiered_ci.TestSkillDeduplicationAndVerifyMatrixTiering` confirming Tiered CI routing, Stage 4 dynamic staging, and `.github/workflows/verify.yml` mutation guards.
- **Boundary Check**: Verify `configure-reviewer --mode off` fails closed cleanly (exit code 1, `off` prohibited).
