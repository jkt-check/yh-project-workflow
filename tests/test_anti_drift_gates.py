#!/usr/bin/env python3
"""E2E regression tests for anti-drift governance gates:
1. local-peer-review.sh r1 post-APPROVED incremental diff anchoring (OLD_APPROVED_SHA..HEAD),
   verified human-decisions.md carry-over + tamper rejection, and fail-closed fallbacks
   (amend/rebase, parent MERGE_BASE regression, plan rebase, standard->contract upgrade).
2. release-preflight.sh judge P0/P1 QA-only boundary, APPROVED/minor-ledger bridge,
   minor-ledger deduplication, sealed Round 2+ verification (zero shell expansion),
   sealed-verdict preservation across exit-3 CLI retries and cross-commit verify-evidence failures,
   and ISOMORPHIC_STOP_LOSS immediate exit 42.
3. release-preflight.sh continue-sealed --human-approved [--decision | --decision-file]
   unified 64 KiB byte-size boundary (inline + file), strict non-zero rejection on prohibited
   states (with & without --decision), tamper/symlink guards on BOTH continue-sealed & judge,
   same-HEAD re-judge unlock, physical 5-round cap, and ambient environment variable isolation.
"""

import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from typing import Dict, Optional, Tuple

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
LPR_SRC = REPO_ROOT / "scripts" / "local-peer-review.sh"
RPF_SRC = REPO_ROOT / "scripts" / "release-preflight.sh"


