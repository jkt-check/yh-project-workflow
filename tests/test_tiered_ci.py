#!/usr/bin/env python3
"""Wave-1 runnable golden test suite for Tiered CI Dual-Workflow Contract (NS-2).

Covers:
  1. Single-source Tier classifier ([C4], [N1]) including Gate 4b differential parity & anti-*.txt.
  2. Controlled GitHub REST client & Gate 4c attempt-scoped attestation evaluator ([C1], [C2], [C3]).
  3. legacy_ci_audit & consumer compatibility for missing/unknown fields ([C8]).
  4. Dual-playbook Section 4.2/4.3 isomorphism guard ([C8]).
  5. 5-bucket YAML ownership, single-Gate-4c repeat idempotency, anchor/continue-on-error guards ([C6], [C8]).
"""
import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Callable, Dict, List, Optional, Tuple

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
YH_WF_PATH = REPO_ROOT / "scripts" / "yh-wf.py"
CLI_PB_PATH = REPO_ROOT / "MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md"
ORCA_PB_PATH = REPO_ROOT / "ORCA_FLEET_GOVERNANCE_PLAYBOOK.md"
GATE_WF_PATH = REPO_ROOT / ".github" / "workflows" / "agent-pr-gate.yml"


def _load_yh_wf():
    spec = importlib.util.spec_from_file_location("yh_wf_mod", YH_WF_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


YH = _load_yh_wf()

SHA_BASE = "1" * 40
SHA_OLD_P = "2" * 40
SHA_HEAD = "a" * 40
SHA_OTHER = "b" * 40
SHA_MERGE_GOOD = "c" * 40
SHA_MERGE_STALE = "d" * 40


def _make_attest_step(
    *,
    repo: str = "acme/app",
    pr: int = 42,
    head: str = SHA_HEAD,
    base: str = "main",
    basesha: str = SHA_BASE,
    tested: str = SHA_MERGE_GOOD,
    mode: str = "merge",
    p1: str = SHA_BASE,
    p2: str = SHA_HEAD,
    wf: str = ".github/workflows/agent-pr-verify.yml",
    run_id: int = 1001,
    attempt: int = 1,
    tier: str = "light",
    status: str = "completed",
    conclusion: Optional[str] = "success",
) -> dict:
    name = (
        f"Verify Attestation [repo={repo} pr={pr} head={head} base={base} basesha={basesha} "
        f"tested={tested} mode={mode} p1={p1} p2={p2} wf={wf} run={run_id} attempt={attempt} tier={tier}]"
    )
    return {"name": name, "status": status, "conclusion": conclusion}


class _MockGitHubServer:
    """Thread-backed local HTTP server simulating GitHub REST endpoints."""

    def __init__(self, handler_fn: Callable[[str, Dict[str, str]], Tuple[int, Dict[str, str], bytes]]) -> None:
        self._handler_fn = handler_fn
        self.requests: List[str] = []
        outer = self

        class _H(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                outer.requests.append(self.path)
                st, hdrs, body = outer._handler_fn(self.path, dict(self.headers.items()))
                self.send_response(st)
                for k, v in hdrs.items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)

            def address_string(self) -> str:
                return "127.0.0.1"

            def log_message(self, fmt: str, *args: Any) -> None:
                return

        self._srv = HTTPServer(("127.0.0.1", 0), _H)
        self.base_url = f"http://127.0.0.1:{self._srv.server_address[1]}"
        self._thr = threading.Thread(target=self._srv.serve_forever, daemon=True)

    def __enter__(self) -> "_MockGitHubServer":
        self._thr.start()
        return self

    def __exit__(self, *_: Any) -> None:
        self._srv.shutdown()
        self._srv.server_close()
        self._thr.join(timeout=5)


class TestTierClassifierGolden(unittest.TestCase):
    """Wave-1 Suite 1: Tier classifier positive/negative, Gate 4b parity & [N1] anti-*.txt."""

    def test_precedence_and_core_tiers(self) -> None:
        self.assertEqual(YH.classify_pr_tier("push", "main", "main", False, [], ["README.md"]), "heavy")
        self.assertEqual(YH.classify_pr_tier("merge_group", "main", "main", False, [], ["README.md"]), "heavy")
        self.assertEqual(YH.classify_pr_tier("pull_request", "main", "feat/parent", False, ["full-ci"], ["src/a.py"]), "skip")
        self.assertEqual(YH.classify_pr_tier("pull_request", "main", "main", True, ["full-ci"], ["src/a.py"]), "skip")
        self.assertEqual(YH.classify_pr_tier("pull_request", "main", "main", False, [], []), "light")
        self.assertEqual(YH.classify_pr_tier("pull_request", "main", "main", False, [], ["README.md", "docs/guide.md", "LICENSE.txt", ".gitignore"]), "docs-skip")
        self.assertEqual(YH.classify_pr_tier("pull_request", "main", "main", False, [], ["src/app.py"]), "light")

    def test_n1_anti_txt_and_docs_scripts_never_docs_skip(self) -> None:
        for p in ("CMakeLists.txt", "requirements.txt", "requirements-dev.txt", "constraints.txt", "docs/build.sh", "docs/schema.json"):
            self.assertEqual(
                YH.classify_pr_tier("pull_request", "main", "main", False, [], [p]),
                "light",
                f"[N1] {p} MUST NOT route to docs-skip!",
            )

    def test_heavy_labels_and_protected_exec_paths(self) -> None:
        for lbl in ("contract-spine", "breaking-change", "release-train", "full-ci"):
            self.assertEqual(YH.classify_pr_tier("pull_request", "main", "main", False, [lbl], ["README.md"]), "heavy")
        for p in (
            ".github/workflows/ci.yml",
            "scripts/local-peer-review.sh",
            "scripts/release-preflight.sh",
            ".contract-paths",
            ".agents/skills/ship-stack/SKILL.md",
            ".claude/commands/ship-release.md",
        ):
            self.assertEqual(YH.classify_pr_tier("pull_request", "main", "main", False, [], [p]), "heavy")

    def test_source_repo_executable_markdown_and_compiler_protection(self) -> None:
        for heavy_p in (
            "MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md",
            "ORCA_FLEET_GOVERNANCE_PLAYBOOK.md",
            "skills/yh-workflow-bootstrap/references/MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md",
            "skills/yh-workflow-bootstrap/references/ORCA_FLEET_GOVERNANCE_PLAYBOOK.md",
            "scripts/yh-wf.py",
            "skills/yh-workflow-bootstrap/scripts/yh-wf.py",
            "scripts/verify-playbooks.py",
        ):
            self.assertEqual(
                YH.classify_pr_tier(
                    "pull_request", "main", "main", False, [], [heavy_p],
                    heavy_path_regex=YH.SOURCE_REPO_HEAVY_PATH_REGEX,
                    docs_skip_exclude_regex=YH.SOURCE_REPO_DOCS_SKIP_EXCLUDE_REGEX,
                ),
                "heavy",
                f"[C4] source-repo executable artifact {heavy_p} must route heavy!",
            )
        self.assertEqual(
            YH.classify_pr_tier(
                "pull_request", "main", "main", False, [], ["skills/ship-stack/SKILL.md"],
                heavy_path_regex=YH.SOURCE_REPO_HEAVY_PATH_REGEX,
                docs_skip_exclude_regex=YH.SOURCE_REPO_DOCS_SKIP_EXCLUDE_REGEX,
            ),
            "light",
        )
        self.assertEqual(
            YH.classify_pr_tier(
                "pull_request", "main", "main", False, [], ["README.md", "docs/agent-playbooks/04-pr-governance-and-rework.md"],
                heavy_path_regex=YH.SOURCE_REPO_HEAVY_PATH_REGEX,
                docs_skip_exclude_regex=YH.SOURCE_REPO_DOCS_SKIP_EXCLUDE_REGEX,
            ),
            "docs-skip",
        )

    def test_gate4b_differential_parity_and_custom_contract_bounds(self) -> None:
        # Execute actual awk predicate from Gate 4b in agent-pr-gate.yml to prove zero drift!
        wf_txt = GATE_WF_PATH.read_text(encoding="utf-8")
        m_awk = re.search(r"if awk -v p=\"\$cfile\" 'BEGIN \{(.*?)\n            \}'; then", wf_txt, re.S)
        self.assertIsNotNone(m_awk, "Failed to locate Gate 4b awk matcher in agent-pr-gate.yml")
        awk_prog = "BEGIN {" + m_awk.group(1) + "\n}"  # type: ignore[union-attr]
        samples = [
            "db/migrations/001_init.sql",
            "alembic/versions/abc.py",
            "prisma/schema.prisma",
            "schema.sql",
            "src/drizzle/user_schema.ts",
            "db/schema.rb",
            "api/v1/user.proto",
            "proto/events.json",
            "api/schema.graphql",
            "openapi.yaml",
            "swagger.json",
            "openapi/v2.json",
            "packages/shared-types/order.ts",
            "src-tauri/capabilities/main.json",
            "tests/migrations/001_test.sql",
            "docs/openapi.yaml",
            "src/regular_service.py",
        ]
        for sample in samples:
            rc = subprocess.run(["awk", "-v", f"p={sample}", awk_prog], check=False).returncode
            tier = YH.classify_pr_tier("pull_request", "main", "main", False, [], [sample])
            if rc == 0:
                self.assertEqual(tier, "heavy", f"[C4] Gate 4b hit {sample} but classifier returned {tier}")
            else:
                self.assertNotEqual(tier, "heavy", f"[C4] Gate 4b skipped {sample} but classifier returned heavy")
        self.assertEqual(
            YH.classify_pr_tier("pull_request", "main", "main", False, [], ["core/rpc/wire.py"], custom_contract_bounds=["core/rpc/**"]),
            "heavy",
        )
        self.assertEqual(
            YH.classify_pr_tier("pull_request", "main", "main", False, [], ["core/rpc/test_wire.py"], custom_contract_bounds=["core/rpc/**"]),
            "light",
        )

    def test_unknown_tier_and_invalid_regex_fail_closed(self) -> None:
        with self.assertRaises(ValueError):
            YH.tier_rank("medium")
        with self.assertRaises(ValueError):
            YH.tier_rank("")
        with self.assertRaises(ValueError):
            YH.classify_pr_tier("pull_request", "main", "main", False, [], ["a.py"], heavy_path_regex="[unclosed")
        with self.assertRaises(ValueError):
            YH.classify_pr_tier("pull_request", "main", "main", False, [], ["a.py"], docs_skip_exclude_regex="a\nb")


class TestGitHubRestAndGate4cGolden(unittest.TestCase):
    """Wave-1 Suite 2: Mock HTTP REST client error matrix & Gate 4c state/attestation snapshots."""

    def test_live_pr_metadata_error_classification_and_retries(self) -> None:
        valid_pr = {
            "head": {"sha": SHA_HEAD},
            "base": {"ref": "main", "sha": SHA_BASE},
            "draft": False,
            "labels": [{"name": "full-ci"}],
        }
        # 1. Missing token -> AUTH_FORBIDDEN
        code, meta = YH.resolve_live_pr_metadata("http://127.0.0.1:1", "acme/app", 42, SHA_HEAD, "")
        self.assertEqual((code, meta), ("AUTH_FORBIDDEN", None))

        # 2. HTTP 200 OK_LIVE & SUPERSEDED
        with _MockGitHubServer(lambda p, h: (200, {}, json.dumps(valid_pr).encode())) as srv:
            code, meta = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_HEAD, "tok")
            self.assertEqual(code, "OK_LIVE")
            self.assertEqual(meta["labels"], ["full-ci"])  # type: ignore[index]
            code_sup, _ = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_OTHER, "tok")
            self.assertEqual(code_sup, "SUPERSEDED")

        # 3. 401/403 AUTH_FORBIDDEN (zero retries!)
        for st in (401, 403):
            with _MockGitHubServer(lambda p, h, _s=st: (_s, {}, b'{"message":"denied"}')) as srv:
                code, _ = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_HEAD, "tok", sleep_fn=lambda _: None)
                self.assertEqual(code, "AUTH_FORBIDDEN")
                self.assertEqual(len(srv.requests), 1)

        # 4. 429 RATE_LIMITED recovery & budget exhaustion
        state = {"n": 0}

        def _rl_recover(p: str, h: Dict[str, str]) -> Tuple[int, Dict[str, str], bytes]:
            state["n"] += 1
            if state["n"] == 1:
                return 429, {"Retry-After": "0"}, b"{}"
            return 200, {}, json.dumps(valid_pr).encode()

        with _MockGitHubServer(_rl_recover) as srv:
            code, _ = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_HEAD, "tok", sleep_fn=lambda _: None)
            self.assertEqual(code, "OK_LIVE")
            self.assertEqual(len(srv.requests), 2)

        with _MockGitHubServer(lambda p, h: (429, {"Retry-After": "120"}, b"{}")) as srv:
            code, _ = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_HEAD, "tok", sleep_fn=lambda _: None, total_budget=35.0)
            self.assertEqual(code, "RATE_LIMITED")
            self.assertEqual(len(srv.requests), 1)

        # 5. 503 TRANSIENT_ERROR recovery & exhaustion
        state503 = {"n": 0}

        def _503_recover(p: str, h: Dict[str, str]) -> Tuple[int, Dict[str, str], bytes]:
            state503["n"] += 1
            if state503["n"] < 3:
                return 503, {}, b"unavailable"
            return 200, {}, json.dumps(valid_pr).encode()

        with _MockGitHubServer(_503_recover) as srv:
            code, _ = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_HEAD, "tok", sleep_fn=lambda _: None)
            self.assertEqual(code, "OK_LIVE")
            self.assertEqual(len(srv.requests), 3)

        with _MockGitHubServer(lambda p, h: (503, {}, b"down")) as srv:
            code, _ = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_HEAD, "tok", sleep_fn=lambda _: None)
            self.assertEqual(code, "TRANSIENT_ERROR")
            self.assertEqual(len(srv.requests), 3)

        # 6. Timeout -> TRANSIENT_ERROR with bounded retries
        t_calls = {"n": 0}

        def _timeout_opener(req: Any, timeout: float = 10.0) -> Any:
            t_calls["n"] += 1
            raise TimeoutError("simulated timeout")

        code_to, _ = YH.resolve_live_pr_metadata("http://127.0.0.1:1", "acme/app", 42, SHA_HEAD, "tok", opener=_timeout_opener, sleep_fn=lambda _: None)
        self.assertEqual(code_to, "TRANSIENT_ERROR")
        self.assertEqual(t_calls["n"], 3)

        # 7. Malformed JSON & missing/null/wrong-type schema fields
        bad_payloads = [
            b"{not-json",
            b"[]",
            json.dumps({**valid_pr, "draft": "false"}).encode(),
            json.dumps({**valid_pr, "head": {"sha": "short"}}).encode(),
            json.dumps({**valid_pr, "labels": [{"name": ""}]}).encode(),
        ]
        for bp in bad_payloads:
            with _MockGitHubServer(lambda p, h, _b=bp: (200, {}, _b)) as srv:
                code, _ = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_HEAD, "tok")
                self.assertEqual(code, "MALFORMED_RESPONSE")

    def test_gate4c_strict_parent_identity_pending_setup_anti_fallback_and_cross_pr(self) -> None:
        live_meta = {"pr": 42, "head_sha": SHA_HEAD, "base_ref": "main", "base_sha": SHA_BASE, "draft": False, "labels": []}

        # Strict parent map: SHA_MERGE_GOOD has parents (B, H); SHA_MERGE_STALE has parents (P, H)
        parents_map = {
            SHA_MERGE_GOOD: (SHA_BASE, SHA_HEAD),
            SHA_MERGE_STALE: (SHA_OLD_P, SHA_HEAD),
        }
        git_parents = lambda sha: parents_map.get(sha)
        # Even though BOTH B and H are ancestors of M_stale (simulated by always-True ancestor fn),
        # strict parent binding MUST STILL REJECT SHA_MERGE_STALE! ([C1])
        git_is_anc = lambda a, b: True

        self.assertTrue(YH.verify_tested_tree_identity(SHA_MERGE_GOOD, "merge", SHA_BASE, SHA_HEAD, SHA_BASE, SHA_HEAD, git_parents, git_is_anc))
        self.assertFalse(YH.verify_tested_tree_identity(SHA_MERGE_STALE, "merge", SHA_OLD_P, SHA_HEAD, SHA_BASE, SHA_HEAD, git_parents, git_is_anc))
        self.assertFalse(YH.verify_tested_tree_identity(SHA_MERGE_STALE, "merge", SHA_BASE, SHA_HEAD, SHA_BASE, SHA_HEAD, git_parents, git_is_anc))
        self.assertTrue(YH.verify_tested_tree_identity(SHA_HEAD, "head", "none", "none", SHA_BASE, SHA_HEAD, git_parents, git_is_anc))

        def _run_eval(runs_payload: dict, jobs_by_path: Dict[str, Tuple[int, dict]], req_tier: str = "light") -> Tuple[str, str]:
            def _h(path: str, hdrs: Dict[str, str]) -> Tuple[int, Dict[str, str], bytes]:
                if "/actions/runs?" in path:
                    return 200, {}, json.dumps(runs_payload).encode()
                for prefix, (st, body) in jobs_by_path.items():
                    if path.startswith(prefix):
                        return st, {}, json.dumps(body).encode()
                return 404, {}, b"{}"

            with _MockGitHubServer(_h) as srv:
                st, det, _ = YH.evaluate_gate4c_runs(
                    srv.base_url, "acme/app", 42, live_meta, req_tier, "tok", git_parents, git_is_anc, sleep_fn=lambda _: None
                )
                return st, det

        # Case 1: Completed Satisfied (reused cleanly by pure PR body edit!)
        run_ok = {"id": 1001, "run_attempt": 1, "path": ".github/workflows/agent-pr-verify.yml", "status": "completed", "conclusion": "success", "head_sha": SHA_HEAD, "pull_requests": [{"number": 42}]}
        jobs_ok = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "completed", "conclusion": "success", "steps": [
            _make_attest_step(run_id=1001, attempt=1, tier="light"),
            {"name": YH.TIER_STEP_NAMES["light"], "status": "completed", "conclusion": "success"},
        ]}]}
        st, _ = _run_eval({"total_count": 1, "workflow_runs": [run_ok]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_ok)}, "light")
        self.assertEqual(st, "Satisfied")

        # Case 2: full-ci label added -> Insufficient, then rerun attempt=2 heavy -> Satisfied!
        st_ins, _ = _run_eval({"total_count": 1, "workflow_runs": [run_ok]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_ok)}, "heavy")
        self.assertEqual(st_ins, "Insufficient")
        run_a2 = {**run_ok, "run_attempt": 2}
        jobs_a2 = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "completed", "conclusion": "success", "steps": [
            _make_attest_step(run_id=1001, attempt=2, tier="heavy"),
            {"name": YH.TIER_STEP_NAMES["heavy"], "status": "completed", "conclusion": "success"},
        ]}]}
        st_a2, _ = _run_eval({"total_count": 1, "workflow_runs": [run_a2]}, {"/repos/acme/app/actions/runs/1001/attempts/2/jobs": (200, jobs_a2)}, "heavy")
        self.assertEqual(st_a2, "Satisfied")

        # Case 3: [C2] Pending setup window (Verify Attestation succeeded, user setup running, Tier: light still queued -> MUST be Pending, NEVER Satisfied!)
        run_ip = {**run_ok, "status": "in_progress", "conclusion": None}
        jobs_setup_win = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "in_progress", "conclusion": None, "steps": [
            _make_attest_step(run_id=1001, attempt=1, tier="light"),
            {"name": "Setup Node", "status": "in_progress", "conclusion": None},
            {"name": YH.TIER_STEP_NAMES["light"], "status": "queued", "conclusion": None},
        ]}]}
        st_pend, det_pend = _run_eval({"total_count": 1, "workflow_runs": [run_ip]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_setup_win)}, "light")
        self.assertEqual(st_pend, "Pending")
        self.assertEqual(det_pend, "attested_setup_in_progress")

        # Once Tier: light enters in_progress -> Satisfied!
        jobs_tier_ip = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "in_progress", "conclusion": None, "steps": [
            _make_attest_step(run_id=1001, attempt=1, tier="light"),
            {"name": YH.TIER_STEP_NAMES["light"], "status": "in_progress", "conclusion": None},
        ]}]}
        st_ip_ok, _ = _run_eval({"total_count": 1, "workflow_runs": [run_ip]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_tier_ip)}, "light")
        self.assertEqual(st_ip_ok, "Satisfied")

        # Case 4: [C1] Stack retargeted P -> B: stale merge commit M=merge(P,H) rejected as Insufficient!
        jobs_stale_tree = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "completed", "conclusion": "success", "steps": [
            _make_attest_step(run_id=1001, attempt=1, tier="light", base="main", basesha=SHA_BASE, tested=SHA_MERGE_STALE, p1=SHA_OLD_P, p2=SHA_HEAD),
            {"name": YH.TIER_STEP_NAMES["light"], "status": "completed", "conclusion": "success"},
        ]}]}
        st_stale, _ = _run_eval({"total_count": 1, "workflow_runs": [run_ok]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_stale_tree)}, "light")
        self.assertEqual(st_stale, "Insufficient")

        # Case 5: [C1] Same-SHA cross-PR isolation: run 2002 belongs to PR #99 (empty pull_requests array), run 1001 belongs to PR #42!
        run_other_pr = {**run_ok, "id": 2002, "pull_requests": []}
        jobs_other_pr = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "completed", "conclusion": "success", "steps": [
            _make_attest_step(pr=99, run_id=2002, attempt=1, tier="heavy"),
            {"name": YH.TIER_STEP_NAMES["heavy"], "status": "completed", "conclusion": "success"},
        ]}]}
        st_xpr, _ = _run_eval(
            {"total_count": 2, "workflow_runs": [run_other_pr, run_ok]},
            {
                "/repos/acme/app/actions/runs/2002/attempts/1/jobs": (200, jobs_other_pr),
                "/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_ok),
            },
            "heavy",
        )
        # Must ignore PR #99's heavy run and see PR #42's light run -> Insufficient!
        self.assertEqual(st_xpr, "Insufficient")

        # Case 6: [C1]/[C3] Strict anti-fallback: newest run (2005) attempt 2 failed OR 404s while older run 1001 succeeded -> MUST NOT fall back to 1001!
        run_new_fail = {**run_ok, "id": 2005, "run_attempt": 2, "conclusion": "failure"}
        jobs_new_fail = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "completed", "conclusion": "failure", "steps": [
            _make_attest_step(run_id=2005, attempt=2, tier="light"),
            {"name": YH.TIER_STEP_NAMES["light"], "status": "completed", "conclusion": "failure"},
        ]}]}
        st_nf, _ = _run_eval(
            {"total_count": 2, "workflow_runs": [run_new_fail, run_ok]},
            {
                "/repos/acme/app/actions/runs/2005/attempts/2/jobs": (200, jobs_new_fail),
                "/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_ok),
            },
            "light",
        )
        self.assertEqual(st_nf, "Failed")

        run_new_404 = {**run_ok, "id": 2006, "run_attempt": 2, "status": "completed", "conclusion": "success"}
        st_404, _ = _run_eval(
            {"total_count": 2, "workflow_runs": [run_new_404, run_ok]},
            {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_ok)},
            "light",
        )
        self.assertEqual(st_404, "ATTEMPT_JOBS_MISSING")

        # Case 6b: Cancelled run fails closed (never falls back to older run!)
        run_new_canc = {**run_ok, "id": 2007, "run_attempt": 1, "conclusion": "cancelled"}
        st_canc, _ = _run_eval(
            {"total_count": 2, "workflow_runs": [run_new_canc, run_ok]},
            {
                "/repos/acme/app/actions/runs/2007/attempts/1/jobs": (200, jobs_ok),
                "/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_ok),
            },
            "light",
        )
        self.assertEqual(st_canc, "Failed")

        # Case 7: [C3] Pagination truncation fails closed
        st_trunc, _ = _run_eval({"total_count": 350, "workflow_runs": []}, {}, "light")
        self.assertEqual(st_trunc, "Pending")  # empty page stops loop
        fake_other = {**run_ok, "id": 9, "path": ".github/workflows/other.yml"}
        st_trunc2, _ = _run_eval({"total_count": 350, "workflow_runs": [fake_other] * 100}, {}, "light")
        self.assertEqual(st_trunc2, "PAGINATION_TRUNCATED")


