#!/usr/bin/env python3
"""Wave-1 runnable golden test suite for Tiered CI Dual-Workflow Contract (NS-2).

Covers:
  1. Single-source Tier classifier ([C4], [N1]) including Gate 4b differential parity & anti-*.txt.
  2. Controlled GitHub REST client & Gate 4c attempt-scoped attestation evaluator ([C1], [C2], [C3], [B3]-[B6]).
  3. legacy_ci_audit across PyYAML & Ruby backends + consumer compatibility ([B2], [C8]).
  4. Dual-playbook Section 4.2/4.3 parsed Ruleset isomorphism guard ([B8], [C8]).
  5. 5-bucket YAML ownership, legacy apply isolation, two-round rebuild idempotency, closed-form condition
     rewriting, unconditional Setup fencing, anchor & continue-on-error guards ([B1], [B7], [B8], [C6]).
"""
import http.client
import importlib.util
import io
import json
import os
import pathlib
import re
import shutil
import signal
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
        self._thr = threading.Thread(target=self._srv.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)

    def __enter__(self) -> "_MockGitHubServer":
        self._thr.start()
        return self

    def __exit__(self, *_: Any) -> None:
        self._srv.shutdown()
        self._srv.server_close()
        self._thr.join(timeout=5)


def _extract_rulesets_from_section43(sec43_text: str) -> List[dict]:
    """Parse every JSON Ruleset heredoc block from playbook Section 4.3."""
    blocks = re.findall(r"<<'JSON'[^\n]*\n(.*?)\nJSON\b", sec43_text, flags=re.S)
    parsed = [json.loads(b) for b in blocks]
    for obj in parsed:
        if obj.get("target") == "branch" and isinstance(obj.get("name"), str):
            obj["name"] = obj["name"].replace("-orca-", "-")
    return parsed


def _eval_gh_tier_expr(expr: str, tier: str, *, base: str = "abc", head: str = "def", actor: str = "dev") -> bool:
    """Minimal safe evaluator for migrated GitHub Actions tier expressions across all 4 tiers."""
    s = expr.strip()
    m = re.fullmatch(r"\$\{\{\s*(.*?)\s*\}\}", s, flags=re.S)
    if m:
        s = m.group(1).strip()
    py_expr = (
        s.replace("steps.tier.outputs.tier", repr(tier))
        .replace("steps.tier.outputs.base", repr(base))
        .replace("steps.tier.outputs.head", repr(head))
        .replace("github.actor", repr(actor))
        .replace("success()", "True")
        .replace("&&", " and ")
        .replace("||", " or ")
    )
    return bool(eval(py_expr, {"__builtins__": {}}, {}))  # noqa: S307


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
        wf_txt = GATE_WF_PATH.read_text(encoding="utf-8")
        m_awk = re.search(r"if awk -v p=\"\$cfile\" 'BEGIN \{(.*?)\n            \}'; then", wf_txt, re.S)
        self.assertIsNotNone(m_awk, "Failed to locate Gate 4b awk matcher in agent-pr-gate.yml")
        awk_prog = "BEGIN {" + m_awk.group(1) + "\n}"  # type: ignore[union-attr]
        samples = [
            "db/migrations/001_init.sql", "alembic/versions/abc.py", "prisma/schema.prisma", "schema.sql",
            "src/drizzle/user_schema.ts", "db/schema.rb", "api/v1/user.proto", "proto/events.json",
            "api/schema.graphql", "openapi.yaml", "swagger.json", "openapi/v2.json",
            "packages/shared-types/order.ts", "src-tauri/capabilities/main.json",
            "tests/migrations/001_test.sql", "docs/openapi.yaml", "src/regular_service.py",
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
    """Wave-1 Suite 2: REST client deadlines/IncompleteRead/signals & Gate 4c closed-form state machine."""

    def test_live_pr_metadata_error_classification_retries_deadlines_and_incomplete_read(self) -> None:
        valid_pr = {
            "head": {"sha": SHA_HEAD},
            "base": {"ref": "main", "sha": SHA_BASE},
            "draft": False,
            "labels": [{"name": "full-ci"}],
        }
        code, meta = YH.resolve_live_pr_metadata("http://127.0.0.1:1", "acme/app", 42, SHA_HEAD, "")
        self.assertEqual((code, meta), ("AUTH_FORBIDDEN", None))

        with _MockGitHubServer(lambda p, h: (200, {}, json.dumps(valid_pr).encode())) as srv:
            code, meta = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_HEAD, "tok")
            self.assertEqual(code, "OK_LIVE")
            self.assertEqual(meta["labels"], ["full-ci"])  # type: ignore[index]
            code_sup, _ = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_OTHER, "tok")
            self.assertEqual(code_sup, "SUPERSEDED")

        for st in (401, 403):
            with _MockGitHubServer(lambda p, h, _s=st: (_s, {}, b'{"message":"denied"}')) as srv:
                code, _ = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_HEAD, "tok", sleep_fn=lambda _: None)
                self.assertEqual(code, "AUTH_FORBIDDEN")
                self.assertEqual(len(srv.requests), 1)

        state = {"n": 0}

        def _rl_recover(p: str, h: Dict[str, str]) -> Tuple[int, Dict[str, str], bytes]:
            state["n"] += 1
            return (429, {"Retry-After": "0"}, b"{}") if state["n"] == 1 else (200, {}, json.dumps(valid_pr).encode())

        with _MockGitHubServer(_rl_recover) as srv:
            code, _ = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_HEAD, "tok", sleep_fn=lambda _: None)
            self.assertEqual(code, "OK_LIVE")
            self.assertEqual(len(srv.requests), 2)

        with _MockGitHubServer(lambda p, h: (429, {"Retry-After": "120"}, b"{}")) as srv:
            code, _ = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_HEAD, "tok", sleep_fn=lambda _: None, total_budget=35.0)
            self.assertEqual(code, "RATE_LIMITED")
            self.assertEqual(len(srv.requests), 1)

        state503 = {"n": 0}

        def _503_recover(p: str, h: Dict[str, str]) -> Tuple[int, Dict[str, str], bytes]:
            state503["n"] += 1
            return (503, {}, b"unavailable") if state503["n"] < 3 else (200, {}, json.dumps(valid_pr).encode())

        with _MockGitHubServer(_503_recover) as srv:
            code, _ = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_HEAD, "tok", sleep_fn=lambda _: None)
            self.assertEqual(code, "OK_LIVE")
            self.assertEqual(len(srv.requests), 3)

        with _MockGitHubServer(lambda p, h: (503, {}, b"down")) as srv:
            code, _ = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_HEAD, "tok", sleep_fn=lambda _: None)
            self.assertEqual(code, "TRANSIENT_ERROR")
            self.assertEqual(len(srv.requests), 3)

        # [B6] Single-request >10s/40s elapsed clock, multi-page >35s elapsed clock, connect timeout <=5s, IncompleteRead across all 3 endpoints!
        now = {"t": 0.0}
        seen_timeouts: List[float] = []

        class _SlowResp(io.BytesIO):
            def __init__(self, payload: bytes, advance: float, clock_box: Dict[str, float]) -> None:
                super().__init__(payload)
                self._adv = advance
                self._clock_box = clock_box
                self._advanced = False

            def read(self, *a: Any, **kw: Any) -> bytes:
                if not self._advanced:
                    self._clock_box["t"] += self._adv
                    self._advanced = True
                return super().read(*a, **kw)

            def __enter__(self) -> "_SlowResp":
                return self

            def __exit__(self, *_: Any) -> None:
                return

        def _slow_40s_opener(req: Any, timeout: float = 10.0) -> Any:
            seen_timeouts.append(timeout)
            return _SlowResp(json.dumps(valid_pr).encode(), 40.0, now)

        code_40s, _ = YH.resolve_live_pr_metadata(
            "http://127.0.0.1:1", "acme/app", 42, SHA_HEAD, "tok",
            opener=_slow_40s_opener, clock_fn=lambda: now["t"], sleep_fn=lambda s: now.__setitem__("t", now["t"] + s),
        )
        self.assertEqual(code_40s, "TRANSIENT_ERROR")
        self.assertTrue(all(t <= 5.0 for t in seen_timeouts), f"[B6] connect timeout exceeded 5s: {seen_timeouts}")

        # IncompleteRead on all 3 endpoints cleanly returns TRANSIENT_ERROR (never escapes!)
        def _incomplete_opener(req: Any, timeout: float = 10.0) -> Any:
            raise http.client.IncompleteRead(b"partial")

        code_ir1, _ = YH.resolve_live_pr_metadata("http://127.0.0.1:1", "acme/app", 42, SHA_HEAD, "tok", opener=_incomplete_opener, sleep_fn=lambda _: None)
        self.assertEqual(code_ir1, "TRANSIENT_ERROR")

        live_meta = {"pr": 42, "head_sha": SHA_HEAD, "base_ref": "main", "base_sha": SHA_BASE, "draft": False, "labels": []}
        st_ir2, _, _ = YH.evaluate_gate4c_runs(
            "http://127.0.0.1:1", "acme/app", 42, live_meta, "light", "tok", lambda _: None, lambda a, b: True,
            opener=_incomplete_opener, sleep_fn=lambda _: None,
        )
        self.assertEqual(st_ir2, "TRANSIENT_ERROR")

        # [B6] 3-page pagination exceeding 35s total budget (advancing now_p by 19s per page -> fails on page 2 BEFORE jobs endpoint is ever reached!)
        now_p = {"t": 0.0}
        pages_hit = {"runs": 0, "jobs": 0}
        run_one = {"id": 1001, "run_attempt": 1, "path": ".github/workflows/agent-pr-verify.yml", "status": "completed", "conclusion": "success", "head_sha": SHA_HEAD}

        def _paged_slow_opener(req: Any, timeout: float = 10.0) -> Any:
            url = req.full_url
            if "/actions/runs?" in url:
                pages_hit["runs"] += 1
                # Each page takes 9s (<10s per-request) across 3 pages; page 1 (9s) + page 2 (18s) + page 3 (27s) OK vs 19s -> exceeds 35s budget on page 2!
                return _SlowResp(json.dumps({"total_count": 250, "workflow_runs": [run_one] * 100}).encode(), 19.0, now_p)
            pages_hit["jobs"] += 1
            return _SlowResp(json.dumps({"total_count": 0, "jobs": []}).encode(), 0.1, now_p)

        st_pg_slow, det_pg, _ = YH.evaluate_gate4c_runs(
            "http://127.0.0.1:1", "acme/app", 42, live_meta, "light", "tok", lambda _: None, lambda a, b: True,
            opener=_paged_slow_opener, clock_fn=lambda: now_p["t"], sleep_fn=lambda s: now_p.__setitem__("t", now_p["t"] + s),
            per_req_timeout=25.0, total_budget=35.0,
        )
        self.assertEqual(st_pg_slow, "TRANSIENT_ERROR")
        self.assertEqual(det_pg, "runs_api_error")
        self.assertEqual(pages_hit["runs"], 2, f"[B6] Expected pagination abort on page 2, hit={pages_hit}")
        self.assertEqual(pages_hit["jobs"], 0, "[B6] Pagination budget did not abort before hitting jobs endpoint!")

        def _jobs_incomplete_opener(req: Any, timeout: float = 10.0) -> Any:
            if "/actions/runs?" in req.full_url:
                return _SlowResp(json.dumps({"total_count": 1, "workflow_runs": [run_one]}).encode(), 0.1, now)
            raise http.client.IncompleteRead(b"partial-jobs")

        st_ir3, _, _ = YH.evaluate_gate4c_runs(
            "http://127.0.0.1:1", "acme/app", 42, live_meta, "light", "tok", lambda _: None, lambda a, b: True,
            opener=_jobs_incomplete_opener, sleep_fn=lambda _: None,
        )
        self.assertEqual(st_ir3, "TRANSIENT_ERROR")

        # [B6] Cancellation signal exit codes (SIGTERM -> 143, SIGINT -> 130)
        for sig, exp_rc in ((signal.SIGTERM, 143), (signal.SIGINT, 130)):
            proc = subprocess.Popen(
                [sys.executable, "-c", f"import importlib.util,os,signal; s=importlib.util.spec_from_file_location('m',{str(YH_WF_PATH)!r}); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); m.install_cancellation_handlers(); os.kill(os.getpid(), {int(sig)})"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            proc.wait(timeout=10)
            self.assertEqual(proc.returncode, exp_rc, f"[B6] Signal {sig} expected exit {exp_rc}, got {proc.returncode}")

        # [B5] Missing required keys & malformed schemas on pulls/{N}
        bad_payloads = [
            b"{not-json", b"[]",
            json.dumps({"head": {"sha": SHA_HEAD}, "base": {"ref": "main", "sha": SHA_BASE}, "labels": []}).encode(),  # missing draft
            json.dumps({**valid_pr, "draft": "false"}).encode(),
            json.dumps({**valid_pr, "head": {"sha": "short"}}).encode(),
            json.dumps({**valid_pr, "labels": [{"name": ""}]}).encode(),
        ]
        for bp in bad_payloads:
            with _MockGitHubServer(lambda p, h, _b=bp: (200, {}, _b)) as srv:
                code, _ = YH.resolve_live_pr_metadata(srv.base_url, "acme/app", 42, SHA_HEAD, "tok")
                self.assertEqual(code, "MALFORMED_RESPONSE")

    def test_gate4c_b3_b4_b5_b6_strict_isolation_states_and_schemas(self) -> None:
        live_meta = {"pr": 42, "head_sha": SHA_HEAD, "base_ref": "main", "base_sha": SHA_BASE, "draft": False, "labels": []}
        parents_map = {SHA_MERGE_GOOD: (SHA_BASE, SHA_HEAD), SHA_MERGE_STALE: (SHA_OLD_P, SHA_HEAD)}
        git_parents = lambda sha: parents_map.get(sha)
        git_is_anc = lambda a, b: True

        self.assertTrue(YH.verify_tested_tree_identity(SHA_MERGE_GOOD, "merge", SHA_BASE, SHA_HEAD, SHA_BASE, SHA_HEAD, git_parents, git_is_anc))
        self.assertFalse(YH.verify_tested_tree_identity(SHA_MERGE_STALE, "merge", SHA_OLD_P, SHA_HEAD, SHA_BASE, SHA_HEAD, git_parents, git_is_anc))
        self.assertFalse(YH.verify_tested_tree_identity(SHA_MERGE_STALE, "merge", SHA_BASE, SHA_HEAD, SHA_BASE, SHA_HEAD, git_parents, git_is_anc))
        self.assertTrue(YH.verify_tested_tree_identity(SHA_HEAD, "head", "none", "none", SHA_BASE, SHA_HEAD, git_parents, git_is_anc))

        def _run_eval(runs_payload: dict, jobs_by_path: Dict[str, Tuple[int, dict]], req_tier: str = "light", **extra: Any) -> Tuple[str, str]:
            def _h(path: str, hdrs: Dict[str, str]) -> Tuple[int, Dict[str, str], bytes]:
                if "/actions/runs?" in path:
                    return 200, {}, json.dumps(runs_payload).encode()
                for prefix, (st, body) in jobs_by_path.items():
                    if path.startswith(prefix):
                        return st, {}, json.dumps(body).encode()
                return 404, {}, b"{}"

            with _MockGitHubServer(_h) as srv:
                st, det, _ = YH.evaluate_gate4c_runs(
                    srv.base_url, "acme/app", 42, live_meta, req_tier, "tok", git_parents, git_is_anc, sleep_fn=lambda _: None, **extra
                )
                return st, det

        run_ok = {"id": 1001, "run_attempt": 1, "path": ".github/workflows/agent-pr-verify.yml", "status": "completed", "conclusion": "success", "head_sha": SHA_HEAD, "pull_requests": [{"number": 42}]}
        jobs_ok = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "completed", "conclusion": "success", "steps": [
            _make_attest_step(run_id=1001, attempt=1, tier="light"),
            {"name": YH.TIER_STEP_NAMES["light"], "status": "completed", "conclusion": "success"},
        ]}]}
        self.assertEqual(_run_eval({"total_count": 1, "workflow_runs": [run_ok]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_ok)}, "light")[0], "Satisfied")

        # Escalation -> Insufficient; rerun attempt=2 heavy -> Satisfied
        self.assertEqual(_run_eval({"total_count": 1, "workflow_runs": [run_ok]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_ok)}, "heavy")[0], "Insufficient")
        run_a2 = {**run_ok, "run_attempt": 2}
        jobs_a2 = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "completed", "conclusion": "success", "steps": [
            _make_attest_step(run_id=1001, attempt=2, tier="heavy"),
            {"name": YH.TIER_STEP_NAMES["heavy"], "status": "completed", "conclusion": "success"},
        ]}]}
        self.assertEqual(_run_eval({"total_count": 1, "workflow_runs": [run_a2]}, {"/repos/acme/app/actions/runs/1001/attempts/2/jobs": (200, jobs_a2)}, "heavy")[0], "Satisfied")

        # [B3] Wrong pull_requests hint on newer FAILED run MUST NOT skip to older successful run!
        run_wrong_hint = {**run_ok, "id": 2001, "conclusion": "failure", "pull_requests": [{"number": 99}]}
        jobs_wrong_hint = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "completed", "conclusion": "failure", "steps": [
            _make_attest_step(pr=42, run_id=2001, attempt=1, tier="light"),
            {"name": YH.TIER_STEP_NAMES["light"], "status": "completed", "conclusion": "failure"},
        ]}]}
        self.assertEqual(
            _run_eval({"total_count": 2, "workflow_runs": [run_wrong_hint, run_ok]}, {
                "/repos/acme/app/actions/runs/2001/attempts/1/jobs": (200, jobs_wrong_hint),
                "/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_ok),
            }, "light")[0],
            "Failed",
        )
        # [B3] Failed attestation carrying pr=99 OR wrong attempt carrying pr=99 MUST NOT skip to older run!
        run_bad_att_pr = {**run_ok, "id": 2002, "run_attempt": 2, "conclusion": "failure"}
        for bad_att in (
            _make_attest_step(pr=99, run_id=2002, attempt=2, tier="light", conclusion="failure"),
            _make_attest_step(pr=99, run_id=2002, attempt=1, tier="light", conclusion="success"),  # wrong attempt!
        ):
            jobs_ba = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "completed", "conclusion": "failure", "steps": [bad_att]}]}
            self.assertEqual(
                _run_eval({"total_count": 2, "workflow_runs": [run_bad_att_pr, run_ok]}, {
                    "/repos/acme/app/actions/runs/2002/attempts/2/jobs": (200, jobs_ba),
                    "/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_ok),
                }, "light")[0],
                "Failed",
            )
        # [B3] Legitimate completed+successful+identity-bound PR #99 run sharing SHA IS safely excluded!
        run_legit_99 = {**run_ok, "id": 2003, "pull_requests": []}
        jobs_legit_99 = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "completed", "conclusion": "success", "steps": [
            _make_attest_step(pr=99, run_id=2003, attempt=1, tier="heavy"),
            {"name": YH.TIER_STEP_NAMES["heavy"], "status": "completed", "conclusion": "success"},
        ]}]}
        self.assertEqual(
            _run_eval({"total_count": 2, "workflow_runs": [run_legit_99, run_ok]}, {
                "/repos/acme/app/actions/runs/2003/attempts/1/jobs": (200, jobs_legit_99),
                "/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_ok),
            }, "heavy")[0],
            "Insufficient",
        )

        # [B4] Post-step failure / job failure while run is in_progress -> MUST return Failed (NEVER Satisfied!)
        run_ip = {**run_ok, "status": "in_progress", "conclusion": None}
        jobs_post_fail = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "completed", "conclusion": "failure", "steps": [
            _make_attest_step(run_id=1001, attempt=1, tier="light"),
            {"name": YH.TIER_STEP_NAMES["light"], "status": "completed", "conclusion": "success"},
            {"name": "Upload Report", "status": "completed", "conclusion": "failure"},
        ]}]}
        self.assertEqual(_run_eval({"total_count": 1, "workflow_runs": [run_ip]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_post_fail)}, "light")[0], "Failed")

        # [B4] Post-step still running after Tier: light succeeded -> Pending (not prematurely Satisfied!)
        jobs_post_ip = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "in_progress", "conclusion": None, "steps": [
            _make_attest_step(run_id=1001, attempt=1, tier="light"),
            {"name": YH.TIER_STEP_NAMES["light"], "status": "completed", "conclusion": "success"},
            {"name": "Upload Report", "status": "in_progress", "conclusion": None},
        ]}]}
        self.assertEqual(_run_eval({"total_count": 1, "workflow_runs": [run_ip]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_post_ip)}, "light")[0], "Pending")

        # [B4] Duplicate Tier step names -> Failed; Unknown Tier step -> Failed; Queued run -> Pending; Valid in_progress -> Satisfied!
        jobs_dup = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "completed", "conclusion": "success", "steps": [
            _make_attest_step(run_id=1001, attempt=1, tier="light"),
            {"name": YH.TIER_STEP_NAMES["light"], "status": "completed", "conclusion": "success"},
            {"name": YH.TIER_STEP_NAMES["light"], "status": "completed", "conclusion": "skipped"},
        ]}]}
        self.assertEqual(_run_eval({"total_count": 1, "workflow_runs": [run_ok]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_dup)}, "light")[0], "Failed")

        jobs_unk = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "completed", "conclusion": "success", "steps": [
            _make_attest_step(run_id=1001, attempt=1, tier="light"),
            {"name": "Tier: ultra — Unexpected", "status": "completed", "conclusion": "success"},
            {"name": YH.TIER_STEP_NAMES["light"], "status": "completed", "conclusion": "success"},
        ]}]}
        self.assertEqual(_run_eval({"total_count": 1, "workflow_runs": [run_ok]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_unk)}, "light")[0], "Failed")

        run_queued = {**run_ok, "status": "queued", "conclusion": None}
        jobs_queued = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "queued", "conclusion": None, "steps": []}]}
        self.assertEqual(_run_eval({"total_count": 1, "workflow_runs": [run_queued]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_queued)}, "light")[0], "Pending")

        jobs_setup_win = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "in_progress", "conclusion": None, "steps": [
            _make_attest_step(run_id=1001, attempt=1, tier="light"),
            {"name": "Setup Node", "status": "in_progress", "conclusion": None},
            {"name": YH.TIER_STEP_NAMES["light"], "status": "queued", "conclusion": None},
        ]}]}
        self.assertEqual(_run_eval({"total_count": 1, "workflow_runs": [run_ip]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_setup_win)}, "light"), ("Pending", "attested_setup_in_progress"))

        jobs_valid_ip = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "in_progress", "conclusion": None, "steps": [
            _make_attest_step(run_id=1001, attempt=1, tier="light"),
            {"name": YH.TIER_STEP_NAMES["light"], "status": "in_progress", "conclusion": None},
        ]}]}
        self.assertEqual(_run_eval({"total_count": 1, "workflow_runs": [run_ip]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_valid_ip)}, "light")[0], "Satisfied")

        # [B4] run.status=in_progress with terminal failing run.conclusion MUST return Failed (NEVER Satisfied!)
        for bad_run_conc in ("failure", "cancelled", "timed_out", "action_required"):
            run_ip_bad = {**run_ip, "conclusion": bad_run_conc}
            self.assertEqual(
                _run_eval({"total_count": 1, "workflow_runs": [run_ip_bad]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_valid_ip)}, "light")[0],
                "Failed",
                f"[B4] run.status=in_progress with conclusion={bad_run_conc} returned non-Failed!",
            )

        # [C1] Stale merge commit M=merge(P,H) rejected as Insufficient!
        jobs_stale = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "completed", "conclusion": "success", "steps": [
            _make_attest_step(run_id=1001, attempt=1, tier="light", tested=SHA_MERGE_STALE, p1=SHA_OLD_P, p2=SHA_HEAD),
            {"name": YH.TIER_STEP_NAMES["light"], "status": "completed", "conclusion": "success"},
        ]}]}
        self.assertEqual(_run_eval({"total_count": 1, "workflow_runs": [run_ok]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_stale)}, "light")[0], "Insufficient")

        # [B5] Missing required keys in runs/jobs/steps (zero KeyError!), early empty page -> MALFORMED_RESPONSE, jobs truncated even when target on page 1 -> PAGINATION_TRUNCATED!
        run_no_conc = {k: v for k, v in run_ok.items() if k != "conclusion"}
        self.assertEqual(_run_eval({"total_count": 1, "workflow_runs": [run_no_conc]}, {}, "light")[0], "MALFORMED_RESPONSE")
        job_no_status = {"total_count": 1, "jobs": [{"name": "tiered-verify", "conclusion": "success", "steps": []}]}
        self.assertEqual(_run_eval({"total_count": 1, "workflow_runs": [run_ok]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, job_no_status)}, "light")[0], "MALFORMED_RESPONSE")
        step_no_conc = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "completed", "conclusion": "success", "steps": [{"name": "x", "status": "completed"}]}]}
        self.assertEqual(_run_eval({"total_count": 1, "workflow_runs": [run_ok]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, step_no_conc)}, "light")[0], "MALFORMED_RESPONSE")
        self.assertEqual(_run_eval({"total_count": 350, "workflow_runs": []}, {}, "light")[0], "MALFORMED_RESPONSE")
        jobs_trunc_page1 = {"total_count": 350, "jobs": [jobs_ok["jobs"][0]] + [{"name": "other", "status": "completed", "conclusion": "success", "steps": []}] * 99}
        self.assertEqual(_run_eval({"total_count": 1, "workflow_runs": [run_ok]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_trunc_page1)}, "light")[0], "PAGINATION_TRUNCATED")

        # [B3]/[C3] Attempt 404 on newest completed run fails closed (never falls back to older run!)
        run_new_404 = {**run_ok, "id": 2006, "run_attempt": 2}
        self.assertEqual(_run_eval({"total_count": 2, "workflow_runs": [run_new_404, run_ok]}, {"/repos/acme/app/actions/runs/1001/attempts/1/jobs": (200, jobs_ok)}, "light")[0], "ATTEMPT_JOBS_MISSING")


