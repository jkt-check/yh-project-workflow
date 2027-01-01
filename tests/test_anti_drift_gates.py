#!/usr/bin/env python3
"""E2E regression tests for anti-drift governance gates:
1. local-peer-review.sh r1 post-APPROVED incremental diff anchoring (OLD_APPROVED_SHA..HEAD)
   and fail-closed fallbacks (rebase/amend, plan rebase, standard->contract upgrade).
2. release-preflight.sh judge P0/P1 QA-only boundary, APPROVED/minor-ledger bridge,
   sealed Round 2+ verification (zero shell expansion), minor-ledger archiving,
   and ISOMORPHIC_STOP_LOSS immediate exit 42.
3. release-preflight.sh continue-sealed --human-approved [--decision | --decision-file]
   human ruling persistence, tamper/symlink guards, same-HEAD re-judge unlock, and
   ambient environment variable isolation.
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

            # Commit 2 on top of APPROVED sha_c1: new_hotfix.py -> r1 MUST anchor ONLY on sha_c1..HEAD
            # AND MUST clear stale human-decisions.md from the prior approved review cycle so old rulings cannot bleed into new commits!
            state_dir = repo / ".wt-meta" / "peer-review" / "feat-inc-test"
            hdec_lpr = state_dir / "human-decisions.md"
            hdec_lpr.write_text("- [Round 2 -> 3 人类拍板裁决] Stale prior-session ruling.\n", encoding="utf-8")
            hdec_ck = hashlib.sha256(hdec_lpr.read_bytes()).hexdigest()
            st_p = state_dir / "state.env"
            st_txt = st_p.read_text("utf-8").replace("APPROVED_DECISION_CKSUM=''", f"APPROVED_DECISION_CKSUM='{hdec_ck}'")
            st_p.write_text(st_txt, encoding="utf-8")

            (repo / "new_hotfix.py").write_text("NEW_HOTFIX_BETA = 222\n", encoding="utf-8")
            self._git(repo, env, "add", "new_hotfix.py")
            self._git(repo, env, "commit", "-m", "fix: small follow-up hotfix")

            r2 = subprocess.run(["/bin/bash", str(lpr), "r1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r2.returncode, 0, f"incremental r1 failed: {r2.stdout}\n{r2.stderr}")
            inc_prompt = prompt_f.read_text("utf-8")
            self.assertIn("NEW_HOTFIX_BETA", inc_prompt, "Incremental r1 missed new commit diff!")
            self.assertNotIn("OLD_MARKER_ALPHA", inc_prompt, "Incremental r1 re-reviewed already-APPROVED historical code!")
            self.assertIn(sha_c1[:7], inc_prompt, "Incremental r1 prompt must cite prior APPROVED anchor SHA!")
            self.assertFalse(hdec_lpr.exists(), "Fresh post-APPROVED r1 must clear stale prior human-decisions.md!")
            self.assertNotIn("Stale prior-session ruling.", inc_prompt)

            # Fallback 1: amending breaks ancestry from OLD_APPROVED_SHA -> MUST fall back to full origin/main..HEAD!
            (repo / "new_hotfix.py").write_text("NEW_HOTFIX_BETA = 333\n", encoding="utf-8")
            self._git(repo, env, "add", "new_hotfix.py")
            self._git(repo, env, "commit", "--amend", "-m", "fix: amended hotfix")
            r_amend = subprocess.run(["/bin/bash", str(lpr), "r1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_amend.returncode, 0, f"post-amend r1 failed: {r_amend.stdout}\n{r_amend.stderr}")
            amend_prompt = prompt_f.read_text("utf-8")
            self.assertIn("OLD_MARKER_ALPHA", amend_prompt, "Post-amend r1 failed to fall back to full origin/main..HEAD diff!")
            self.assertIn("NEW_HOTFIX_BETA", amend_prompt)

            # Fallback 2: Commit 3 touches a contract-spine path (proto/api.proto) -> standard->contract upgrade MUST review full branch!
            (repo / "proto").mkdir(exist_ok=True)
            (repo / "proto" / "api.proto").write_text('syntax = "proto3";\nmessage Ping {}\n', encoding="utf-8")
            self._git(repo, env, "add", "proto/api.proto")
            self._git(repo, env, "commit", "-m", "feat: add proto contract")
            r_con = subprocess.run(["/bin/bash", str(lpr), "r1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_con.returncode, 0, f"contract-upgrade r1 failed: {r_con.stdout}\n{r_con.stderr}")
            con_prompt = prompt_f.read_text("utf-8")
            self.assertIn("OLD_MARKER_ALPHA", con_prompt, "standard->contract upgrade must review full branch diff!")
            self.assertIn("message Ping", con_prompt)

    def test_release_judge_anti_drift_bridge_sealed_round_minor_ledger_and_continue_sealed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="t-rpf-anti-drift-") as td:
            td_p = pathlib.Path(td)
            mock_bin = td_p / "mock-bin"
            verdict_f = td_p / "verdict.txt"
            prompt_f = td_p / "captured-prompt.txt"
            self._write_mock_codex(mock_bin, verdict_f, prompt_f)
            env = self._clean_env(td_p, mock_bin)
            _, repo = self._init_repo_with_scripts(td_p, env, branch="release/v1.0.1")
            lpr = repo / "scripts" / "local-peer-review.sh"
            rpf = repo / "scripts" / "release-preflight.sh"

            # Make 1 prod commit on release/v1.0.1 and earn local-peer-review.sh APPROVED + 1 existing P2 in shared minor-ledger.md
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

            # Verify ambient caller env vars cannot poison verify-evidence or judge!
            qa_dir = self._stamp_release_evidence(
                repo,
                {**env, "QA_MAX_ROUNDS": "99", "QA_HALTED_42": "1", "QA_APPROVED_DECISION_CKSUM": "deadbeef"},
                tag="v1.0.1",
            )

            # Round 1 judge: returns CHANGES_REQUESTED with shell metacharacters $(echo PWNED) + NON_BLOCKING_MINORS [P2]
            verdict_f.write_text(
                "Found issue.\n"
                "[Q1] app.py — literal payload $(touch /tmp/should-not-run-v342) check\n"
                "=== NON_BLOCKING_MINORS (P2/P3) ===\n"
                "- [P2] app.py:1 — judge-discovered minor cosmetic note\n"
                "ESCALATION_REASON: NONE\n"
                "VERDICT: CHANGES_REQUESTED\n",
                encoding="utf-8",
            )
            r_j1 = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_j1.returncode, 1, f"Round 1 judge expected rc=1, got {r_j1.returncode}: {r_j1.stdout}\n{r_j1.stderr}")
            p1 = prompt_f.read_text("utf-8")
            self.assertIn("CODE_REVIEW_STATUS=APPROVED", p1, "Round 1 judge prompt missing local-peer-review APPROVED bridge!")
            self.assertIn("existing deferred lint nit", p1, "Round 1 judge prompt missing existing minor-ledger.md bridge!")
            self.assertIn("NON_BLOCKING_MINORS (P2/P3)", p1, "Round 1 judge prompt missing P2/P3 ledger instruction!")

            # Confirm judge archived its [P2] into shared <git-common-dir>/yh-workflow/minor-ledger.md!
            ledger_p = repo / ".git" / "yh-workflow" / "minor-ledger.md"
            self.assertTrue(ledger_p.is_file(), "Shared minor-ledger.md was not created!")
            ledger_txt = ledger_p.read_text("utf-8")
            self.assertIn("existing deferred lint nit", ledger_txt)
            self.assertIn("judge-discovered minor cosmetic note", ledger_txt)

            # Negative guard: continue-sealed MUST refuse before halt (not yet halted at Round 1!)
            r_cs_early = subprocess.run(
                ["/bin/bash", str(rpf), "continue-sealed", "v1.0.1", "--human-approved", "--decision", "too early"],
                cwd=str(repo), env=env, text=True, capture_output=True,
            )
            self.assertNotEqual(r_cs_early.returncode, 0, "continue-sealed with --decision must fail before halt!")

            # Commit fix on release/v1.0.1 -> exercise transient verify-evidence failure + recovery, then verify Round 2 judge STILL receives sealed Round 1 verdict (NO shell expansion!) and triggers ISOMORPHIC_STOP_LOSS -> immediate exit 42!
            (repo / "app.py").write_text("VALUE = 3\n", encoding="utf-8")
            self._git(repo, env, "add", "app.py")
            self._git(repo, env, "commit", "-m", "fix: address Q1")
            r_ve_fail = subprocess.run(["/bin/bash", str(rpf), "verify-evidence", "v1.0.1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertNotEqual(r_ve_fail.returncode, 0, "Stale matrix after new commit must fail verify-evidence!")
            self._stamp_release_evidence(repo, env, tag="v1.0.1")

            verdict_f.write_text(
                "Still isomorphic.\n"
                "[Q1] app.py — repeated heuristic edge case\n"
                "ESCALATION_REASON: ISOMORPHIC_STOP_LOSS\n"
                "VERDICT: CHANGES_REQUESTED\n",
                encoding="utf-8",
            )
            r_j2 = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_j2.returncode, 42, f"ISOMORPHIC_STOP_LOSS must halt immediately with exit 42, got {r_j2.returncode}: {r_j2.stdout}\n{r_j2.stderr}")
            p2 = prompt_f.read_text("utf-8")
            self.assertIn("封账核销铁律", p2, "Round 2 judge prompt missing sealed-round anti-goalpost-moving block!")
            self.assertIn("literal payload $(touch /tmp/should-not-run-v342) check", p2, "Round 2 sealed verdict failed literal injection!")
            self.assertFalse(pathlib.Path("/tmp/should-not-run-v342").exists(), "Shell expansion executed inside previous judge verdict!")

            # Negative guard: continue-sealed without --human-approved MUST fail!
            r_cs_noauth = subprocess.run(
                ["/bin/bash", str(rpf), "continue-sealed", "v1.0.1", "--decision", "unauthorized"],
                cwd=str(repo), env=env, text=True, capture_output=True,
            )
            self.assertNotEqual(r_cs_noauth.returncode, 0)

            # Negative guard: judge MUST stay blocked at exit 42 until continue-sealed --human-approved!
            r_j_blocked = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_j_blocked.returncode, 42, "Halted judge did not stay blocked at exit 42!")

            # Positive flow: human authorizes continue-sealed --human-approved --decision-file <path> -> unlocks SAME-HEAD re-judge!
            dec_file = td_p / "human-ruling.txt"
            dec_file.write_text("Q1 accepted as non-blocking P2; approve v1.0.1 release.\n", encoding="utf-8")
            r_cs_ok = subprocess.run(
                ["/bin/bash", str(rpf), "continue-sealed", "v1.0.1", "--human-approved", "--decision-file", str(dec_file)],
                cwd=str(repo), env=env, text=True, capture_output=True,
            )
            self.assertEqual(r_cs_ok.returncode, 0, f"continue-sealed failed: {r_cs_ok.stdout}\n{r_cs_ok.stderr}")
            hdec_p = qa_dir / "human-decisions.md"
            self.assertTrue(hdec_p.is_file())

            # Negative tamper guard: unauthorized edit to human-decisions.md MUST fail closed!
            orig_hdec = hdec_p.read_text("utf-8")
            hdec_p.write_text(orig_hdec + "- [TAMPERED] forged decision\n", encoding="utf-8")
            r_tamper = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertNotEqual(r_tamper.returncode, 0, "Tampered human-decisions.md was not rejected!")
            hdec_p.write_text(orig_hdec, encoding="utf-8")

            # Same-HEAD re-judge succeeds with human decision injected into prompt!
            verdict_f.write_text(
                "Honoring human ruling; all QA evidence verified.\n"
                "=== NON_BLOCKING_MINORS (P2/P3) ===\n"
                "NONE\n"
                "ESCALATION_REASON: NONE\n"
                "VERDICT: APPROVED\n",
                encoding="utf-8",
            )
            r_j3 = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertEqual(r_j3.returncode, 0, f"Post continue-sealed same-HEAD judge failed: {r_j3.stdout}\n{r_j3.stderr}")
            p3 = prompt_f.read_text("utf-8")
            self.assertIn("Q1 accepted as non-blocking P2; approve v1.0.1 release.", p3, "Human decision not injected into judge prompt!")
            self.assertTrue((qa_dir / "QA_APPROVED").is_file())

            # Negative symlink guard: symlinked human-decisions.md MUST fail closed on judge/continue-sealed!
            (qa_dir / "QA_APPROVED").unlink()
            (qa_dir / "QA_APPROVED_SEAL").unlink()
            hdec_p.unlink()
            ext_dec = td_p / "ext-decision.md"
            ext_dec.write_text("- external\n", encoding="utf-8")
            hdec_p.symlink_to(ext_dec)
            r_sym = subprocess.run(["/bin/bash", str(rpf), "judge", "v1.0.1"], cwd=str(repo), env=env, text=True, capture_output=True)
            self.assertNotEqual(r_sym.returncode, 0, "Symlinked human-decisions.md was not rejected!")

            # Physical 5-round cap guard on continue-sealed!
            hdec_p.unlink()
            (qa_dir / "qa-state.env").write_text(
                "QA_ROUND=5\nQA_MAX_ROUNDS=5\nQA_HALTED_42=1\nLAST_VERDICT='CHANGES_REQUESTED'\nLAST_SHA=''\nPRE_EV_ROUND=5\nPRE_EV_VERDICT=''\nPRE_EV_SHA=''\nQA_APPROVED_DECISION_CKSUM=''\nQA_CONSUMED_DECISION_CKSUM=''\n",
                encoding="utf-8",
            )
            r_cap = subprocess.run(
                ["/bin/bash", str(rpf), "continue-sealed", "v1.0.1", "--human-approved", "--decision", "try round 6"],
                cwd=str(repo), env=env, text=True, capture_output=True,
            )
            self.assertNotEqual(r_cap.returncode, 0, "continue-sealed must enforce physical 5-round cap!")


def run_all() -> None:
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    res = unittest.TextTestRunner(verbosity=2).run(suite)
    if not res.wasSuccessful():
        sys.exit(1)


if __name__ == "__main__":
    run_all()