class TestAntiDriftGovernanceGates(unittest.TestCase):
    @staticmethod
    def _clean_env(tmp_dir: pathlib.Path, mock_bin: pathlib.Path, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        env = dict(os.environ)
        for k in list(env.keys()):
            if k.startswith(("PEER_", "RELEASE_", "MOCK_", "GENERATOR_", "QA_", "LAST_", "PRE_EV_")) or k in (
                "CODEX_CI",
                "CLAUDECODE",
                "CLAUDE_CODE",
                "ANTIGRAVITY_AGENT",
                "OPENCODE",
                "BASH_ENV",
                "ENV",
                "ALLOW_GOVERNANCE_EDIT",
            ):
                env.pop(k, None)
        fake_home = tmp_dir / "fake-home"
        fake_home.mkdir(parents=True, exist_ok=True)
        gitconfig = tmp_dir / "gitconfig"
        if not gitconfig.exists():
            gitconfig.write_text(
                "[user]\n\tname = Tester\n\temail = tester@example.com\n[commit]\n\tgpgsign = false\n[tag]\n\tgpgSign = false\n",
                encoding="utf-8",
            )
        env["HOME"] = str(fake_home)
        env["XDG_CONFIG_HOME"] = str(fake_home / ".config")
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        env["GIT_CONFIG_GLOBAL"] = str(gitconfig)
        env["PATH"] = str(mock_bin) + os.pathsep + env.get("PATH", "")
        env["CODEX_CI"] = "1"
        env["PEER_REVIEW_MODE"] = "self"
        env["PEER_AGENT"] = "codex"
        env["LOCAL_VERIFY_CMD"] = "true"
        if extra:
            env.update(extra)
        return env

    @staticmethod
    def _git(cwd: pathlib.Path, env: Dict[str, str], *args: str) -> str:
        r = subprocess.run(["git", *args], cwd=str(cwd), env=env, text=True, capture_output=True, check=True)
        return r.stdout.strip()

    @staticmethod
    def _write_mock_codex(mock_bin: pathlib.Path, verdict_file: pathlib.Path, prompt_capture: pathlib.Path) -> None:
        mock_bin.mkdir(parents=True, exist_ok=True)
        codex_bin = mock_bin / "codex"
        codex_bin.write_text(
            "#!/bin/sh\n"
            'case " $* " in *" --help "*|*" --version "*) echo "--ephemeral --sandbox --image -c"; exit 0 ;; esac\n'
            f'cat > "{prompt_capture}"\n'
            f'cat "{verdict_file}"\n',
            encoding="utf-8",
        )
        codex_bin.chmod(0o755)

    def _init_repo_with_scripts(self, td_p: pathlib.Path, env: Dict[str, str], branch: str = "feat/demo") -> Tuple[pathlib.Path, pathlib.Path]:
        bare = td_p / "origin.git"
        repo = td_p / "repo"
        self._git(td_p, env, "init", "--bare", "-b", "main", str(bare))
        self._git(td_p, env, "clone", str(bare), str(repo))
        (repo / "scripts").mkdir(parents=True, exist_ok=True)
        shutil.copy2(LPR_SRC, repo / "scripts" / "local-peer-review.sh")
        shutil.copy2(RPF_SRC, repo / "scripts" / "release-preflight.sh")
        (repo / "scripts" / "local-peer-review.sh").chmod(0o755)
        (repo / "scripts" / "release-preflight.sh").chmod(0o755)
        (repo / "docs").mkdir(parents=True, exist_ok=True)
        (repo / "docs" / "GOLDEN_JOURNEYS.md").write_text(
            "# Golden\n### S01 — Smoke\nVerify app.\n",
            encoding="utf-8",
        )
        (repo / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
        (repo / ".gitignore").write_text(".wt-meta/\n", encoding="utf-8")
        self._git(repo, env, "add", ".")
        self._git(repo, env, "commit", "-m", "init")
        self._git(repo, env, "push", "-u", "origin", "main")
        self._git(repo, env, "tag", "-a", "v1.0.0", "-m", "v1.0.0")
        self._git(repo, env, "push", "origin", "refs/tags/v1.0.0")
        self._git(repo, env, "checkout", "-b", branch)
        return bare, repo

    @staticmethod
    def _stamp_release_evidence(repo: pathlib.Path, env: Dict[str, str], tag: str = "v1.0.1") -> pathlib.Path:
        rpf = repo / "scripts" / "release-preflight.sh"
        r_im = subprocess.run(
            ["/bin/bash", str(rpf), "init-matrix", tag],
            cwd=str(repo), env=env, text=True, capture_output=True,
        )
        assert r_im.returncode == 0, f"init-matrix failed: {r_im.stdout}\n{r_im.stderr}"
        r_rb = subprocess.run(
            ["/bin/bash", str(rpf), "record-build", tag, "true"],
            cwd=str(repo), env=env, text=True, capture_output=True,
        )
        assert r_rb.returncode == 0, f"record-build failed: {r_rb.stdout}\n{r_rb.stderr}"
        qa_dir = repo / ".wt-meta" / "release-qa" / tag
        ev_dir = qa_dir / "evidence"
        ev_dir.mkdir(parents=True, exist_ok=True)
        head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(repo), env=env, text=True).strip()
        (ev_dir / "S01-smoke.txt").write_text(f"HEAD: {head_sha}\nOK: app.py smoke verified\n", encoding="utf-8")
        scope = json.loads((qa_dir / "scope.json").read_text("utf-8"))
        matrix = {
            "tag": tag,
            "tested_sha": head_sha,
            "items": [
                {
                    "id": "S01",
                    "kind": "cli_script",
                    "status": "PASS",
                    "user_journey": "Run app.py smoke check against real repo HEAD.",
                    "covered_files": scope.get("changed_prod_files", []),
                    "primary_evidence": "evidence/S01-smoke.txt",
                    "boundary_check": "Verified invalid arg exits non-zero cleanly.",
                    "telemetry": {"console_errors": 0, "uncaught_exceptions": 0, "unexpected_5xx": 0, "process_panics": 0},
                }
            ],
        }
        (qa_dir / "matrix.json").write_text(json.dumps(matrix, indent=2) + "\n", encoding="utf-8")
        r_ve = subprocess.run(
            ["/bin/bash", str(rpf), "verify-evidence", tag],
            cwd=str(repo), env=env, text=True, capture_output=True,
        )
        assert r_ve.returncode == 0, f"verify-evidence failed: {r_ve.stdout}\n{r_ve.stderr}"
        return qa_dir

    def test_lpr_r1_post_approved_incremental_anchor_and_fallbacks(self) -> None:
        with tempfile.TemporaryDirectory(prefix="t-lpr-inc-") as td:
            td_p = pathlib.Path(td)
            mock_bin = td_p / "mock-bin"
            verdict_f = td_p / "verdict.txt"
            prompt_f = td_p / "captured-prompt.txt"
            self._write_mock_codex(mock_bin, verdict_f, prompt_f)
            env = self._clean_env(td_p, mock_bin)
            _, repo = self._init_repo_with_scripts(td_p, env, branch="feat/inc-test")
            lpr = repo / "scripts" / "local-peer-review.sh"
            state_dir = repo / ".wt-meta" / "peer-review" / "feat-inc-test"

            # Approve Plan v1 first so we can verify plan-rebase fallback later
            plan_f = repo / ".wt-meta" / "plan-v1.md"
            plan_f.parent.mkdir(parents=True, exist_ok=True)
            plan_f.write_text("# Plan v1\nDeliver historical_module.py and new_hotfix.py.\n", encoding="utf-8")
            verdict_f.write_text("Plan OK.\nVERDICT: APPROVED\n", encoding="utf-8")
            r_p1 = subprocess.run(["/bin/bash", str(lpr), "plan", str(plan_f)], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_p1.returncode, 0, f"plan v1 failed: {r_p1.stdout}\n{r_p1.stderr}")

            # Commit 1: historical_module.py -> R1 APPROVED
            (repo / "historical_module.py").write_text("OLD_MARKER_ALPHA = 111\n", encoding="utf-8")
            self._git(repo, env, "add", "historical_module.py")
            self._git(repo, env, "commit", "-m", "feat: add historical module")
            sha_c1 = self._git(repo, env, "rev-parse", "HEAD")

            verdict_f.write_text(
                "All good.\n=== NON_BLOCKING_MINORS (P2/P3) ===\nNONE\nBLOCKER_COUNT: 0\nVERDICT: APPROVED\n",
                encoding="utf-8",
            )
            r1 = subprocess.run(["/bin/bash", str(lpr), "r1", "origin/main"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r1.returncode, 0, f"initial r1 failed: {r1.stdout}\n{r1.stderr}")
            self.assertIn("OLD_MARKER_ALPHA", prompt_f.read_text("utf-8"))

            # Register a verified human-decisions.md on the APPROVED session
            hdec_lpr = state_dir / "human-decisions.md"
            hdec_lpr.write_text("- [Round 2 -> 3 人类拍板裁决] Keep helper parser closed-form.\n", encoding="utf-8")
            hdec_ck = hashlib.sha256(hdec_lpr.read_bytes()).hexdigest()
            st_p = state_dir / "state.env"
            st_p.write_text(
                st_p.read_text("utf-8").replace("APPROVED_DECISION_CKSUM=''", f"APPROVED_DECISION_CKSUM='{hdec_ck}'"),
                encoding="utf-8",
            )

            # Commit 2 on top of APPROVED sha_c1
            (repo / "new_hotfix.py").write_text("NEW_HOTFIX_BETA = 222\n", encoding="utf-8")
            self._git(repo, env, "add", "new_hotfix.py")
            self._git(repo, env, "commit", "-m", "fix: small follow-up hotfix")

            # Negative tamper guard: tampered human-decisions.md MUST fail closed on incremental r1!
            orig_hdec = hdec_lpr.read_text("utf-8")
            hdec_lpr.write_text(orig_hdec + "- [FORGED] untrusted override\n", encoding="utf-8")
            r_tamper = subprocess.run(["/bin/bash", str(lpr), "r1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertNotEqual(r_tamper.returncode, 0, "Tampered human-decisions.md must be rejected on incremental r1!")
            hdec_lpr.write_text(orig_hdec, encoding="utf-8")

            # Valid incremental r1 MUST anchor ONLY on sha_c1..HEAD, preserve & inject human-decisions.md, and carry checksum!
            r2 = subprocess.run(["/bin/bash", str(lpr), "r1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r2.returncode, 0, f"incremental r1 failed: {r2.stdout}\n{r2.stderr}")
            inc_prompt = prompt_f.read_text("utf-8")
            self.assertIn("NEW_HOTFIX_BETA", inc_prompt, "Incremental r1 missed new commit diff!")
            self.assertNotIn("OLD_MARKER_ALPHA", inc_prompt, "Incremental r1 re-reviewed already-APPROVED historical code!")
            self.assertIn(sha_c1[:7], inc_prompt, "Incremental r1 prompt must cite prior APPROVED anchor SHA!")
            self.assertTrue(hdec_lpr.is_file(), "Incremental r1 deleted verified human-decisions.md!")
            self.assertIn("Keep helper parser closed-form.", inc_prompt, "Incremental r1 did not inject verified human-decisions.md!")
            self.assertIn(f"APPROVED_DECISION_CKSUM={hdec_ck}", st_p.read_text("utf-8").replace("'", ""), "Incremental r1 did not carry APPROVED_DECISION_CKSUM!")

            # Fallback 1 (Plan Rebase): Approve Plan v2 -> new commit r1 MUST fall back to full origin/main..HEAD AND clear human-decisions.md!
            plan_f.write_text("# Plan v2\nExpanded scope including extra_module.py.\n", encoding="utf-8")
            verdict_f.write_text("Plan v2 OK.\nVERDICT: APPROVED\n", encoding="utf-8")
            r_p2 = subprocess.run(["/bin/bash", str(lpr), "plan", str(plan_f)], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_p2.returncode, 0, f"plan v2 failed: {r_p2.stdout}\n{r_p2.stderr}")
            (repo / "extra_module.py").write_text("EXTRA_GAMMA = 333\n", encoding="utf-8")
            self._git(repo, env, "add", "extra_module.py")
            self._git(repo, env, "commit", "-m", "feat: add extra module under plan v2")
            verdict_f.write_text("All good.\nBLOCKER_COUNT: 0\nVERDICT: APPROVED\n", encoding="utf-8")
            r_plan_fb = subprocess.run(["/bin/bash", str(lpr), "r1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_plan_fb.returncode, 0, f"plan-rebase fallback r1 failed: {r_plan_fb.stdout}\n{r_plan_fb.stderr}")
            plan_fb_prompt = prompt_f.read_text("utf-8")
            self.assertIn("OLD_MARKER_ALPHA", plan_fb_prompt, "Plan-rebase r1 must fall back to full origin/main..HEAD!")
            self.assertIn("EXTRA_GAMMA", plan_fb_prompt)
            self.assertFalse(hdec_lpr.exists(), "Plan-rebase full fallback must clear stale human-decisions.md!")

            # Fallback 2 (Amend): Re-attach verified human-decisions.md, amend commit -> MUST fall back to full diff AND clear human-decisions.md!
            hdec_lpr.write_text("- [Round 2 -> 3 人类拍板裁决] Ruling before amend.\n", encoding="utf-8")
            ck_am = hashlib.sha256(hdec_lpr.read_bytes()).hexdigest()
            st_p.write_text(
                st_p.read_text("utf-8").replace("APPROVED_DECISION_CKSUM=''", f"APPROVED_DECISION_CKSUM='{ck_am}'"),
                encoding="utf-8",
            )
            (repo / "extra_module.py").write_text("EXTRA_GAMMA = 444\n", encoding="utf-8")
            self._git(repo, env, "add", "extra_module.py")
            self._git(repo, env, "commit", "--amend", "-m", "feat: amended extra module")
            r_amend = subprocess.run(["/bin/bash", str(lpr), "r1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_amend.returncode, 0, f"post-amend r1 failed: {r_amend.stdout}\n{r_amend.stderr}")
            amend_prompt = prompt_f.read_text("utf-8")
            self.assertIn("OLD_MARKER_ALPHA", amend_prompt, "Post-amend r1 failed to fall back to full origin/main..HEAD diff!")
            self.assertFalse(hdec_lpr.exists(), "Post-amend full fallback must clear stale human-decisions.md!")

            # Fallback 3 (standard -> contract upgrade): touching proto/api.proto MUST review full branch!
            (repo / "proto").mkdir(exist_ok=True)
            (repo / "proto" / "api.proto").write_text('syntax = "proto3";\nmessage Ping {}\n', encoding="utf-8")
            self._git(repo, env, "add", "proto/api.proto")
            self._git(repo, env, "commit", "-m", "feat: add proto contract")
            r_con = subprocess.run(["/bin/bash", str(lpr), "r1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_con.returncode, 0, f"contract-upgrade r1 failed: {r_con.stdout}\n{r_con.stderr}")
            con_prompt = prompt_f.read_text("utf-8")
            self.assertIn("OLD_MARKER_ALPHA", con_prompt, "standard->contract upgrade must review full branch diff!")
            self.assertIn("message Ping", con_prompt)

            # Fallback 4 (Parent MERGE_BASE regression: A -> B -> C -> D):
            # Approve C with parent B, then append D and invoke r1 with older parent A -> MUST review full A..D (including A..B)!
            self._git(repo, env, "checkout", "-b", "feat/base-regress", "origin/main")
            sha_a = self._git(repo, env, "rev-parse", "HEAD")
            (repo / "unreviewed_ab.py").write_text("UNREVIEWED_AB_MARKER = 1\n", encoding="utf-8")
            self._git(repo, env, "add", "unreviewed_ab.py")
            self._git(repo, env, "commit", "-m", "commit B")
            sha_b = self._git(repo, env, "rev-parse", "HEAD")
            self._git(repo, env, "branch", "parent-b", sha_b)
            (repo / "reviewed_bc.py").write_text("REVIEWED_BC_MARKER = 2\n", encoding="utf-8")
            self._git(repo, env, "add", "reviewed_bc.py")
            self._git(repo, env, "commit", "-m", "commit C")
            r_bc = subprocess.run(["/bin/bash", str(lpr), "r1", "parent-b"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_bc.returncode, 0, f"r1 parent-b failed: {r_bc.stdout}\n{r_bc.stderr}")
            self.assertNotIn("UNREVIEWED_AB_MARKER", prompt_f.read_text("utf-8"))
            self.assertIn("REVIEWED_BC_MARKER", prompt_f.read_text("utf-8"))

            (repo / "commit_d.py").write_text("COMMIT_D_MARKER = 3\n", encoding="utf-8")
            self._git(repo, env, "add", "commit_d.py")
            self._git(repo, env, "commit", "-m", "commit D")
            r_reg = subprocess.run(["/bin/bash", str(lpr), "r1", sha_a], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_reg.returncode, 0, f"r1 parent-regression failed: {r_reg.stdout}\n{r_reg.stderr}")
            reg_prompt = prompt_f.read_text("utf-8")
            self.assertIn("UNREVIEWED_AB_MARKER", reg_prompt, "Parent MERGE_BASE regression skipped unreviewed A..B commits!")
            self.assertIn("COMMIT_D_MARKER", reg_prompt)

            # [B1] Lockfile-only fast path without approved plan MUST persist state.env & CARRY_DEC_CKSUM so a subsequent code commit stays incremental & retains verified human-decisions.md!
            self._git(repo, env, "checkout", "-b", "feat/lockfile-carry", "origin/main")
            lf_state_dir = repo / ".wt-meta" / "peer-review" / "feat-lockfile-carry"
            (repo / "base_code.py").write_text("LOCK_BASE_ALPHA = 1\n", encoding="utf-8")
            self._git(repo, env, "add", "base_code.py")
            self._git(repo, env, "commit", "-m", "feat: base code")
            r_lf1 = subprocess.run(["/bin/bash", str(lpr), "r1", "origin/main"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_lf1.returncode, 0, f"lockfile-carry base r1 failed: {r_lf1.stdout}\n{r_lf1.stderr}")
            lf_hdec = lf_state_dir / "human-decisions.md"
            lf_hdec.write_text("- [Round 2 -> 3 人类拍板裁决] Preserve across lockfile-only commit.\n", encoding="utf-8")
            lf_ck = hashlib.sha256(lf_hdec.read_bytes()).hexdigest()
            lf_st = lf_state_dir / "state.env"
            lf_st.write_text(
                lf_st.read_text("utf-8").replace("APPROVED_DECISION_CKSUM=''", f"APPROVED_DECISION_CKSUM='{lf_ck}'"),
                encoding="utf-8",
            )
            (repo / "package-lock.json").write_text('{"name":"demo","lockfileVersion":3}\n', encoding="utf-8")
            self._git(repo, env, "add", "package-lock.json")
            self._git(repo, env, "commit", "-m", "chore: lockfile only")
            sha_lock = self._git(repo, env, "rev-parse", "HEAD")
            r_lf2 = subprocess.run(["/bin/bash", str(lpr), "r1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_lf2.returncode, 0, f"lockfile-only r1 failed: {r_lf2.stdout}\n{r_lf2.stderr}")
            self.assertTrue(lf_st.is_file(), "Lockfile-only fast path failed to persist state.env!")
            self.assertIn(f"APPROVED_DECISION_CKSUM={lf_ck}", lf_st.read_text("utf-8").replace("'", ""))
            self.assertTrue(lf_hdec.is_file(), "Lockfile-only fast path deleted verified human-decisions.md!")
            (repo / "after_lock.py").write_text("AFTER_LOCK_BETA = 2\n", encoding="utf-8")
            self._git(repo, env, "add", "after_lock.py")
            self._git(repo, env, "commit", "-m", "feat: code after lockfile")
            r_lf3 = subprocess.run(["/bin/bash", str(lpr), "r1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_lf3.returncode, 0, f"post-lockfile incremental r1 failed: {r_lf3.stdout}\n{r_lf3.stderr}")
            lf3_prompt = prompt_f.read_text("utf-8")
            self.assertIn("AFTER_LOCK_BETA", lf3_prompt)
            self.assertNotIn("LOCK_BASE_ALPHA", lf3_prompt, "Post-lockfile r1 fell back to full diff instead of incremental!")
            self.assertIn(sha_lock[:7], lf3_prompt)
            self.assertTrue(lf_hdec.is_file())
            self.assertIn("Preserve across lockfile-only commit.", lf3_prompt)

    def test_release_judge_anti_drift_bridge_sealed_round_minor_ledger_and_continue_sealed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="t-rpf-anti-drift-") as td:
            td_p = pathlib.Path(td)
            mock_bin = td_p / "mock-bin"
            verdict_f = td_p / "verdict.txt"
            prompt_f = td_p / "captured-prompt.txt"
            self._write_mock_codex(mock_bin, verdict_f, prompt_f)
            env = self._clean_env(td_p, mock_bin)
            poisoned_env = {
                **env,
                "QA_ROUND": "99",
                "QA_MAX_ROUNDS": "99",
                "QA_HALTED_42": "1",
                "QA_APPROVED_DECISION_CKSUM": "deadbeef",
                "LAST_VERDICT": "APPROVED",
                "LAST_JUDGE_VERDICT": "APPROVED",
            }
            _, repo = self._init_repo_with_scripts(td_p, env, branch="release/v1.0.1")
            lpr = repo / "scripts" / "local-peer-review.sh"
            rpf = repo / "scripts" / "release-preflight.sh"
            sentinel_path = td_p / "should-not-run-sentinel"

            # Make Commit A on release/v1.0.1 and earn local-peer-review.sh APPROVED + 1 existing P2 in shared minor-ledger.md
            (repo / "app.py").write_text("VALUE = 2\n", encoding="utf-8")
            self._git(repo, env, "add", "app.py")
            self._git(repo, env, "commit", "-m", "feat: bump value to 2")
            verdict_f.write_text(
                "Approved.\n"
                "=== NON_BLOCKING_MINORS (P2/P3) ===\n"
                "- [P2] app.py:1 — existing deferred lint nit\n"
                "BLOCKER_COUNT: 0\n"
                "VERDICT: APPROVED\n",
                encoding="utf-8",
            )
            r_lpr = subprocess.run(["/bin/bash", str(lpr), "r1", "origin/main"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_lpr.returncode, 0, f"lpr r1 failed: {r_lpr.stdout}\n{r_lpr.stderr}")

            # Verify ambient caller env vars cannot poison verify-evidence OR judge!
            qa_dir = self._stamp_release_evidence(repo, poisoned_env, tag="v1.0.1")

            # Round 1 judge (under poisoned ambient env!): returns CHANGES_REQUESTED with shell payload + 1 duplicate & 1 new [P2]
            verdict_f.write_text(
                "Found issue.\n"
                f"[Q1] app.py — literal payload $(touch {sentinel_path}) check\n"
                "=== NON_BLOCKING_MINORS (P2/P3) ===\n"
                "- [P2] app.py:1 — existing deferred lint nit\n"
                "- [P2] app.py:1 — judge-discovered minor cosmetic note\n"
                "ESCALATION_REASON: NONE\n"
                "VERDICT: CHANGES_REQUESTED\n",
                encoding="utf-8",
            )
            r_j1 = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.1"], cwd=str(repo), env=poisoned_env, text=True, capture_output=True)
            self.assertEqual(r_j1.returncode, 1, f"Round 1 judge expected rc=1, got {r_j1.returncode}: {r_j1.stdout}\n{r_j1.stderr}")
            p1 = prompt_f.read_text("utf-8")
            self.assertIn("CODE_REVIEW_STATUS=APPROVED", p1, "Round 1 judge prompt missing local-peer-review APPROVED bridge!")
            self.assertIn("发版 QA 终审边界铁律", p1, "Round 1 judge prompt missing QA-only boundary rule!")
            self.assertIn("仅限 P0/P1 级发版阻断", p1, "Round 1 judge prompt missing P0/P1-only boundary!")
            self.assertIn("非安全边界防泛化 P1 门槛", p1, "Round 1 judge prompt missing non-security anti-overgeneralization floor!")
            self.assertIn("existing deferred lint nit", p1, "Round 1 judge prompt missing existing minor-ledger.md bridge!")
            self.assertIn("NON_BLOCKING_MINORS (P2/P3)", p1, "Round 1 judge prompt missing P2/P3 ledger instruction!")

            # Confirm judge archived its [P2] into shared <git-common-dir>/yh-workflow/minor-ledger.md AND deduplicated the existing entry!
            ledger_p = repo / ".git" / "yh-workflow" / "minor-ledger.md"
            self.assertTrue(ledger_p.is_file(), "Shared minor-ledger.md was not created!")
            ledger_txt = ledger_p.read_text("utf-8")
            self.assertEqual(ledger_txt.count("existing deferred lint nit"), 1, "Minor ledger failed to deduplicate identical [P2] entry!")
            self.assertEqual(ledger_txt.count("judge-discovered minor cosmetic note"), 1)

            # [B4] Prohibited state (not yet halted at Round 1): continue-sealed MUST return non-zero BOTH with AND without --decision, without mutating state!
            st_before_early = (qa_dir / "qa-state.env").read_text("utf-8")
            for extra_args in ([], ["--decision", "too early"]):
                r_cs_early = subprocess.run(
                    ["/bin/bash", str(rpf), "continue-sealed", "v1.0.1", "--human-approved", *extra_args],
                    cwd=str(repo), env=poisoned_env, text=True, capture_output=True,
                )
                self.assertNotEqual(r_cs_early.returncode, 0, f"continue-sealed ({extra_args}) must fail before halt!")
                self.assertEqual((qa_dir / "qa-state.env").read_text("utf-8"), st_before_early)
                self.assertFalse((qa_dir / "human-decisions.md").exists())

            # Commit fix on release/v1.0.1 -> Round 2 judge receives sealed Round 1 verdict (NO shell expansion!)
            # and triggers ISOMORPHIC_STOP_LOSS at Round 2 (NEXT_ROUND=2 < QA_MAX_ROUNDS=3) -> MUST halt early with exit 42!
            (repo / "app.py").write_text("VALUE = 3\n", encoding="utf-8")
            self._git(repo, env, "add", "app.py")
            self._git(repo, env, "commit", "-m", "fix: commit C addresses Q1")
            self._stamp_release_evidence(repo, env, tag="v1.0.1")

            # [B3] Exit-3 CLI invalid verdict retry path: CLI returns garbage -> exit 3, round stays 1, prior [Q1] preserved!
            st_before_rc3 = (qa_dir / "qa-state.env").read_text("utf-8")
            verdict_f.write_text("TRANSIENT_RATE_LIMIT_NO_VERDICT\n", encoding="utf-8")
            r_j2_rc3 = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_j2_rc3.returncode, 3, f"Invalid judge output must exit 3, got {r_j2_rc3.returncode}")
            self.assertEqual((qa_dir / "qa-state.env").read_text("utf-8"), st_before_rc3, "Exit-3 CLI error must not mutate qa-state.env!")
            self.assertIn(f"literal payload $(touch {sentinel_path}) check", (qa_dir / "judge-verdict.md").read_text("utf-8"))

            # Retry Round 2 judge -> MUST STILL inject Commit A's literal [Q1] (zero shell expansion!) and halt early (Round 2/3) on ISOMORPHIC_STOP_LOSS!
            verdict_f.write_text(
                "Still isomorphic.\n"
                "[Q1] app.py — repeated heuristic edge case\n"
                "=== NON_BLOCKING_MINORS (P2/P3) ===\n"
                "- [P2] app.py:1 — judge-discovered minor cosmetic note\n"
                "ESCALATION_REASON: ISOMORPHIC_STOP_LOSS\n"
                "VERDICT: CHANGES_REQUESTED\n",
                encoding="utf-8",
            )
            r_j2 = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_j2.returncode, 42, f"ISOMORPHIC_STOP_LOSS at Round 2/3 must halt early with exit 42, got {r_j2.returncode}: {r_j2.stdout}\n{r_j2.stderr}")
            self.assertIn("QA_ROUND=2", (qa_dir / "qa-state.env").read_text("utf-8"))
            self.assertIn("QA_MAX_ROUNDS=3", (qa_dir / "qa-state.env").read_text("utf-8"))
            p2 = prompt_f.read_text("utf-8")
            self.assertIn("封账核销铁律", p2, "Round 2 judge prompt missing sealed-round anti-goalpost-moving block!")
            self.assertIn(f"literal payload $(touch {sentinel_path}) check", p2, "Round 2 lost sealed Commit A [Q1] after exit-3 retry!")
            self.assertFalse(sentinel_path.exists(), "Shell expansion executed inside previous judge verdict!")
            # Verify duplicate minor emitted again in Round 2 is still deduplicated to 1!
            self.assertEqual(ledger_p.read_text("utf-8").count("judge-discovered minor cosmetic note"), 1)

            # Negative guard: continue-sealed without --human-approved MUST fail!
            r_cs_noauth = subprocess.run(
                ["/bin/bash", str(rpf), "continue-sealed", "v1.0.1", "--decision", "unauthorized"],
                cwd=str(repo), env=env, text=True, capture_output=True,
            )
            self.assertNotEqual(r_cs_noauth.returncode, 0)

            # [B4] Byte-size boundary: 65537 bytes MUST fail for BOTH inline --decision and --decision= (without mutating state!)
            st_halted = (qa_dir / "qa-state.env").read_text("utf-8")
            too_big = "A" * 65537
            for big_args in (["--decision", too_big], [f"--decision={too_big}"]):
                r_big = subprocess.run(
                    ["/bin/bash", str(rpf), "continue-sealed", "v1.0.1", "--human-approved", *big_args],
                    cwd=str(repo), env=env, text=True, capture_output=True,
                )
                self.assertNotEqual(r_big.returncode, 0, f"continue-sealed accepted 65537-byte inline decision ({big_args[0][:14]})!")
                self.assertEqual((qa_dir / "qa-state.env").read_text("utf-8"), st_halted)
                self.assertFalse((qa_dir / "human-decisions.md").exists())

            # Negative guard: judge MUST stay blocked at exit 42 until continue-sealed --human-approved!
            r_j_blocked = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_j_blocked.returncode, 42, "Halted judge did not stay blocked at exit 42!")

            # Positive flow 1: exact 65536-byte inline --decision succeeds (and persists)!
            exact_64k = "B" * 65536
            r_cs_64k = subprocess.run(
                ["/bin/bash", str(rpf), "continue-sealed", "v1.0.1", "--human-approved", f"--decision={exact_64k}"],
                cwd=str(repo), env=poisoned_env, text=True, capture_output=True,
            )
            self.assertEqual(r_cs_64k.returncode, 0, f"continue-sealed rejected exact 65536-byte inline decision: {r_cs_64k.stderr}")
            hdec_p = qa_dir / "human-decisions.md"
            self.assertTrue(hdec_p.is_file())

            # Trigger another halt at Round 3 so we can also test tamper/symlink on continue-sealed AND --decision-file happy path!
            verdict_f.write_text(
                "[Q1] still halting\nESCALATION_REASON: ISOMORPHIC_STOP_LOSS\nVERDICT: CHANGES_REQUESTED\n",
                encoding="utf-8",
            )
            r_j3_halt = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_j3_halt.returncode, 42)

            # Negative tamper guard on BOTH continue-sealed AND judge!
            # Assert exact rc=1 (NOT halt rc=42!) + explicit tamper rejection reason so reverting tamper guard MUST fail!
            orig_hdec = hdec_p.read_text("utf-8")
            hdec_p.write_text(orig_hdec + "- [TAMPERED] forged decision\n", encoding="utf-8")
            r_cs_tamper = subprocess.run(
                ["/bin/bash", str(rpf), "continue-sealed", "v1.0.1", "--human-approved", "--decision", "valid text"],
                cwd=str(repo), env=env, text=True, capture_output=True,
            )
            self.assertEqual(r_cs_tamper.returncode, 1, f"continue-sealed tamper expected rc=1, got {r_cs_tamper.returncode}: {r_cs_tamper.stderr}")
            self.assertIn("私改", r_cs_tamper.stderr)
            r_j_tamper = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_j_tamper.returncode, 1, f"judge tamper expected rc=1 (not halt 42), got {r_j_tamper.returncode}: {r_j_tamper.stderr}")
            self.assertIn("私改", r_j_tamper.stderr)

            # Negative symlink guard on BOTH continue-sealed AND judge!
            # Use BYTE-IDENTICAL orig_hdec as symlink target so SHA-256 matches and ONLY symlink rejection can trigger (rc=1 + '符号链接')!
            hdec_p.unlink()
            ext_dec = td_p / "ext-decision.md"
            ext_dec.write_text(orig_hdec, encoding="utf-8")
            hdec_p.symlink_to(ext_dec)
            r_cs_sym = subprocess.run(
                ["/bin/bash", str(rpf), "continue-sealed", "v1.0.1", "--human-approved", "--decision", "valid text"],
                cwd=str(repo), env=env, text=True, capture_output=True,
            )
            self.assertEqual(r_cs_sym.returncode, 1, f"continue-sealed symlink expected rc=1, got {r_cs_sym.returncode}: {r_cs_sym.stderr}")
            self.assertIn("符号链接", r_cs_sym.stderr)
            r_j_sym = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_j_sym.returncode, 1, f"judge symlink expected rc=1 (not halt 42), got {r_j_sym.returncode}: {r_j_sym.stderr}")
            self.assertIn("符号链接", r_j_sym.stderr)
            hdec_p.unlink()
            hdec_p.write_text(orig_hdec, encoding="utf-8")

            # Positive flow 2: human authorizes continue-sealed --human-approved --decision-file <path> -> unlocks SAME-HEAD re-judge!
            dec_file = td_p / "human-ruling.txt"
            dec_file.write_text("Q1 accepted as non-blocking P2; approve v1.0.1 release.\n", encoding="utf-8")
            r_cs_ok = subprocess.run(
                ["/bin/bash", str(rpf), "continue-sealed", "v1.0.1", "--human-approved", "--decision-file", str(dec_file)],
                cwd=str(repo), env=poisoned_env, text=True, capture_output=True,
            )
            self.assertEqual(r_cs_ok.returncode, 0, f"continue-sealed --decision-file failed: {r_cs_ok.stdout}\n{r_cs_ok.stderr}")

            # Same-HEAD re-judge succeeds with human decision injected into prompt!
            verdict_f.write_text(
                "Honoring human ruling; all QA evidence verified.\n"
                "=== NON_BLOCKING_MINORS (P2/P3) ===\n"
                "NONE\n"
                "ESCALATION_REASON: NONE\n"
                "VERDICT: APPROVED\n",
                encoding="utf-8",
            )
            r_j4 = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.1"], cwd=str(repo), env=poisoned_env, text=True, capture_output=True)
            self.assertEqual(r_j4.returncode, 0, f"Post continue-sealed same-HEAD judge failed: {r_j4.stdout}\n{r_j4.stderr}")
            p4 = prompt_f.read_text("utf-8")
            self.assertIn("Q1 accepted as non-blocking P2; approve v1.0.1 release.", p4, "Human decision not injected into judge prompt!")
            self.assertTrue((qa_dir / "QA_APPROVED").is_file())

            # [B4] Prohibited state (already QA_APPROVED): continue-sealed MUST fail BOTH with AND without --decision, without mutating state!
            st_approved = (qa_dir / "qa-state.env").read_text("utf-8")
            for extra_args in ([], ["--decision", "after approval"]):
                r_cs_app = subprocess.run(
                    ["/bin/bash", str(rpf), "continue-sealed", "v1.0.1", "--human-approved", *extra_args],
                    cwd=str(repo), env=env, text=True, capture_output=True,
                )
                self.assertNotEqual(r_cs_app.returncode, 0, f"continue-sealed ({extra_args}) must fail when QA_APPROVED is fresh!")
                self.assertEqual((qa_dir / "qa-state.env").read_text("utf-8"), st_approved)

            # Physical 5-round cap guard on continue-sealed!
            (qa_dir / "QA_APPROVED").unlink()
            (qa_dir / "QA_APPROVED_SEAL").unlink()
            hdec_p.unlink()
            (qa_dir / "qa-state.env").write_text(
                "QA_ROUND=5\nQA_MAX_ROUNDS=5\nQA_HALTED_42=1\nLAST_VERDICT='CHANGES_REQUESTED'\nLAST_SHA=''\nLAST_JUDGE_VERDICT='CHANGES_REQUESTED'\nLAST_JUDGE_SHA=''\nPRE_EV_ROUND=5\nPRE_EV_VERDICT=''\nPRE_EV_SHA=''\nQA_APPROVED_DECISION_CKSUM=''\nQA_CONSUMED_DECISION_CKSUM=''\n",
                encoding="utf-8",
            )
            r_cap = subprocess.run(
                ["/bin/bash", str(rpf), "continue-sealed", "v1.0.1", "--human-approved", "--decision", "try round 6"],
                cwd=str(repo), env=env, text=True, capture_output=True,
            )
            self.assertNotEqual(r_cap.returncode, 0, "continue-sealed must enforce physical 5-round cap!")

    def test_release_judge_cross_commit_evidence_failure_and_cli_crash_preserve_sealed_verdict(self) -> None:
        with tempfile.TemporaryDirectory(prefix="t-rpf-b3-") as td:
            td_p = pathlib.Path(td)
            mock_bin = td_p / "mock-bin"
            verdict_f = td_p / "verdict.txt"
            prompt_f = td_p / "captured-prompt.txt"
            fail_flag = td_p / "fail-cli.flag"
            mock_bin.mkdir(parents=True, exist_ok=True)
            codex_bin = mock_bin / "codex"
            codex_bin.write_text(
                "#!/bin/sh\n"
                'case " $* " in *" --help "*|*" --version "*) echo "--ephemeral --sandbox --image -c"; exit 0 ;; esac\n'
                f'cat > "{prompt_f}"\n'
                f'if [ -f "{fail_flag}" ]; then echo "HTTP 429 rate limit"; exit 1; fi\n'
                f'cat "{verdict_f}"\n',
                encoding="utf-8",
            )
            codex_bin.chmod(0o755)
            env = self._clean_env(td_p, mock_bin)
            _, repo = self._init_repo_with_scripts(td_p, env, branch="release/v1.0.2")
            rpf = repo / "scripts" / "release-preflight.sh"

            # Commit A rejected by judge -> [Q1] sealed
            (repo / "app.py").write_text("VALUE = 10\n", encoding="utf-8")
            self._git(repo, env, "add", "app.py")
            self._git(repo, env, "commit", "-m", "commit A")
            qa_dir = self._stamp_release_evidence(repo, env, tag="v1.0.2")
            verdict_f.write_text(
                "[Q1] app.py — sealed Commit A defect $(echo DO_NOT_EXPAND)\n"
                "ESCALATION_REASON: NONE\n"
                "VERDICT: CHANGES_REQUESTED\n",
                encoding="utf-8",
            )
            r_j1 = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.2"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_j1.returncode, 1)

            # Commit B FAILS verify-evidence -> LAST_VERDICT=EVIDENCE_FAILED, LAST_SHA=B
            (repo / "app.py").write_text("VALUE = 11\n", encoding="utf-8")
            self._git(repo, env, "add", "app.py")
            self._git(repo, env, "commit", "-m", "commit B broken evidence")
            r_ve_b = subprocess.run(["/bin/bash", str(rpf), "verify-evidence", "v1.0.2"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertNotEqual(r_ve_b.returncode, 0)

            # Commit C PASSES verify-evidence (different SHA from B!)
            (repo / "app.py").write_text("VALUE = 12\n", encoding="utf-8")
            self._git(repo, env, "add", "app.py")
            self._git(repo, env, "commit", "-m", "commit C fixed evidence")
            self._stamp_release_evidence(repo, env, tag="v1.0.2")

            # CLI crash (exit 1 -> judge exits 3) MUST NOT destroy sealed Commit A verdict or increment round!
            st_pre_crash = (qa_dir / "qa-state.env").read_text("utf-8")
            fail_flag.write_text("1", encoding="utf-8")
            r_crash = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.2"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_crash.returncode, 3, f"CLI crash must exit 3, got {r_crash.returncode}")
            self.assertEqual((qa_dir / "qa-state.env").read_text("utf-8"), st_pre_crash)
            fail_flag.unlink()

            # Retry judge on Commit C -> MUST STILL inject Commit A's literal [Q1]!
            verdict_f.write_text("All fixed.\nESCALATION_REASON: NONE\nVERDICT: APPROVED\n", encoding="utf-8")
            r_ok = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.2"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_ok.returncode, 0, f"Retry judge on Commit C failed: {r_ok.stdout}\n{r_ok.stderr}")
            p_retry = prompt_f.read_text("utf-8")
            self.assertIn("封账核销铁律", p_retry)
            self.assertIn("[Q1] app.py — sealed Commit A defect $(echo DO_NOT_EXPAND)", p_retry)


def run_all() -> None:
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    res = unittest.TextTestRunner(verbosity=2).run(suite)
    if not res.wasSuccessful():
        sys.exit(1)


if __name__ == "__main__":
    run_all()