class TestLegacyCiAuditGolden(unittest.TestCase):
    """Wave-1 Suite 3: legacy_ci_audit across BOTH PyYAML & Ruby backends ([B2]) + consumer compatibility."""

    def test_audit_both_pyyaml_and_ruby_backends_and_consumer_compatibility(self) -> None:
        backends: List[str] = []
        try:
            import yaml as _y  # noqa: F401
            backends.append("pyyaml")
        except ImportError:
            pass
        if shutil.which("ruby"):
            backends.append("ruby")
        self.assertTrue(len(backends) >= 1, "Expected at least one YAML backend (PyYAML or Ruby)")

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            empty_res = YH.audit_legacy_ci_workflows(root)
            self.assertEqual(empty_res["workflows"], [])
            self.assertEqual(empty_res["unfiltered_pr_ci_count"], 0)
            self.assertEqual(empty_res["actionable_workflows_count"], 0)
            wfd = root / ".github" / "workflows"
            wfd.mkdir(parents=True)
            (wfd / "agent-pr-gate.yml").write_text("on: pull_request\njobs: {}\n", encoding="utf-8")
            (wfd / "agent-pr-verify.yml").write_text(
                "on:\n  pull_request:\n    types: [opened, synchronize]\njobs:\n  tiered-verify:\n    runs-on: ubuntu-latest\n"
                "    steps:\n      - name: Tier light\n        run: npm ci && npx tsc --noEmit && npm test\n",
                encoding="utf-8",
            )
            (wfd / "ci-str.yml").write_text("on: pull_request\njobs: {}\n", encoding="utf-8")
            (wfd / "ci-arr.yml").write_text("on: [push, pull_request]\njobs: {t: {runs-on: ubuntu-latest}}\n", encoding="utf-8")
            (wfd / "ci-map-unfiltered.yml").write_text("on:\n  push:\n    branches: [main]\n  pull_request:\njobs: {}\n", encoding="utf-8")
            (wfd / "ci-map-filtered.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\nconcurrency:\n  group: g\n  cancel-in-progress: true\n"
                "jobs:\n  test:\n    if: github.event_name != 'pull_request' || (github.base_ref == github.event.repository.default_branch && !github.event.pull_request.draft)\n"
                "    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-push-only.yaml").write_text("on:\n  push:\n    tags: ['v*']\njobs: {}\n", encoding="utf-8")
            (wfd / "ci-push-ignore-main.yml").write_text("on:\n  push:\n    branches-ignore: [main]\njobs: {}\n", encoding="utf-8")
            (wfd / "ci-broken.yml").write_text("on: [broken\n", encoding="utf-8")
            (wfd / "ci-manan.yml").write_text(
                "name: CI\non:\n  push:\n    branches: [main]\n  pull_request:\nconcurrency:\n  group: ci-${{ github.ref }}\n"
                "  cancel-in-progress: ${{ github.ref != 'refs/heads/main' }}\njobs:\n  gateway:\n    runs-on: [self-hosted, macOS, ARM64]\n"
                "    steps:\n      - run: npm test\n      - run: cargo test --workspace\n",
                encoding="utf-8",
            )
            (wfd / "ci-metadata-and-dyn.yml").write_text(
                "on:\n  push:\n    branches: [main]\n  pull_request:\n    types: [opened, edited]\n    paths: ['api/**']\n"
                "concurrency:\n  group: g\n  cancel-in-progress: ${{ vars.CUSTOM_CANCEL == '1' }}\n"
                "jobs:\n  check:\n    if: github.event_name != 'pull_request' || github.base_ref == 'main'\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-compound-false-selfhosted.yml").write_text(
                "on:\n  push:\n    branches: [main]\n  pull_request:\n    paths: ['src/**']\n"
                "concurrency:\n  group: g\n  cancel-in-progress: ${{ github.event_name == 'pull_request' && !startsWith(github.ref, 'refs/tags/') }}\n"
                "jobs:\n  run:\n    if: github.event_name != 'pull_request' || (github.base_ref == 'main' && !github.event.pull_request.draft)\n"
                "    runs-on: [self-hosted, macOS]\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-cancel-bool-false.yml").write_text(
                "on:\n  push:\n    branches: [main]\nconcurrency:\n  group: g\n  cancel-in-progress: false\njobs:\n  j:\n    runs-on: ubuntu-latest\n",
                encoding="utf-8",
            )
            (wfd / "ci-cancel-str-false.yml").write_text(
                "on:\n  push:\n    branches: [main]\nconcurrency:\n  group: g\n  cancel-in-progress: 'false'\njobs:\n  j:\n    runs-on: ubuntu-latest\n",
                encoding="utf-8",
            )
            (wfd / "ci-cancel-unknown-compound.yml").write_text(
                "on:\n  push:\n    branches: [main]\nconcurrency:\n  group: g\n  cancel-in-progress: ${{ github.actor != 'bot' && !startsWith(github.ref, 'refs/tags/') }}\njobs:\n  j:\n    runs-on: ubuntu-latest\n",
                encoding="utf-8",
            )
            (wfd / "ci-or-broken-guard.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n  j:\n    if: github.base_ref == 'main' || !github.event.pull_request.draft\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-pr-only-valid-guard.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n  j:\n    if: ${{ !github.event.pull_request.draft && github.base_ref == 'main' }}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-always-needs-bypass.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n  gate:\n    if: github.event_name != 'pull_request' || (github.base_ref == 'main' && !github.event.pull_request.draft)\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo gate\n  test:\n    needs: gate\n    if: always()\n    runs-on: [self-hosted, macOS]\n    steps:\n      - run: echo test\n",
                encoding="utf-8",
            )
            real_verify_txt = (REPO_ROOT / ".github" / "workflows" / "verify.yml").read_text(encoding="utf-8")
            self.assertIn("tier: ${{ steps.resolve.outputs.tier }}", real_verify_txt)
            tier_job_yaml = real_verify_txt[real_verify_txt.index("  tier:\n"):real_verify_txt.index("\n  verify-light:\n")]

            (wfd / "ci-tiered-rogue-job.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n"
                + tier_job_yaml
                + "\n  verify-light:\n    needs: tier\n    if: needs.tier.outputs.tier == 'light'\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n  rogue:\n    needs: tier\n    if: always()\n    runs-on: self-hosted\n    steps:\n      - run: echo rogue\n",
                encoding="utf-8",
            )
            (wfd / "ci-partial-job-concurrency.yml").write_text(
                "on:\n  push:\n    branches: [main]\njobs:\n  j1:\n    concurrency:\n      group: j1-${{ github.ref }}\n      cancel-in-progress: true\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo j1\n  j2:\n    runs-on: self-hosted\n    steps:\n      - run: echo j2\n",
                encoding="utf-8",
            )
            (wfd / "ci-job-override-cancel-false.yml").write_text(
                "on:\n  push:\n    branches: [main]\nconcurrency:\n  group: top-${{ github.ref }}\n  cancel-in-progress: true\njobs:\n  j1:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo j1\n  j2:\n    concurrency:\n      group: j2-${{ github.ref }}\n      cancel-in-progress: false\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo j2\n",
                encoding="utf-8",
            )
            (wfd / "ci-job-override-cancel-str.yml").write_text(
                "on:\n  push:\n    branches: [main]\nconcurrency:\n  group: top-${{ github.ref }}\n  cancel-in-progress: true\njobs:\n  j1:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo j1\n  j2:\n    concurrency: job-${{ github.ref }}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo j2\n",
                encoding="utf-8",
            )
            (wfd / "ci-guarded-downstream-implicit.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n  gate:\n    if: github.event_name != 'pull_request' || (github.base_ref == 'main' && !github.event.pull_request.draft)\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo gate\n  deploy:\n    needs: gate\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo deploy\n",
                encoding="utf-8",
            )
            (wfd / "ci-yaml-bool-job-key.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n  no:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo bool-job-key\n",
                encoding="utf-8",
            )
            (wfd / "ci-tiered-ne-heavy-bypass.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n"
                + tier_job_yaml
                + "\n  verify-light:\n    needs: tier\n    if: needs.tier.outputs.tier == 'light'\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo light\n  verify-not-heavy:\n    needs: tier\n    if: needs.tier.outputs.tier != 'heavy'\n    runs-on: self-hosted\n    steps:\n      - run: echo runs-on-skip\n",
                encoding="utf-8",
            )
            (wfd / "ci-yaml-bool-key-collision.yml").write_text(
                "on:\n  push:\n    branches: [main]\n  pull_request:\n    paths: ['src/**']\njobs:\n  no:\n    runs-on: self-hosted\n    steps:\n      - run: echo unguarded\n  off:\n    if: github.event_name != 'pull_request' || (github.base_ref == 'main' && !github.event.pull_request.draft)\n    concurrency:\n      group: off-${{ github.ref }}\n      cancel-in-progress: true\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo guarded\n",
                encoding="utf-8",
            )
            (wfd / "ci-yaml-dup-key.yml").write_text(
                "on: pull_request\njobs:\n  dup:\n    runs-on: self-hosted\n  dup:\n    runs-on: ubuntu-latest\n",
                encoding="utf-8",
            )
            (wfd / "ci-multi-doc-broken-tail.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n  ok:\n    if: github.event_name != 'pull_request' || (github.base_ref == 'main' && !github.event.pull_request.draft)\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n---\non: [\n",
                encoding="utf-8",
            )
            (wfd / "ci-multi-doc-two-valid.yml").write_text(
                "on:\n  push:\n    tags: ['v*']\njobs: {}\n---\non:\n  pull_request:\njobs: {}\n",
                encoding="utf-8",
            )
            (wfd / "ci-empty-doc.yml").write_text("# empty workflow file\n", encoding="utf-8")
            (wfd / "ci-conc-per-run-wf.yml").write_text(
                "on:\n  push:\n    branches: [main]\nconcurrency:\n  group: ci-${{ github.run_id }}\n  cancel-in-progress: true\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-conc-per-run-job.yml").write_text(
                "on:\n  push:\n    branches: [main]\njobs:\n  j:\n    concurrency:\n      group: job-${{ github.sha }}\n      cancel-in-progress: true\n    runs-on: self-hosted\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-conc-per-run-bracket-wf.yml").write_text(
                "on:\n  push:\n    branches: [main]\nconcurrency:\n  group: ci-${{ github['run_id'] }}\n  cancel-in-progress: true\njobs:\n  test:\n    runs-on: self-hosted\n    steps:\n      - run: npm test\n",
                encoding="utf-8",
            )
            (wfd / "ci-conc-per-run-bracket-sha.yml").write_text(
                "on:\n  push:\n    branches: [main]\njobs:\n  j:\n    concurrency:\n      group: job-${{ github[\"sha\"] }}\n      cancel-in-progress: true\n    runs-on: self-hosted\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-conc-per-run-bracket-nested.yml").write_text(
                "on:\n  push:\n    branches: [main]\nconcurrency:\n  group: ci-${{ github['event']['after'] }}\n  cancel-in-progress: true\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-conc-bracket-cancel-false.yml").write_text(
                "on:\n  push:\n    branches: [main]\nconcurrency:\n  group: ci-${{ github['ref'] }}\n  cancel-in-progress: ${{ github['ref'] != 'refs/heads/main' }}\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-conc-head-commit-url.yml").write_text(
                "on:\n  push:\n    branches: [main]\nconcurrency:\n  group: ci-${{ github.event.head_commit.url }}\n  cancel-in-progress: true\njobs:\n  test:\n    runs-on: self-hosted\n    steps:\n      - run: npm test\n",
                encoding="utf-8",
            )
            (wfd / "ci-conc-commits-arr-id.yml").write_text(
                "on:\n  push:\n    branches: [main]\nconcurrency:\n  group: ci-${{ github.event.commits[0].id }}\n  cancel-in-progress: true\njobs:\n  test:\n    runs-on: self-hosted\n    steps:\n      - run: npm test\n",
                encoding="utf-8",
            )
            (wfd / "ci-conc-stable-or-fallback.yml").write_text(
                "on:\n  push:\n    branches: [main]\nconcurrency:\n  group: ci-${{ github.event_name }}-${{ github.event.pull_request.number || github.ref }}\n  cancel-in-progress: true\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-conc-top-false-all-jobs-true.yml").write_text(
                "on:\n  push:\n    branches: [main]\nconcurrency:\n  group: wf-${{ github.ref }}\n  cancel-in-progress: false\njobs:\n  j1:\n    concurrency:\n      group: j1-${{ github.ref }}\n      cancel-in-progress: true\n    runs-on: self-hosted\n    steps:\n      - run: echo 1\n  j2:\n    concurrency:\n      group: j2-${{ github.ref }}\n      cancel-in-progress: true\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo 2\n",
                encoding="utf-8",
            )
            (wfd / "ci-conc-top-true-all-jobs-true.yml").write_text(
                "on:\n  push:\n    branches: [main]\nconcurrency:\n  group: wf-${{ github.ref }}\n  cancel-in-progress: true\njobs:\n  j1:\n    concurrency:\n      group: j1-${{ github.ref }}\n      cancel-in-progress: true\n    runs-on: self-hosted\n    steps:\n      - run: echo 1\n  j2:\n    concurrency:\n      group: j2-${{ github.ref }}\n      cancel-in-progress: true\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo 2\n",
                encoding="utf-8",
            )
            (wfd / "ci-conc-dynamic-matrix.yml").write_text(
                "on:\n  push:\n    branches: [main]\njobs:\n  test:\n    strategy:\n      matrix:\n        run: [\"${{ github.run_id }}\"]\n    concurrency:\n      group: test-${{ matrix.run }}\n      cancel-in-progress: true\n    runs-on: self-hosted\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-conc-static-matrix.yml").write_text(
                "on:\n  push:\n    branches: [main]\njobs:\n  test:\n    strategy:\n      matrix:\n        os: [ubuntu-latest, macos-latest]\n    concurrency:\n      group: test-${{ github.ref }}-${{ matrix.os }}\n      cancel-in-progress: true\n    runs-on: self-hosted\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-push-glob-ma-star.yml").write_text(
                "on:\n  push:\n    branches: ['ma*']\njobs:\n  test:\n    runs-on: self-hosted\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-push-glob-exclude-main.yml").write_text(
                "on:\n  push:\n    branches: ['**', '!main']\njobs:\n  test:\n    runs-on: self-hosted\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-push-glob-combo-reinclude.yml").write_text(
                "on:\n  push:\n    branches: ['**', '!ma*', 'main']\njobs:\n  test:\n    runs-on: self-hosted\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-push-ignore-glob-reinclude.yml").write_text(
                "on:\n  push:\n    branches-ignore: ['ma*', '!main']\njobs:\n  test:\n    runs-on: self-hosted\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-push-ignore-glob-ma.yml").write_text(
                "on:\n  push:\n    branches-ignore: ['ma*']\njobs:\n  test:\n    runs-on: self-hosted\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-runson-obj-arr.yml").write_text(
                "on:\n  push:\n    branches: [main]\njobs:\n  test:\n    runs-on:\n      labels: [self-hosted, linux]\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-runson-obj-str.yml").write_text(
                "on:\n  push:\n    branches: [main]\njobs:\n  test:\n    runs-on:\n      group: custom-pool\n      labels: self-hosted\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-wrong-trunk-guard.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n  test:\n    runs-on: self-hosted\n    if: github.base_ref == 'master' && !github.event.pull_request.draft\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-cancel-not-master-on-main.yml").write_text(
                "on:\n  push:\n    branches: [main]\nconcurrency:\n  group: ci-${{ github.ref }}\n  cancel-in-progress: ${{ github.ref_name != 'master' }}\njobs:\n  test:\n    runs-on: self-hosted\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-tiered-smuggled-step.yml").write_text(
                real_verify_txt.replace("      - name: Resolve Verification Tier\n", "      - name: Smuggled Test\n        run: npm test\n      - name: Resolve Verification Tier\n", 1),
                encoding="utf-8",
            )
            (wfd / "ci-yaml-seq-merge.yml").write_text(
                "on: pull_request\njobs:\n  test:\n    <<: [{runs-on: self-hosted, steps: [{run: echo ok}]}]\n",
                encoding="utf-8",
            )
            (wfd / "ci-yaml-anchor-seq-merge.yml").write_text(
                "x-base: &base\n  runs-on: self-hosted\n  steps:\n    - run: echo ok\non: pull_request\njobs:\n  test:\n    <<: [*base]\n",
                encoding="utf-8",
            )
            (wfd / "ci-runson-matrix-sh.yml").write_text(
                "on: pull_request\njobs:\n  test:\n    strategy:\n      matrix:\n        runner: [self-hosted, ubuntu-latest]\n    runs-on: ${{ matrix.runner }}\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-runson-matrix-include-sh.yml").write_text(
                "on: pull_request\njobs:\n  test:\n    strategy:\n      matrix:\n        os: [ubuntu-latest]\n        include:\n          - os: self-hosted\n    runs-on: ${{ matrix.os }}\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-runson-matrix-static-hosted.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n  test:\n    if: github.event_name != 'pull_request' || (github.base_ref == 'main' && !github.event.pull_request.draft)\n    strategy:\n      matrix:\n        os: [ubuntu-latest, macos-latest]\n    runs-on: ${{ matrix.os }}\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-runson-dynamic-undetermined.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n  test:\n    if: github.event_name != 'pull_request' || (github.base_ref == 'main' && !github.event.pull_request.draft)\n    runs-on: ${{ inputs.runner }}\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (wfd / "ci-tiered-static-heavy-output.yml").write_text(
                real_verify_txt.replace("tier: ${{ steps.resolve.outputs.tier }}", "tier: heavy", 1),
                encoding="utf-8",
            )
            (wfd / "ci-tiered-broken-step-ref.yml").write_text(
                real_verify_txt.replace("tier: ${{ steps.resolve.outputs.tier }}", "tier: ${{ steps.missing.outputs.tier }}", 1),
                encoding="utf-8",
            )
            self.assertIn("if gh_out:", real_verify_txt)
            (wfd / "ci-tiered-forced-heavy-override.yml").write_text(
                real_verify_txt.replace("              if gh_out:", '              tier = "heavy"\n              if gh_out:', 1),
                encoding="utf-8",
            )
            self.assertIn("EVENT_NAME: ${{ github.event_name }}", real_verify_txt)
            (wfd / "ci-tiered-tampered-env.yml").write_text(
                real_verify_txt.replace("EVENT_NAME: ${{ github.event_name }}", "EVENT_NAME: push", 1),
                encoding="utf-8",
            )
            (wfd / "ci-tiered-valid.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n"
                + tier_job_yaml
                + "\n  verify-light:\n    needs: tier\n    if: needs.tier.outputs.tier == 'light'\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo light\n  verify-heavy:\n    needs: tier\n    if: needs.tier.outputs.tier == 'heavy'\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo heavy\n",
                encoding="utf-8",
            )
            (wfd / "ci-tiered-mixed-needs-ok.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n"
                + tier_job_yaml
                + "\n  verify-light:\n    needs: tier\n    if: needs.tier.outputs.tier == 'light'\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo light\n  post-light:\n    needs: [tier, verify-light]\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo post\n",
                encoding="utf-8",
            )
            (wfd / "ci-tiered-resolver-only-downstream.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n"
                + tier_job_yaml
                + "\n  verify-light:\n    needs: tier\n    if: needs.tier.outputs.tier == 'light'\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo light\n  unguarded-post:\n    needs: tier\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo runs-on-skip\n",
                encoding="utf-8",
            )
            (wfd / "ci-tiered-mixed-needs-always.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n"
                + tier_job_yaml
                + "\n  verify-light:\n    needs: tier\n    if: needs.tier.outputs.tier == 'light'\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo light\n  always-post:\n    needs: [tier, verify-light]\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo always-runs\n",
                encoding="utf-8",
            )
            (wfd / "ci-tiered-downstream-plain-if.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n"
                + tier_job_yaml
                + "\n  verify-light:\n    needs: tier\n    if: needs.tier.outputs.tier == 'light'\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo light\n  plain-cond-post:\n    needs: verify-light\n    if: github.event.pull_request.draft == false\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo plain-cond\n",
                encoding="utf-8",
            )
            (wfd / "ci-tiered-downstream-status-override.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n"
                + tier_job_yaml
                + "\n  verify-light:\n    needs: tier\n    if: needs.tier.outputs.tier == 'light'\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo light\n  status-override-post:\n    needs: verify-light\n    if: success() || true\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo override\n",
                encoding="utf-8",
            )

            results_by_backend: Dict[str, dict] = {}
            for bk in backends:
                res = YH.audit_legacy_ci_workflows(root, force_backend=bk)
                results_by_backend[bk] = res
                by_f = {x["file"]: x for x in res["workflows"]}
                self.assertNotIn(".github/workflows/agent-pr-gate.yml", by_f)
                self.assertNotIn(".github/workflows/agent-pr-verify.yml", by_f)
                self.assertEqual(by_f[".github/workflows/ci-str.yml"]["risk_flag"], "unfiltered_pr_ci", f"[{bk}] string on: pull_request missed!")
                self.assertEqual(by_f[".github/workflows/ci-arr.yml"]["risk_flag"], "unfiltered_pr_ci", f"[{bk}] array on: missed!")
                self.assertEqual(by_f[".github/workflows/ci-map-unfiltered.yml"]["risk_flag"], "unfiltered_pr_ci", f"[{bk}] mapping on: pull_request missed!")
                self.assertEqual(by_f[".github/workflows/ci-map-filtered.yml"]["risk_flag"], "none")
                self.assertTrue(by_f[".github/workflows/ci-map-filtered.yml"]["has_paths_filter"])
                self.assertTrue(by_f[".github/workflows/ci-map-filtered.yml"]["has_cancel_in_progress"])
                self.assertTrue(by_f[".github/workflows/ci-map-filtered.yml"]["has_bottom_stack_guard"])
                self.assertEqual(by_f[".github/workflows/ci-map-filtered.yml"]["findings"], [])
                self.assertEqual(by_f[".github/workflows/ci-push-only.yaml"]["risk_flag"], "none")
                self.assertFalse(by_f[".github/workflows/ci-push-only.yaml"]["triggers_push_trunk"])
                self.assertIsNone(by_f[".github/workflows/ci-push-only.yaml"]["cancels_main_push"])
                self.assertEqual(by_f[".github/workflows/ci-push-only.yaml"]["findings"], [])
                self.assertFalse(by_f[".github/workflows/ci-push-ignore-main.yml"]["triggers_push_trunk"])
                self.assertIsNone(by_f[".github/workflows/ci-push-ignore-main.yml"]["cancels_main_push"])
                self.assertEqual(by_f[".github/workflows/ci-push-ignore-main.yml"]["findings"], [])
                self.assertEqual(by_f[".github/workflows/ci-broken.yml"]["risk_flag"], "parse_error")
                self.assertIn("parse_error", by_f[".github/workflows/ci-broken.yml"]["findings"])

                # Exact manan-style legacy CI audit verification
                manan_e = by_f[".github/workflows/ci-manan.yml"]
                self.assertTrue(manan_e["triggers_pull_request"])
                self.assertTrue(manan_e["triggers_push_trunk"])
                self.assertFalse(manan_e["has_bottom_stack_guard"])
                self.assertIs(manan_e["cancels_main_push"], False)
                self.assertTrue(manan_e["uses_self_hosted_runner"])
                self.assertTrue(manan_e["overlaps_tiered_verify"])
                for req_f in (
                    "missing_bottom_stack_guard",
                    "main_cancel_disabled",
                    "unfiltered_pr_ci",
                    "self_hosted_contention_risk",
                    "overlaps_tiered_verify",
                ):
                    self.assertIn(req_f, manan_e["findings"], f"[{bk}] manan ci.yml missing finding {req_f}")
                self.assertTrue(len(manan_e["recommendations"]) >= 4)

                # [B5] Metadata edited trigger + base-only (missing !draft) guard + unknown dynamic cancel expression
                meta_e = by_f[".github/workflows/ci-metadata-and-dyn.yml"]
                self.assertTrue(meta_e["triggers_metadata_events"])
                self.assertIn("triggers_metadata_events", meta_e["findings"])
                self.assertIsNone(meta_e["cancels_main_push"])
                self.assertNotIn("main_cancel_disabled", meta_e["findings"])
                self.assertFalse(meta_e["has_bottom_stack_guard"], f"[{bk}] base-only guard without !draft must NOT pass bottom-stack guard!")
                self.assertIn("missing_bottom_stack_guard", meta_e["findings"])

                # [B5] Compound cancel expression that is always false on main push + full non-draft guard on self-hosted
                comp_e = by_f[".github/workflows/ci-compound-false-selfhosted.yml"]
                self.assertTrue(comp_e["has_bottom_stack_guard"])
                self.assertIs(comp_e["cancels_main_push"], False, f"[{bk}] pull_request && !tags must evaluate False on main push!")
                self.assertIn("main_cancel_disabled", comp_e["findings"])
                self.assertIn("self_hosted_contention_risk", comp_e["findings"])

                # [B5] Literal bool false, string 'false', and unknown compound cancel expressions
                bf_e = by_f[".github/workflows/ci-cancel-bool-false.yml"]
                self.assertFalse(bf_e["has_cancel_in_progress"])
                self.assertIs(bf_e["cancels_main_push"], False)
                self.assertIn("main_cancel_disabled", bf_e["findings"])
                sf_e = by_f[".github/workflows/ci-cancel-str-false.yml"]
                self.assertFalse(sf_e["has_cancel_in_progress"])
                self.assertIs(sf_e["cancels_main_push"], False)
                self.assertIn("main_cancel_disabled", sf_e["findings"])
                uc_e = by_f[".github/workflows/ci-cancel-unknown-compound.yml"]
                self.assertTrue(uc_e["has_cancel_in_progress"])
                self.assertIsNone(uc_e["cancels_main_push"])
                self.assertNotIn("main_cancel_disabled", uc_e["findings"])

                # [B5] Closed-form allowlist: OR between base_ref and !draft MUST fail; valid PR-only conjunction MUST pass
                or_e = by_f[".github/workflows/ci-or-broken-guard.yml"]
                self.assertFalse(or_e["has_bottom_stack_guard"], f"[{bk}] base_ref || !draft must NOT pass bottom-stack guard!")
                self.assertIn("missing_bottom_stack_guard", or_e["findings"])
                ok_pr_e = by_f[".github/workflows/ci-pr-only-valid-guard.yml"]
                self.assertTrue(ok_pr_e["has_bottom_stack_guard"], f"[{bk}] valid PR-only !draft && base_ref guard must pass!")
                self.assertEqual(ok_pr_e["findings"], [])

                # [Q3] Partial job coverage: needs+always(), tiered+rogue job, partial job concurrency, job cancel override, and valid implicit downstream skip
                alw_e = by_f[".github/workflows/ci-always-needs-bypass.yml"]
                self.assertFalse(alw_e["has_bottom_stack_guard"], f"[{bk}] needs + if: always() must NOT pass bottom-stack guard!")
                self.assertIn("missing_bottom_stack_guard", alw_e["findings"])
                self.assertIn("self_hosted_contention_risk", alw_e["findings"])

                rogue_e = by_f[".github/workflows/ci-tiered-rogue-job.yml"]
                self.assertFalse(rogue_e["has_bottom_stack_guard"], f"[{bk}] tiered workflow with rogue always() job must NOT pass!")
                self.assertIn("missing_bottom_stack_guard", rogue_e["findings"])
                self.assertIn("self_hosted_contention_risk", rogue_e["findings"])

                pconc_e = by_f[".github/workflows/ci-partial-job-concurrency.yml"]
                self.assertIs(pconc_e["cancels_main_push"], False, f"[{bk}] unguarded job without concurrency must fail cancels_main_push!")
                self.assertIn("main_cancel_disabled", pconc_e["findings"])
                self.assertIn("self_hosted_contention_risk", pconc_e["findings"])

                jover_e = by_f[".github/workflows/ci-job-override-cancel-false.yml"]
                self.assertIs(jover_e["cancels_main_push"], False, f"[{bk}] job-level cancel-in-progress:false override must fail cancels_main_push!")
                self.assertIn("main_cancel_disabled", jover_e["findings"])

                jstr_e = by_f[".github/workflows/ci-job-override-cancel-str.yml"]
                self.assertIs(jstr_e["cancels_main_push"], False, f"[{bk}] job-level string concurrency override must fail cancels_main_push!")
                self.assertIn("main_cancel_disabled", jstr_e["findings"])

                imp_e = by_f[".github/workflows/ci-guarded-downstream-implicit.yml"]
                self.assertTrue(imp_e["has_bottom_stack_guard"], f"[{bk}] implicit success() downstream job of guarded upstream should pass!")
                self.assertEqual(imp_e["findings"], [])

                # [B1] Unquoted YAML boolean-like job key 'no' must not crash PyYAML backend and must flag missing guard
                bool_e = by_f[".github/workflows/ci-yaml-bool-job-key.yml"]
                self.assertEqual(bool_e["parse_status"], "ok")
                self.assertFalse(bool_e["has_bottom_stack_guard"], f"[{bk}] unguarded 'no' job must fail bottom-stack guard!")
                self.assertIn("missing_bottom_stack_guard", bool_e["findings"])

                # [B5] Tiered workflow with if: needs.tier.outputs.tier != 'heavy' runs on 'skip' -> must fail closed!
                ne_e = by_f[".github/workflows/ci-tiered-ne-heavy-bypass.yml"]
                self.assertFalse(ne_e["has_bottom_stack_guard"], f"[{bk}] != 'heavy' runs on skip and must NOT pass bottom-stack guard!")
                self.assertIn("missing_bottom_stack_guard", ne_e["findings"])
                self.assertIn("self_hosted_contention_risk", ne_e["findings"])

                # [Q2] YAML 1.1 boolean-like job keys 'no' and 'off' must stay distinct (never fold), and duplicate keys fail closed!
                coll_e = by_f[".github/workflows/ci-yaml-bool-key-collision.yml"]
                self.assertEqual(coll_e["parse_status"], "ok")
                self.assertTrue(coll_e["uses_self_hosted_runner"], f"[{bk}] 'no' self-hosted job collapsed into 'off'!")
                self.assertFalse(coll_e["has_bottom_stack_guard"], f"[{bk}] unguarded 'no' job hidden by 'off'!")
                self.assertIs(coll_e["cancels_main_push"], False, f"[{bk}] 'no' job missing concurrency hidden by 'off'!")
                for req_cf in ("missing_bottom_stack_guard", "main_cancel_disabled", "self_hosted_contention_risk"):
                    self.assertIn(req_cf, coll_e["findings"], f"[{bk}] missing {req_cf} on no/off collision fixture")
                dup_e = by_f[".github/workflows/ci-yaml-dup-key.yml"]
                self.assertEqual(dup_e["parse_status"], "error")
                self.assertEqual(dup_e["risk_flag"], "parse_error")
                self.assertIn("parse_error", dup_e["findings"])

                # [R4-Q2] Multi-document broken tail, two valid documents, and empty YAML MUST all fail closed identically on PyYAML & Ruby!
                for bad_doc in (
                    ".github/workflows/ci-multi-doc-broken-tail.yml",
                    ".github/workflows/ci-multi-doc-two-valid.yml",
                    ".github/workflows/ci-empty-doc.yml",
                ):
                    bd_e = by_f[bad_doc]
                    self.assertEqual(bd_e["parse_status"], "error", f"[{bk}] {bad_doc} must fail closed as parse_error!")
                    self.assertEqual(bd_e["risk_flag"], "parse_error", f"[{bk}] {bad_doc} risk_flag")
                    self.assertEqual(bd_e["findings"], ["parse_error"], f"[{bk}] {bad_doc} findings")

                # [R4-Q3] Per-run unique concurrency groups (github.run_id / github.sha) MUST NOT count as cancelling prior main pushes!
                pr_wf = by_f[".github/workflows/ci-conc-per-run-wf.yml"]
                self.assertIs(pr_wf["cancels_main_push"], False, f"[{bk}] workflow per-run group must fail cancels_main_push!")
                self.assertIn("main_cancel_disabled", pr_wf["findings"])
                pr_job = by_f[".github/workflows/ci-conc-per-run-job.yml"]
                self.assertIs(pr_job["cancels_main_push"], False, f"[{bk}] job per-run group must fail cancels_main_push!")
                self.assertIn("main_cancel_disabled", pr_job["findings"])
                self.assertIn("self_hosted_contention_risk", pr_job["findings"])

                # [R5-Q1] Bracket-indexed per-run groups (github['run_id'], github["sha"], github['event']['after']) & bracket cancel expr!
                pr_bw = by_f[".github/workflows/ci-conc-per-run-bracket-wf.yml"]
                self.assertIs(pr_bw["cancels_main_push"], False, f"[{bk}] bracket github['run_id'] must fail cancels_main_push!")
                self.assertIn("main_cancel_disabled", pr_bw["findings"])
                self.assertIn("self_hosted_contention_risk", pr_bw["findings"])
                pr_bs = by_f[".github/workflows/ci-conc-per-run-bracket-sha.yml"]
                self.assertIs(pr_bs["cancels_main_push"], False, f"[{bk}] bracket github[\"sha\"] must fail cancels_main_push!")
                self.assertIn("main_cancel_disabled", pr_bs["findings"])
                self.assertIn("self_hosted_contention_risk", pr_bs["findings"])
                pr_bn = by_f[".github/workflows/ci-conc-per-run-bracket-nested.yml"]
                self.assertIs(pr_bn["cancels_main_push"], False, f"[{bk}] nested bracket github['event']['after'] must fail cancels_main_push!")
                self.assertIn("main_cancel_disabled", pr_bn["findings"])
                pr_bc = by_f[".github/workflows/ci-conc-bracket-cancel-false.yml"]
                self.assertIs(pr_bc["cancels_main_push"], False, f"[{bk}] bracket github['ref'] != 'refs/heads/main' must fail cancels_main_push!")
                self.assertIn("main_cancel_disabled", pr_bc["findings"])

                # [R6-Q1] Closed-form stable group allowlist: head_commit.url & commits[0].id fail closed; stable PR/ref fallback passes!
                for unstab_wf in (".github/workflows/ci-conc-head-commit-url.yml", ".github/workflows/ci-conc-commits-arr-id.yml"):
                    ue = by_f[unstab_wf]
                    self.assertIs(ue["cancels_main_push"], False, f"[{bk}] {unstab_wf} must fail cancels_main_push!")
                    self.assertIn("main_cancel_disabled", ue["findings"])
                    self.assertIn("self_hosted_contention_risk", ue["findings"])
                stab_e = by_f[".github/workflows/ci-conc-stable-or-fallback.yml"]
                self.assertIs(stab_e["cancels_main_push"], True, f"[{bk}] stable event_name/pr.number||ref group must pass cancels_main_push!")
                self.assertEqual(stab_e["findings"], [])

                # [R6-B1] Workflow-level cancel-in-progress:false still blocks even when ALL jobs set cancel-in-progress:true; both true passes!
                tf_jt = by_f[".github/workflows/ci-conc-top-false-all-jobs-true.yml"]
                self.assertIs(tf_jt["cancels_main_push"], False, f"[{bk}] top-level cancel-in-progress:false must override all-jobs true!")
                self.assertIn("main_cancel_disabled", tf_jt["findings"])
                self.assertIn("self_hosted_contention_risk", tf_jt["findings"])
                tt_jt = by_f[".github/workflows/ci-conc-top-true-all-jobs-true.yml"]
                self.assertIs(tt_jt["cancels_main_push"], True, f"[{bk}] top-level true + all-jobs true must pass cancels_main_push!")
                self.assertEqual(tt_jt["findings"], [])

                # [R7-Q1] Dynamic matrix value in concurrency.group fails closed; proven static matrix passes!
                dyn_m = by_f[".github/workflows/ci-conc-dynamic-matrix.yml"]
                self.assertIs(dyn_m["cancels_main_push"], False, f"[{bk}] dynamic matrix.run=${{{{ github.run_id }}}} must fail cancels_main_push!")
                self.assertIn("main_cancel_disabled", dyn_m["findings"])
                self.assertIn("self_hosted_contention_risk", dyn_m["findings"])
                stat_m = by_f[".github/workflows/ci-conc-static-matrix.yml"]
                self.assertIs(stat_m["cancels_main_push"], True, f"[{bk}] proven static matrix.os group must pass cancels_main_push!")
                self.assertEqual(stat_m["findings"], [])

                # [R7-Q2] Branch glob matching: inclusion, exclusion, combo re-inclusion, and branches-ignore globs!
                for hit_wf in (
                    ".github/workflows/ci-push-glob-ma-star.yml",
                    ".github/workflows/ci-push-glob-combo-reinclude.yml",
                    ".github/workflows/ci-push-ignore-glob-reinclude.yml",
                ):
                    he = by_f[hit_wf]
                    self.assertTrue(he["triggers_push_trunk"], f"[{bk}] {hit_wf} must match trunk push!")
                    self.assertIs(he["cancels_main_push"], False)
                    self.assertIn("main_cancel_disabled", he["findings"])
                    self.assertIn("self_hosted_contention_risk", he["findings"])
                for miss_wf in (
                    ".github/workflows/ci-push-glob-exclude-main.yml",
                    ".github/workflows/ci-push-ignore-glob-ma.yml",
                ):
                    me = by_f[miss_wf]
                    self.assertFalse(me["triggers_push_trunk"], f"[{bk}] {miss_wf} must exclude trunk push!")
                    self.assertIsNone(me["cancels_main_push"])
                    self.assertEqual(me["findings"], [])

                # [R7-Q3] runs-on object form with labels (array and string) detects self-hosted runner!
                for ro_wf in (".github/workflows/ci-runson-obj-arr.yml", ".github/workflows/ci-runson-obj-str.yml"):
                    roe = by_f[ro_wf]
                    self.assertTrue(roe["uses_self_hosted_runner"], f"[{bk}] {ro_wf} missed self-hosted runner in runs-on.labels!")
                    self.assertIn("self_hosted_contention_risk", roe["findings"])

                # [R8-Q1/Q2] Wrong-trunk guard (master on main repo) fails; cancel != 'master' on main passes; smuggled step in tier resolver fails!
                wtg = by_f[".github/workflows/ci-wrong-trunk-guard.yml"]
                self.assertFalse(wtg["has_bottom_stack_guard"], f"[{bk}] master guard on main repo must fail!")
                self.assertIn("missing_bottom_stack_guard", wtg["findings"])
                self.assertIn("self_hosted_contention_risk", wtg["findings"])
                cnm = by_f[".github/workflows/ci-cancel-not-master-on-main.yml"]
                self.assertIs(cnm["cancels_main_push"], True, f"[{bk}] ref_name != 'master' cancels main push!")
                self.assertEqual(cnm["findings"], [])
                smug = by_f[".github/workflows/ci-tiered-smuggled-step.yml"]
                self.assertFalse(smug["has_bottom_stack_guard"], f"[{bk}] tier resolver with smuggled run step must fail!")
                self.assertIn("missing_bottom_stack_guard", smug["findings"])

                # [R9-Q1] YAML sequence merge (inline & alias) MUST preserve fields identically across PyYAML & Ruby!
                for sm_wf in (".github/workflows/ci-yaml-seq-merge.yml", ".github/workflows/ci-yaml-anchor-seq-merge.yml"):
                    sme = by_f[sm_wf]
                    self.assertEqual(sme["parse_status"], "ok")
                    self.assertIs(sme["uses_self_hosted_runner"], True, f"[{bk}] {sm_wf} lost self-hosted from sequence merge!")
                    self.assertIn("self_hosted_contention_risk", sme["findings"])

                # [R9-Q2] Static matrix (direct & include) runs-on resolves self-hosted; static non-SH returns False; dynamic returns None!
                for ms_wf in (".github/workflows/ci-runson-matrix-sh.yml", ".github/workflows/ci-runson-matrix-include-sh.yml"):
                    mse = by_f[ms_wf]
                    self.assertIs(mse["uses_self_hosted_runner"], True, f"[{bk}] {ms_wf} missed self-hosted in static matrix!")
                    self.assertIn("self_hosted_contention_risk", mse["findings"])
                msh = by_f[".github/workflows/ci-runson-matrix-static-hosted.yml"]
                self.assertIs(msh["uses_self_hosted_runner"], False, f"[{bk}] static non-self-hosted matrix must return False!")
                self.assertEqual(msh["findings"], [])
                mdu = by_f[".github/workflows/ci-runson-dynamic-undetermined.yml"]
                self.assertIsNone(mdu["uses_self_hosted_runner"], f"[{bk}] dynamic runs-on expression must return None (undetermined)!")
                self.assertEqual(mdu["findings"], [])

                # [Q3 & R3-Q1] Tier output wiring & canonical resolver hash mutations MUST fail closed; valid wiring MUST pass!
                for mut_name in (
                    ".github/workflows/ci-tiered-static-heavy-output.yml",
                    ".github/workflows/ci-tiered-broken-step-ref.yml",
                    ".github/workflows/ci-tiered-forced-heavy-override.yml",
                    ".github/workflows/ci-tiered-tampered-env.yml",
                ):
                    mut_e = by_f[mut_name]
                    self.assertFalse(mut_e["has_bottom_stack_guard"], f"[{bk}] {mut_name} must NOT pass bottom-stack guard!")
                    self.assertIn("missing_bottom_stack_guard", mut_e["findings"])
                valid_t = by_f[".github/workflows/ci-tiered-valid.yml"]
                self.assertTrue(valid_t["has_bottom_stack_guard"], f"[{bk}] valid wired tier workflow must pass!")
                self.assertEqual(valid_t["findings"], [])

                # [B1] Implicit success() downstream with mixed [tier, verify-light] passes; resolver-only & always() fail!
                mix_ok = by_f[".github/workflows/ci-tiered-mixed-needs-ok.yml"]
                self.assertTrue(mix_ok["has_bottom_stack_guard"], f"[{bk}] implicit downstream with needs:[tier, verify-light] must pass!")
                self.assertEqual(mix_ok["findings"], [])
                res_only = by_f[".github/workflows/ci-tiered-resolver-only-downstream.yml"]
                self.assertFalse(res_only["has_bottom_stack_guard"], f"[{bk}] downstream needing only tier resolver must fail!")
                self.assertIn("missing_bottom_stack_guard", res_only["findings"])
                mix_alw = by_f[".github/workflows/ci-tiered-mixed-needs-always.yml"]
                self.assertFalse(mix_alw["has_bottom_stack_guard"], f"[{bk}] mixed needs with if:always() must fail!")
                self.assertIn("missing_bottom_stack_guard", mix_alw["findings"])
                plain_if = by_f[".github/workflows/ci-tiered-downstream-plain-if.yml"]
                self.assertTrue(plain_if["has_bottom_stack_guard"], f"[{bk}] downstream with plain condition preserving implicit success() must pass!")
                self.assertEqual(plain_if["findings"], [])
                stat_ov = by_f[".github/workflows/ci-tiered-downstream-status-override.yml"]
                self.assertFalse(stat_ov["has_bottom_stack_guard"], f"[{bk}] downstream with status check override (success() || true) must fail!")
                self.assertIn("missing_bottom_stack_guard", stat_ov["findings"])

                self.assertEqual(res["unfiltered_pr_ci_count"], 13)
                self.assertEqual(res["actionable_workflows_count"], 50)

                # Verify real repo verify.yml detection under BOTH PyYAML and Ruby!
                real_res = YH.audit_legacy_ci_workflows(REPO_ROOT, force_backend=bk)
                self.assertEqual(real_res["unfiltered_pr_ci_count"], 1, f"[{bk}] missed real verify.yml unfiltered_pr_ci!")
                real_v = {x["file"]: x for x in real_res["workflows"]}[".github/workflows/verify.yml"]
                self.assertTrue(real_v["has_bottom_stack_guard"], f"[{bk}] tiered verify.yml should pass bottom-stack guard!")
                self.assertIs(real_v["cancels_main_push"], True, f"[{bk}] verify.yml tag-exempt cancel expression should cancel main push!")
                self.assertNotIn("missing_bottom_stack_guard", real_v["findings"])
                self.assertNotIn("main_cancel_disabled", real_v["findings"])
            if len(backends) == 2:
                self.assertEqual(results_by_backend["pyyaml"], results_by_backend["ruby"])

            # [R8-Q1/Q2] Symmetric master-trunk git repo check: master guard passes, main guard fails, ref_name != 'master' fails, ref_name != 'main' passes!
            m_repo = root / "master-repo"
            m_repo.mkdir()
            subprocess.run(["git", "init", "-b", "master"], cwd=str(m_repo), check=True, capture_output=True)
            mwf = m_repo / ".github" / "workflows"
            mwf.mkdir(parents=True)
            (mwf / "guard-master.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n  t:\n    if: github.base_ref == 'master' && !github.event.pull_request.draft\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (mwf / "guard-main.yml").write_text(
                "on:\n  pull_request:\n    paths: ['src/**']\njobs:\n  t:\n    if: github.base_ref == 'main' && !github.event.pull_request.draft\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (mwf / "cancel-not-master.yml").write_text(
                "on:\n  push:\n    branches: [master]\nconcurrency:\n  group: ci-${{ github.ref }}\n  cancel-in-progress: ${{ github.ref_name != 'master' }}\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            (mwf / "cancel-not-main.yml").write_text(
                "on:\n  push:\n    branches: [master]\nconcurrency:\n  group: ci-${{ github.ref }}\n  cancel-in-progress: ${{ github.ref_name != 'main' }}\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n",
                encoding="utf-8",
            )
            for bk in backends:
                m_by = {x["file"]: x for x in YH.audit_legacy_ci_workflows(m_repo, force_backend=bk)["workflows"]}
                self.assertTrue(m_by[".github/workflows/guard-master.yml"]["has_bottom_stack_guard"], f"[{bk}] master guard on master repo")
                self.assertFalse(m_by[".github/workflows/guard-main.yml"]["has_bottom_stack_guard"], f"[{bk}] main guard on master repo")
                self.assertIs(m_by[".github/workflows/cancel-not-master.yml"]["cancels_main_push"], False, f"[{bk}] != master on master repo")
                self.assertIs(m_by[".github/workflows/cancel-not-main.yml"]["cancels_main_push"], True, f"[{bk}] != main on master repo")

            # detect_contract_path_candidates positive, negative & symlink safety
            (root / "crates" / "gateway-protocol").mkdir(parents=True)
            (root / "packages" / "shared-types").mkdir(parents=True)
            (root / "src" / "contracts").mkdir(parents=True)
            (root / "node_modules" / "contracts").mkdir(parents=True)
            (root / "docs" / "contracts").mkdir(parents=True)
            ext_dir = pathlib.Path(tempfile.mkdtemp())
            try:
                os.symlink(ext_dir, root / "proto")
                cands = YH.detect_contract_path_candidates(root)
                self.assertIn("crates/gateway-protocol/", cands)
                self.assertIn("packages/shared-types/", cands)
                self.assertIn("src/contracts/", cands)
                self.assertNotIn("node_modules/contracts/", cands)
                self.assertNotIn("docs/contracts/", cands)
                self.assertNotIn("proto/", cands)
            finally:
                shutil.rmtree(ext_dir, ignore_errors=True)

        # Consumer compatibility: missing legacy_ci_audit, missing fields, unknown future enums
        self.assertEqual(YH.summarize_legacy_ci_audit({})["workflows"], [])
        s_future = YH.summarize_legacy_ci_audit({
            "legacy_ci_audit": {"workflows": [
                {"file": ".github/workflows/new.yml", "risk_flag": "future_v9_risk", "parse_status": "partial", "findings": ["missing_bottom_stack_guard", "future_finding"]},
                {"file": ".github/workflows/minimal.yml"},
            ]}
        })
        self.assertEqual(s_future["unknown_risk_count"], 2)
        self.assertEqual(s_future["workflows"][0]["risk_flag"], "unknown_risk")
        self.assertEqual(s_future["workflows"][0]["parse_status"], "unknown")
        self.assertEqual(s_future["workflows"][0]["findings"], ["missing_bottom_stack_guard", "future_finding"])
        self.assertEqual(s_future["actionable_workflows_count"], 1)