class TestLegacyCiAuditGolden(unittest.TestCase):
    """Wave-1 Suite 3: legacy_ci_audit & consumer compatibility for missing/unknown enums."""

    def test_audit_variants_and_consumer_compatibility(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            # Missing .github/workflows -> empty cleanly
            empty = YH.audit_legacy_ci_workflows(root)
            self.assertEqual(empty, {"workflows": [], "unfiltered_pr_ci_count": 0})

            wfd = root / ".github" / "workflows"
            wfd.mkdir(parents=True)
            (wfd / "agent-pr-gate.yml").write_text("on: pull_request\njobs: {}\n", encoding="utf-8")
            (wfd / "agent-pr-verify.yml").write_text("on: pull_request\njobs: {}\n", encoding="utf-8")
            (wfd / "ci-unfiltered.yml").write_text("on: [push, pull_request]\njobs: {t: {runs-on: ubuntu-latest}}\n", encoding="utf-8")
            (wfd / "ci-filtered.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\nconcurrency:\n  group: g\n  cancel-in-progress: true\njobs: {}\n",
                encoding="utf-8",
            )
            (wfd / "ci-push-only.yaml").write_text("on: push\njobs: {}\n", encoding="utf-8")
            (wfd / "ci-broken.yml").write_text("on: [broken\n", encoding="utf-8")

            res = YH.audit_legacy_ci_workflows(root)
            by_f = {x["file"]: x for x in res["workflows"]}
            self.assertNotIn(".github/workflows/agent-pr-gate.yml", by_f)
            self.assertNotIn(".github/workflows/agent-pr-verify.yml", by_f)
            self.assertEqual(by_f[".github/workflows/ci-unfiltered.yml"]["risk_flag"], "unfiltered_pr_ci")
            self.assertEqual(by_f[".github/workflows/ci-filtered.yml"]["risk_flag"], "none")
            self.assertTrue(by_f[".github/workflows/ci-filtered.yml"]["has_paths_filter"])
            self.assertTrue(by_f[".github/workflows/ci-filtered.yml"]["has_cancel_in_progress"])
            self.assertEqual(by_f[".github/workflows/ci-push-only.yaml"]["risk_flag"], "none")
            self.assertEqual(by_f[".github/workflows/ci-broken.yml"]["risk_flag"], "parse_error")
            self.assertEqual(res["unfiltered_pr_ci_count"], 1)

        # Consumer compatibility: missing legacy_ci_audit key, missing optional fields, unknown future enums
        s_missing = YH.summarize_legacy_ci_audit({})
        self.assertEqual(s_missing["workflows"], [])
        s_future = YH.summarize_legacy_ci_audit({
            "legacy_ci_audit": {
                "workflows": [
                    {"file": ".github/workflows/new.yml", "risk_flag": "future_v9_risk", "parse_status": "partial"},
                    {"file": ".github/workflows/minimal.yml"},
                ]
            }
        })
        self.assertEqual(s_future["unknown_risk_count"], 2)
        self.assertEqual(s_future["workflows"][0]["risk_flag"], "unknown_risk")
        self.assertEqual(s_future["workflows"][0]["parse_status"], "unknown")


class TestDualPlaybookAndFiveBucketMigrationGolden(unittest.TestCase):
    """Wave-1 Suites 4 & 5: Dual-playbook isomorphism & 5-bucket YAML migration/idempotency."""

    def test_dual_playbook_section42_and_43_isomorphism(self) -> None:
        cli_pb = CLI_PB_PATH.read_text(encoding="utf-8")
        orca_pb = ORCA_PB_PATH.read_text(encoding="utf-8")
        cli_wf = YH.extract_fenced_blocks_in_section(cli_pb, r"^#### 4\.2 ")[0]
        orca_wf = YH.extract_fenced_blocks_in_section(orca_pb, r"^#### 4\.2 ")[0]
        self.assertEqual(
            re.findall(r"^      - name: (Gate \w+)", cli_wf, flags=re.M),
            re.findall(r"^      - name: (Gate \w+)", orca_wf, flags=re.M),
        )
        cli_43 = YH.extract_fenced_blocks_in_section(cli_pb, r"^#### 4\.3 ")[0]
        orca_43 = YH.extract_fenced_blocks_in_section(orca_pb, r"^#### 4\.3 ")[0]
        cli_labels = set(re.findall(r'"([a-z0-9:_-]+)\|[0-9a-f]{6}\|', cli_43))
        orca_labels = set(re.findall(r'"([a-z0-9:_-]+)\|[0-9a-f]{6}\|', orca_43))
        self.assertEqual(cli_labels, orca_labels)
        self.assertIn("governance-and-verify", cli_43)
        self.assertIn("governance-and-verify", orca_43)

    def test_five_bucket_single_gate4c_idempotency_anchors_and_continue_on_error(self) -> None:
        wf_tpl = YH.extract_fenced_blocks_in_section(CLI_PB_PATH.read_text(encoding="utf-8"), r"^#### 4\.2 ")[0]
        gate4c_step = (
            "      - name: Gate 4c — Tiered Verify Freshness Guard\n"
            "        if: github.event_name == 'pull_request'\n"
            "        run: echo ok\n\n"
        )
        user_tail = (
            "      - name: Setup Go\n"
            "        if: steps.shas.outputs.run_gate5 == 'true'\n"
            "        uses: actions/setup-go@v5\n"
            "      - name: Gate 5 — Custom Suite\n"
            "        if: steps.shas.outputs.run_gate5 == 'true' && (github.actor != 'bot')\n"
            "        working-directory: ./pkg\n"
            "        shell: bash\n"
            "        timeout-minutes: 20\n"
            "        env: &buildenv\n"
            "          BASE_SHA: ${{ steps.shas.outputs.base }}\n"
            "          HEAD_SHA: ${{ steps.shas.outputs.head }}\n"
            "        run: |\n"
            "          go test ./...\n"
            "      - name: Upload Coverage\n"
            "        if: steps.shas.outputs.run_gate5 == 'true'\n"
            "        env: *buildenv\n"
            "        run: ./upload.sh\n"
            "  extra-audit:\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "      - run: echo sibling\n"
        )
        # Expanded workflow ALREADY containing Gate 4c -> Bucket 1 must stop AT Gate 4c (never duplicating Gate 4c into user_setup!)
        expanded_wf = re.sub(r"      - name: Gate 5 —.*\Z", lambda _: gate4c_step + user_tail, wf_tpl, flags=re.S)
        b = YH.classify_gate_workflow_buckets(expanded_wf)
        self.assertTrue(b["migration_safe"], f"Unexpected migration block: {b['migration_block_reason']}")
        self.assertNotIn("Gate 4c", b["user_setup"])
        self.assertIn("Setup Go", b["user_setup"])
        self.assertIn("Upload Coverage", b["user_post"])
        self.assertIn("extra-audit:", b["sibling_jobs"])
        # Re-rendering template (with 1 Gate 4c) + migrated user_setup produces EXACTLY 1 Gate 4c!
        rerendered = b["managed_prefix"] + b["user_setup"] + b["gate5_step"] + b["user_post"] + b["sibling_jobs"]
        self.assertEqual(len(re.findall(r"Gate 4c —", rerendered)), 1)

        ok, mig, reason = YH.migrate_gate5_buckets_to_verify_steps(b)
        self.assertTrue(ok, f"Migration failed: {reason}")
        self.assertIn("(steps.tier.outputs.tier == 'light' || steps.tier.outputs.tier == 'heavy')", mig["user_setup"])
        self.assertIn(YH.TIER_STEP_NAMES["heavy"], mig["heavy_step"])
        self.assertIn("steps.tier.outputs.tier == 'heavy' && ((github.actor != 'bot'))", mig["heavy_step"])
        self.assertIn("working-directory: ./pkg", mig["heavy_step"])
        self.assertIn("timeout-minutes: 20", mig["heavy_step"])
        self.assertIn("env: &buildenv", mig["heavy_step"])
        self.assertIn("steps.tier.outputs.base", mig["heavy_step"])
        self.assertIn("env: *buildenv", mig["user_post"])

        # [C6] continue-on-error: true or expression MUST fail closed! (literal false allowed)
        for coe_val, exp_safe in (("true", False), ("${{ vars.SOFT }}", False), ("false", True)):
            coe_tail = user_tail.replace("timeout-minutes: 20\n", f"timeout-minutes: 20\n        continue-on-error: {coe_val}\n")
            coe_wf = re.sub(r"      - name: Gate 5 —.*\Z", lambda _: gate4c_step + coe_tail, wf_tpl, flags=re.S)
            bc = YH.classify_gate_workflow_buckets(coe_wf)
            self.assertEqual(bc["migration_safe"], exp_safe, f"continue-on-error={coe_val} unexpected safe={bc['migration_safe']}")
            if not exp_safe:
                self.assertEqual(bc["migration_block_reason"], "gate5_continue_on_error")
                ok_c, _, r_c = YH.migrate_gate5_buckets_to_verify_steps(bc)
                self.assertFalse(ok_c)
                self.assertEqual(r_c, "gate5_continue_on_error")

        # [C6] Intra-user-bucket YAML anchor (defined in Bucket 2 Setup, aliased in Bucket 3 Gate 5) MUST migrate safely!
        intra_tail = (
            "      - name: Setup Go\n"
            "        env: &setup_env\n"
            "          GOWORK: off\n"
            "        uses: actions/setup-go@v5\n"
            "      - name: Gate 5 — Aliased Env Suite\n"
            "        env: *setup_env\n"
            "        run: go test ./...\n"
        )
        intra_wf = re.sub(r"      - name: Gate 5 —.*\Z", lambda _: gate4c_step + intra_tail, wf_tpl, flags=re.S)
        bi = YH.classify_gate_workflow_buckets(intra_wf)
        self.assertTrue(bi["migration_safe"], f"Intra-user-bucket anchor blocked: {bi['migration_block_reason']}")
        ok_i, mig_i, r_i = YH.migrate_gate5_buckets_to_verify_steps(bi)
        self.assertTrue(ok_i, f"Intra-user-bucket migration failed: {r_i}")
        self.assertIn("env: &setup_env", mig_i["user_setup"])
        self.assertIn("env: *setup_env", mig_i["heavy_step"])

        # [C6] Cross-bucket YAML anchor (defined in Bucket 1 Gate 4c, aliased in Bucket 3 Gate 5) MUST fail closed!
        x_g4c = gate4c_step.replace("        run: echo ok\n", "        env: &gov_env\n          A: '1'\n        run: echo ok\n")
        x_tail = user_tail.replace(
            "        env: &buildenv\n          BASE_SHA: ${{ steps.shas.outputs.base }}\n          HEAD_SHA: ${{ steps.shas.outputs.head }}\n",
            "        env: *gov_env\n",
        ).replace("        env: *buildenv\n", "")
        x_wf = re.sub(r"      - name: Gate 5 —.*\Z", lambda _: x_g4c + x_tail, wf_tpl, flags=re.S)
        bx = YH.classify_gate_workflow_buckets(x_wf)
        self.assertFalse(bx["migration_safe"])
        self.assertEqual(bx["migration_block_reason"], "cross_bucket_yaml_anchor")

        # [C6] Flow-style Gate 5 fails closed verbatim
        flow_wf = re.sub(r"      - name: Gate 5 —.*\Z", lambda _: "      - {name: Gate 5 — Flow, run: pytest}\n", wf_tpl, flags=re.S)
        bf = YH.classify_gate_workflow_buckets(flow_wf)
        ok_f, _, r_f = YH.migrate_gate5_buckets_to_verify_steps(bf)
        self.assertFalse(ok_f)
        self.assertIn(r_f, ("flow_style_gate5_unsupported", "unparseable_yaml"))


def run_all() -> None:
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    res = unittest.TextTestRunner(verbosity=1).run(suite)
    if not res.wasSuccessful():
        sys.exit(1)


if __name__ == "__main__":
    run_all()