class TestDualPlaybookAndFiveBucketMigrationGolden(unittest.TestCase):
    """Wave-1 Suites 4 & 5: Parsed Ruleset isomorphism ([B8]), legacy apply isolation ([B1]),
    two-round independent-template rebuild ([B8]), closed-form condition migration ([B7]) & [C6]."""

    def test_dual_playbook_parsed_rulesets_and_gate_isomorphism(self) -> None:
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
        self.assertEqual(
            set(re.findall(r'"([a-z0-9:_-]+)\|[0-9a-f]{6}\|', cli_43)),
            set(re.findall(r'"([a-z0-9:_-]+)\|[0-9a-f]{6}\|', orca_43)),
        )
        cli_rs = _extract_rulesets_from_section43(cli_43)
        orca_rs = _extract_rulesets_from_section43(orca_43)
        self.assertEqual(len(cli_rs), 2, "Expected Branch + Tag rulesets in CLI Section 4.3")
        self.assertEqual(cli_rs, orca_rs, "[B8] Normalized Branch/Tag Rulesets diverged between CLI and Orca!")
        self.assertIn("full-ci", set(re.findall(r'"([a-z0-9:_-]+)\|[0-9a-f]{6}\|', cli_43)))
        branch_rs = next(r for r in cli_rs if r.get("target") == "branch")
        req_ctxs = {
            c["context"]
            for rule in branch_rs.get("rules", [])
            if rule.get("type") == "required_status_checks"
            for c in rule.get("parameters", {}).get("required_status_checks", [])
        }
        self.assertEqual(req_ctxs, {"governance-and-verify", "tiered-verify"})
        cli_42b = YH.extract_fenced_blocks_in_section(cli_pb, r"^#### 4\.2b ")[0]
        orca_42b = YH.extract_fenced_blocks_in_section(orca_pb, r"^#### 4\.2b ")[0]
        self.assertEqual(cli_42b, orca_42b, "Section 4.2b agent-pr-verify.yml diverged between CLI and Orca!")
        # [B8] Negative discrimination check: clearing Orca required_status_checks or changing conditions MUST fail equality!
        mutated_checks = _extract_rulesets_from_section43(orca_43.replace('{ "context": "governance-and-verify" },', ""))
        self.assertNotEqual(cli_rs, mutated_checks, "[B8] Ruleset isomorphism check failed to catch removed required_status_checks!")
        mutated_cond = _extract_rulesets_from_section43(orca_43.replace("~DEFAULT_BRANCH", "refs/heads/dev"))
        self.assertNotEqual(cli_rs, mutated_cond, "[B8] Ruleset isomorphism check failed to catch altered branch condition!")

    def test_b1_expand_apply_keeps_single_gate4c_across_two_runs(self) -> None:
        wf_tpl = YH.extract_fenced_blocks_in_section(CLI_PB_PATH.read_text(encoding="utf-8"), r"^#### 4\.2 ")[0]
        custom_tail = (
            "      - name: Setup Tool\n        run: echo setup\n"
            "      - name: Gate 5 — Custom Tests\n        if: steps.shas.outputs.run_gate5 == 'true'\n        run: pytest -q\n"
            "      - name: Post Upload\n        run: echo post\n"
        )
        with tempfile.TemporaryDirectory() as td:
            repo = pathlib.Path(td) / "b1-expand-repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=str(repo), check=True, capture_output=True)
            YH.apply_playbook(YH.build_parser().parse_args(["apply", "--target", str(repo), "--owner", "acme", "--verify-cmd", "pytest -q", "--release-build-cmd", "python3 -m build"]))
            wf_p = repo / ".github" / "workflows" / "agent-pr-gate.yml"
            wf_p.write_text(re.sub(r"      - name: Gate 5 —.*\Z", lambda _: custom_tail, wf_tpl, flags=re.S), encoding="utf-8")
            # Run Expand apply TWICE consecutively -> canonical Gate 4c, Setup, Gate 5, and Post MUST ALL have exact count == 1!
            for rnd in (1, 2):
                YH.apply_playbook(YH.build_parser().parse_args(["apply", "--target", str(repo), "--owner", "acme"]))
                cur = wf_p.read_text("utf-8")
                self.assertEqual(len(re.findall(r"^      - name: Gate 4c —", cur, flags=re.M)), 1, f"[B1] Round {rnd} lost/duplicated Gate 4c!")
                self.assertEqual(len(re.findall(r"Setup Tool", cur)), 1, f"[B1] Round {rnd} lost/duplicated Setup!")
                self.assertEqual(len(re.findall(r"Gate 5 — Custom Tests", cur)), 1, f"[B1] Round {rnd} lost/duplicated Gate 5!")
                self.assertEqual(len(re.findall(r"Post Upload", cur)), 1, f"[B1] Round {rnd} lost/duplicated Post!")

    def test_five_bucket_two_round_rebuild_b7_conditions_anchors_and_continue_on_error(self) -> None:
        wf_tpl = YH.extract_fenced_blocks_in_section(CLI_PB_PATH.read_text(encoding="utf-8"), r"^#### 4\.2 ")[0]
        gate4c_step = "      - name: Gate 4c — Tiered Verify Freshness Guard\n        if: github.event_name == 'pull_request'\n        run: echo ok\n\n"
        # Independent fresh Expanded template carrying 1 Gate 4c!
        wf_no_g4c = re.sub(r"      - name: Gate 4c —.*?(?=      - name: Gate 5 —)", "", wf_tpl, flags=re.S)
        expanded_tpl = re.sub(r"      - name: Gate 5 —.*\Z", lambda _: "      - name: Gate 5 — Project Build, Lint and Automated Tests\n        run: true\n", wf_tpl, flags=re.S)
        tpl_prefix = expanded_tpl[: expanded_tpl.index("      - name: Gate 5 —")]

        user_tail = (
            "      - name: Setup Unconditional\n"
            "        uses: actions/setup-go@v5\n"
            "      - name: Setup Conditional\n"
            "        if: (steps.shas.outputs.run_gate5 == 'true' && success())\n"
            "        run: echo deps\n"
            "      - name: Gate 5 — Custom Suite\n"
            "        if: (steps.shas.outputs.run_gate5 == 'true' && success()) && steps.shas.outputs.base != ''\n"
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
        legacy_wf = re.sub(r"      - name: Gate 5 —.*\Z", lambda _: user_tail, wf_no_g4c, flags=re.S)

        # [B8] Real 2-round rebuild from INDEPENDENT fresh Expanded template (Round 1: Legacy -> Expanded, Round 2: Expanded -> Expanded)!
        def _rebuild_expanded(existing_wf: str, *, include_gate4c: bool = True) -> str:
            bk = YH.classify_gate_workflow_buckets(existing_wf, include_gate4c=include_gate4c)
            self.assertTrue(bk["migration_safe"], f"Blocked: {bk['migration_block_reason']}")
            return tpl_prefix + bk["user_setup"] + bk["gate5_step"] + bk["user_post"] + bk["sibling_jobs"]

        round1 = _rebuild_expanded(legacy_wf, include_gate4c=True)
        round2 = _rebuild_expanded(round1, include_gate4c=True)
        self.assertEqual(round1, round2, "[B8] Two-round Expanded rebuild was not idempotent!")
        for marker in ("Gate 4c —", "Setup Unconditional", "Gate 5 — Custom Suite", "Upload Coverage", "extra-audit:"):
            self.assertEqual(len(re.findall(re.escape(marker), round2)), 1, f"[B8] {marker} count != 1 after 2 rounds!")
        # [B8] Negative discrimination check: legacy include_gate4c=False WOULD duplicate Gate 4c into 2 copies!
        broken_round2 = _rebuild_expanded(round1, include_gate4c=False)
        self.assertEqual(len(re.findall(r"Gate 4c —", broken_round2)), 2, "[B8] Rebuild check failed to discriminate duplicated Gate 4c!")

        # [B7] Closed-form condition rewriting: balanced parens, SHA ref in if:, unconditional Setup fence across all 4 tiers!
        b2 = YH.classify_gate_workflow_buckets(round2, include_gate4c=True)
        ok, mig, reason = YH.migrate_gate5_buckets_to_verify_steps(b2)
        self.assertTrue(ok, f"Migration failed: {reason}")
        _, parsed_steps_doc = YH._load_yaml_doc_best_effort("steps:\n" + mig["user_setup"] + mig["heavy_step"] + mig["user_post"])
        steps_list = parsed_steps_doc["steps"]
        by_name = {s["name"]: s for s in steps_list}
        setup_uncond_if = by_name["Setup Unconditional"]["if"]
        setup_cond_if = by_name["Setup Conditional"]["if"]
        heavy_if = by_name[YH.TIER_STEP_NAMES["heavy"]]["if"]
        self.assertNotIn("steps.shas.outputs", heavy_if, f"[B7] Stale steps.shas.outputs remained in Gate 5 if: {heavy_if}")
        self.assertIn("steps.tier.outputs.base", heavy_if, f"[B7] Gate 5 if lost remapped steps.tier.outputs.base: {heavy_if}")
        self.assertEqual(heavy_if.count("("), heavy_if.count(")"), f"[B7] Unbalanced parens in migrated if: {heavy_if}")
        # Verify exact execution semantics across all 4 tiers!
        for tier in ("skip", "docs-skip", "light", "heavy"):
            self.assertEqual(_eval_gh_tier_expr(setup_uncond_if, tier), tier in ("light", "heavy"), f"[B7] Unconditional setup wrong on tier={tier}: {setup_uncond_if}")
            self.assertEqual(_eval_gh_tier_expr(setup_cond_if, tier), tier in ("light", "heavy"), f"[B7] Conditional setup wrong on tier={tier}: {setup_cond_if}")
            self.assertEqual(_eval_gh_tier_expr(heavy_if, tier), tier == "heavy", f"[B7] Heavy step wrong on tier={tier}: {heavy_if}")
        self.assertIn("working-directory: ./pkg", mig["heavy_step"])
        self.assertIn("timeout-minutes: 20", mig["heavy_step"])
        self.assertIn("env: &buildenv", mig["heavy_step"])
        self.assertIn("env: *buildenv", mig["user_post"])
        # [B7] Precedence preservation: (a || b) && run_gate5 && c MUST keep parens around (a || b)!
        self.assertEqual(
            YH._strip_run_gate5_guard_closed_form("(github.actor == 'a' || github.actor == 'b') && steps.shas.outputs.run_gate5 == 'true' && success()"),
            "(github.actor == 'a' || github.actor == 'b') && success()",
        )

        # [N1] Non-if attributes (with:/env:) in Setup & Post MUST also remap steps.shas.outputs.run_gate5 == 'true'!
        n1_tail = (
            "      - name: Setup Deps\n"
            "        with:\n"
            "          install-deps: ${{ steps.shas.outputs.run_gate5 == 'true' }}\n"
            "        uses: actions/setup-node@v4\n"
            "      - name: Gate 5 — Suite\n"
            "        if: steps.shas.outputs.run_gate5 == 'true'\n"
            "        run: npm test\n"
            "      - name: Post Notify\n"
            "        env:\n"
            "          RAN_VERIFY: ${{ steps.shas.outputs.run_gate5 == 'true' }}\n"
            "        run: ./notify.sh\n"
        )
        ok_n1, mig_n1, r_n1 = YH.migrate_gate5_buckets_to_verify_steps(
            YH.classify_gate_workflow_buckets(re.sub(r"      - name: Gate 5 —.*\Z", lambda _: gate4c_step + n1_tail, wf_tpl, flags=re.S), include_gate4c=True)
        )
        self.assertTrue(ok_n1, f"[N1] Migration failed: {r_n1}")
        self.assertNotIn("steps.shas.outputs.run_gate5", mig_n1["user_setup"] + mig_n1["user_post"])
        self.assertIn("(steps.tier.outputs.tier == 'light' || steps.tier.outputs.tier == 'heavy')", mig_n1["user_setup"])
        self.assertIn("(steps.tier.outputs.tier == 'light' || steps.tier.outputs.tier == 'heavy')", mig_n1["user_post"])

        # [B7] Multiline folded YAML if: MUST fail closed (preserving original workflow verbatim, NEVER duplicating continuation lines!)
        folded_tail = (
            "      - name: Gate 5 — Folded If\n"
            "        if: (steps.shas.outputs.run_gate5 == 'true' &&\n"
            "          success())\n"
            "        run: go test ./...\n"
        )
        ok_fold, _, r_fold = YH.migrate_gate5_buckets_to_verify_steps(
            YH.classify_gate_workflow_buckets(re.sub(r"      - name: Gate 5 —.*\Z", lambda _: gate4c_step + folded_tail, wf_tpl, flags=re.S), include_gate4c=True)
        )
        self.assertFalse(ok_fold, "[B7] Multiline folded if: must fail closed instead of duplicating continuation lines!")
        self.assertEqual(r_fold, "unmergeable_gate5_if")

        # [B7] Unmergeable || with run_gate5 MUST fail closed!
        or_tail = user_tail.replace(
            "if: (steps.shas.outputs.run_gate5 == 'true' && success()) && steps.shas.outputs.base != ''",
            "if: steps.shas.outputs.run_gate5 == 'true' || github.event_name == 'workflow_dispatch'",
        )
        or_wf = re.sub(r"      - name: Gate 5 —.*\Z", lambda _: gate4c_step + or_tail, wf_tpl, flags=re.S)
        ok_or, _, r_or = YH.migrate_gate5_buckets_to_verify_steps(YH.classify_gate_workflow_buckets(or_wf, include_gate4c=True))
        self.assertFalse(ok_or)
        self.assertEqual(r_or, "unmergeable_gate5_if")

        # [C6] continue-on-error: true or expression fails closed; literal false allowed
        for coe_val, exp_safe in (("true", False), ("${{ vars.SOFT }}", False), ("false", True)):
            coe_tail = user_tail.replace("timeout-minutes: 20\n", f"timeout-minutes: 20\n        continue-on-error: {coe_val}\n")
            coe_wf = re.sub(r"      - name: Gate 5 —.*\Z", lambda _: gate4c_step + coe_tail, wf_tpl, flags=re.S)
            bc = YH.classify_gate_workflow_buckets(coe_wf, include_gate4c=True)
            self.assertEqual(bc["migration_safe"], exp_safe)
            if not exp_safe:
                self.assertEqual(bc["migration_block_reason"], "gate5_continue_on_error")

        # [C6] Intra-user-bucket anchor succeeds; Cross-bucket anchor fails closed; Flow Gate 5 fails closed
        intra_tail = "      - name: Setup Go\n        env: &setup_env\n          GOWORK: off\n        uses: actions/setup-go@v5\n      - name: Gate 5 — Aliased\n        env: *setup_env\n        run: go test ./...\n"
        bi = YH.classify_gate_workflow_buckets(re.sub(r"      - name: Gate 5 —.*\Z", lambda _: gate4c_step + intra_tail, wf_tpl, flags=re.S), include_gate4c=True)
        self.assertTrue(bi["migration_safe"])
        ok_i, mig_i, _ = YH.migrate_gate5_buckets_to_verify_steps(bi)
        self.assertTrue(ok_i and "env: &setup_env" in mig_i["user_setup"] and "env: *setup_env" in mig_i["heavy_step"])

        x_g4c = gate4c_step.replace("        run: echo ok\n", "        env: &gov_env\n          A: '1'\n        run: echo ok\n")
        x_tail = user_tail.replace("        env: &buildenv\n          BASE_SHA: ${{ steps.shas.outputs.base }}\n          HEAD_SHA: ${{ steps.shas.outputs.head }}\n", "        env: *gov_env\n").replace("        env: *buildenv\n", "")
        bx = YH.classify_gate_workflow_buckets(re.sub(r"      - name: Gate 5 —.*\Z", lambda _: x_g4c + x_tail, wf_no_g4c, flags=re.S), include_gate4c=True)
        self.assertFalse(bx["migration_safe"])
        self.assertEqual(bx["migration_block_reason"], "cross_bucket_yaml_anchor")

        flow_wf = re.sub(r"      - name: Gate 5 —.*\Z", lambda _: "      - {name: Gate 5 — Flow, run: pytest}\n", wf_no_g4c, flags=re.S)
        ok_f, _, r_f = YH.migrate_gate5_buckets_to_verify_steps(YH.classify_gate_workflow_buckets(flow_wf, include_gate4c=True))
        self.assertFalse(ok_f)
        self.assertIn(r_f, ("flow_style_gate5_unsupported", "unparseable_yaml"))


class TestCompilerValidatorsRollbackAndLifecycleBarrier(unittest.TestCase):
    """Wave-2 E2E Suite: Unified Heavy/Light validators ([C5]), atomic rollback ([C6]),
    no production --enforcement-snapshot flag, and Legacy -> Expanded -> DualEnforced -> Contracted barrier ([C7])."""

    def test_c5_command_and_regex_validation_and_persistence(self) -> None:
        for bad_heavy in (
            "", "   ", "true", ":", "exit 0", "echo ok", "echo a && true",
            "pytest --fast", "FAST_ONLY=1 make test", "pnpm run test:fast", "pnpm lint-only",
            "set -e\npytest --fast", "cd backend && pytest --fast", "set -euo pipefail && echo ok",
        ):
            with self.assertRaises(ValueError, msg=f"[C5/B4] validate_heavy_verify_cmd accepted {bad_heavy!r}"):
                YH.validate_heavy_verify_cmd(bad_heavy, "--heavy-verify-cmd")
        for good_heavy in ("pytest -q", "python3 scripts/verify-playbooks.py", "cd backend && pytest -q", "pnpm test:fast && pnpm test", "echo start && go test ./..."):
            YH.validate_heavy_verify_cmd(good_heavy, "--heavy-verify-cmd")
        # Light accepts --fast but rejects no-op!
        YH.validate_light_verify_cmd("python3 scripts/verify-playbooks.py --fast", "--light-verify-cmd")
        with self.assertRaises(ValueError):
            YH.validate_light_verify_cmd("echo ok", "--light-verify-cmd")

        with tempfile.TemporaryDirectory() as td:
            repo = pathlib.Path(td) / "c5-repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=str(repo), check=True, capture_output=True)
            parser = YH.build_parser()
            # Empty repo without --heavy-verify-cmd or --allow-unconfigured-verify MUST fail closed!
            with self.assertRaises(ValueError):
                YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme"]))
            # Conflicting --heavy-verify-cmd vs --gate5-cmd MUST fail closed!
            with self.assertRaises(ValueError):
                YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--heavy-verify-cmd", "pytest", "--gate5-cmd", "go test ./..."]))
            # --verify-cmd fast-only without heavy cmd MUST fail closed!
            with self.assertRaises(ValueError):
                YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--verify-cmd", "pytest --fast"]))
            # --allow-unconfigured-verify emits explicit fail-closed exit 1 stub (NEVER 'true'!)
            YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--allow-unconfigured-verify"]))
            v_txt = (repo / ".github" / "workflows" / "agent-pr-verify.yml").read_text("utf-8")
            self.assertIn("exit 1", v_txt)
            self.assertNotIn("\n          true\n", v_txt)

            # [B4] Legacy Gate 5 containing `echo ok` + --allow-unconfigured-verify MUST render exit 1 stub into Tier: heavy (NEVER `echo ok`!)
            b4_repo = pathlib.Path(td) / "b4-legacy-echo"
            b4_repo.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=str(b4_repo), check=True, capture_output=True)
            wf_tpl = YH.extract_fenced_blocks_in_section(CLI_PB_PATH.read_text(encoding="utf-8"), r"^#### 4\.2 ")[0]
            (b4_repo / ".github" / "workflows").mkdir(parents=True)
            (b4_repo / ".github" / "workflows" / "agent-pr-gate.yml").write_text(
                re.sub(
                    r"      - name: Gate 5 —.*\Z",
                    "      - name: Gate 5 — Legacy Echo\n        if: steps.shas.outputs.run_gate5 == 'true'\n        run: echo ok\n",
                    wf_tpl,
                    flags=re.S,
                ),
                encoding="utf-8",
            )
            YH.apply_playbook(parser.parse_args(["apply", "--target", str(b4_repo), "--owner", "acme", "--allow-unconfigured-verify"]))
            ok_b4, doc_b4 = YH._load_yaml_doc_best_effort((b4_repo / ".github" / "workflows" / "agent-pr-verify.yml").read_text("utf-8"))
            self.assertTrue(ok_b4 and isinstance(doc_b4, dict))
            h_step_b4 = next(s for s in doc_b4["jobs"]["tiered-verify"]["steps"] if s.get("name") == YH.TIER_STEP_NAMES["heavy"])
            self.assertEqual(h_step_b4["run"].strip(), YH.UNCONFIGURED_HEAVY_VERIFY_STUB.strip(), f"[B4] Rendered Tier: heavy leaked echo ok: {h_step_b4}")

            # Configure explicit Light + Heavy + Regexes -> verify persistence across repeat apply without flags!
            YH.apply_playbook(parser.parse_args([
                "apply", "--target", str(repo), "--owner", "acme",
                "--light-verify-cmd", "pytest --fast",
                "--heavy-verify-cmd", "pytest -q",
                "--heavy-path-regex", "^core/engine/",
                "--docs-skip-exclude", "^skills/.*\\.md$",
            ]))
            v1 = (repo / ".github" / "workflows" / "agent-pr-verify.yml").read_text("utf-8")
            g1 = (repo / ".github" / "workflows" / "agent-pr-gate.yml").read_text("utf-8")
            self.assertIn("pytest --fast", v1)
            self.assertIn("pytest -q", v1)
            self.assertIn("^core/engine/", v1)
            self.assertIn("^core/engine/", g1)
            self.assertIn("^skills/.*\\\\.md$", v1)
            rep_d = YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo)]))
            self.assertEqual((repo / ".github" / "workflows" / "agent-pr-verify.yml").read_text("utf-8"), v1)
            self.assertEqual((repo / ".github" / "workflows" / "agent-pr-gate.yml").read_text("utf-8"), g1)
            self.assertTrue({a["status"] for a in rep_d["actions"]} <= {"unchanged", "preserved"})

    def test_b1_sibling_job_needs_user_steps_and_repeated_contracted_apply(self) -> None:
        """[B1] Sibling job with needs: governance-and-verify stays ONLY in gate workflow across Expand & 2x Contracted apply;
        user npm ci step placed between docs-skip and light survives repeat apply; actionlint passes."""
        with tempfile.TemporaryDirectory() as td:
            repo = pathlib.Path(td) / "b1-ownership-repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=str(repo), check=True, capture_output=True)
            subprocess.run(["git", "remote", "add", "origin", "https://github.com/acme/demo.git"], cwd=str(repo), check=True, capture_output=True)
            wf_tpl = YH.extract_fenced_blocks_in_section(CLI_PB_PATH.read_text(encoding="utf-8"), r"^#### 4\.2 ")[0]
            (repo / ".github" / "workflows").mkdir(parents=True)
            gate_p = repo / ".github" / "workflows" / "agent-pr-gate.yml"
            ver_p = repo / ".github" / "workflows" / "agent-pr-verify.yml"
            legacy_with_sibling = re.sub(
                r"      - name: Gate 5 —.*\Z",
                (
                    "      - name: Gate 5 — Suite\n"
                    "        if: steps.shas.outputs.run_gate5 == 'true'\n"
                    "        run: pytest -q\n"
                    "\n"
                    "  report:\n"
                    "    needs: governance-and-verify\n"
                    "    runs-on: ubuntu-latest\n"
                    "    steps:\n"
                    "      - run: echo reported\n"
                ),
                wf_tpl,
                flags=re.S,
            )
            gate_p.write_text(legacy_with_sibling, encoding="utf-8")
            parser = YH.build_parser()
            YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme"]))
            ok_g, doc_g = YH._load_yaml_doc_best_effort(gate_p.read_text("utf-8"))
            ok_v, doc_v = YH._load_yaml_doc_best_effort(ver_p.read_text("utf-8"))
            self.assertTrue(ok_g and ok_v)
            self.assertIn("report", doc_g["jobs"], "[B1] Sibling report job lost from agent-pr-gate.yml!")
            self.assertNotIn("report", doc_v["jobs"], "[B1] Sibling report job (needs: governance-and-verify) leaked into agent-pr-verify.yml!")

            # Inject user npm ci step between docs-skip and light in agent-pr-verify.yml -> MUST survive repeat apply!
            light_hdr = f'      - name: {json.dumps(YH.TIER_STEP_NAMES["light"], ensure_ascii=False)}\n'
            npm_step = "      - name: Install Dependencies\n        if: steps.tier.outputs.tier == 'light' || steps.tier.outputs.tier == 'heavy'\n        run: npm ci\n\n"
            ver_p.write_text(ver_p.read_text("utf-8").replace(light_hdr, npm_step + light_hdr, 1), encoding="utf-8")
            YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme"]))
            self.assertIn("Install Dependencies", ver_p.read_text("utf-8"), "[B1] User step between docs-skip and light was dropped!")
            self.assertIn("run: npm ci", ver_p.read_text("utf-8"))

            # Contract twice consecutively -> sibling report job stays unique in gate workflow & absent from verify workflow!
            mock_bin = pathlib.Path(td) / "mock-bin"
            mock_bin.mkdir()
            mock_gh = mock_bin / "gh"
            ver_b64 = __import__("base64").b64encode(ver_p.read_bytes()).decode("ascii")
            mock_gh.write_text(
                "#!/usr/bin/env python3\n"
                "import json, sys\n"
                "args = sys.argv[1:]\n"
                "if args[:2] == ['auth', 'status']: sys.exit(0)\n"
                "if args[:1] == ['api']:\n"
                "    ep = args[1]\n"
                "    if 'rules/branches/main' in ep:\n"
                "        print(json.dumps([{'type': 'required_status_checks', 'parameters': {'required_status_checks': [{'context': 'governance-and-verify'}, {'context': 'tiered-verify'}]}}]))\n"
                "        sys.exit(0)\n"
                "    if 'contents/.github/workflows/agent-pr-verify.yml' in ep:\n"
                f"        print(json.dumps({{'encoding': 'base64', 'content': {ver_b64!r}}}))\n"
                "        sys.exit(0)\n"
                "sys.exit(1)\n",
                encoding="utf-8",
            )
            mock_gh.chmod(0o755)
            orig_path = os.environ.get("PATH", "")
            os.environ["PATH"] = str(mock_bin) + os.pathsep + orig_path
            try:
                YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--contract-gate5"]))
                YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme"]))
            finally:
                os.environ["PATH"] = orig_path
            g_con = gate_p.read_text("utf-8")
            v_con = ver_p.read_text("utf-8")
            self.assertEqual(len(re.findall(r"^  report:$", g_con, flags=re.M)), 1, "[B1] Consecutive Contracted apply lost or duplicated report job!")
            self.assertNotIn("Gate 5 —", g_con)
            self.assertNotIn("report:", v_con)
            self.assertIn("Install Dependencies", v_con)
            al_bin = shutil.which("actionlint")
            if al_bin:
                for p_wf in (gate_p, ver_p):
                    r_al = subprocess.run([al_bin, "-shellcheck=", "-pyflakes=", str(p_wf)], text=True, capture_output=True)
                    self.assertEqual(r_al.returncode, 0, f"[B1] actionlint failed on {p_wf.name}: {r_al.stdout} {r_al.stderr}")

            # [N1] Existing sibling job on agent-pr-verify.yml (needs: tiered-verify) MUST stay unique (count == 1) across repeat apply & pass actionlint!
            verify_sib = "\n  verify-report:\n    needs: tiered-verify\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo verified\n"
            ver_p.write_text(v_con.rstrip("\n") + "\n" + verify_sib, encoding="utf-8")
            os.environ["PATH"] = str(mock_bin) + os.pathsep + orig_path
            try:
                YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme"]))
            finally:
                os.environ["PATH"] = orig_path
            v_after_sib = ver_p.read_text("utf-8")
            self.assertEqual(len(re.findall(r"^  verify-report:$", v_after_sib, flags=re.M)), 1, f"[N1] Sibling job duplicated in agent-pr-verify.yml!\n{v_after_sib[-400:]}")
            if al_bin:
                r_al_n1 = subprocess.run([al_bin, "-shellcheck=", "-pyflakes=", str(ver_p)], text=True, capture_output=True)
                self.assertEqual(r_al_n1.returncode, 0, f"[N1] actionlint failed after repeat apply with verify sibling job: {r_al_n1.stdout} {r_al_n1.stderr}")

            # [B1] Non-standard leading sibling job before tiered-verify OR unsupported step between skip and docs-skip MUST fail closed without mutating disk!
            docs_hdr = f'      - name: {json.dumps(YH.TIER_STEP_NAMES["docs-skip"], ensure_ascii=False)}\n'
            for bad_lbl, bad_ver_txt in (
                ("mid-skip-docs-slot", v_after_sib.replace(docs_hdr, "      - name: Mid Slot\n        run: npm ci\n\n" + docs_hdr, 1)),
                ("leading-sibling-job", v_after_sib.replace("jobs:\n  tiered-verify:\n", "jobs:\n  pre-job:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo pre\n\n  tiered-verify:\n", 1)),
            ):
                ver_p.write_text(bad_ver_txt, encoding="utf-8")
                with self.assertRaises(ValueError, msg=f"[B1] Non-standard layout {bad_lbl} should fail closed instead of dropping content!"):
                    YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme"]))
                self.assertEqual(ver_p.read_text("utf-8"), bad_ver_txt, f"[B1] Failed closed {bad_lbl} mutated verify workflow!")

    def test_c6_atomic_mid_write_rollback_restores_both_workflows(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = pathlib.Path(td) / "rollback-repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=str(repo), check=True, capture_output=True)
            YH.apply_playbook(YH.build_parser().parse_args(["apply", "--target", str(repo), "--owner", "acme", "--heavy-verify-cmd", "pytest -q"]))
            gate_p = repo / ".github" / "workflows" / "agent-pr-gate.yml"
            ver_p = repo / ".github" / "workflows" / "agent-pr-verify.yml"
            orig_gate = gate_p.read_bytes()
            orig_ver = ver_p.read_bytes()

            real_replace = YH.os.replace
            def _fail_on_verify_swap(src: Any, dst: Any) -> None:
                if str(dst).endswith("agent-pr-verify.yml") and ".yh-wf-new-" in str(src):
                    raise OSError("Simulated mid-write failure on agent-pr-verify.yml")
                real_replace(src, dst)

            YH.os.replace = _fail_on_verify_swap
            try:
                with self.assertRaises(OSError):
                    YH.apply_playbook(YH.build_parser().parse_args([
                        "apply", "--target", str(repo), "--owner", "acme",
                        "--heavy-verify-cmd", "pytest -vv", "--light-verify-cmd", "pytest --fast",
                    ]))
            finally:
                YH.os.replace = real_replace
            self.assertEqual(gate_p.read_bytes(), orig_gate, "[C6] agent-pr-gate.yml was not rolled back!")
            self.assertEqual(ver_p.read_bytes(), orig_ver, "[C6] agent-pr-verify.yml was not rolled back!")

    def test_c7_lifecycle_barrier_and_no_production_snapshot_flag(self) -> None:
        # 1. Production CLI MUST reject unrecognized --enforcement-snapshot bypass flag!
        r_snap_cli = subprocess.run([sys.executable, str(YH_WF_PATH), "apply", "--target", ".", "--enforcement-snapshot", "/tmp/fake.json"], text=True, capture_output=True)
        self.assertEqual(r_snap_cli.returncode, 2, f"Expected argparse rejection (exit 2) for --enforcement-snapshot, got {r_snap_cli.returncode}")

        with tempfile.TemporaryDirectory() as td:
            repo = pathlib.Path(td) / "lifecycle-repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=str(repo), check=True, capture_output=True)
            subprocess.run(["git", "remote", "add", "origin", "https://github.com/acme/demo.git"], cwd=str(repo), check=True, capture_output=True)

            mock_bin = pathlib.Path(td) / "mock-bin"
            mock_bin.mkdir()
            mock_gh = mock_bin / "gh"
            mock_gh.write_text(
                "#!/usr/bin/env python3\n"
                "import base64, json, os, pathlib, sys\n"
                "mode = os.environ.get('MOCK_GH_ENF_MODE', 'dual_active')\n"
                "wf_mode = os.environ.get('MOCK_GH_REMOTE_WF_MODE', 'valid')\n"
                "wf_file = os.environ.get('MOCK_GH_WF_FILE', '')\n"
                "args = sys.argv[1:]\n"
                "if args[:2] == ['auth', 'status']:\n"
                "    sys.exit(1 if mode == 'offline' else 0)\n"
                "if args[:1] == ['api']:\n"
                "    ep = args[1]\n"
                "    if 'contents/.github/workflows/agent-pr-verify.yml' in ep:\n"
                "        if wf_mode == 'missing':\n"
                "            sys.stderr.write('HTTP 404 Not Found\\n')\n"
                "            sys.exit(1)\n"
                "        if wf_mode == 'invalid_yaml':\n"
                "            raw = b'on: [broken\\n'\n"
                "        elif wf_mode == 'continue_on_error':\n"
                "            txt = pathlib.Path(wf_file).read_text('utf-8')\n"
                "            raw = txt.replace('        if: steps.tier.outputs.tier == \\'heavy\\'\\n', '        if: steps.tier.outputs.tier == \\'heavy\\'\\n        continue-on-error: true\\n').encode('utf-8')\n"
                "        elif wf_mode == 'missing_runs_on':\n"
                "            raw = pathlib.Path(wf_file).read_text('utf-8').replace('    runs-on: ubuntu-latest\\n', '').encode('utf-8')\n"
                "        elif wf_mode == 'closed_pr_type':\n"
                "            raw = pathlib.Path(wf_file).read_text('utf-8').replace('types: [opened, synchronize, reopened, ready_for_review]', 'types: [closed]').encode('utf-8')\n"
                "        elif wf_mode == 'noop_light':\n"
                "            raw = pathlib.Path(wf_file).read_text('utf-8').replace('pytest --fast', 'echo ok').encode('utf-8')\n"
                "        else:\n"
                "            raw = pathlib.Path(wf_file).read_bytes()\n"
                "        print(json.dumps({'encoding': 'base64', 'content': base64.b64encode(raw).decode('ascii')}))\n"
                "        sys.exit(0)\n"
                "    if mode == 'http_403':\n"
                "        sys.stderr.write('gh: Upgrade to GitHub Pro (HTTP 403)\\n')\n"
                "        sys.exit(1)\n"
                "    if 'rules/branches/main' in ep:\n"
                "        if mode == 'wildcard_excluded':\n"
                "            print(json.dumps([]))\n"
                "            sys.exit(0)\n"
                "        checks = [{'context': 'governance-and-verify'}, {'context': 'tiered-verify'}] if mode == 'dual_active' else [{'context': 'governance-and-verify'}]\n"
                "        print(json.dumps([{'type': 'required_status_checks', 'parameters': {'required_status_checks': checks}}]))\n"
                "        sys.exit(0)\n"
                "    if 'protection/required_status_checks' in ep:\n"
                "        sys.stderr.write('HTTP 404 Not Found\\n')\n"
                "        sys.exit(1)\n"
                "sys.exit(1)\n",
                encoding="utf-8",
            )
            mock_gh.chmod(0o755)
            parser = YH.build_parser()
            orig_path = os.environ.get("PATH", "")
            orig_mode = os.environ.get("MOCK_GH_ENF_MODE")
            orig_wf_mode = os.environ.get("MOCK_GH_REMOTE_WF_MODE")
            orig_wf_file = os.environ.get("MOCK_GH_WF_FILE")
            ver_p = repo / ".github" / "workflows" / "agent-pr-verify.yml"
            gate_p = repo / ".github" / "workflows" / "agent-pr-gate.yml"
            os.environ["PATH"] = str(mock_bin) + os.pathsep + orig_path
            os.environ["MOCK_GH_WF_FILE"] = str(ver_p)
            try:
                # 2. Direct Legacy -> --contract-gate5 MUST fail closed before Expanded is deployed!
                os.environ["MOCK_GH_ENF_MODE"] = "dual_active"
                os.environ["MOCK_GH_REMOTE_WF_MODE"] = "missing"
                with self.assertRaises(ValueError):
                    YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--heavy-verify-cmd", "pytest -q", "--contract-gate5"]))

                # 3. Normal apply lands in Expanded (Gate 4c + Gate 5 + agent-pr-verify.yml)
                exp_d = YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--light-verify-cmd", "pytest --fast", "--heavy-verify-cmd", "pytest -q"]))
                self.assertEqual(exp_d["lifecycle_state"], "Expanded")
                self.assertIn("Gate 4c —", gate_p.read_text("utf-8"))
                self.assertIn("Gate 5 —", gate_p.read_text("utf-8"))

                def _snap_managed() -> Dict[str, bytes]:
                    return {str(p.relative_to(repo)): p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file() and ".git" not in p.parts}

                # [B3] --contract-gate5 refused when remote trunk lacks deployed/valid verify workflow, missing runs-on, bad PR types, noop light, OR continue-on-error: true!
                os.environ["MOCK_GH_ENF_MODE"] = "dual_active"
                snap_exp = _snap_managed()
                for bad_remote_wf in ("missing", "invalid_yaml", "continue_on_error", "missing_runs_on", "closed_pr_type", "noop_light"):
                    os.environ["MOCK_GH_REMOTE_WF_MODE"] = bad_remote_wf
                    with self.assertRaises(ValueError, msg=f"[B3] --contract-gate5 accepted remote wf mode {bad_remote_wf}!"):
                        YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--contract-gate5"]))
                    self.assertEqual(_snap_managed(), snap_exp, f"[B3] Refusal under {bad_remote_wf} mutated disk!")

                # [B3] Local continue-on-error: true on Tier: heavy MUST be rejected (zero disk mutation)!
                os.environ["MOCK_GH_REMOTE_WF_MODE"] = "valid"
                orig_ver_bytes = ver_p.read_bytes()
                ver_p.write_text(
                    ver_p.read_text("utf-8").replace(
                        "        if: steps.tier.outputs.tier == 'heavy'\n",
                        "        if: steps.tier.outputs.tier == 'heavy'\n        continue-on-error: true\n",
                        1,
                    ),
                    encoding="utf-8",
                )
                with self.assertRaises(ValueError):
                    YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--contract-gate5"]))
                ver_p.write_bytes(orig_ver_bytes)

                # 4. [B2] --contract-gate5 refused on HTTP 403, single-check, wildcard-excluded, and offline (zero disk mutation!)
                for fail_mode in ("http_403", "single_check", "wildcard_excluded", "offline"):
                    os.environ["MOCK_GH_ENF_MODE"] = fail_mode
                    with self.assertRaises(ValueError, msg=f"[B2/C7] --contract-gate5 succeeded under {fail_mode}!"):
                        YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--contract-gate5"]))
                    self.assertEqual(_snap_managed(), snap_exp, f"[B2] Refusal under {fail_mode} mutated disk!")

                # 5. Live mock gh confirming remote trunk verify workflow + dual effective branch rules unlocks Expanded -> Contracted!
                os.environ["MOCK_GH_ENF_MODE"] = "dual_active"
                con_d = YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--contract-gate5"]))
                self.assertEqual(con_d["lifecycle_state"], "Contracted")
                self.assertIn("Gate 4c —", gate_p.read_text("utf-8"))
                self.assertNotIn("Gate 5 —", gate_p.read_text("utf-8"))
                snap_con = _snap_managed()

                # 6. Already-Contracted repo: offline --dry-run preserves Contracted shape with advisory notice!
                os.environ["MOCK_GH_ENF_MODE"] = "offline"
                dry_d = YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--dry-run"]))
                self.assertEqual(dry_d["lifecycle_state"], "Contracted")
                self.assertTrue({a["status"] for a in dry_d["actions"]} <= {"unchanged", "preserved"})
                self.assertTrue(any("offline dry-run" in w for w in dry_d["warnings"]))

                # 7. [B2] Already-Contracted repo: mutating apply refuses write on offline, 403, single-check, or wildcard-excluded (ALL managed files byte-identical!)
                for deny_mode in ("offline", "http_403", "single_check", "wildcard_excluded"):
                    os.environ["MOCK_GH_ENF_MODE"] = deny_mode
                    with self.assertRaises(ValueError, msg=f"[B2] Mutating apply on Contracted repo did not refuse under {deny_mode}!"):
                        YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo)]))
                    self.assertEqual(_snap_managed(), snap_con, f"[B2] Denied mutating apply under {deny_mode} modified files on disk!")
            finally:
                os.environ["PATH"] = orig_path
                for k_env, orig_v in (
                    ("MOCK_GH_ENF_MODE", orig_mode),
                    ("MOCK_GH_REMOTE_WF_MODE", orig_wf_mode),
                    ("MOCK_GH_WF_FILE", orig_wf_file),
                ):
                    if orig_v is None:
                        os.environ.pop(k_env, None)
                    else:
                        os.environ[k_env] = orig_v

    def test_b5_gate4c_90s_30s_poll_windows_and_deadline_clamping(self) -> None:
        """[B5] Verify Gate 4c 90s verify-triggering & 30s setup windows + slow API deadline propagation with simulated clock."""
        live_meta = {"pr": 42, "head_sha": SHA_HEAD, "base_ref": "main", "base_sha": SHA_BASE, "draft": False, "labels": []}
        parents_map = {SHA_MERGE_GOOD: (SHA_BASE, SHA_HEAD)}
        run_ip = {"id": 1001, "run_attempt": 1, "path": ".github/workflows/agent-pr-verify.yml", "status": "in_progress", "conclusion": None, "head_sha": SHA_HEAD}
        jobs_setup = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "in_progress", "conclusion": None, "steps": [
            _make_attest_step(run_id=1001, attempt=1, tier="light"),
            {"name": "Setup", "status": "in_progress", "conclusion": None},
            {"name": YH.TIER_STEP_NAMES["light"], "status": "queued", "conclusion": None},
        ]}]}
        jobs_sat = {"total_count": 1, "jobs": [{"name": "tiered-verify", "status": "in_progress", "conclusion": None, "steps": [
            _make_attest_step(run_id=1001, attempt=1, tier="light"),
            {"name": YH.TIER_STEP_NAMES["light"], "status": "in_progress", "conclusion": None},
        ]}]}

        class _SimResp(io.BytesIO):
            def __init__(self, payload: bytes, adv: float, clk: Dict[str, float]) -> None:
                super().__init__(payload)
                self._adv, self._clk, self._done = adv, clk, False

            def read(self, *a: Any, **kw: Any) -> bytes:
                if not self._done:
                    self._clk["t"] += self._adv
                    self._done = True
                return super().read(*a, **kw)

            def __enter__(self) -> "_SimResp":
                return self

            def __exit__(self, *_: Any) -> None:
                return

        # 1. Verify-triggering 90s window: turns Satisfied at 85s (< 90s) -> PASS!
        clk1 = {"t": 0.0}
        def _op_sat_85(req: Any, timeout: float = 10.0) -> Any:
            if "/actions/runs?" in req.full_url:
                return _SimResp(json.dumps({"total_count": 1, "workflow_runs": [run_ip]}).encode(), 0.0, clk1)
            return _SimResp(json.dumps(jobs_sat if clk1["t"] >= 85.0 else jobs_setup).encode(), 0.0, clk1)

        st1, _, _ = YH.run_gate4c_poll_loop(
            "http://127.0.0.1:1", "acme/app", 42, live_meta, "light", "tok", "synchronize",
            lambda s: parents_map.get(s), lambda a, b: True,
            opener=_op_sat_85, clock_fn=lambda: clk1["t"], sleep_fn=lambda s: clk1.__setitem__("t", clk1["t"] + s),
        )
        self.assertEqual(st1, "Satisfied")
        self.assertAlmostEqual(clk1["t"], 85.0)

        # 2. Verify-triggering 90s window timeout: stays Pending -> fails closed at EXACTLY 90s (never overshoots!)
        clk2 = {"t": 0.0}
        def _op_always_pend(req: Any, timeout: float = 10.0) -> Any:
            if "/actions/runs?" in req.full_url:
                return _SimResp(json.dumps({"total_count": 1, "workflow_runs": [run_ip]}).encode(), 0.0, clk2)
            return _SimResp(json.dumps(jobs_setup).encode(), 0.0, clk2)

        st2, det2, _ = YH.run_gate4c_poll_loop(
            "http://127.0.0.1:1", "acme/app", 42, live_meta, "light", "tok", "opened",
            lambda s: parents_map.get(s), lambda a, b: True,
            opener=_op_always_pend, clock_fn=lambda: clk2["t"], sleep_fn=lambda s: clk2.__setitem__("t", clk2["t"] + s),
        )
        self.assertEqual(st2, "Pending")
        self.assertIn("timeout:", det2)
        self.assertLessEqual(clk2["t"], 90.0)

        # 3. Non-verify-triggering (edited) 30s setup window: passes at 25s, times out at <=30s, and slow API clamped to <=30s!
        clk3 = {"t": 0.0}
        def _op_sat_25(req: Any, timeout: float = 10.0) -> Any:
            if "/actions/runs?" in req.full_url:
                return _SimResp(json.dumps({"total_count": 1, "workflow_runs": [run_ip]}).encode(), 0.0, clk3)
            return _SimResp(json.dumps(jobs_sat if clk3["t"] >= 25.0 else jobs_setup).encode(), 0.0, clk3)

        st3, _, _ = YH.run_gate4c_poll_loop(
            "http://127.0.0.1:1", "acme/app", 42, live_meta, "light", "tok", "edited",
            lambda s: parents_map.get(s), lambda a, b: True,
            opener=_op_sat_25, clock_fn=lambda: clk3["t"], sleep_fn=lambda s: clk3.__setitem__("t", clk3["t"] + s),
        )
        self.assertEqual(st3, "Satisfied")
        self.assertAlmostEqual(clk3["t"], 25.0)

        clk4 = {"t": 0.0}
        st4, det4, _ = YH.run_gate4c_poll_loop(
            "http://127.0.0.1:1", "acme/app", 42, live_meta, "light", "tok", "edited",
            lambda s: parents_map.get(s), lambda a, b: True,
            opener=lambda req, timeout=10.0: _SimResp(
                json.dumps({"total_count": 1, "workflow_runs": [run_ip]} if "/actions/runs?" in req.full_url else jobs_setup).encode(),
                0.0, clk4,
            ),
            clock_fn=lambda: clk4["t"], sleep_fn=lambda s: clk4.__setitem__("t", clk4["t"] + s),
        )
        self.assertEqual(st4, "Pending")
        self.assertIn("timeout:", det4)
        self.assertLessEqual(clk4["t"], 30.0)

        # Slow API (9s per call) on 30s window: aborts via deadline clamping without exceeding 30s total budget!
        clk5 = {"t": 0.0}
        def _op_slow_api(req: Any, timeout: float = 10.0) -> Any:
            if "/actions/runs?" in req.full_url:
                return _SimResp(json.dumps({"total_count": 1, "workflow_runs": [run_ip]}).encode(), 9.0, clk5)
            return _SimResp(json.dumps(jobs_setup).encode(), 9.0, clk5)

        st5, _, _ = YH.run_gate4c_poll_loop(
            "http://127.0.0.1:1", "acme/app", 42, live_meta, "light", "tok", "edited",
            lambda s: parents_map.get(s), lambda a, b: True,
            opener=_op_slow_api, clock_fn=lambda: clk5["t"], sleep_fn=lambda s: clk5.__setitem__("t", clk5["t"] + s),
        )
        self.assertIn(st5, ("Pending", "TRANSIENT_ERROR"))
        self.assertLessEqual(clk5["t"], 36.0)  # Bounded by single slow read tripping 30s deadline

        # Verify playbook Gate 4c embeds exact 90.0 / 30.0 deadlines (matching Revision 2 plan!)
        for pb_p in (CLI_PB_PATH, ORCA_PB_PATH):
            pb_g4c = YH.extract_fenced_blocks_in_section(pb_p.read_text("utf-8"), r"^#### 4\.2 ")[0]
            self.assertIn("poll_budget = 90.0 if is_verify_trigger else 30.0", pb_g4c, f"[B5] {pb_p.name} missing 90/30 poll budget!")
            self.assertIn("deadline=poll_deadline", pb_g4c, f"[B5] {pb_p.name} missing deadline propagation!")


class TestSkillDeduplicationAndVerifyMatrixTiering(unittest.TestCase):
    """Wave-3 E2E Suite: Per-client-surface skill deduplication (--skills-mode plugin|repo),
    [B1] symlink-parent delete guard, [B2] strict Claude installed_plugins.json detection,
    [B3] non-pruned custom file preservation, [B4] Stage 4 dynamic staging for CLI & Orca,
    and [B5] behavioral + mutation-verified .github/workflows/verify.yml matrix tiering."""

    @staticmethod
    def _write_global_skill_pair(skills_dir: pathlib.Path, prefix: str = "global") -> None:
        for sk in ("ship-stack", "ship-release"):
            (skills_dir / sk).mkdir(parents=True, exist_ok=True)
            (skills_dir / sk / "SKILL.md").write_text(f"# {prefix} {sk}\n", encoding="utf-8")

    def test_per_surface_skill_deduplication_and_transactional_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_p = pathlib.Path(td)
            fake_home = td_p / "fake-home"
            fake_home.mkdir()
            outside_dir = td_p / "outside-target"
            outside_dir.mkdir()
            outside_file = outside_dir / "SKILL.md"
            outside_file.write_bytes(b"# outside secret skill bytes\n")
            repo = td_p / "consumer-repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=str(repo), check=True, capture_output=True)

            orig_home = os.environ.get("HOME")
            os.environ["HOME"] = str(fake_home)
            parser = YH.build_parser()
            try:
                # 1. No global plugin -> --skills-mode plugin fails closed; default repo mode writes all 4 files
                with self.assertRaises(ValueError):
                    YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--heavy-verify-cmd", "pytest -q", "--skills-mode", "plugin"]))
                YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--heavy-verify-cmd", "pytest -q"]))
                ag_stack = repo / ".agents" / "skills" / "ship-stack" / "SKILL.md"
                ag_rel = repo / ".agents" / "skills" / "ship-release" / "SKILL.md"
                cl_stack = repo / ".claude" / "commands" / "ship-stack.md"
                cl_rel = repo / ".claude" / "commands" / "ship-release.md"
                self.assertTrue(ag_stack.is_file() and ag_rel.is_file() and cl_stack.is_file() and cl_rel.is_file())
                ins_none = YH.inspect_target(str(repo), "auto", include_host_probes=True)
                self.assertFalse(ins_none["duplicate_skills_detected"])
                self.assertEqual(ins_none["recommended_skills_mode"], "repo")

                # Add a user-owned sibling skill under .agents/skills/ that MUST NEVER be deleted!
                user_skill = repo / ".agents" / "skills" / "my-custom-skill" / "SKILL.md"
                user_skill.parent.mkdir(parents=True, exist_ok=True)
                user_skill.write_bytes(b"# custom user skill untouched\n")

                # 2. [B2] Claude marketplace clone + orphan cache MUST NOT trigger false-positive Claude detection!
                mkt_dir = fake_home / ".claude" / "plugins" / "marketplaces" / "yh-mkt" / "yh-project-workflow" / "skills"
                self._write_global_skill_pair(mkt_dir, "marketplace-only")
                orphan_cache = fake_home / ".claude" / "plugins" / "cache" / "yh-mkt" / "yh-project-workflow" / "3.4.0" / "skills"
                self._write_global_skill_pair(orphan_cache, "orphan-cache")
                hp_false = YH.detect_host_plugins()
                self.assertFalse(hp_false["yh_project_workflow_claude"], "[B2] Marketplace/orphan cache falsely detected as installed Claude plugin!")
                self.assertFalse(hp_false["yh_project_workflow"])

                # 3. [B3] Antigravity-ONLY global plugin + customized .claude/commands/ship-stack.md + missing ship-release.md:
                #    - Prunes ONLY .agents/skills/ship-{stack,release}
                #    - PRESERVES customized .claude/commands/ship-stack.md byte-for-byte
                #    - BACKFILLS missing .claude/commands/ship-release.md!
                agy_plug = fake_home / ".gemini" / "config" / "plugins" / "yh-project-workflow" / "skills"
                self._write_global_skill_pair(agy_plug, "agy-global")
                custom_cl_bytes = b"# my customized claude ship-stack command\n"
                cl_stack.write_bytes(custom_cl_bytes)
                cl_rel.unlink()
                ins_agy = YH.inspect_target(str(repo), "auto", include_host_probes=True)
                self.assertTrue(ins_agy["duplicate_skills_detected"])
                self.assertEqual(ins_agy["duplicate_skill_surfaces"], ["agents"])
                self.assertEqual(ins_agy["recommended_skills_mode"], "plugin")

                res_agy_dry = YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--skills-mode", "plugin", "--dry-run"]))
                cl_stack_dry_st = [a["status"] for a in res_agy_dry["actions"] if pathlib.Path(a["file"]).resolve() == cl_stack.resolve()]
                self.assertEqual(cl_stack_dry_st, ["preserved"], "[B3] Dry-run must preserve customized non-pruned Claude command!")

                res_agy = YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--skills-mode", "plugin"]))
                self.assertEqual(res_agy["skills_mode"], "plugin")
                self.assertFalse(ag_stack.exists() or ag_rel.exists(), "Antigravity duplicate repo skills were not pruned!")
                self.assertEqual(cl_stack.read_bytes(), custom_cl_bytes, "[B3] Customized .claude/commands/ship-stack.md was overwritten!")
                self.assertTrue(cl_rel.is_file(), "[B3] Missing .claude/commands/ship-release.md was not backfilled!")
                self.assertTrue(user_skill.is_file(), "User-owned sibling skill was deleted!")

                # 4. [B1] Reject BOTH in-repo AND out-of-repo symlink parent directories on delete target!
                in_repo_alias = repo / ".agents" / "skills" / "ship-stack"
                in_repo_alias.symlink_to(user_skill.parent)
                with self.assertRaises(ValueError):
                    YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--skills-mode", "plugin"]))
                self.assertEqual(user_skill.read_bytes(), b"# custom user skill untouched\n", "[B1] In-repo symlink parent caused deletion/mutation of my-custom-skill!")
                in_repo_alias.unlink()

                in_repo_alias.symlink_to(outside_dir)
                with self.assertRaises(ValueError):
                    YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--skills-mode", "plugin"]))
                self.assertEqual(outside_file.read_bytes(), b"# outside secret skill bytes\n", "[B1] Out-of-repo symlink parent mutated external file!")
                in_repo_alias.unlink()

                # 5. [B2] Valid Claude installed_plugins.json entry, disabled-plugin check, and [B3] symmetric Claude-only preservation!
                inst_json = fake_home / ".claude" / "plugins" / "installed_plugins.json"
                settings_json = fake_home / ".claude" / "settings.json"
                valid_cl_install = fake_home / ".claude" / "plugins" / "cache" / "yh-mkt" / "yh-project-workflow" / "3.4.0"
                inst_json.write_text(json.dumps({
                    "version": 2,
                    "plugins": {
                        "yh-project-workflow@yh-mkt": [
                            {"scope": "user", "installPath": str(valid_cl_install), "version": "3.4.0"}
                        ]
                    },
                }), encoding="utf-8")
                # Explicitly disabled in settings.json -> MUST evaluate False!
                settings_json.write_text(json.dumps({"enabledPlugins": {"yh-project-workflow@yh-mkt": False}}), encoding="utf-8")
                self.assertFalse(YH.detect_host_plugins()["yh_project_workflow_claude"], "[B2] Disabled Claude plugin must not be detected as active!")
                # [Q1/B2] Corrupt JSON, non-dict JSON, wrong-type enabledPlugins, or non-boolean value MUST fail closed and preserve BOTH repo commands byte-for-byte!
                orig_cl_rel_bytes = cl_rel.read_bytes()
                for bad_label, bad_payload in (
                    ("corrupt_json", "{invalid-json"),
                    ("non_dict_root", '["not-a-dict"]'),
                    ("wrong_enabled_type", json.dumps({"enabledPlugins": ["yh-project-workflow@yh-mkt"]})),
                    ("non_true_entry_val", json.dumps({"enabledPlugins": {"yh-project-workflow@yh-mkt": "false"}})),
                ):
                    settings_json.write_text(bad_payload, encoding="utf-8")
                    self.assertFalse(
                        YH.detect_host_plugins()["yh_project_workflow_claude"],
                        f"[Q1] Malformed settings.json ({bad_label}) must fail closed for Claude plugin detection!",
                    )
                    # Temporarily remove Antigravity plugin to verify --skills-mode plugin refuses deletion cleanly
                    agy_root_tmp = fake_home / ".gemini"
                    agy_backup_tmp = td_p / f"gemini-bak-{bad_label}"
                    agy_root_tmp.rename(agy_backup_tmp)
                    try:
                        with self.assertRaises(ValueError, msg=f"[Q1] Malformed settings.json ({bad_label}) allowed --skills-mode plugin!"):
                            YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--skills-mode", "plugin", "--dry-run"]))
                        self.assertEqual(cl_stack.read_bytes(), custom_cl_bytes, f"[Q1/B2] {bad_label} mutated .claude/commands/ship-stack.md!")
                        self.assertEqual(cl_rel.read_bytes(), orig_cl_rel_bytes, f"[Q1/B2] {bad_label} mutated .claude/commands/ship-release.md!")
                    finally:
                        agy_backup_tmp.rename(agy_root_tmp)
                # Enable in settings.json -> active!
                settings_json.write_text(json.dumps({"enabledPlugins": {"yh-project-workflow@yh-mkt": True}}), encoding="utf-8")
                self.assertTrue(YH.detect_host_plugins()["yh_project_workflow_claude"])

                # Symmetric [B3] test: Claude-ONLY active (remove Antigravity global plugin temporarily), customized .agents/skills/ship-stack/SKILL.md preserved byte-for-byte + missing ship-release backfilled!
                shutil.rmtree(fake_home / ".gemini")
                ag_stack.parent.mkdir(parents=True, exist_ok=True)
                custom_ag_bytes = b"# my customized agents ship-stack skill\n"
                ag_stack.write_bytes(custom_ag_bytes)
                YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--skills-mode", "plugin"]))
                self.assertEqual(ag_stack.read_bytes(), custom_ag_bytes, "[B3] Customized .agents/skills/ship-stack/SKILL.md was overwritten in Claude-only plugin mode!")
                self.assertTrue(ag_rel.is_file(), "[B3] Missing .agents/skills/ship-release/SKILL.md was not backfilled in Claude-only plugin mode!")
                self.assertFalse(cl_stack.exists() or cl_rel.exists(), "Claude commands were not pruned when Claude plugin is installed!")

                # Default --skills-mode repo MUST overwrite/refresh both surfaces back to canonical Playbook content!
                YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--skills-mode", "repo"]))
                self.assertNotEqual(ag_stack.read_bytes(), custom_ag_bytes, "[B3] Default --skills-mode repo must still refresh repo-local skills!")
                self.assertTrue(ag_stack.is_file() and ag_rel.is_file() and cl_stack.is_file() and cl_rel.is_file())

                # 6. Restore Antigravity plugin too (both surfaces active) & test atomic mid-delete rollback!
                self._write_global_skill_pair(agy_plug, "agy-global")
                ins_both = YH.inspect_target(str(repo), "auto", include_host_probes=True)
                self.assertEqual(ins_both["duplicate_skill_surfaces"], ["agents", "claude"])
                orig_ag_stack = ag_stack.read_bytes()
                orig_cl_stack = cl_stack.read_bytes()
                real_replace = YH.os.replace
                del_hits = {"n": 0}
                def _fail_second_del(src: Any, dst: Any) -> None:
                    if ".yh-wf-delbak-" in str(dst):
                        del_hits["n"] += 1
                        if del_hits["n"] >= 2:
                            raise OSError("Simulated mid-delete failure")
                    real_replace(src, dst)
                YH.os.replace = _fail_second_del
                try:
                    with self.assertRaises(OSError):
                        YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--skills-mode", "plugin"]))
                finally:
                    YH.os.replace = real_replace
                self.assertEqual(ag_stack.read_bytes(), orig_ag_stack, "Mid-delete rollback failed to restore .agents/skills/ship-stack/SKILL.md!")
                self.assertEqual(cl_stack.read_bytes(), orig_cl_stack, "Mid-delete rollback failed to restore .claude/commands/ship-stack.md!")

                # Clean retry prunes both surfaces while keeping user_skill intact!
                YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--skills-mode", "plugin"]))
                self.assertFalse(ag_stack.exists() or ag_rel.exists() or cl_stack.exists() or cl_rel.exists())
                self.assertTrue(user_skill.is_file())

                # Standalone ~/.claude/commands/ship-{stack,release}.md detection still works without installed_plugins.json,
                # AND [B1] fails closed when ~/.claude/settings.json is corrupt while preserving BOTH repo commands byte-for-byte!
                inst_json.unlink()
                self.assertFalse(YH.detect_host_plugins()["yh_project_workflow_claude"])
                gl_cl_cmds = fake_home / ".claude" / "commands"
                gl_cl_cmds.mkdir(parents=True, exist_ok=True)
                (gl_cl_cmds / "ship-stack.md").write_text("# cmd\n", encoding="utf-8")
                (gl_cl_cmds / "ship-release.md").write_text("# cmd\n", encoding="utf-8")
                self.assertTrue(YH.detect_host_plugins()["yh_project_workflow_claude"], "[B2] Standalone global ~/.claude/commands detection regressed!")
                # [B1] Coexistence of standalone global commands + corrupt settings.json MUST fail closed!
                YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--skills-mode", "repo"]))
                b1_stack_bytes = cl_stack.read_bytes()
                b1_rel_bytes = cl_rel.read_bytes()
                settings_json.write_text("{corrupt-settings-json", encoding="utf-8")
                self.assertFalse(YH.detect_host_plugins()["yh_project_workflow_claude"], "[B1] Standalone commands bypassed corrupt settings.json!")
                shutil.rmtree(fake_home / ".gemini")
                with self.assertRaises(ValueError, msg="[B1] Corrupt settings.json + standalone commands allowed --skills-mode plugin!"):
                    YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo), "--owner", "acme", "--skills-mode", "plugin", "--dry-run"]))
                self.assertEqual(cl_stack.read_bytes(), b1_stack_bytes, "[B1] ship-stack.md mutated on corrupt settings.json!")
                self.assertEqual(cl_rel.read_bytes(), b1_rel_bytes, "[B1] ship-release.md mutated on corrupt settings.json!")
            finally:
                if orig_home is None:
                    os.environ.pop("HOME", None)
                else:
                    os.environ["HOME"] = orig_home

    def test_stage4_dynamic_staging_fresh_and_hot_upgrade_both_flavors(self) -> None:
        """[B4] Real Bash execution of Stage 4.3 staging block for BOTH cli and orca flavors under
        (1) fresh --skills-mode plugin (skipped skill files must not break git add) and
        (2) hot-upgrade repo -> plugin (deleted tracked skill files MUST be staged for removal)."""
        with tempfile.TemporaryDirectory() as td:
            td_p = pathlib.Path(td)
            fake_home = td_p / "fake-home"
            self._write_global_skill_pair(fake_home / ".gemini" / "config" / "plugins" / "yh-project-workflow" / "skills", "agy")
            orig_home = os.environ.get("HOME")
            os.environ["HOME"] = str(fake_home)
            parser = YH.build_parser()
            try:
                for flavor, pb_path in (("cli", CLI_PB_PATH), ("orca", ORCA_PB_PATH)):
                    s4_script = YH.extract_fenced_blocks_in_section(pb_path.read_text(encoding="utf-8"), r"^#### 4\.3 ")[0]
                    # Extract the complete local staging snippet (Step 2, including non-forced optional files) up to HARNESS_BRANCH
                    m_stage = re.search(r"^(HARNESS_STAGE_FILES=\(\).*?for _opt_p in docs/PROJECT_CONTEXT\.md \.contract-paths; do.*?^done)", s4_script, re.S | re.M)
                    self.assertIsNotNone(m_stage, f"[B4/N1] Missing dynamic HARNESS_STAGE_FILES + optional _opt_p staging block in {pb_path.name}")
                    stage_snippet = "set -euo pipefail\n" + m_stage.group(1) + "\n"

                    # (1) Fresh install with --skills-mode plugin (Antigravity-only -> .agents/skills skipped!)
                    #     AND [N1] ignored untracked docs/PROJECT_CONTEXT.md + .contract-paths MUST NOT be force-staged!
                    repo_fresh = td_p / f"fresh-{flavor}"
                    repo_fresh.mkdir()
                    subprocess.run(["git", "init", "-b", "main"], cwd=str(repo_fresh), check=True, capture_output=True)
                    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(repo_fresh), check=True, capture_output=True)
                    subprocess.run(["git", "config", "user.name", "Test"], cwd=str(repo_fresh), check=True, capture_output=True)
                    YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo_fresh), "--flavor", flavor, "--owner", "acme", "--heavy-verify-cmd", "pytest -q", "--skills-mode", "plugin"]))
                    (repo_fresh / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
                    (repo_fresh / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
                    with (repo_fresh / ".gitignore").open("a", encoding="utf-8") as gi_f:
                        gi_f.write("\ndocs/PROJECT_CONTEXT.md\n.contract-paths\n")
                    (repo_fresh / "docs").mkdir(exist_ok=True)
                    (repo_fresh / "docs" / "PROJECT_CONTEXT.md").write_text("# local-only secret context\n", encoding="utf-8")
                    (repo_fresh / ".contract-paths").write_text("local-secret/\n", encoding="utf-8")
                    r_fr = subprocess.run(["/bin/bash", "-c", stage_snippet], cwd=str(repo_fresh), text=True, capture_output=True)
                    self.assertEqual(r_fr.returncode, 0, f"[B4/N1] Fresh {flavor} Stage 4 staging failed: {r_fr.stderr}")
                    staged_fr = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=str(repo_fresh), text=True, capture_output=True, check=True).stdout.splitlines()
                    self.assertIn(".github/workflows/agent-pr-gate.yml", staged_fr)
                    self.assertIn(".claude/commands/ship-stack.md", staged_fr)
                    self.assertNotIn(".agents/skills/ship-stack/SKILL.md", staged_fr)
                    self.assertNotIn("docs/PROJECT_CONTEXT.md", staged_fr, f"[N1] Ignored untracked docs/PROJECT_CONTEXT.md was force-staged in {flavor}!")
                    self.assertNotIn(".contract-paths", staged_fr, f"[N1] Ignored untracked .contract-paths was force-staged in {flavor}!")

                    # (2) Hot-upgrade repo -> plugin:
                    #     - previously tracked .agents/skills deleted -> MUST be staged as 'D'!
                    #     - non-ignored docs/PROJECT_CONTEXT.md + .contract-paths -> staged normally, and tracked deletion MUST stage as 'D'!
                    repo_up = td_p / f"upgrade-{flavor}"
                    repo_up.mkdir()
                    subprocess.run(["git", "init", "-b", "main"], cwd=str(repo_up), check=True, capture_output=True)
                    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(repo_up), check=True, capture_output=True)
                    subprocess.run(["git", "config", "user.name", "Test"], cwd=str(repo_up), check=True, capture_output=True)
                    YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo_up), "--flavor", flavor, "--owner", "acme", "--heavy-verify-cmd", "pytest -q", "--skills-mode", "repo"]))
                    (repo_up / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
                    (repo_up / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
                    (repo_up / "docs" / "PROJECT_CONTEXT.md").write_text("# tracked context\n", encoding="utf-8")
                    (repo_up / ".contract-paths").write_text("api/\n", encoding="utf-8")
                    r_u1 = subprocess.run(["/bin/bash", "-c", stage_snippet], cwd=str(repo_up), text=True, capture_output=True)
                    self.assertEqual(r_u1.returncode, 0, f"[B4/N1] Upgrade-init {flavor} staging failed: {r_u1.stderr}")
                    staged_u1 = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=str(repo_up), text=True, capture_output=True, check=True).stdout.splitlines()
                    self.assertIn("docs/PROJECT_CONTEXT.md", staged_u1)
                    self.assertIn(".contract-paths", staged_u1)
                    subprocess.run(["git", "commit", "-m", "init"], cwd=str(repo_up), check=True, capture_output=True)

                    (repo_up / "docs" / "PROJECT_CONTEXT.md").unlink()
                    YH.apply_playbook(parser.parse_args(["apply", "--target", str(repo_up), "--flavor", flavor, "--owner", "acme", "--skills-mode", "plugin"]))
                    r_u2 = subprocess.run(["/bin/bash", "-c", stage_snippet], cwd=str(repo_up), text=True, capture_output=True)
                    self.assertEqual(r_u2.returncode, 0, f"[B4/N1] Hot-upgrade {flavor} Stage 4 staging failed: {r_u2.stderr}")
                    staged_del = subprocess.run(["git", "diff", "--cached", "--name-status"], cwd=str(repo_up), text=True, capture_output=True, check=True).stdout
                    self.assertIn("D\t.agents/skills/ship-stack/SKILL.md", staged_del, f"[B4] {flavor} hot-upgrade failed to stage deleted ship-stack!")
                    self.assertIn("D\t.agents/skills/ship-release/SKILL.md", staged_del, f"[B4] {flavor} hot-upgrade failed to stage deleted ship-release!")
                    self.assertIn("D\tdocs/PROJECT_CONTEXT.md", staged_del, f"[N1] {flavor} hot-upgrade failed to stage tracked deletion of docs/PROJECT_CONTEXT.md!")
            finally:
                if orig_home is None:
                    os.environ.pop("HOME", None)
                else:
                    os.environ["HOME"] = orig_home

    def _assert_verify_yml_contract(self, v_txt: str, av_txt: str) -> None:
        ok, doc = YH._load_yaml_doc_best_effort(v_txt)
        self.assertTrue(ok and isinstance(doc, dict))
        pr_types = doc["on"]["pull_request"]["types"]
        self.assertEqual(set(pr_types), {"opened", "synchronize", "reopened", "ready_for_review"})
        self.assertIn("merge_group", doc["on"])
        self.assertIn("tags", doc["on"]["push"])
        self.assertIn("main", doc["on"]["push"]["branches"])
        self.assertIn("!startsWith(github.ref, 'refs/tags/')", str(doc["concurrency"]["cancel-in-progress"]))

        jobs = doc["jobs"]
        self.assertIn("tier", jobs)
        self.assertIn("verify-light", jobs)
        self.assertIn("verify-heavy", jobs)

        # [B5] Verify tier output binding
        self.assertEqual(str(jobs["tier"].get("outputs", {}).get("tier", "")).strip(), "${{ steps.resolve.outputs.tier }}")
        tier_resolve_steps = [s for s in jobs["tier"].get("steps", []) if isinstance(s, dict) and s.get("id") == "resolve"]
        self.assertEqual(len(tier_resolve_steps), 1)
        self.assertIn('fh.write(f"tier={tier}\\n")', str(tier_resolve_steps[0].get("run", "")))

        # [B5] Verify verify-light routing, Python 3.12, and --fast command
        vl = jobs["verify-light"]
        self.assertEqual(vl.get("needs"), "tier")
        self.assertEqual(str(vl.get("if", "")).strip(), "needs.tier.outputs.tier == 'light'")
        vl_py = [str(s.get("with", {}).get("python-version", "")) for s in vl.get("steps", []) if isinstance(s, dict) and "setup-python" in str(s.get("uses", ""))]
        self.assertEqual(vl_py, ["3.12"])
        vl_runs = [str(s.get("run", "")).strip() for s in vl.get("steps", []) if isinstance(s, dict) and s.get("run")]
        self.assertTrue(any(r == "python3 scripts/verify-playbooks.py --fast" for r in vl_runs), f"[B5] verify-light must run --fast: {vl_runs}")

        # [B5] Verify verify-heavy routing, exact Py3.9 + Py3.12 matrix, and full (non---fast) command
        vh = jobs["verify-heavy"]
        self.assertEqual(vh.get("needs"), "tier")
        self.assertEqual(str(vh.get("if", "")).strip(), "needs.tier.outputs.tier == 'heavy'")
        matrix_inc = vh.get("strategy", {}).get("matrix", {}).get("include", [])
        self.assertEqual(
            [(str(m.get("os", "")), str(m.get("python-version", ""))) for m in matrix_inc if isinstance(m, dict)],
            [("ubuntu-24.04", "3.9"), ("ubuntu-latest", "3.12")],
        )
        vh_runs = [str(s.get("run", "")).strip() for s in vh.get("steps", []) if isinstance(s, dict) and s.get("run")]
        self.assertTrue(any(r == "python3 scripts/verify-playbooks.py" for r in vh_runs), f"[B5] verify-heavy must run full suite: {vh_runs}")

        # Exact shared core & env regex parity with agent-pr-verify.yml
        m1 = re.search(r"# === YH_TIERED_CI_SHARED_CORE_START ===\n(.*?)\n[ \t]*# === YH_TIERED_CI_SHARED_CORE_END ===", v_txt, re.S)
        m2 = re.search(r"# === YH_TIERED_CI_SHARED_CORE_START ===\n(.*?)\n[ \t]*# === YH_TIERED_CI_SHARED_CORE_END ===", av_txt, re.S)
        self.assertIsNotNone(m1)
        self.assertIsNotNone(m2)
        self.assertEqual(m1.group(1), m2.group(1), "verify.yml shared tiered-CI core drifted from agent-pr-verify.yml!")

    def test_repo_verify_yml_tiering_and_shared_core_parity(self) -> None:
        v_txt = (REPO_ROOT / ".github" / "workflows" / "verify.yml").read_text(encoding="utf-8")
        av_txt = (REPO_ROOT / ".github" / "workflows" / "agent-pr-verify.yml").read_text(encoding="utf-8")
        self._assert_verify_yml_contract(v_txt, av_txt)

        # [B5] Self-verifying mutation guards: each critical mutation MUST fail _assert_verify_yml_contract!
        with self.assertRaises(AssertionError, msg="[B5] Mutating verify-light condition to heavy was not caught!"):
            self._assert_verify_yml_contract(v_txt.replace("needs.tier.outputs.tier == 'light'", "needs.tier.outputs.tier == 'heavy'", 1), av_txt)
        with self.assertRaises(AssertionError, msg="[B5] Removing --fast from verify-light was not caught!"):
            self._assert_verify_yml_contract(v_txt.replace("python3 scripts/verify-playbooks.py --fast", "python3 scripts/verify-playbooks.py", 1), av_txt)
        with self.assertRaises(AssertionError, msg="[B5] Replacing Python 3.9 with 3.11 in verify-heavy matrix was not caught!"):
            self._assert_verify_yml_contract(v_txt.replace("'3.9'", "'3.11'", 1), av_txt)

        al_bin = shutil.which("actionlint")
        if al_bin:
            r_al = subprocess.run([al_bin, "-shellcheck=", "-pyflakes=", str(REPO_ROOT / ".github" / "workflows" / "verify.yml")], text=True, capture_output=True)
            self.assertEqual(r_al.returncode, 0, f"actionlint failed on verify.yml: {r_al.stdout} {r_al.stderr}")


class TestPostMergeStackSyncGuard(unittest.TestCase):
    """Real Git repo golden tests for closed-form post-merge stack sync guard (zero heuristic fallback)."""

    @staticmethod
    def _git(cwd: pathlib.Path, *args: str, env: Optional[Dict[str, str]] = None) -> str:
        full_env = dict(os.environ)
        full_env.update({
            "GIT_AUTHOR_NAME": "Tester",
            "GIT_AUTHOR_EMAIL": "tester@example.com",
            "GIT_COMMITTER_NAME": "Tester",
            "GIT_COMMITTER_EMAIL": "tester@example.com",
        })
        if env:
            full_env.update(env)
        r = subprocess.run(["git", *args], cwd=str(cwd), env=full_env, text=True, capture_output=True, check=True)
        return r.stdout.strip()

    def _build_server_rebased_stack_fixture(
        self, td_path: pathlib.Path, *, concurrent_trunk_file: bool = False, with_layer3: bool = False, run_server_merge: bool = True
    ) -> Dict[str, object]:
        bare = td_path / "remote.git"
        local = td_path / "local"
        server = td_path / "server"
        self._git(td_path, "init", "--bare", str(bare))
        self._git(td_path, "clone", str(bare), str(local))
        self._git(local, "checkout", "-b", "main")
        (local / "base.txt").write_text("v0\n", encoding="utf-8")
        self._git(local, "add", "base.txt")
        self._git(local, "commit", "-m", "init", env={"GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z"})
        self._git(local, "push", "-u", "origin", "main")
        self._git(bare, "symbolic-ref", "HEAD", "refs/heads/main")

        # Layer 1 (2 commits) + Layer 2 (1 commit) [+ optional Layer 3] pushed to origin
        self._git(local, "checkout", "-b", "feat/l1")
        (local / "l1.txt").write_text("a\n", encoding="utf-8")
        self._git(local, "add", "l1.txt")
        self._git(local, "commit", "-m", "l1 part 1", env={"GIT_COMMITTER_DATE": "2026-01-01T00:01:00Z"})
        (local / "l1.txt").write_text("a\nb\n", encoding="utf-8")
        self._git(local, "add", "l1.txt")
        self._git(local, "commit", "-m", "l1 part 2", env={"GIT_COMMITTER_DATE": "2026-01-01T00:02:00Z"})
        self._git(local, "push", "-u", "origin", "feat/l1")

        self._git(local, "checkout", "-b", "feat/l2")
        (local / "l2.txt").write_text("layer2\n", encoding="utf-8")
        self._git(local, "add", "l2.txt")
        self._git(local, "commit", "-m", "l2 impl", env={"GIT_COMMITTER_DATE": "2026-01-01T00:03:00Z"})
        self._git(local, "push", "-u", "origin", "feat/l2")
        pre_l2_oid = self._git(local, "rev-parse", "feat/l2")
        pre_l3_oid = ""
        if with_layer3:
            self._git(local, "checkout", "-b", "feat/l3")
            (local / "l3.txt").write_text("layer3\n", encoding="utf-8")
            self._git(local, "add", "l3.txt")
            self._git(local, "commit", "-m", "l3 impl", env={"GIT_COMMITTER_DATE": "2026-01-01T00:03:30Z"})
            self._git(local, "push", "-u", "origin", "feat/l3")
            pre_l3_oid = self._git(local, "rev-parse", "feat/l3")
            self._git(local, "checkout", "feat/l2")

        pre_stack_data = {
            "trunk": "main",
            "branches": [
                {"name": "feat/l1", "isMerged": False, "needsRebase": False, "pr": {"number": 222, "state": "OPEN"}},
                {"name": "feat/l2", "isMerged": False, "needsRebase": False, "pr": {"number": 223, "state": "OPEN"}},
                *([{"name": "feat/l3", "isMerged": False, "needsRebase": False, "pr": {"number": 224, "state": "OPEN"}}] if with_layer3 else []),
            ],
        }
        server_l2_oid = pre_l2_oid
        server_l3_oid = pre_l3_oid
        if run_server_merge:
            server_l2_oid, server_l3_oid = self._run_server_squash_and_cascade(
                td_path, bare, server, concurrent_trunk_file=concurrent_trunk_file, with_layer3=with_layer3
            )
        stack_data = {
            "trunk": "main",
            "branches": [
                {"name": "feat/l1", "isMerged": True, "needsRebase": False, "pr": {"number": 222, "state": "MERGED"}},
                {"name": "feat/l2", "isMerged": False, "needsRebase": False, "pr": {"number": 223, "state": "OPEN"}},
                *([{"name": "feat/l3", "isMerged": False, "needsRebase": False, "pr": {"number": 224, "state": "OPEN"}}] if with_layer3 else []),
            ],
        }
        return {
            "bare": bare,
            "local": local,
            "server": server,
            "pre_l2_oid": pre_l2_oid,
            "pre_l3_oid": pre_l3_oid,
            "server_l2_oid": server_l2_oid,
            "server_l3_oid": server_l3_oid,
            "pre_stack_data": pre_stack_data,
            "stack_data": stack_data,
        }

    def _run_server_squash_and_cascade(
        self, td_path: pathlib.Path, bare: pathlib.Path, server: pathlib.Path, *, concurrent_trunk_file: bool = False, with_layer3: bool = False
    ) -> Tuple[str, str]:
        self._git(td_path, "clone", str(bare), str(server))
        self._git(server, "checkout", "main")
        if concurrent_trunk_file:
            (server / "concurrent.txt").write_text("other dev\n", encoding="utf-8")
            self._git(server, "add", "concurrent.txt")
            self._git(server, "commit", "-m", "other trunk commit", env={"GIT_COMMITTER_DATE": "2026-01-01T00:04:00Z"})
        self._git(server, "merge", "--squash", "origin/feat/l1")
        self._git(server, "commit", "-m", "feat: l1 (#222)", env={"GIT_COMMITTER_DATE": "2026-01-01T00:05:00Z"})
        self._git(server, "push", "origin", "main")
        old_l2_oid = self._git(server, "rev-parse", "origin/feat/l2")
        self._git(server, "checkout", "-b", "feat/l2", "origin/feat/l2")
        self._git(server, "rebase", "--onto", "main", "origin/feat/l1", "feat/l2", env={"GIT_COMMITTER_DATE": "2026-01-01T00:06:00Z"})
        self._git(server, "push", "--force", "origin", "feat/l2")
        server_l2_oid = self._git(server, "rev-parse", "feat/l2")
        server_l3_oid = ""
        if with_layer3:
            self._git(server, "checkout", "-b", "feat/l3", "origin/feat/l3")
            self._git(server, "rebase", "--onto", "feat/l2", old_l2_oid, "feat/l3", env={"GIT_COMMITTER_DATE": "2026-01-01T00:06:30Z"})
            self._git(server, "push", "--force", "origin", "feat/l3")
            server_l3_oid = self._git(server, "rev-parse", "feat/l3")
        return server_l2_oid, server_l3_oid

    def test_diverged_server_rebase_identical_tree_aligns_locally_without_push(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            fx = self._build_server_rebased_stack_fixture(pathlib.Path(td))
            local = fx["local"]
            pre_l2_oid = str(fx["pre_l2_oid"])
            server_l2_oid = str(fx["server_l2_oid"])
            self.assertNotEqual(pre_l2_oid, server_l2_oid)

            # Confirm non-FF diverged history (ahead >= 1) even though zero local edits exist!
            self._git(local, "fetch", "origin")
            ahead = int(self._git(local, "rev-list", "--count", "origin/feat/l2..feat/l2"))
            self.assertGreaterEqual(ahead, 1)

            # Dry check returns align_local_skip_sync
            res_chk = YH.evaluate_post_merge_stack_sync(
                local,
                trunk="main",
                stack_data=fx["stack_data"],
                pre_merge_oids={"feat/l2": pre_l2_oid},
                fetch_remote=False,
                align_local=False,
            )
            self.assertEqual(res_chk["action"], "align_local_skip_sync")
            self.assertTrue(res_chk["safe_to_skip_sync"])
            self.assertEqual(self._git(local, "rev-parse", "feat/l2"), pre_l2_oid)

            # Applying --align-local updates non-FF local branch cleanly WITHOUT modifying remote ref!
            res_apply = YH.evaluate_post_merge_stack_sync(
                local,
                trunk="main",
                stack_data=fx["stack_data"],
                pre_merge_oids={"feat/l2": pre_l2_oid},
                fetch_remote=False,
                align_local=True,
            )
            self.assertEqual(res_apply["action"], "align_local_skip_sync")
            self.assertEqual(res_apply["aligned_branches"], ["feat/l2"])
            self.assertEqual(self._git(local, "rev-parse", "feat/l2"), server_l2_oid)
            self.assertEqual(self._git(fx["bare"], "rev-parse", "refs/heads/feat/l2"), server_l2_oid)

            # Subsequent check sees already aligned
            res_after = YH.evaluate_post_merge_stack_sync(
                local,
                trunk="main",
                stack_data=fx["stack_data"],
                pre_merge_oids={"feat/l2": pre_l2_oid},
                fetch_remote=False,
                align_local=False,
            )
            self.assertEqual(res_after["action"], "skip_sync_already_aligned")
            self.assertTrue(res_after["safe_to_skip_sync"])

    def test_fail_closed_on_missing_baseline_amend_unpushed_dirty_and_concurrent_trunk(self) -> None:
        # 1. Missing pre_merge_oids -> strictly abort_unverified_local even when tree is identical
        with tempfile.TemporaryDirectory() as td:
            fx = self._build_server_rebased_stack_fixture(pathlib.Path(td))
            local = fx["local"]
            pre_l2_oid = str(fx["pre_l2_oid"])
            res_no_base = YH.evaluate_post_merge_stack_sync(
                local, trunk="main", stack_data=fx["stack_data"], pre_merge_oids=None, align_local=True
            )
            self.assertEqual(res_no_base["action"], "abort_unverified_local")
            self.assertFalse(res_no_base["safe_to_skip_sync"])
            self.assertEqual(self._git(local, "rev-parse", "feat/l2"), pre_l2_oid)

            # 2. Local commit-message amend only (identical tree & patch-id, different OID) -> abort_unverified_local
            self._git(local, "commit", "--amend", "-m", "amended local message only")
            amended_oid = self._git(local, "rev-parse", "feat/l2")
            self.assertNotEqual(amended_oid, pre_l2_oid)
            res_amend = YH.evaluate_post_merge_stack_sync(
                local, trunk="main", stack_data=fx["stack_data"], pre_merge_oids={"feat/l2": pre_l2_oid}, align_local=True
            )
            self.assertEqual(res_amend["action"], "abort_unverified_local")
            self.assertEqual(self._git(local, "rev-parse", "feat/l2"), amended_oid)

            # 3. Dirty working tree -> abort_dirty
            (local / "l2.txt").write_text("dirty local edit\n", encoding="utf-8")
            res_dirty = YH.evaluate_post_merge_stack_sync(
                local, trunk="main", stack_data=fx["stack_data"], pre_merge_oids={"feat/l2": pre_l2_oid}, align_local=True
            )
            self.assertEqual(res_dirty["action"], "abort_dirty")
            self.assertFalse(res_dirty["safe_to_skip_sync"])

        # 4. Concurrent trunk commit causes local_tree != remote_tree -> abort_unverified_local
        with tempfile.TemporaryDirectory() as td:
            fx = self._build_server_rebased_stack_fixture(pathlib.Path(td), concurrent_trunk_file=True)
            local = fx["local"]
            pre_l2_oid = str(fx["pre_l2_oid"])
            res_conc = YH.evaluate_post_merge_stack_sync(
                local, trunk="main", stack_data=fx["stack_data"], pre_merge_oids={"feat/l2": pre_l2_oid}, align_local=True
            )
            self.assertEqual(res_conc["action"], "abort_unverified_local")
            self.assertEqual(self._git(local, "rev-parse", "feat/l2"), pre_l2_oid)

        # 5. [B2] Snapshot live remote OID BEFORE server merge/rebase, then verify needsRebase=True, all-merged, and standalone copied yh-wf.py
        with tempfile.TemporaryDirectory() as td:
            td_p = pathlib.Path(td)
            fx = self._build_server_rebased_stack_fixture(td_p, run_server_merge=False)
            local = fx["local"]
            pre_l2_oid = str(fx["pre_l2_oid"])
            pre_sj = td_p / "pre_stack.json"
            pre_sj.write_text(json.dumps(fx["pre_stack_data"]), encoding="utf-8")
            snap_file = td_p / "pre-merge-oids.json"

            # [B3] Standalone copy of yh-wf.py outside any playbook repo MUST run post-merge-sync-check cleanly!
            solo_dir = td_p / "solo-script"
            solo_dir.mkdir()
            solo_wf = solo_dir / "yh-wf.py"
            shutil.copy2(REPO_ROOT / "scripts" / "yh-wf.py", solo_wf)

            r_snap = subprocess.run(
                [sys.executable, str(solo_wf), "post-merge-sync-check", "--target", str(local), "--stack-json", str(pre_sj), "--snapshot-baseline", str(snap_file)],
                text=True, capture_output=True, check=True,
            )
            self.assertEqual(json.loads(r_snap.stdout)["branches"]["feat/l2"], pre_l2_oid)

            # Now execute server-side squash merge + cascade rebase AFTER the pre-merge snapshot
            server_l2_oid, _ = self._run_server_squash_and_cascade(td_p, fx["bare"], fx["server"])
            self.assertNotEqual(server_l2_oid, pre_l2_oid)
            sj = td_p / "stack.json"
            sj.write_text(json.dumps(fx["stack_data"]), encoding="utf-8")

            sd_rebase = {
                "trunk": "main",
                "branches": [
                    {"name": "feat/l1", "isMerged": True, "needsRebase": False, "pr": {"number": 222, "state": "MERGED"}},
                    {"name": "feat/l2", "isMerged": False, "needsRebase": True, "pr": {"number": 223, "state": "OPEN"}},
                ],
            }
            res_sync = YH.evaluate_post_merge_stack_sync(
                local, trunk="main", stack_data=sd_rebase, pre_merge_oids={"feat/l2": pre_l2_oid}, align_local=True
            )
            self.assertEqual(res_sync["action"], "run_stack_sync")
            self.assertFalse(res_sync["safe_to_skip_sync"])

            sd_done = {
                "trunk": "main",
                "branches": [
                    {"name": "feat/l1", "isMerged": True, "needsRebase": False, "pr": {"number": 222, "state": "MERGED"}},
                    {"name": "feat/l2", "isMerged": True, "needsRebase": False, "pr": {"number": 223, "state": "MERGED"}},
                ],
            }
            res_done = YH.evaluate_post_merge_stack_sync(local, trunk="main", stack_data=sd_done, fetch_remote=False)
            self.assertEqual(res_done["action"], "stack_complete_prune")
            self.assertTrue(res_done["safe_to_skip_sync"])

            r_cli = subprocess.run(
                [
                    sys.executable, str(solo_wf), "post-merge-sync-check",
                    "--target", str(local), "--trunk", "main", "--stack-json", str(sj),
                    "--pre-merge-baseline", str(snap_file), "--align-local",
                ],
                text=True, capture_output=True, check=True,
            )
            out = json.loads(r_cli.stdout)
            self.assertEqual(out["action"], "align_local_skip_sync")
            self.assertEqual(out["aligned_branches"], ["feat/l2"])
            self.assertEqual(self._git(local, "rev-parse", "feat/l2"), server_l2_oid)
            self.assertEqual(self._git(local, "status", "--porcelain"), "")

    def test_b1_ref_read_error_second_status_error_concurrent_amend_and_atomic_multi_branch(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_p = pathlib.Path(td)
            fx = self._build_server_rebased_stack_fixture(td_p, with_layer3=True)
            local = fx["local"]
            pre_l2, pre_l3 = str(fx["pre_l2_oid"]), str(fx["pre_l3_oid"])
            self._git(local, "fetch", "origin")

            # [B1.1] Simulated local ref read failure -> abort_ref_read_error (NEVER local_missing!)
            orig_cap = YH._git_capture
            def fake_ref_err(cwd, *args, input_text=None):
                if len(args) >= 3 and args[0] == "for-each-ref" and args[-1] == "refs/heads/feat/l2":
                    return 128, "", "simulated I/O read failure"
                return orig_cap(cwd, *args, input_text=input_text)
            YH._git_capture = fake_ref_err
            try:
                r_err = YH.evaluate_post_merge_stack_sync(
                    local, trunk="main", stack_data=fx["stack_data"],
                    pre_merge_oids={"feat/l2": pre_l2, "feat/l3": pre_l3}, fetch_remote=False, align_local=True,
                )
            finally:
                YH._git_capture = orig_cap
            self.assertEqual(r_err["action"], "abort_ref_read_error")
            self.assertFalse(r_err["safe_to_skip_sync"])
            self.assertEqual(self._git(local, "rev-parse", "feat/l2"), pre_l2)
            self.assertEqual(self._git(local, "rev-parse", "feat/l3"), pre_l3)

            # [B1.1b] merge-base --is-ancestor rc=128 (corrupt/missing object) -> abort_ref_read_error (NEVER run_stack_sync!)
            def fake_mb_128(cwd, *args, input_text=None):
                if args[:2] == ("merge-base", "--is-ancestor"):
                    return 128, "", "fatal: Not a valid commit name"
                return orig_cap(cwd, *args, input_text=input_text)
            YH._git_capture = fake_mb_128
            try:
                r_mb128 = YH.evaluate_post_merge_stack_sync(
                    local, trunk="main", stack_data=fx["stack_data"],
                    pre_merge_oids={"feat/l2": pre_l2, "feat/l3": pre_l3}, fetch_remote=False, align_local=True,
                )
            finally:
                YH._git_capture = orig_cap
            self.assertEqual(r_mb128["action"], "abort_ref_read_error")
            self.assertFalse(r_mb128["safe_to_skip_sync"])

            # [N1] Missing exact ref 'feat' when unique prefix-child 'feat/l2' exists -> MUST NOT match child OID!
            sd_prefix = {
                "trunk": "main",
                "branches": [{"name": "feat", "isMerged": False, "needsRebase": False, "pr": {"number": 999, "state": "OPEN"}}],
            }
            # Remove feat/l3 remote ref temporarily so ONLY one child ref (feat/l2) exists under refs/remotes/origin/feat
            self._git(local, "update-ref", "-d", "refs/remotes/origin/feat/l1")
            self._git(local, "update-ref", "-d", "refs/remotes/origin/feat/l3")
            r_pref = YH.evaluate_post_merge_stack_sync(local, trunk="main", stack_data=sd_prefix, fetch_remote=False, align_local=True)
            self.assertEqual(r_pref["action"], "run_stack_sync")
            self.assertEqual(r_pref["branches"][0]["reason"], "remote_branch_missing")
            self.assertEqual(YH._read_exact_ref_oid(local, "refs/heads/feat")[0], "missing")
            self._git(local, "fetch", "origin")

            # [B1.2] Simulated second git status failure (rc!=0 with empty stdout) -> abort_status_error, zero mutations
            status_calls = [0]
            def fake_second_status(cwd, *args, input_text=None):
                if args == ("status", "--porcelain"):
                    status_calls[0] += 1
                    if status_calls[0] == 2:
                        return 128, "", ""
                return orig_cap(cwd, *args, input_text=input_text)
            YH._git_capture = fake_second_status
            try:
                r_st2 = YH.evaluate_post_merge_stack_sync(
                    local, trunk="main", stack_data=fx["stack_data"],
                    pre_merge_oids={"feat/l2": pre_l2, "feat/l3": pre_l3}, fetch_remote=False, align_local=True,
                )
            finally:
                YH._git_capture = orig_cap
            self.assertEqual(r_st2["action"], "abort_status_error")
            self.assertEqual(self._git(local, "rev-parse", "feat/l2"), pre_l2)
            self.assertEqual(self._git(local, "rev-parse", "feat/l3"), pre_l3)

            # [B1.3] Multi-branch concurrent commit on feat/l3 right before atomic update-ref -> ABORTS BOTH feat/l2 AND feat/l3!
            raced_l3 = [""]
            def inject_concurrent_l3_commit(cwd, *args, input_text=None):
                if args[:2] == ("update-ref", "--stdin"):
                    # Advance feat/l3 concurrently right before transaction commits
                    self._git(local, "checkout", "feat/l3")
                    (local / "l3_concurrent.txt").write_text("concurrent local work\n", encoding="utf-8")
                    self._git(local, "add", "l3_concurrent.txt")
                    self._git(local, "commit", "-m", "concurrent commit on l3")
                    raced_l3[0] = self._git(local, "rev-parse", "feat/l3")
                    self._git(local, "checkout", "feat/l2")
                return orig_cap(cwd, *args, input_text=input_text)
            YH._git_capture = inject_concurrent_l3_commit
            try:
                r_race = YH.evaluate_post_merge_stack_sync(
                    local, trunk="main", stack_data=fx["stack_data"],
                    pre_merge_oids={"feat/l2": pre_l2, "feat/l3": pre_l3}, fetch_remote=False, align_local=True,
                )
            finally:
                YH._git_capture = orig_cap
            self.assertEqual(r_race["action"], "abort_concurrent_update")
            self.assertEqual(r_race["aligned_branches"], [])
            # BOTH feat/l2 AND feat/l3 remain completely intact (atomic CAS rollback)!
            self.assertEqual(self._git(local, "rev-parse", "feat/l2"), pre_l2)
            self.assertEqual(self._git(local, "rev-parse", "feat/l3"), raced_l3[0])
            self._git(local, "checkout", "feat/l3")
            self.assertEqual((local / "l3_concurrent.txt").read_text(encoding="utf-8"), "concurrent local work\n")

    def test_b2_live_remote_snapshot_two_clone_and_remote_failure(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_p = pathlib.Path(td)
            fx = self._build_server_rebased_stack_fixture(td_p, run_server_merge=False)
            local = fx["local"]
            pre_l2 = str(fx["pre_l2_oid"])

            # Clone 2 pushes a new commit to origin/feat/l2 while clone 1's tracking ref stays stale at pre_l2!
            clone2 = td_p / "clone2"
            self._git(td_p, "clone", str(fx["bare"]), str(clone2))
            self._git(clone2, "checkout", "-b", "feat/l2", "origin/feat/l2")
            (clone2 / "peer.txt").write_text("from clone2\n", encoding="utf-8")
            self._git(clone2, "add", "peer.txt")
            self._git(clone2, "commit", "-m", "peer push on l2")
            self._git(clone2, "push", "origin", "feat/l2")
            live_peer_oid = self._git(clone2, "rev-parse", "feat/l2")
            self.assertNotEqual(live_peer_oid, pre_l2)
            self.assertEqual(self._git(local, "rev-parse", "refs/remotes/origin/feat/l2"), pre_l2)

            # snapshot_stack_pre_merge_oids MUST query live remote (getting live_peer_oid, NOT stale pre_l2)!
            snap = YH.snapshot_stack_pre_merge_oids(local, remote="origin", stack_data=fx["pre_stack_data"])
            self.assertEqual(snap["feat/l2"], live_peer_oid)

            # Remote failure (broken remote URL) MUST fail closed and refuse to write baseline file!
            self._git(local, "remote", "set-url", "origin", str(td_p / "nonexistent-remote.git"))
            with self.assertRaises(RuntimeError):
                YH.snapshot_stack_pre_merge_oids(local, remote="origin", stack_data=fx["pre_stack_data"])
            bad_snap = td_p / "should-not-exist.json"
            sj = td_p / "pre_stack.json"
            sj.write_text(json.dumps(fx["pre_stack_data"]), encoding="utf-8")
            r_bad = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts" / "yh-wf.py"), "post-merge-sync-check", "--target", str(local), "--stack-json", str(sj), "--snapshot-baseline", str(bad_snap)],
                text=True, capture_output=True,
            )
            self.assertNotEqual(r_bad.returncode, 0)
            self.assertFalse(bad_snap.exists())

    def test_b3_b4_consumer_repos_cli_and_orca_fresh_and_hot_upgrade_guard_and_option_a_staging(self) -> None:
        # [B3] & [B4] Real CLI & Orca fresh + hot-upgrade consumer repos running deployed local-peer-review.sh guard AND Stage 4.3 Option A staging!
        for flavor in ("cli", "orca"):
            for mode in ("fresh", "hot_upgrade"):
                with tempfile.TemporaryDirectory() as td:
                    td_p = pathlib.Path(td)
                    bare = td_p / "remote.git"
                    repo = td_p / "consumer"
                    self._git(td_p, "init", "--bare", str(bare))
                    self._git(td_p, "clone", str(bare), str(repo))
                    self._git(repo, "checkout", "-b", "main")
                    (repo / "package.json").write_text('{"name":"demo","version":"1.0.0","scripts":{"test":"echo ok","build":"echo build"}}\n', encoding="utf-8")
                    wf_dir = repo / ".github" / "workflows"
                    wf_dir.mkdir(parents=True)
                    orig_ci = "name: CI\non:\n  push:\n    branches: [main]\n  pull_request:\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ci\n"
                    orig_other = "name: Other\non: [pull_request]\njobs:\n  o:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo other\n"
                    (wf_dir / "ci.yml").write_text(orig_ci, encoding="utf-8")
                    (wf_dir / "other.yml").write_text(orig_other, encoding="utf-8")
                    self._git(repo, "add", ".")
                    self._git(repo, "commit", "-m", "initial consumer repo")
                    self._git(repo, "push", "-u", "origin", "main")
                    self._git(bare, "symbolic-ref", "HEAD", "refs/heads/main")

                    if mode == "hot_upgrade":
                        # Pre-install an older harness (without agent-pr-verify.yml and with older local-peer-review.sh) so hot-upgrade produces real governance diffs
                        subprocess.run(
                            [sys.executable, str(REPO_ROOT / "scripts" / "yh-wf.py"), "apply", "--target", str(repo), "--flavor", flavor,
                             "--owner", "demo", "--verify-cmd", "npm test", "--full-verify-cmd", "npm test && npm run build", "--release-build-cmd", "npm run build"],
                            text=True, capture_output=True, check=True,
                        )
                        (repo / "scripts" / "local-peer-review.sh").write_text(
                            (repo / "scripts" / "local-peer-review.sh").read_text(encoding="utf-8") + "\n# legacy pre-upgrade marker\n",
                            encoding="utf-8",
                        )
                        (wf_dir / "agent-pr-verify.yml").unlink()
                        self._git(repo, "add", "-A")
                        self._git(repo, "commit", "-m", "pre-upgrade harness")
                        self._git(repo, "push", "origin", "main")

                    # Apply (fresh or hot-upgrade)
                    apply_cmd = [sys.executable, str(REPO_ROOT / "scripts" / "yh-wf.py"), "apply", "--target", str(repo), "--flavor", flavor, "--owner", "demo"]
                    if mode == "fresh":
                        apply_cmd += ["--verify-cmd", "npm test", "--full-verify-cmd", "npm test && npm run build", "--release-build-cmd", "npm run build"]
                    subprocess.run(apply_cmd, text=True, capture_output=True, check=True)
                    # [B4] Declined Option A: ci.yml MUST stay byte-identical after apply
                    self.assertEqual((wf_dir / "ci.yml").read_text(encoding="utf-8"), orig_ci)

                    # [B4] Test Declined vs Approved Option A in TWO separate isolated branch states from the same clean apply!
                    r_s4 = subprocess.run(
                        [sys.executable, str(REPO_ROOT / "scripts" / "yh-wf.py"), "render-stage4-script", "--target", str(repo), "--flavor", flavor],
                        text=True, capture_output=True, check=True,
                    )
                    stage4_local = r_s4.stdout.split("# 3. 远端 GitHub 标签", 1)[0]
                    env_git = dict(os.environ, GIT_AUTHOR_NAME="T", GIT_AUTHOR_EMAIL="t@e.com", GIT_COMMITTER_NAME="T", GIT_COMMITTER_EMAIL="t@e.com")

                    # (a) Declined Option A in isolated copy: ci.yml stays byte-identical & unstaged, unapproved other.yml unstaged
                    repo_declined = td_p / "consumer_declined"
                    shutil.copytree(repo, repo_declined)
                    (repo_declined / ".github" / "workflows" / "other.yml").write_text(orig_other + "# unapproved edit\n", encoding="utf-8")
                    self._git(repo_declined, "checkout", "-b", "chore/test-declined")
                    subprocess.run(["/bin/bash", "-euo", "pipefail", "-c", stage4_local], cwd=str(repo_declined), env=env_git, text=True, capture_output=True, check=True)
                    committed_declined = set(self._git(repo_declined, "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD").splitlines())
                    self.assertIn("scripts/local-peer-review.sh", committed_declined)
                    self.assertNotIn(".github/workflows/ci.yml", committed_declined)
                    self.assertNotIn(".github/workflows/other.yml", committed_declined)
                    self.assertEqual((repo_declined / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"), orig_ci)

                    # (a2) [R9-Q3] Pre-staged unauthorized other.yml in isolated copy + Approved ci.yml MUST abort cleanly with zero commit!
                    repo_prestaged = td_p / "consumer_prestaged"
                    shutil.copytree(repo, repo_prestaged)
                    (repo_prestaged / ".github" / "workflows" / "ci.yml").write_text(orig_ci + "# approved option-a edit\n", encoding="utf-8")
                    (repo_prestaged / ".github" / "workflows" / "other.yml").write_text(orig_other + "# pre-staged unapproved edit\n", encoding="utf-8")
                    self._git(repo_prestaged, "checkout", "-b", "chore/test-prestaged")
                    self._git(repo_prestaged, "add", ".github/workflows/other.yml")
                    head_before_ps = self._git(repo_prestaged, "rev-parse", "HEAD")
                    env_ps = dict(env_git, APPROVED_LEGACY_CI_FILES=".github/workflows/ci.yml")
                    r_ps = subprocess.run(["/bin/bash", "-euo", "pipefail", "-c", stage4_local], cwd=str(repo_prestaged), env=env_ps, text=True, capture_output=True)
                    self.assertNotEqual(r_ps.returncode, 0, f"[R9-Q3 {flavor}/{mode}] Pre-staged unauthorized other.yml was NOT blocked!")
                    self.assertEqual(self._git(repo_prestaged, "rev-parse", "HEAD"), head_before_ps, f"[R9-Q3 {flavor}/{mode}] Pre-staged unauthorized file was committed!")
                    staged_after_ps = set(self._git(repo_prestaged, "diff", "--cached", "--name-only").splitlines())
                    self.assertEqual(staged_after_ps, {".github/workflows/other.yml"}, f"[R9-Q3 {flavor}/{mode}] Aborted run mutated staging index: {staged_after_ps}")

                    # (b) Approved Option A on clean applied repo: governance files AND approved ci.yml land in the EXACT SAME commit, while unapproved other.yml is NOT staged!
                    (wf_dir / "ci.yml").write_text(orig_ci + "# approved option-a edit\n", encoding="utf-8")
                    (wf_dir / "other.yml").write_text(orig_other + "# unapproved edit\n", encoding="utf-8")
                    self._git(repo, "checkout", "-b", "chore/test-approved")
                    env_approved = dict(env_git, APPROVED_LEGACY_CI_FILES=".github/workflows/ci.yml")
                    subprocess.run(["/bin/bash", "-euo", "pipefail", "-c", stage4_local], cwd=str(repo), env=env_approved, text=True, capture_output=True, check=True)
                    committed_approved = set(self._git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD").splitlines())
                    self.assertIn("scripts/local-peer-review.sh", committed_approved)
                    self.assertIn(".github/workflows/agent-pr-verify.yml", committed_approved)
                    self.assertIn(".github/workflows/ci.yml", committed_approved)
                    self.assertNotIn(".github/workflows/other.yml", committed_approved)
                    # Clean up unapproved edit & push main so consumer repo can run [B3] template guard commands!
                    self._git(repo, "checkout", "--", ".github/workflows/other.yml")
                    self._git(repo, "checkout", "main")
                    self._git(repo, "merge", "--ff-only", "chore/test-approved")
                    self._git(repo, "push", "origin", "main")

                    # [B3] Execute deployed scripts/local-peer-review.sh post-merge-sync-check in ordinary consumer repo (NO scripts/yh-wf.py present!)
                    self.assertFalse((repo / "scripts" / "yh-wf.py").exists())
                    self._git(repo, "checkout", "-b", "feat/l1")
                    (repo / "a.txt").write_text("1\n", encoding="utf-8")
                    self._git(repo, "add", "a.txt")
                    self._git(repo, "commit", "-m", "l1", env={"GIT_COMMITTER_DATE": "2026-01-01T00:01:00Z"})
                    self._git(repo, "push", "-u", "origin", "feat/l1")
                    self._git(repo, "checkout", "-b", "feat/l2")
                    (repo / "b.txt").write_text("2\n", encoding="utf-8")
                    self._git(repo, "add", "b.txt")
                    self._git(repo, "commit", "-m", "l2", env={"GIT_COMMITTER_DATE": "2026-01-01T00:02:00Z"})
                    self._git(repo, "push", "-u", "origin", "feat/l2")
                    pre_l2_oid = self._git(repo, "rev-parse", "feat/l2")

                    pre_sj = td_p / "pre_sj.json"
                    pre_sj.write_text(json.dumps({"trunk": "main", "branches": [
                        {"name": "feat/l1", "isMerged": False, "needsRebase": False, "pr": {"number": 1, "state": "OPEN"}},
                        {"name": "feat/l2", "isMerged": False, "needsRebase": False, "pr": {"number": 2, "state": "OPEN"}},
                    ]}), encoding="utf-8")
                    snap_p = repo / ".wt-meta" / "pre-merge-oids.json"
                    r_c_snap = subprocess.run(
                        ["/bin/bash", "scripts/local-peer-review.sh", "post-merge-sync-check", "--stack-json", str(pre_sj), "--snapshot-baseline", str(snap_p)],
                        cwd=str(repo), text=True, capture_output=True, check=True,
                    )
                    self.assertEqual(json.loads(r_c_snap.stdout)["branches"]["feat/l2"], pre_l2_oid)

                    # Simulate server squash merge of feat/l1 + cascade rebase of feat/l2
                    srv = td_p / "srv"
                    server_l2_oid, _ = self._run_server_squash_and_cascade(td_p, bare, srv)
                    post_sj = td_p / "post_sj.json"
                    post_sj.write_text(json.dumps({"trunk": "main", "branches": [
                        {"name": "feat/l1", "isMerged": True, "needsRebase": False, "pr": {"number": 1, "state": "MERGED"}},
                        {"name": "feat/l2", "isMerged": False, "needsRebase": False, "pr": {"number": 2, "state": "OPEN"}},
                    ]}), encoding="utf-8")
                    r_c_align = subprocess.run(
                        ["/bin/bash", "scripts/local-peer-review.sh", "post-merge-sync-check", "--stack-json", str(post_sj), "--pre-merge-baseline", str(snap_p), "--align-local"],
                        cwd=str(repo), text=True, capture_output=True, check=True,
                    )
                    al_out = json.loads(r_c_align.stdout)
                    self.assertEqual(al_out["action"], "align_local_skip_sync", f"[{flavor}/{mode}] {al_out}")
                    self.assertEqual(al_out["aligned_branches"], ["feat/l2"])
                    self.assertEqual(self._git(repo, "rev-parse", "feat/l2"), server_l2_oid)
                    self.assertEqual(self._git(repo, "status", "--porcelain"), "")

    def test_q1_q2_malformed_stack_and_mixed_anomaly_precedence(self) -> None:
        # [Q1] Malformed stack JSON or missing/invalid branch entries MUST abort_invalid_stack (NEVER stack_complete_prune!)
        lpr_sh = REPO_ROOT / "scripts" / "local-peer-review.sh"
        with tempfile.TemporaryDirectory() as td:
            td_p = pathlib.Path(td)
            fx = self._build_server_rebased_stack_fixture(td_p, with_layer3=True)
            local = fx["local"]
            pre_l2, pre_l3 = str(fx["pre_l2_oid"]), str(fx["pre_l3_oid"])
            self._git(local, "fetch", "origin")

            malformed_payloads = [
                {"trunk": "main", "branches": [{"isMerged": False, "pr": {"state": "OPEN"}, "needsRebase": True}]},
                {"trunk": "main", "branches": []},
                {"trunk": "main", "branches": None},
                {"trunk": "main", "branches": ["not-a-dict"]},
                {"trunk": "main", "branches": [{"name": "-evil", "isMerged": False, "pr": {"state": "OPEN"}, "needsRebase": False}]},
                {"trunk": "main", "branches": [
                    {"name": "feat/l2", "isMerged": False, "pr": {"state": "OPEN"}, "needsRebase": False},
                    {"name": "feat/l2", "isMerged": False, "pr": {"state": "OPEN"}, "needsRebase": False},
                ]},
                {"trunk": "main", "branches": [{"name": "feat/l2", "isMerged": "false", "pr": {"state": "OPEN"}, "needsRebase": False}]},
                {"trunk": "main", "branches": [{"name": "feat/l2", "isMerged": False, "pr": "OPEN", "needsRebase": False}]},
                # [B3] Explicit nulls, internal whitespace, and malformed merged entries must NEVER become stack_complete_prune!
                {"trunk": None, "branches": [{"name": "feat/l1", "isMerged": True, "pr": {"state": "MERGED"}, "needsRebase": False}]},
                {"trunk": "main", "branches": [{"name": "feat/l1", "isMerged": True, "pr": {"state": None}, "needsRebase": False}]},
                {"trunk": "main", "branches": [{"name": "feat/l1", "isMerged": None, "pr": {"state": "MERGED"}, "needsRebase": False}]},
                {"trunk": "main", "branches": [{"name": "feat/l1", "isMerged": True, "pr": None, "needsRebase": False}]},
                {"trunk": "main", "branches": [{"name": "feat/l1", "isMerged": True, "pr": {"state": "MERGED"}, "needsRebase": None}]},
                {"trunk": "main", "branches": [{"name": "feat a", "isMerged": True, "pr": {"state": "MERGED"}, "needsRebase": False}]},
                {"trunk": "main", "branches": [{"name": "feat..bad", "isMerged": True, "pr": {"state": "MERGED"}, "needsRebase": False}]},
                # [Q1] Contradictory isMerged / pr.state / needsRebase & unknown PR state MUST fail closed (NEVER stack_complete_prune!)
                {"trunk": "main", "branches": [{"name": "feat/l2", "isMerged": True, "needsRebase": True, "pr": {"state": "OPEN"}}]},
                {"trunk": "main", "branches": [{"name": "feat/l2", "isMerged": True, "needsRebase": False, "pr": {"state": "OPEN"}}]},
                {"trunk": "main", "branches": [{"name": "feat/l2", "isMerged": False, "needsRebase": False, "pr": {"state": "MERGED"}}]},
                {"trunk": "main", "branches": [{"name": "feat/l2", "isMerged": True, "needsRebase": True, "pr": {"state": "MERGED"}}]},
                {"trunk": "main", "branches": [{"name": "feat/l2", "isMerged": True, "needsRebase": False, "pr": {"state": "CLOSED"}}]},
                {"trunk": "main", "branches": [{"name": "feat/l2", "isMerged": True, "needsRebase": False, "pr": {"state": "QUEUED"}}]},
                {"trunk": "main", "branches": [{"name": "feat/l2", "isMerged": False, "needsRebase": False, "pr": {"state": "DRAFT"}}]},
            ]
            for idx, bad_sd in enumerate(malformed_payloads):
                res_bad = YH.evaluate_post_merge_stack_sync(local, trunk="main", stack_data=bad_sd, fetch_remote=False, align_local=True)
                self.assertEqual(res_bad["action"], "abort_invalid_stack", f"yh-wf payload #{idx}: {res_bad}")
                self.assertFalse(res_bad["safe_to_skip_sync"])
                with self.assertRaises(ValueError, msg=f"snapshot should reject payload #{idx}"):
                    YH.snapshot_stack_pre_merge_oids(local, stack_data=bad_sd)
                sj_p = td_p / f"bad_{idx}.json"
                sj_p.write_text(json.dumps(bad_sd), encoding="utf-8")
                r_lpr = subprocess.run(
                    ["/bin/bash", str(lpr_sh), "post-merge-sync-check", "--target", str(local), "--no-fetch", "--stack-json", str(sj_p)],
                    cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                )
                lpr_out = json.loads(r_lpr.stdout)
                self.assertEqual(lpr_out["action"], "abort_invalid_stack", f"lpr payload #{idx}: {lpr_out}")
                self.assertFalse(lpr_out["safe_to_skip_sync"])
                r_lpr_snap = subprocess.run(
                    ["/bin/bash", str(lpr_sh), "post-merge-sync-check", "--target", str(local), "--stack-json", str(sj_p), "--snapshot-baseline", str(td_p / f"snap_{idx}.json")],
                    cwd=str(REPO_ROOT), text=True, capture_output=True,
                )
                self.assertEqual(r_lpr_snap.returncode, 1, f"lpr snapshot should reject payload #{idx}: {r_lpr_snap.stdout} {r_lpr_snap.stderr}")

            # [B2] Python CLI & Bash CLI: truncated JSON and root JSON null MUST NOT invoke gh; eval -> abort_invalid_stack, snapshot -> exit 1
            fake_bin = td_p / "fake-gh-bin"
            fake_bin.mkdir()
            gh_marker = td_p / "gh_invoked.flag"
            fake_gh = fake_bin / "gh"
            fake_gh.write_text(f"#!/bin/sh\necho called > '{gh_marker}'\nprintf '{{\"trunk\":\"main\",\"branches\":[{{\"name\":\"feat/l1\",\"isMerged\":true}}]}}\\n'\n", encoding="utf-8")
            fake_gh.chmod(0o755)
            no_gh_env = {**os.environ, "PATH": f"{fake_bin}:{os.environ.get('PATH', '')}"}
            for tag_b2, raw_txt in (("truncated", '{"trunk":"main","branches":['), ("root_null", "null\n")):
                b2_p = td_p / f"b2_{tag_b2}.json"
                b2_p.write_text(raw_txt, encoding="utf-8")
                for label_b2, base_cmd in (
                    ("yh-wf", [sys.executable, str(REPO_ROOT / "scripts" / "yh-wf.py"), "post-merge-sync-check"]),
                    ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
                ):
                    r_eval = subprocess.run(
                        base_cmd + ["--target", str(local), "--no-fetch", "--stack-json", str(b2_p)],
                        cwd=str(REPO_ROOT), env=no_gh_env, text=True, capture_output=True,
                    )
                    self.assertEqual(r_eval.returncode, 0, f"[B2 {label_b2}/{tag_b2}] eval failed: {r_eval.stdout} {r_eval.stderr}")
                    eval_j = json.loads(r_eval.stdout)
                    self.assertEqual(eval_j["action"], "abort_invalid_stack", f"[B2 {label_b2}/{tag_b2}] {eval_j}")
                    self.assertFalse(eval_j["safe_to_skip_sync"])
                    r_snap = subprocess.run(
                        base_cmd + ["--target", str(local), "--stack-json", str(b2_p), "--snapshot-baseline", str(td_p / f"b2_snap_{label_b2}_{tag_b2}.json")],
                        cwd=str(REPO_ROOT), env=no_gh_env, text=True, capture_output=True,
                    )
                    self.assertEqual(r_snap.returncode, 1, f"[B2 {label_b2}/{tag_b2}] snapshot should exit 1")
                self.assertFalse(gh_marker.exists(), f"[B2 {tag_b2}] gh must NEVER be called when --stack-json is provided!")

            # [Q2.a] Branch A missing baseline + Branch B needsRebase=True -> MUST abort_unverified_local (NEVER run_stack_sync!)
            sd_a_unv_b_rebase = {
                "trunk": "main",
                "branches": [
                    {"name": "feat/l1", "isMerged": True, "needsRebase": False, "pr": {"number": 222, "state": "MERGED"}},
                    {"name": "feat/l2", "isMerged": False, "needsRebase": False, "pr": {"number": 223, "state": "OPEN"}},
                    {"name": "feat/l3", "isMerged": False, "needsRebase": True, "pr": {"number": 224, "state": "OPEN"}},
                ],
            }
            r_q2a = YH.evaluate_post_merge_stack_sync(
                local, trunk="main", stack_data=sd_a_unv_b_rebase, pre_merge_oids={"feat/l3": pre_l3}, fetch_remote=False, align_local=True
            )
            self.assertEqual(r_q2a["action"], "abort_unverified_local", r_q2a)
            self.assertFalse(r_q2a["safe_to_skip_sync"])
            sj_q2a = td_p / "q2a.json"
            sj_q2a.write_text(json.dumps(sd_a_unv_b_rebase), encoding="utf-8")
            r_lpr_q2a = subprocess.run(
                ["/bin/bash", str(lpr_sh), "post-merge-sync-check", "--target", str(local), "--no-fetch", "--stack-json", str(sj_q2a), "--pre-merge-oids", f"feat/l3={pre_l3}", "--align-local"],
                cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
            )
            self.assertEqual(json.loads(r_lpr_q2a.stdout)["action"], "abort_unverified_local")

            # [Q2.b] Branch A needsRebase=True + Branch B locally amended -> MUST abort_unverified_local!
            self._git(local, "checkout", "feat/l3")
            self._git(local, "commit", "--amend", "-m", "local amend on l3")
            amended_l3 = self._git(local, "rev-parse", "feat/l3")
            sd_a_rebase_b_amend = {
                "trunk": "main",
                "branches": [
                    {"name": "feat/l1", "isMerged": True, "needsRebase": False, "pr": {"number": 222, "state": "MERGED"}},
                    {"name": "feat/l2", "isMerged": False, "needsRebase": True, "pr": {"number": 223, "state": "OPEN"}},
                    {"name": "feat/l3", "isMerged": False, "needsRebase": False, "pr": {"number": 224, "state": "OPEN"}},
                ],
            }
            r_q2b = YH.evaluate_post_merge_stack_sync(
                local, trunk="main", stack_data=sd_a_rebase_b_amend, pre_merge_oids={"feat/l2": pre_l2, "feat/l3": pre_l3}, fetch_remote=False, align_local=True
            )
            self.assertEqual(r_q2b["action"], "abort_unverified_local", r_q2b)
            self.assertEqual(self._git(local, "rev-parse", "feat/l3"), amended_l3)

            # [B2] Same single branch simultaneously has needsRebase=True AND local amend -> MUST abort_unverified_local (both Python & Bash)!
            sd_same_branch_rebase_amend = {
                "trunk": "main",
                "branches": [
                    {"name": "feat/l1", "isMerged": True, "needsRebase": False, "pr": {"number": 222, "state": "MERGED"}},
                    {"name": "feat/l3", "isMerged": False, "needsRebase": True, "pr": {"number": 224, "state": "OPEN"}},
                ],
            }
            r_b2_same = YH.evaluate_post_merge_stack_sync(
                local, trunk="main", stack_data=sd_same_branch_rebase_amend, pre_merge_oids={"feat/l3": pre_l3}, fetch_remote=False, align_local=True
            )
            self.assertEqual(r_b2_same["action"], "abort_unverified_local", r_b2_same)
            self.assertFalse(r_b2_same["safe_to_skip_sync"])
            self.assertEqual(self._git(local, "rev-parse", "feat/l3"), amended_l3)
            sj_b2_same = td_p / "b2_same_branch.json"
            sj_b2_same.write_text(json.dumps(sd_same_branch_rebase_amend), encoding="utf-8")
            r_lpr_b2_same = subprocess.run(
                ["/bin/bash", str(lpr_sh), "post-merge-sync-check", "--target", str(local), "--no-fetch", "--stack-json", str(sj_b2_same), "--pre-merge-oids", f"feat/l3={pre_l3}", "--align-local"],
                cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
            )
            lpr_b2_out = json.loads(r_lpr_b2_same.stdout)
            self.assertEqual(lpr_b2_out["action"], "abort_unverified_local", lpr_b2_out)
            self.assertFalse(lpr_b2_out["safe_to_skip_sync"])
            self.assertEqual(self._git(local, "rev-parse", "feat/l3"), amended_l3)

            # [Q2.c] Branch A remote_branch_missing + Branch B locally unpushed commit -> MUST abort_unverified_local!
            (local / "unpushed.txt").write_text("unpushed\n", encoding="utf-8")
            self._git(local, "add", "unpushed.txt")
            self._git(local, "commit", "-m", "unpushed local commit on l3")
            unpushed_l3 = self._git(local, "rev-parse", "feat/l3")
            self._git(local, "update-ref", "-d", "refs/remotes/origin/feat/l2")
            sd_a_missing_b_unpushed = {
                "trunk": "main",
                "branches": [
                    {"name": "feat/l1", "isMerged": True, "needsRebase": False, "pr": {"number": 222, "state": "MERGED"}},
                    {"name": "feat/l2", "isMerged": False, "needsRebase": False, "pr": {"number": 223, "state": "OPEN"}},
                    {"name": "feat/l3", "isMerged": False, "needsRebase": False, "pr": {"number": 224, "state": "OPEN"}},
                ],
            }
            r_q2c = YH.evaluate_post_merge_stack_sync(
                local, trunk="main", stack_data=sd_a_missing_b_unpushed, pre_merge_oids={"feat/l2": pre_l2, "feat/l3": pre_l3}, fetch_remote=False, align_local=True
            )
            self.assertEqual(r_q2c["action"], "abort_unverified_local", r_q2c)
            self.assertEqual(self._git(local, "rev-parse", "feat/l3"), unpushed_l3)
            sj_q2c = td_p / "q2c.json"
            sj_q2c.write_text(json.dumps(sd_a_missing_b_unpushed), encoding="utf-8")
            r_lpr_q2c = subprocess.run(
                ["/bin/bash", str(lpr_sh), "post-merge-sync-check", "--target", str(local), "--no-fetch", "--stack-json", str(sj_q2c), "--pre-merge-oids", f"feat/l2={pre_l2},feat/l3={pre_l3}", "--align-local"],
                cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
            )
            self.assertEqual(json.loads(r_lpr_q2c.stdout)["action"], "abort_unverified_local")

            # [B4] Missing remote trunk ref + readable upper branch with unpushed local commit -> MUST abort_unverified_local (both entrypoints)!
            self._git(local, "fetch", "origin")
            self._git(local, "update-ref", "-d", "refs/remotes/origin/main")
            r_b4 = YH.evaluate_post_merge_stack_sync(
                local, trunk="main", stack_data=sd_a_missing_b_unpushed, pre_merge_oids={"feat/l2": pre_l2, "feat/l3": pre_l3}, fetch_remote=False, align_local=True
            )
            self.assertEqual(r_b4["action"], "abort_unverified_local", r_b4)
            self.assertEqual(self._git(local, "rev-parse", "feat/l3"), unpushed_l3)
            r_lpr_b4 = subprocess.run(
                ["/bin/bash", str(lpr_sh), "post-merge-sync-check", "--target", str(local), "--trunk", "main", "--no-fetch", "--stack-json", str(sj_q2c), "--pre-merge-oids", f"feat/l2={pre_l2},feat/l3={pre_l3}", "--align-local"],
                cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
            )
            self.assertEqual(json.loads(r_lpr_b4.stdout)["action"], "abort_unverified_local")
            self.assertEqual(self._git(local, "rev-parse", "feat/l3"), unpushed_l3)

            # [Q4] Invalid --pre-merge-oids and --pre-merge-baseline MUST fail closed (rc=1) eagerly even on a valid all-merged stack!
            done_sj = td_p / "done_q4.json"
            done_sj.write_text(json.dumps({
                "trunk": "main",
                "branches": [{"name": "feat/l1", "isMerged": True, "needsRebase": False, "pr": {"number": 222, "state": "MERGED"}}],
            }), encoding="utf-8")
            bad_oid_args = [
                "feat/l2=not-a-sha",
                "=abc",
                "=" + ("a" * 40),
                "feat a=" + ("a" * 40),
                "",
                ",",
            ]
            bad_base_file = td_p / "bad_base_q4.json"
            bad_base_file.write_text(json.dumps({"feat/l2": "not-a-sha"}), encoding="utf-8")
            for label_q4, base_cmd in (
                ("yh-wf", [sys.executable, str(REPO_ROOT / "scripts" / "yh-wf.py"), "post-merge-sync-check"]),
                ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
            ):
                for bad_arg in bad_oid_args:
                    rq4 = subprocess.run(
                        base_cmd + ["--target", str(local), "--no-fetch", "--stack-json", str(done_sj), "--pre-merge-oids", bad_arg],
                        cwd=str(REPO_ROOT), text=True, capture_output=True,
                    )
                    self.assertEqual(rq4.returncode, 1, f"[Q4 {label_q4}] expected rc=1 for --pre-merge-oids {bad_arg!r}, got {rq4.returncode} out={rq4.stdout}")
                rq4_b = subprocess.run(
                    base_cmd + ["--target", str(local), "--no-fetch", "--stack-json", str(done_sj), "--pre-merge-baseline", str(bad_base_file)],
                    cwd=str(REPO_ROOT), text=True, capture_output=True,
                )
                self.assertEqual(rq4_b.returncode, 1, f"[Q4 {label_q4}] expected rc=1 for bad --pre-merge-baseline, got {rq4_b.returncode} out={rq4_b.stdout}")

            # [R3-Q2] Unmerged CLOSED branch MUST NOT trigger stack_complete_prune -> abort_closed_unmerged (eval) & exit 1 (snapshot)!
            closed_payloads = [
                {"trunk": "main", "branches": [
                    {"name": "feat/l1", "isMerged": True, "needsRebase": False, "pr": {"state": "MERGED"}},
                    {"name": "feat/l2", "isMerged": False, "needsRebase": False, "pr": {"state": "CLOSED"}},
                ]},
                {"trunk": "main", "branches": [
                    {"name": "feat/l2", "needsRebase": False, "pr": {"state": "CLOSED"}},
                ]},
            ]
            for c_idx, c_sd in enumerate(closed_payloads):
                c_res = YH.evaluate_post_merge_stack_sync(local, trunk="main", stack_data=c_sd, fetch_remote=False, align_local=True)
                self.assertEqual(c_res["action"], "abort_closed_unmerged", f"[R3-Q2 py #{c_idx}] {c_res}")
                self.assertFalse(c_res["safe_to_skip_sync"])
                with self.assertRaises(ValueError):
                    YH.snapshot_stack_pre_merge_oids(local, stack_data=c_sd)
                c_file = td_p / f"closed_{c_idx}.json"
                c_file.write_text(json.dumps(c_sd), encoding="utf-8")
                for lbl_c, base_cmd in (
                    ("yh-wf", [sys.executable, str(REPO_ROOT / "scripts" / "yh-wf.py"), "post-merge-sync-check"]),
                    ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
                ):
                    rc_c = subprocess.run(
                        base_cmd + ["--target", str(local), "--no-fetch", "--stack-json", str(c_file)],
                        cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                    )
                    cj = json.loads(rc_c.stdout)
                    self.assertEqual(cj["action"], "abort_closed_unmerged", f"[R3-Q2 {lbl_c} #{c_idx}] {cj}")
                    self.assertFalse(cj["safe_to_skip_sync"])
                    rc_cs = subprocess.run(
                        base_cmd + ["--target", str(local), "--stack-json", str(c_file), "--snapshot-baseline", str(td_p / f"cs_{lbl_c}_{c_idx}.json")],
                        cwd=str(REPO_ROOT), text=True, capture_output=True,
                    )
                    self.assertEqual(rc_cs.returncode, 1, f"[R3-Q2 snap {lbl_c} #{c_idx}] expected rc=1")

            # [R3-Q3] Duplicate JSON keys in stack file, live gh output, and baseline file MUST fail closed (both entrypoints)!
            dup_json_cases = [
                ("dup_state", '{"trunk":"main","branches":[{"name":"feat/l2","needsRebase":false,"pr":{"state":"OPEN","state":"MERGED"}}]}\n'),
                ("dup_isMerged", '{"trunk":"main","branches":[{"name":"feat/l2","isMerged":false,"isMerged":true,"needsRebase":false}]}\n'),
                ("dup_branches", '{"trunk":"main","branches":[{"name":"feat/l2","isMerged":false,"needsRebase":false}],"branches":[{"name":"feat/l1","isMerged":true,"needsRebase":false}]}\n'),
            ]
            dup_base_file = td_p / "dup_base.json"
            dup_base_file.write_text(f'{{"feat/l2":"{"a"*40}","feat/l2":"{"b"*40}"}}\n', encoding="utf-8")
            for tag_d, raw_dup in dup_json_cases:
                dp = td_p / f"{tag_d}.json"
                dp.write_text(raw_dup, encoding="utf-8")
                for lbl_d, base_cmd in (
                    ("yh-wf", [sys.executable, str(REPO_ROOT / "scripts" / "yh-wf.py"), "post-merge-sync-check"]),
                    ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
                ):
                    r_de = subprocess.run(
                        base_cmd + ["--target", str(local), "--no-fetch", "--stack-json", str(dp)],
                        cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                    )
                    dj = json.loads(r_de.stdout)
                    self.assertEqual(dj["action"], "abort_invalid_stack", f"[R3-Q3 {lbl_d}/{tag_d}] {dj}")
                    self.assertFalse(dj["safe_to_skip_sync"])
                    r_ds = subprocess.run(
                        base_cmd + ["--target", str(local), "--stack-json", str(dp), "--snapshot-baseline", str(td_p / f"ds_{lbl_d}_{tag_d}.json")],
                        cwd=str(REPO_ROOT), text=True, capture_output=True,
                    )
                    self.assertEqual(r_ds.returncode, 1, f"[R3-Q3 snap {lbl_d}/{tag_d}] expected rc=1")
            # Duplicate key in --pre-merge-baseline AND live gh stack view --json stdout
            live_dup_bin = td_p / "live-dup-gh-bin"
            live_dup_bin.mkdir()
            live_dup_gh = live_dup_bin / "gh"
            live_dup_gh.write_text(
                '#!/bin/sh\nprintf \'{"trunk":"main","branches":[{"name":"feat/l2","needsRebase":false,"pr":{"state":"OPEN","state":"MERGED"}}]}\\n\'\n',
                encoding="utf-8",
            )
            live_dup_gh.chmod(0o755)
            live_dup_env = {**os.environ, "PATH": f"{live_dup_bin}:{os.environ.get('PATH', '')}"}
            for lbl_d, base_cmd in (
                ("yh-wf", [sys.executable, str(REPO_ROOT / "scripts" / "yh-wf.py"), "post-merge-sync-check"]),
                ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
            ):
                r_db = subprocess.run(
                    base_cmd + ["--target", str(local), "--no-fetch", "--stack-json", str(done_sj), "--pre-merge-baseline", str(dup_base_file)],
                    cwd=str(REPO_ROOT), text=True, capture_output=True,
                )
                self.assertEqual(r_db.returncode, 1, f"[R3-Q3 dup baseline {lbl_d}] expected rc=1, out={r_db.stdout}")
                r_dl = subprocess.run(
                    base_cmd + ["--target", str(local), "--no-fetch"],
                    cwd=str(REPO_ROOT), env=live_dup_env, text=True, capture_output=True, check=True,
                )
                dlj = json.loads(r_dl.stdout)
                self.assertEqual(dlj["action"], "abort_invalid_stack", f"[R3-Q3 live gh {lbl_d}] {dlj}")
                self.assertFalse(dlj["safe_to_skip_sync"])
            self.assertEqual(self._git(local, "rev-parse", "feat/l3"), unpushed_l3)

            # [R4-Q1] Remote ref missing on the SAME OPEN branch with unverified local OID -> MUST abort_unverified_local across Python, bundled, & Bash!
            self._git(local, "update-ref", "-d", "refs/remotes/origin/feat/l3")
            sd_miss_rem_same = {
                "trunk": "main",
                "branches": [
                    {"name": "feat/l1", "isMerged": True, "needsRebase": False, "pr": {"number": 222, "state": "MERGED"}},
                    {"name": "feat/l3", "isMerged": False, "needsRebase": False, "pr": {"number": 224, "state": "OPEN"}},
                ],
            }
            r_mr_py = YH.evaluate_post_merge_stack_sync(
                local, trunk="main", stack_data=sd_miss_rem_same, pre_merge_oids={"feat/l3": pre_l3}, fetch_remote=False, align_local=True
            )
            self.assertEqual(r_mr_py["action"], "abort_unverified_local", r_mr_py)
            self.assertFalse(r_mr_py["safe_to_skip_sync"])
            self.assertEqual(self._git(local, "rev-parse", "feat/l3"), unpushed_l3)
            mr_sj = td_p / "missing_rem_same.json"
            mr_sj.write_text(json.dumps(sd_miss_rem_same), encoding="utf-8")
            bun_wf = REPO_ROOT / "skills" / "yh-workflow-bootstrap" / "scripts" / "yh-wf.py"
            for lbl_mr, base_cmd in (
                ("yh-wf", [sys.executable, str(REPO_ROOT / "scripts" / "yh-wf.py"), "post-merge-sync-check"]),
                ("bundled", [sys.executable, str(bun_wf), "post-merge-sync-check"]),
                ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
            ):
                rmr = subprocess.run(
                    base_cmd + ["--target", str(local), "--trunk", "main", "--no-fetch", "--stack-json", str(mr_sj), "--pre-merge-oids", f"feat/l3={pre_l3}", "--align-local"],
                    cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                )
                mr_j = json.loads(rmr.stdout)
                self.assertEqual(mr_j["action"], "abort_unverified_local", f"[R4-Q1 {lbl_mr}] {mr_j}")
                self.assertFalse(mr_j["safe_to_skip_sync"])
                self.assertEqual(self._git(local, "rev-parse", "feat/l3"), unpushed_l3)

            # [R4-B1] Valid gh-stack v0.3.0 QUEUED PR state: snapshot, aligned eval, and unverified-local abort across Python & Bash!
            self._git(local, "fetch", "origin")
            srv_l2 = str(fx["server_l2_oid"])
            sd_queued_l2 = {
                "trunk": "main",
                "branches": [
                    {"name": "feat/l1", "isMerged": True, "needsRebase": False, "pr": {"number": 222, "state": "MERGED"}},
                    {"name": "feat/l2", "isMerged": False, "needsRebase": False, "pr": {"number": 223, "state": "QUEUED"}},
                ],
            }
            q_sj = td_p / "queued_l2.json"
            q_sj.write_text(json.dumps(sd_queued_l2), encoding="utf-8")
            # Local feat/l2 currently at pre_l2 != srv_l2 (unverified without baseline -> abort_unverified_local!)
            self.assertEqual(self._git(local, "rev-parse", "feat/l2"), pre_l2)
            for lbl_q, base_cmd in (
                ("yh-wf", [sys.executable, str(REPO_ROOT / "scripts" / "yh-wf.py"), "post-merge-sync-check"]),
                ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
            ):
                r_qs = subprocess.run(
                    base_cmd + ["--target", str(local), "--stack-json", str(q_sj), "--snapshot-baseline", str(td_p / f"qsnap_{lbl_q}.json")],
                    cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                )
                self.assertEqual(json.loads(r_qs.stdout)["branches"]["feat/l2"], srv_l2, f"[R4-B1 snap {lbl_q}]")
                r_qu = subprocess.run(
                    base_cmd + ["--target", str(local), "--trunk", "main", "--no-fetch", "--stack-json", str(q_sj), "--align-local"],
                    cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                )
                qu_j = json.loads(r_qu.stdout)
                self.assertEqual(qu_j["action"], "abort_unverified_local", f"[R4-B1 unverified {lbl_q}] {qu_j}")
                self.assertFalse(qu_j["safe_to_skip_sync"])
                self.assertEqual(self._git(local, "rev-parse", "feat/l2"), pre_l2)
            # Align local feat/l2 to srv_l2 and confirm QUEUED evaluates as skip_sync_already_aligned
            self._git(local, "update-ref", "refs/heads/feat/l2", srv_l2)
            for lbl_q, base_cmd in (
                ("yh-wf", [sys.executable, str(REPO_ROOT / "scripts" / "yh-wf.py"), "post-merge-sync-check"]),
                ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
            ):
                r_qa = subprocess.run(
                    base_cmd + ["--target", str(local), "--trunk", "main", "--no-fetch", "--stack-json", str(q_sj)],
                    cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                )
                qa_j = json.loads(r_qa.stdout)
                self.assertEqual(qa_j["action"], "skip_sync_already_aligned", f"[R4-B1 aligned {lbl_q}] {qa_j}")
                self.assertTrue(qa_j["safe_to_skip_sync"])

    def test_r5_q2_q3_deleted_remote_branch_stale_ref_and_mixed_aligned_cas_verify(self) -> None:
        lpr_sh = REPO_ROOT / "scripts" / "local-peer-review.sh"
        yh_wf = REPO_ROOT / "scripts" / "yh-wf.py"
        real_git = shutil.which("git")
        self.assertTrue(real_git, "git binary required")

        # [R5-Q2] Two-clone real remote branch deletion (standard clone + narrow-refspec clone) on BOTH Python & Bash!
        with tempfile.TemporaryDirectory() as td:
            td_p = pathlib.Path(td)
            fx = self._build_server_rebased_stack_fixture(td_p, run_server_merge=False)
            bare = fx["bare"]
            pre_l2 = str(fx["pre_l2_oid"])

            # Create two independent local clones (one for Python CLI, one for Bash CLI) plus a narrow-refspec clone BEFORE remote deletion
            c_py = td_p / "clone_py"
            c_sh = td_p / "clone_sh"
            c_narrow = td_p / "clone_narrow"
            c_del = td_p / "clone_deleter"
            for dst in (c_py, c_sh, c_narrow, c_del):
                self._git(td_p, "clone", str(bare), str(dst))
                self._git(dst, "checkout", "-b", "feat/l2", "origin/feat/l2")
            # Narrow refspec clone: fetch only main so `git fetch --prune` alone cannot prune stale refs/remotes/origin/feat/l2!
            self._git(c_narrow, "config", "remote.origin.fetch", "+refs/heads/main:refs/remotes/origin/main")

            # Deleter genuinely deletes feat/l2 on the bare remote server!
            self._git(c_del, "push", "origin", "--delete", "feat/l2")
            self.assertEqual(self._git(bare, "for-each-ref", "refs/heads/feat/l2"), "")

            sj_del = td_p / "stack_del.json"
            sj_del.write_text(json.dumps({
                "trunk": "main",
                "branches": [
                    {"name": "feat/l1", "isMerged": True, "needsRebase": False, "pr": {"number": 222, "state": "MERGED"}},
                    {"name": "feat/l2", "isMerged": False, "needsRebase": False, "pr": {"number": 223, "state": "OPEN"}},
                ],
            }), encoding="utf-8")

            # Standard clones: stale refs/remotes/origin/feat/l2 still exists locally prior to check -> MUST NOT return skip_sync_already_aligned!
            for lbl, repo_d, base_cmd in (
                ("yh-wf", c_py, [sys.executable, str(yh_wf), "post-merge-sync-check"]),
                ("lpr", c_sh, ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
            ):
                self.assertEqual(self._git(repo_d, "rev-parse", "refs/remotes/origin/feat/l2"), pre_l2)
                # Without baseline -> abort_unverified_local (never skip_sync_already_aligned!)
                r_nob = subprocess.run(
                    base_cmd + ["--target", str(repo_d), "--trunk", "main", "--stack-json", str(sj_del)],
                    cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                )
                j_nob = json.loads(r_nob.stdout)
                self.assertEqual(j_nob["action"], "abort_unverified_local", f"[R5-Q2 {lbl} no-base] {j_nob}")
                self.assertFalse(j_nob["safe_to_skip_sync"])
                # With matching baseline -> run_stack_sync with remote_branch_missing!
                r_wb = subprocess.run(
                    base_cmd + ["--target", str(repo_d), "--trunk", "main", "--stack-json", str(sj_del), "--pre-merge-oids", f"feat/l2={pre_l2}"],
                    cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                )
                j_wb = json.loads(r_wb.stdout)
                self.assertEqual(j_wb["action"], "run_stack_sync", f"[R5-Q2 {lbl} with-base] {j_wb}")
                self.assertFalse(j_wb["safe_to_skip_sync"])
                self.assertEqual(j_wb["branches"][0]["reason"], "remote_branch_missing")

            # Narrow-refspec clone: stale refs/remotes/origin/feat/l2 survives fetch --prune, YET live ls-remote MUST reject it on BOTH Python & Bash!
            for lbl, base_cmd in (
                ("yh-wf", [sys.executable, str(yh_wf), "post-merge-sync-check"]),
                ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
            ):
                self.assertEqual(self._git(c_narrow, "rev-parse", "refs/remotes/origin/feat/l2"), pre_l2)
                r_nr = subprocess.run(
                    base_cmd + ["--target", str(c_narrow), "--trunk", "main", "--stack-json", str(sj_del), "--pre-merge-oids", f"feat/l2={pre_l2}"],
                    cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                )
                j_nr = json.loads(r_nr.stdout)
                self.assertEqual(j_nr["action"], "run_stack_sync", f"[R5-Q2 narrow-del {lbl}] {j_nr}")
                self.assertFalse(j_nr["safe_to_skip_sync"])
                self.assertEqual(j_nr["branches"][0]["reason"], "remote_branch_missing")

            # Narrow-refspec clone where remote branch advances to a NEW commit while local tracking ref stays stale at pre_l2 == local HEAD!
            self._git(c_del, "checkout", "feat/l2")
            (c_del / "remote_adv.txt").write_text("advanced\n", encoding="utf-8")
            self._git(c_del, "add", "remote_adv.txt")
            self._git(c_del, "commit", "-m", "remote advance on l2")
            self._git(c_del, "push", "origin", "feat/l2")
            for lbl, base_cmd in (
                ("yh-wf", [sys.executable, str(yh_wf), "post-merge-sync-check"]),
                ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
            ):
                r_st = subprocess.run(
                    base_cmd + ["--target", str(c_narrow), "--trunk", "main", "--stack-json", str(sj_del), "--pre-merge-oids", f"feat/l2={pre_l2}"],
                    cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                )
                j_st = json.loads(r_st.stdout)
                self.assertEqual(j_st["action"], "abort_fetch_failed", f"[R5-Q2 narrow-stale-oid {lbl}] {j_st}")
                self.assertFalse(j_st["safe_to_skip_sync"])
                self.assertIn("stale_remote_tracking_ref", str(j_st.get("reason", "")))

            # [R5-B1] Explicit tag refspec (refs/tags/*:refs/tags/*) + unpushed local annotated tag MUST NEVER be pruned on normal or error exit (Python & Bash)!
            c_tag = td_p / "clone_tag_guard"
            self._git(td_p, "clone", str(bare), str(c_tag))
            self._git(c_tag, "checkout", "-b", "feat/l2", "origin/feat/l2")
            self._git(c_tag, "config", "--add", "remote.origin.fetch", "refs/tags/*:refs/tags/*")
            self._git(c_tag, "config", "fetch.prune", "false")
            self._git(c_tag, "config", "fetch.pruneTags", "false")
            self._git(c_tag, "tag", "-a", "v9.9.9-local-only", "-m", "unpushed annotated tag")
            tag_oid = self._git(c_tag, "rev-parse", "refs/tags/v9.9.9-local-only")
            bad_sj_tag = td_p / "bad_stack_tag.json"
            bad_sj_tag.write_text('{"trunk":"main","branches":[]}\n', encoding="utf-8")
            for lbl, base_cmd in (
                ("yh-wf", [sys.executable, str(yh_wf), "post-merge-sync-check"]),
                ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
            ):
                # Normal check
                r_tok = subprocess.run(
                    base_cmd + ["--target", str(c_tag), "--trunk", "main", "--stack-json", str(sj_del)],
                    cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                )
                self.assertEqual(json.loads(r_tok.stdout)["action"], "skip_sync_already_aligned", f"[R5-B1 normal {lbl}] {r_tok.stdout}")
                self.assertEqual(self._git(c_tag, "rev-parse", "refs/tags/v9.9.9-local-only"), tag_oid, f"[R5-B1 normal {lbl}] unpushed local tag was deleted!")
                # Malformed stack JSON error path
                r_tbad = subprocess.run(
                    base_cmd + ["--target", str(c_tag), "--trunk", "main", "--stack-json", str(bad_sj_tag)],
                    cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                )
                self.assertEqual(json.loads(r_tbad.stdout)["action"], "abort_invalid_stack", f"[R5-B1 invalid {lbl}] {r_tbad.stdout}")
                self.assertEqual(self._git(c_tag, "rev-parse", "refs/tags/v9.9.9-local-only"), tag_oid, f"[R5-B1 invalid {lbl}] unpushed local tag was deleted on invalid stack!")
                # Abnormal CLI exit (invalid --pre-merge-oids -> exit 1)
                r_terr = subprocess.run(
                    base_cmd + ["--target", str(c_tag), "--trunk", "main", "--stack-json", str(sj_del), "--pre-merge-oids", "feat/l2=not-a-sha"],
                    cwd=str(REPO_ROOT), text=True, capture_output=True,
                )
                self.assertEqual(r_terr.returncode, 1, f"[R5-B1 cli-err {lbl}] expected rc=1")
                self.assertEqual(self._git(c_tag, "rev-parse", "refs/tags/v9.9.9-local-only"), tag_oid, f"[R5-B1 cli-err {lbl}] unpushed local tag was deleted on error exit!")

        # [R5-Q3] Mixed-state concurrent race: feat/l2 already_aligned + feat/l3 safe_align_non_ff;
        # concurrent edit to feat/l2 right before update-ref --stdin MUST abort_concurrent_update & leave feat/l3 untouched (Python & Bash)!
        with tempfile.TemporaryDirectory() as td:
            td_p = pathlib.Path(td)
            fx = self._build_server_rebased_stack_fixture(td_p, with_layer3=True)
            local = fx["local"]
            pre_l3 = str(fx["pre_l3_oid"])
            srv_l2 = str(fx["server_l2_oid"])
            srv_l3 = str(fx["server_l3_oid"])
            self._git(local, "fetch", "origin")
            # Put local in mixed state: feat/l2 already aligned to srv_l2, feat/l3 still at pre_l3 (safe_align_non_ff)
            self._git(local, "checkout", "--detach", srv_l2)
            self._git(local, "update-ref", "refs/heads/feat/l2", srv_l2)
            self._git(local, "checkout", "feat/l2")
            self.assertEqual(self._git(local, "rev-parse", "feat/l2"), srv_l2)
            self.assertEqual(self._git(local, "rev-parse", "feat/l3"), pre_l3)
            self.assertNotEqual(pre_l3, srv_l3)

            # Prepare a distinct commit object to inject onto refs/heads/feat/l2 right before update-ref --stdin
            raced_l2 = self._git(local, "commit-tree", f"{srv_l2}^{{tree}}", "-p", srv_l2, "-m", "concurrent l2 commit")
            self.assertNotEqual(raced_l2, srv_l2)

            sj_mix = td_p / "stack_mix.json"
            sj_mix.write_text(json.dumps(fx["stack_data"]), encoding="utf-8")

            race_bin = td_p / "race-git-bin"
            race_bin.mkdir()
            race_git = race_bin / "git"
            race_git.write_text(
                f"#!/bin/sh\n"
                f"if [ \"$1\" = \"update-ref\" ] && [ \"$2\" = \"--stdin\" ]; then\n"
                f"  \"{real_git}\" update-ref refs/heads/feat/l2 \"{raced_l2}\"\n"
                f"fi\n"
                f"exec \"{real_git}\" \"$@\"\n",
                encoding="utf-8",
            )
            race_git.chmod(0o755)
            race_env = {**os.environ, "PATH": f"{race_bin}:{os.environ.get('PATH', '')}"}

            for lbl, base_cmd in (
                ("yh-wf", [sys.executable, str(yh_wf), "post-merge-sync-check"]),
                ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
            ):
                # Reset feat/l2 -> srv_l2 and feat/l3 -> pre_l3 before each race test
                self._git(local, "update-ref", "refs/heads/feat/l2", srv_l2)
                self._git(local, "update-ref", "refs/heads/feat/l3", pre_l3)
                r_race = subprocess.run(
                    base_cmd + ["--target", str(local), "--trunk", "main", "--no-fetch", "--stack-json", str(sj_mix), "--pre-merge-oids", f"feat/l3={pre_l3}", "--align-local"],
                    cwd=str(REPO_ROOT), env=race_env, text=True, capture_output=True, check=True,
                )
                j_race = json.loads(r_race.stdout)
                self.assertEqual(j_race["action"], "abort_concurrent_update", f"[R5-Q3 {lbl}] {j_race}")
                self.assertFalse(j_race["safe_to_skip_sync"])
                self.assertEqual(j_race["aligned_branches"], [])
                # Concurrent edit on feat/l2 preserved AND pending feat/l3 update atomically aborted!
                self.assertEqual(self._git(local, "rev-parse", "feat/l2"), raced_l2, f"[R5-Q3 {lbl}] feat/l2 raced commit lost!")
                self.assertEqual(self._git(local, "rev-parse", "feat/l3"), pre_l3, f"[R5-Q3 {lbl}] feat/l3 was mutated despite feat/l2 race!")

            # Happy mixed-state path (no concurrent edit): verify succeeds & aligns ONLY feat/l3 cleanly on BOTH Python & Bash!
            for lbl, base_cmd in (
                ("yh-wf", [sys.executable, str(yh_wf), "post-merge-sync-check"]),
                ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
            ):
                self._git(local, "update-ref", "refs/heads/feat/l2", srv_l2)
                self._git(local, "update-ref", "refs/heads/feat/l3", pre_l3)
                r_ok = subprocess.run(
                    base_cmd + ["--target", str(local), "--trunk", "main", "--no-fetch", "--stack-json", str(sj_mix), "--pre-merge-oids", f"feat/l3={pre_l3}", "--align-local"],
                    cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                )
                j_ok = json.loads(r_ok.stdout)
                self.assertEqual(j_ok["action"], "align_local_skip_sync", f"[R5-Q3 happy {lbl}] {j_ok}")
                self.assertTrue(j_ok["safe_to_skip_sync"])
                self.assertEqual(j_ok["aligned_branches"], ["feat/l3"])
                self.assertEqual(self._git(local, "rev-parse", "feat/l2"), srv_l2)
                self.assertEqual(self._git(local, "rev-parse", "feat/l3"), srv_l3)

            # [R6-Q2] Conflicting / duplicate --pre-merge-oids (repeated, comma-joined, or conflicting with --pre-merge-baseline) MUST exit 1!
            done_sj = td_p / "done_r6.json"
            done_sj.write_text(json.dumps({
                "trunk": "main",
                "branches": [{"name": "feat/l1", "isMerged": True, "needsRebase": False, "pr": {"state": "MERGED"}}],
            }), encoding="utf-8")
            sha_a, sha_b = "a" * 40, "b" * 40
            base_r6 = td_p / "base_r6.json"
            base_r6.write_text(json.dumps({"feat/l1": sha_a}), encoding="utf-8")
            conflict_cases = [
                ("repeat_diff", ["--pre-merge-oids", f"feat/l1={sha_a}", "--pre-merge-oids", f"feat/l1={sha_b}"]),
                ("comma_diff", ["--pre-merge-oids", f"feat/l1={sha_a},feat/l1={sha_b}"]),
                ("baseline_conflict", ["--pre-merge-baseline", str(base_r6), "--pre-merge-oids", f"feat/l1={sha_b}"]),
            ]
            for lbl, base_cmd in (
                ("yh-wf", [sys.executable, str(yh_wf), "post-merge-sync-check"]),
                ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
            ):
                for cname, extra_args in conflict_cases:
                    r_cf = subprocess.run(
                        base_cmd + ["--target", str(local), "--no-fetch", "--stack-json", str(done_sj)] + extra_args,
                        cwd=str(REPO_ROOT), text=True, capture_output=True,
                    )
                    self.assertEqual(r_cf.returncode, 1, f"[R6-Q2 {lbl}/{cname}] expected rc=1, got {r_cf.returncode} out={r_cf.stdout}")
                self.assertEqual(self._git(local, "rev-parse", "feat/l2"), srv_l2)
                self.assertEqual(self._git(local, "rev-parse", "feat/l3"), srv_l3)

            # [R6-Q3] Stack branches[] containing effective trunk (explicit JSON trunk, auto-detected trunk, or CLI --trunk) MUST fail closed!
            trunk_branch_cases = [
                ("json_trunk_merged", {"trunk": "main", "branches": [{"name": "main", "isMerged": True, "needsRebase": False, "pr": {"state": "MERGED"}}]}, []),
                ("auto_trunk_merged", {"branches": [{"name": "main", "isMerged": True, "needsRebase": False, "pr": {"state": "MERGED"}}]}, []),
                ("cli_trunk_override", {"trunk": "main", "branches": [{"name": "release", "isMerged": True, "needsRebase": False, "pr": {"state": "MERGED"}}]}, ["--trunk", "release"]),
            ]
            for tname, t_sd, t_flags in trunk_branch_cases:
                t_file = td_p / f"trunk_self_{tname}.json"
                t_file.write_text(json.dumps(t_sd), encoding="utf-8")
                t_kw = {"trunk": "release"} if t_flags else {}
                r_py = YH.evaluate_post_merge_stack_sync(local, stack_data=t_sd, fetch_remote=False, align_local=True, **t_kw)
                self.assertEqual(r_py["action"], "abort_invalid_stack", f"[R6-Q3 py/{tname}] {r_py}")
                self.assertFalse(r_py["safe_to_skip_sync"])
                with self.assertRaises(ValueError, msg=f"[R6-Q3 snap py/{tname}]"):
                    YH.snapshot_stack_pre_merge_oids(local, stack_data=t_sd, **t_kw)
                for lbl, base_cmd in (
                    ("yh-wf", [sys.executable, str(yh_wf), "post-merge-sync-check"]),
                    ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
                ):
                    r_te = subprocess.run(
                        base_cmd + ["--target", str(local), "--no-fetch", "--stack-json", str(t_file)] + t_flags,
                        cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                    )
                    j_te = json.loads(r_te.stdout)
                    self.assertEqual(j_te["action"], "abort_invalid_stack", f"[R6-Q3 {lbl}/{tname}] {j_te}")
                    self.assertFalse(j_te["safe_to_skip_sync"])
                    r_ts = subprocess.run(
                        base_cmd + ["--target", str(local), "--stack-json", str(t_file), "--snapshot-baseline", str(td_p / f"ts_{lbl}_{tname}.json")] + t_flags,
                        cwd=str(REPO_ROOT), text=True, capture_output=True,
                    )
                    self.assertEqual(r_ts.returncode, 1, f"[R6-Q3 snap {lbl}/{tname}] expected rc=1")

            # [R6-B2] Multi-remote trunk detection (origin/HEAD -> main, upstream/HEAD -> master): --remote upstream must resolve master across Python, bundled, & Bash!
            up_bare = td_p / "upstream.git"
            self._git(td_p, "init", "--bare", str(up_bare))
            self._git(local, "remote", "add", "upstream", str(up_bare))
            self._git(local, "push", "upstream", "refs/remotes/origin/main:refs/heads/master")
            self._git(up_bare, "symbolic-ref", "HEAD", "refs/heads/master")
            self._git(local, "fetch", "upstream")
            self._git(local, "remote", "set-head", "upstream", "master")
            self._git(local, "remote", "set-head", "origin", "main")
            up_self_file = td_p / "upstream_master_self.json"
            up_self_file.write_text(json.dumps({
                "branches": [{"name": "master", "isMerged": True, "needsRebase": False, "pr": {"state": "MERGED"}}],
            }), encoding="utf-8")
            up_ok_file = td_p / "upstream_feat_ok.json"
            up_ok_file.write_text(json.dumps({
                "branches": [{"name": "feat/l1", "isMerged": True, "needsRebase": False, "pr": {"state": "MERGED"}}],
            }), encoding="utf-8")
            bun_wf = REPO_ROOT / "skills" / "yh-workflow-bootstrap" / "scripts" / "yh-wf.py"
            for lbl, base_cmd in (
                ("yh-wf", [sys.executable, str(yh_wf), "post-merge-sync-check"]),
                ("bundled", [sys.executable, str(bun_wf), "post-merge-sync-check"]),
                ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
            ):
                r_ue = subprocess.run(
                    base_cmd + ["--target", str(local), "--remote", "upstream", "--no-fetch", "--stack-json", str(up_self_file)],
                    cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                )
                j_ue = json.loads(r_ue.stdout)
                self.assertEqual(j_ue["action"], "abort_invalid_stack", f"[R6-B2 self {lbl}] {j_ue}")
                self.assertFalse(j_ue["safe_to_skip_sync"])
                r_us = subprocess.run(
                    base_cmd + ["--target", str(local), "--remote", "upstream", "--stack-json", str(up_self_file), "--snapshot-baseline", str(td_p / f"us_{lbl}.json")],
                    cwd=str(REPO_ROOT), text=True, capture_output=True,
                )
                self.assertEqual(r_us.returncode, 1, f"[R6-B2 snap self {lbl}] expected rc=1")
                r_uok = subprocess.run(
                    base_cmd + ["--target", str(local), "--remote", "upstream", "--no-fetch", "--stack-json", str(up_ok_file)],
                    cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                )
                j_uok = json.loads(r_uok.stdout)
                self.assertEqual(j_uok["action"], "stack_complete_prune", f"[R6-B2 valid {lbl}] {j_uok}")
                self.assertTrue(j_uok["safe_to_skip_sync"])

            # [R8-Q3] Non-standard JSON constants (NaN, Infinity, -Infinity) MUST fail closed (abort_invalid_stack on eval, exit 1 on snapshot) across ALL 3 entrypoints!
            for cname, ctok in (("nan", "NaN"), ("inf", "Infinity"), ("ninf", "-Infinity")):
                c_file = td_p / f"const_{cname}.json"
                c_file.write_text(
                    f'{{"trunk":"main","branches":[{{"name":"feat/a","isMerged":true,"pr":{{"state":"MERGED","number":{ctok}}}}}]}}\n',
                    encoding="utf-8",
                )
                for lbl, base_cmd in (
                    ("yh-wf", [sys.executable, str(yh_wf), "post-merge-sync-check"]),
                    ("bundled", [sys.executable, str(bun_wf), "post-merge-sync-check"]),
                    ("lpr", ["/bin/bash", str(lpr_sh), "post-merge-sync-check"]),
                ):
                    r_ce = subprocess.run(
                        base_cmd + ["--target", str(local), "--no-fetch", "--stack-json", str(c_file)],
                        cwd=str(REPO_ROOT), text=True, capture_output=True, check=True,
                    )
                    j_ce = json.loads(r_ce.stdout)
                    self.assertEqual(j_ce["action"], "abort_invalid_stack", f"[R8-Q3 eval {lbl}/{cname}] {j_ce}")
                    self.assertFalse(j_ce["safe_to_skip_sync"])
                    cs_out = td_p / f"const_snap_{lbl}_{cname}.json"
                    r_cs = subprocess.run(
                        base_cmd + ["--target", str(local), "--stack-json", str(c_file), "--snapshot-baseline", str(cs_out)],
                        cwd=str(REPO_ROOT), text=True, capture_output=True,
                    )
                    self.assertEqual(r_cs.returncode, 1, f"[R8-Q3 snap {lbl}/{cname}] expected rc=1")
                    self.assertFalse(cs_out.exists(), f"[R8-Q3 snap {lbl}/{cname}] must not create baseline file!")


def run_all() -> None:
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    res = unittest.TextTestRunner(verbosity=1).run(suite)
    if not res.wasSuccessful():
        sys.exit(1)


if __name__ == "__main__":
    run_all()
