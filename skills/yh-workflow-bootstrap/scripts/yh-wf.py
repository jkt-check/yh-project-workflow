#!/usr/bin/env python3
"""Deterministic inspector, compiler, reviewer configurator, and lossless hot-upgrader for yh-project-workflow.

Single source of truth: compiles governance scripts, skills, playbooks, and CI gates
directly from MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md (Pure-CLI v3.4) or
ORCA_FLEET_GOVERNANCE_PLAYBOOK.md (Orca Fleet v2.4). Zero third-party dependencies
(Python 3.9+ stdlib only) and zero MCP runtime overhead.
"""
import argparse
import base64
import fnmatch
import hashlib
import http.client
import json
import os
import pathlib
import re
import shlex
import shutil
import signal
import socket
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable, Dict, List, Optional, Sequence, Set, Tuple

CLI_PLAYBOOK_NAME = "MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md"
ORCA_PLAYBOOK_NAME = "ORCA_FLEET_GOVERNANCE_PLAYBOOK.md"
PLACEHOLDER_OWNER = "YOUR_GITHUB_USERNAME"

SUPPORTED_PEER_CLIS = ("agy", "claude", "codex", "opencode")
SUPPORTED_PEER_EFFORTS = ("minimal", "low", "medium", "high", "xhigh", "max")
SUPPORTED_RELEASE_ASSET_PUBLISHERS = (
    "external-deploy",
    "ci-workflow",
    "local-explicit",
    "source-only",
)
STRICT_RELEASE_TAG_RE = re.compile(
    r"^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-(?:rc|alpha|beta)\.(0|[1-9][0-9]*))?$"
)
SAFE_PEER_VALUE_RE = re.compile(r"^[A-Za-z0-9_./:@#+,=-]*$")
UNSAFE_PEER_META_RE = re.compile(r"[\$`|;&<>()\\\x00-\x1f\x7f]")

ALLOWED_PEER_KEYS_ORDER: Tuple[str, ...] = (
    "PEER_REVIEW_MODE",
    "PEER_AGENT",
    "PEER_FOR_AGY",
    "PEER_FOR_CLAUDE",
    "PEER_FOR_CODEX",
    "PEER_FOR_OPENCODE",
    "PEER_FALLBACK_ORDER",
    "PEER_STRICT",
    "PEER_EFFORT",
    "PEER_EFFORT_FAST",
    "PEER_EFFORT_STANDARD",
    "PEER_EFFORT_DEEP",
    "PEER_MODEL",
    "PEER_AGY_MODEL",
    "PEER_AGY_FAST_MODEL",
    "PEER_AGY_DEEP_MODEL",
    "PEER_CLAUDE_MODEL",
    "PEER_CLAUDE_FAST_MODEL",
    "PEER_CLAUDE_DEEP_MODEL",
    "PEER_CODEX_MODEL",
    "PEER_CODEX_FAST_MODEL",
    "PEER_CODEX_DEEP_MODEL",
    "PEER_OPENCODE_MODEL",
    "PEER_OPENCODE_FAST_MODEL",
    "PEER_OPENCODE_DEEP_MODEL",
    "PEER_OPENCODE_EFFORT_VARIANT",
)
ALLOWED_PEER_KEYS = set(ALLOWED_PEER_KEYS_ORDER)


def resolve_bundle_root() -> pathlib.Path:
    here = pathlib.Path(__file__).resolve().parent
    candidates = [
        here.parent,
        here.parent / "references",
        here.parent.parent.parent,
    ]
    for cand in candidates:
        if (cand / CLI_PLAYBOOK_NAME).is_file() and (cand / ORCA_PLAYBOOK_NAME).is_file():
            return cand
    raise FileNotFoundError(
        f"Cannot locate {CLI_PLAYBOOK_NAME} and {ORCA_PLAYBOOK_NAME} near {here}"
    )


def run_git(cwd: pathlib.Path, args: List[str]) -> Tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git"] + args,
            cwd=str(cwd),
            text=True,
            capture_output=True,
            check=False,
        )
        return proc.returncode, proc.stdout.strip()
    except OSError:
        return 1, ""


def is_workflow_source_repo(target_root: pathlib.Path) -> bool:
    return (
        (target_root / CLI_PLAYBOOK_NAME).is_file()
        and (target_root / ORCA_PLAYBOOK_NAME).is_file()
        and (target_root / "scripts" / "yh-wf.py").is_file()
        and (target_root / "scripts" / "verify-playbooks.py").is_file()
    )


def resolve_target_root(target: str) -> Tuple[pathlib.Path, bool]:
    p = pathlib.Path(target).expanduser().resolve()
    if not p.exists():
        raise FileNotFoundError(f"Target directory does not exist: {p}")
    if not p.is_dir():
        raise NotADirectoryError(f"Target path is not a directory: {p}")
    rc_gd, in_gd = run_git(p, ["rev-parse", "--is-inside-git-dir"])
    rc_br, is_br = run_git(p, ["rev-parse", "--is-bare-repository"])
    if (rc_gd == 0 and in_gd == "true") or (rc_br == 0 and is_br == "true"):
        raise ValueError(
            f"Target path is a bare Git repository or inside a .git metadata directory (worktree required): {p}"
        )
    rc, top = run_git(p, ["rev-parse", "--show-toplevel"])
    if rc == 0 and top:
        return pathlib.Path(top).resolve(), True
    return p, False


def parse_playbook_version(pb_text: str) -> str:
    first_line = pb_text.splitlines()[0] if pb_text else ""
    m = re.search(r"(v\d+\.\d+(?:\.\d+)?)", first_line)
    return m.group(1) if m else "unknown"


def extract_fenced_blocks_in_section(pb_text: str, section_heading_re: str) -> List[str]:
    m = re.search(section_heading_re, pb_text, re.M)
    if not m:
        raise ValueError(f"Section heading not found: {section_heading_re}")

    blocks: List[str] = []
    lines = pb_text[m.end() :].splitlines()
    in_fence: Optional[Tuple[str, int]] = None
    buf: List[str] = []
    for ln in lines:
        fm = re.match(r"^(\s*)(`{3,}|~{3,})(.*)$", ln)
        if in_fence is None:
            if re.match(r"^#{2,4}\s+", ln):
                break
            if fm:
                fstr = fm.group(2)
                in_fence = (fstr[0], len(fstr))
                buf = []
        else:
            if fm and fm.group(2)[0] == in_fence[0] and len(fm.group(2)) >= in_fence[1] and not fm.group(3).strip():
                blocks.append("\n".join(buf) + "\n")
                in_fence = None
                buf = []
            else:
                buf.append(ln)
    if not blocks:
        raise ValueError(f"No fenced code blocks found under {section_heading_re}")
    return blocks


def detect_github_remote(target_root: pathlib.Path, is_git: bool = True) -> Tuple[str, str]:
    if not is_git:
        return "", ""
    remotes_to_try = ["origin"]
    rc_all, all_rem = run_git(target_root, ["remote"])
    if rc_all == 0 and all_rem:
        for rname in all_rem.splitlines():
            rname = rname.strip()
            if rname and rname not in remotes_to_try:
                remotes_to_try.append(rname)
    for rem in remotes_to_try:
        rc, url = run_git(target_root, ["remote", "get-url", rem])
        if rc != 0 or not url:
            continue
        m = re.search(
            r"(?:^|://[^/@\s]+@|://|@)github(?:\.[A-Za-z0-9-]+)*(?:-[A-Za-z0-9._-]+)?(?::\d+)?[:/]([^/:\s]+)/([^/\s]+?)(?:\.git)?/?$",
            url,
        )
        if m:
            return m.group(1), m.group(2)
    rc_gu, gh_user = run_git(target_root, ["config", "--get", "github.user"])
    if rc_gu == 0 and gh_user:
        return gh_user.strip(), ""
    return "", ""


def detect_trunk_branch(target_root: pathlib.Path, is_git: bool) -> str:
    if not is_git:
        return "main"
    rc, sym = run_git(target_root, ["symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"])
    if rc == 0 and sym.startswith("origin/"):
        return sym.split("/", 1)[1]
    for cand in ("main", "master"):
        rc_l, _ = run_git(target_root, ["show-ref", "--verify", "--quiet", f"refs/heads/{cand}"])
        rc_r, _ = run_git(target_root, ["show-ref", "--verify", "--quiet", f"refs/remotes/origin/{cand}"])
        if rc_l == 0 or rc_r == 0:
            return cand
    rc_c, cur = run_git(target_root, ["branch", "--show-current"])
    return cur if (rc_c == 0 and cur) else "main"


def ensure_no_symlink_dir_escape(target_root: pathlib.Path, path: pathlib.Path) -> None:
    root_res = target_root.resolve()
    rel = path.relative_to(target_root)
    cur = target_root
    for part in rel.parts[:-1]:
        cur = cur / part
        if cur.is_symlink():
            resolved_dir = cur.resolve()
            if resolved_dir != root_res and root_res not in resolved_dir.parents:
                raise ValueError(
                    f"Refusing to traverse symlinked directory escaping target root: {cur} -> {resolved_dir}"
                )
            if not cur.exists():
                raise ValueError(f"Refusing to traverse broken symlink directory: {cur}")


def has_symlink_dir_escape(target_root: pathlib.Path, path: pathlib.Path) -> bool:
    try:
        ensure_no_symlink_dir_escape(target_root, path)
        return False
    except ValueError:
        return True


def is_safe_repo_file(target_root: pathlib.Path, path: pathlib.Path) -> bool:
    return (not has_symlink_dir_escape(target_root, path)) and (not path.is_symlink()) and path.is_file()


def is_safe_repo_dir(target_root: pathlib.Path, path: pathlib.Path) -> bool:
    return (not has_symlink_dir_escape(target_root, path)) and (not path.is_symlink()) and path.is_dir()


def _fold_bash_continuations_and_strip_comments(cmd: str) -> str:
    """Fold unquoted/double-quoted backslash-newline continuations and strip unquoted # comments."""
    out: List[str] = []
    q = ""
    i = 0
    n = len(cmd)
    while i < n:
        ch = cmd[i]
        if q == "'":
            out.append(ch)
            if ch == "'":
                q = ""
            i += 1
            continue
        if q == '"':
            if ch == "\\":
                if i + 1 < n and cmd[i + 1] == "\n":
                    i += 2
                    continue
                if i + 2 < n and cmd[i + 1] == "\r" and cmd[i + 2] == "\n":
                    i += 3
                    continue
                if i + 1 < n:
                    out.append(ch)
                    out.append(cmd[i + 1])
                    i += 2
                    continue
            out.append(ch)
            if ch == '"':
                q = ""
            i += 1
            continue
        if ch == "\\":
            if i + 1 < n and cmd[i + 1] == "\n":
                i += 2
                continue
            if i + 2 < n and cmd[i + 1] == "\r" and cmd[i + 2] == "\n":
                i += 3
                continue
            if i + 1 < n:
                out.append(ch)
                out.append(cmd[i + 1])
                i += 2
                continue
        if ch in ("'", '"'):
            q = ch
            out.append(ch)
            i += 1
            continue
        if ch == "#" and (not out or out[-1] in (" ", "\t", "\n", "\r", ";", "&", "|", "(", ")")):
            while i < n and cmd[i] != "\n":
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _consume_shell_word_span(s: str, start_i: int) -> Tuple[int, str, bool]:
    """Consume one shell word starting at start_i; return (next_i, unquoted_text, had_quotes)."""
    n = len(s)
    i = start_i
    chars: List[str] = []
    had_quotes = False
    while i < n:
        ch = s[i]
        if ch in (" ", "\t", "\r", "\n", ";", "&", "|", "(", ")", "<", ">"):
            break
        if ch == "'":
            had_quotes = True
            i += 1
            while i < n and s[i] != "'":
                chars.append(s[i])
                i += 1
            if i < n:
                i += 1
            continue
        if ch == '"':
            had_quotes = True
            i += 1
            while i < n and s[i] != '"':
                if s[i] == "\\" and i + 1 < n:
                    if s[i + 1] in ('"', "\\", "$", "`"):
                        chars.append(s[i + 1])
                    else:
                        chars.append(s[i])
                        chars.append(s[i + 1])
                    i += 2
                    continue
                if s.startswith("$(", i) and not s.startswith("$((", i):
                    _, next_i = _extract_balanced_cmd_subst(s, i)
                    chars.append("__SUBST__")
                    i = next_i
                    continue
                chars.append(s[i])
                i += 1
            if i < n:
                i += 1
            continue
        if s.startswith("$'", i):
            had_quotes = True
            i += 2
            while i < n and s[i] != "'":
                if s[i] == "\\" and i + 1 < n:
                    chars.append(s[i + 1])
                    i += 2
                    continue
                chars.append(s[i])
                i += 1
            if i < n:
                i += 1
            continue
        if s.startswith("$(", i) and not s.startswith("$((", i):
            _, next_i = _extract_balanced_cmd_subst(s, i)
            chars.append("__SUBST__")
            i = next_i
            continue
        if s.startswith("${", i):
            depth_b = 1
            j = i + 2
            bq = ""
            while j < n and depth_b > 0:
                bc = s[j]
                if bq == "'":
                    if bc == "'":
                        bq = ""
                    j += 1
                    continue
                if bq == '"':
                    if bc == "\\" and j + 1 < n:
                        j += 2
                        continue
                    if bc == '"':
                        bq = ""
                    j += 1
                    continue
                if bc == "\\" and j + 1 < n:
                    j += 2
                    continue
                if bc in ("'", '"'):
                    bq = bc
                elif bc == "{":
                    depth_b += 1
                elif bc == "}":
                    depth_b -= 1
                j += 1
            chars.append(s[i:j])
            i = j
            continue
        if ch == "`":
            j = i + 1
            while j < n and s[j] != "`":
                if s[j] == "\\" and j + 1 < n:
                    j += 2
                    continue
                j += 1
            chars.append("__SUBST__")
            i = j + 1 if j < n else n
            continue
        if ch == "\\" and i + 1 < n:
            had_quotes = True
            chars.append(s[i + 1])
            i += 2
            continue
        chars.append(ch)
        i += 1
    return i, "".join(chars), had_quotes


_BASH_REDIR_OP_RE = re.compile(
    r"^(?:&>>|&>|(?:[0-9]+|\{[A-Za-z_][A-Za-z0-9_]*\})?(?:<<-|<<<|<<|<>|<&|>>|>&|>\||<|>))"
)
_BASH_UNQUOTED_ASSIGN_PREFIX_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\[[^\n\r\]]+\])?\+?=")


def _strip_bash_heredoc_bodies_with_subscripts(script: str) -> Tuple[str, List[str]]:
    """Remove heredoc body lines from a folded Bash script while extracting command substitutions from unquoted heredocs."""
    kept_lines: List[str] = []
    extra_subs: List[str] = []
    q = ""
    heredoc_queue: List[Tuple[bool, str, bool]] = []
    for ln in script.split("\n"):
        if heredoc_queue:
            strip_t, h_delim, quoted_delim = heredoc_queue[0]
            chk = ln.lstrip("\t") if strip_t else ln
            if chk.rstrip("\r") == h_delim:
                heredoc_queue.pop(0)
                continue
            if not quoted_delim:
                si = 0
                sn = len(ln)
                while si < sn:
                    if ln[si] == "\\" and si + 1 < sn:
                        si += 2
                        continue
                    if ln.startswith("$(", si) and not ln.startswith("$((", si):
                        sub_s, next_si = _extract_balanced_cmd_subst(ln, si)
                        extra_subs.append(sub_s)
                        si = next_si
                        continue
                    if ln[si] == "`":
                        sj = si + 1
                        bt_b: List[str] = []
                        while sj < sn and ln[sj] != "`":
                            if ln[sj] == "\\" and sj + 1 < sn:
                                bt_b.append(ln[sj + 1])
                                sj += 2
                                continue
                            bt_b.append(ln[sj])
                            sj += 1
                        extra_subs.append("".join(bt_b))
                        si = sj + 1 if sj < sn else sn
                        continue
                    si += 1
            continue
        was_q = bool(q)
        i = 0
        n = len(ln)
        while i < n:
            c = ln[i]
            if q == "'":
                if c == "'":
                    q = ""
                i += 1
                continue
            if q == '"':
                if c == "\\" and i + 1 < n:
                    i += 2
                    continue
                if c == '"':
                    q = ""
                i += 1
                continue
            if c == "\\" and i + 1 < n:
                i += 2
                continue
            if c in ("'", '"'):
                q = c
                i += 1
                continue
            if c == "#" and (i == 0 or ln[i - 1] in (" ", "\t", ";", "&", "|", "(", ")")):
                break
            i += 1
        kept_lines.append(ln)
        if not was_q and q == "":
            heredoc_queue.extend(_find_unquoted_bash_heredocs_ex(ln))
    return "\n".join(kept_lines), extra_subs


def _skip_balanced_bash_parens(s: str, open_idx: int) -> int:
    """Given `s[open_idx] == '('`, advance past the matching `)` respecting quotes, escapes, and comments."""
    n = len(s)
    i = open_idx + 1
    depth = 1
    q = ""
    while i < n and depth > 0:
        ch = s[i]
        if q == "'":
            if ch == "'":
                q = ""
            i += 1
            continue
        if q == '"':
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if s.startswith("$(", i) and not s.startswith("$((", i):
                _, i = _extract_balanced_cmd_subst(s, i)
                continue
            if ch == '"':
                q = ""
            i += 1
            continue
        if s.startswith("$'", i):
            i += 2
            while i < n and s[i] != "'":
                if s[i] == "\\" and i + 1 < n:
                    i += 2
                    continue
                i += 1
            if i < n:
                i += 1
            continue
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if ch in ("'", '"'):
            q = ch
            i += 1
            continue
        if ch == "#" and (i == 0 or s[i - 1] in (" ", "\t", "\r", "\n", ";", "&", "|", "(", ")")):
            while i < n and s[i] != "\n":
                i += 1
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        i += 1
    return i


def _skip_bash_compound_func_body(s: str, pos: int) -> Optional[int]:
    """Skip a Bash function definition compound command (`{ ... }`, `( ... )`, `(( ... ))`, `[[ ... ]]`) starting at `pos`."""
    n = len(s)
    i = pos
    while i < n:
        while i < n and s[i] in (" ", "\t", "\r", "\n"):
            i += 1
        if i < n and s[i] == "#":
            while i < n and s[i] != "\n":
                i += 1
            continue
        break
    if i >= n:
        return None
    if s[i] == "(":
        end_i = _skip_balanced_bash_parens(s, i)
    elif s[i] == "{" and (i + 1 >= n or s[i + 1] in (" ", "\t", "\r", "\n", ";")):
        depth = 1
        j = i + 1
        while j < n and depth > 0:
            c = s[j]
            if c in (" ", "\t", "\r", "\n", ";", "&", "|"):
                j += 1
                continue
            if c == "(":
                j = _skip_balanced_bash_parens(s, j)
                continue
            if c == ")":
                j += 1
                continue
            if c == "#":
                while j < n and s[j] != "\n":
                    j += 1
                continue
            m_r = _BASH_REDIR_OP_RE.match(s[j:])
            if m_r:
                j += m_r.end()
                while j < n and s[j] in (" ", "\t"):
                    j += 1
                if j < n and s[j] not in ("\r", "\n", ";", "&", "|", "(", ")"):
                    j, _, _ = _consume_shell_word_span(s, j)
                continue
            nj, w_t, hq = _consume_shell_word_span(s, j)
            if nj <= j:
                j += 1
                continue
            if not hq and w_t == "{":
                depth += 1
            elif not hq and w_t == "}":
                depth -= 1
            j = nj
        end_i = j
    elif s.startswith("[[", i) and (i + 2 >= n or s[i + 2] in (" ", "\t", "\r", "\n")):
        j = i + 2
        while j < n:
            if s[j] in (" ", "\t", "\r", "\n"):
                j += 1
                continue
            nj, w_t, hq = _consume_shell_word_span(s, j)
            if nj <= j:
                j += 1
                continue
            j = nj
            if not hq and w_t == "]]":
                break
        end_i = j
    else:
        return None
    while end_i < n:
        while end_i < n and s[end_i] in (" ", "\t"):
            end_i += 1
        m_tr = _BASH_REDIR_OP_RE.match(s[end_i:])
        if not m_tr:
            break
        end_i += m_tr.end()
        while end_i < n and s[end_i] in (" ", "\t"):
            end_i += 1
        if end_i < n and s[end_i] not in ("\r", "\n", ";", "&", "|", "(", ")"):
            end_i, _, _ = _consume_shell_word_span(s, end_i)
    return end_i


def _try_skip_bash_assignment_at(s: str, pos: int) -> Optional[int]:
    """If `s[pos:]` starts a scalar, subscripted, or compound array assignment (`VAR=val`, `VAR[k]=val`, `VAR=(...)`), return index past it."""
    n = len(s)
    m_id = re.match(r"^[A-Za-z_][A-Za-z0-9_]*", s[pos:])
    if not m_id:
        return None
    j = pos + m_id.end()
    if j < n and s[j] == "[":
        depth_b = 1
        j += 1
        q = ""
        while j < n and depth_b > 0:
            c = s[j]
            if q == "'":
                if c == "'":
                    q = ""
                j += 1
                continue
            if q == '"':
                if c == "\\" and j + 1 < n:
                    j += 2
                    continue
                if c == '"':
                    q = ""
                j += 1
                continue
            if c == "\\" and j + 1 < n:
                j += 2
                continue
            if c in ("'", '"'):
                q = c
                j += 1
                continue
            if c in ("\r", "\n"):
                return None
            if c == "[":
                depth_b += 1
            elif c == "]":
                depth_b -= 1
            j += 1
        if depth_b != 0:
            return None
    if j < n and s[j] == "+":
        j += 1
    if j >= n or s[j] != "=":
        return None
    j += 1
    if j < n and s[j] == "(":
        return _skip_balanced_bash_parens(s, j)
    if j < n and s[j] not in (" ", "\t", "\r", "\n", ";", "&", "|", "(", ")", "<", ">"):
        end_w, _, _ = _consume_shell_word_span(s, j)
        return end_w
    return j


def bash_command_has_executable_tokens(cmd: str) -> bool:
    """Return True iff `cmd` executes at least one command word (not solely comments, continuations, assignments, function defs, or bare reserved words)."""
    folded = _fold_bash_continuations_and_strip_comments(cmd)
    if not folded.strip():
        return False
    stripped, _ = _strip_bash_heredoc_bodies_with_subscripts(folded)
    s = stripped
    i = 0
    n = len(s)
    at_cmd_start = True
    in_time_prefix = False
    while i < n:
        ch = s[i]
        if ch in (" ", "\t", "\r"):
            i += 1
            continue
        if ch in ("\n", ";", "(", ")"):
            at_cmd_start = True
            in_time_prefix = False
            i += 1
            continue
        if ch == "|":
            at_cmd_start = True
            in_time_prefix = False
            i += 2 if (i + 1 < n and s[i + 1] in ("|", "&")) else 1
            continue
        if ch == "&" and not (i + 1 < n and s[i + 1] == ">"):
            at_cmd_start = True
            in_time_prefix = False
            i += 2 if (i + 1 < n and s[i + 1] == "&") else 1
            continue
        if ch == "#":
            while i < n and s[i] != "\n":
                i += 1
            continue
        if s.startswith("((", i):
            return True
        m_red = _BASH_REDIR_OP_RE.match(s[i:])
        if m_red:
            i += m_red.end()
            while i < n and s[i] in (" ", "\t"):
                i += 1
            if i < n and s[i] not in ("\r", "\n", ";", "&", "|", "(", ")"):
                i, _, _ = _consume_shell_word_span(s, i)
            continue
        if at_cmd_start:
            asg_end = _try_skip_bash_assignment_at(s, i)
            if asg_end is not None:
                i = asg_end
                continue
        next_i, word_txt, had_q = _consume_shell_word_span(s, i)
        if next_i <= i:
            i += 1
            continue
        raw_span = s[i:next_i]
        i = next_i
        if not had_q and word_txt in ("{", "}", "!"):
            at_cmd_start = True
            in_time_prefix = False
            continue
        if not had_q and at_cmd_start and word_txt == "time":
            in_time_prefix = True
            continue
        if in_time_prefix and not had_q and word_txt in ("-p", "--"):
            if word_txt == "--":
                in_time_prefix = False
            continue
        in_time_prefix = False
        if not had_q and at_cmd_start and word_txt == "function":
            k = i
            while k < n and s[k] in (" ", "\t"):
                k += 1
            fn_end, fn_name, fn_q = _consume_shell_word_span(s, k)
            if fn_end > k and not fn_q and fn_name not in ("{", "}", "(", ")", ";"):
                k = fn_end
                while k < n and s[k] in (" ", "\t"):
                    k += 1
                if s.startswith("()", k):
                    k += 2
                elif k < n and s[k] == "(":
                    p_k = k + 1
                    while p_k < n and s[p_k] in (" ", "\t"):
                        p_k += 1
                    if p_k < n and s[p_k] == ")":
                        k = p_k + 1
                fb_end = _skip_bash_compound_func_body(s, k)
                if fb_end is not None:
                    i = fb_end
                    at_cmd_start = True
                    continue
            return False
        if not had_q and at_cmd_start and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*", word_txt):
            k = i
            while k < n and s[k] in (" ", "\t"):
                k += 1
            if k < n and s[k] == "(":
                p_k = k + 1
                while p_k < n and s[p_k] in (" ", "\t"):
                    p_k += 1
                if p_k < n and s[p_k] == ")":
                    fb_end = _skip_bash_compound_func_body(s, p_k + 1)
                    if fb_end is not None:
                        i = fb_end
                        at_cmd_start = True
                        continue
        if at_cmd_start and _BASH_UNQUOTED_ASSIGN_PREFIX_RE.match(raw_span):
            continue
        return True
    return False


def check_bash_command_syntax_err(cmd: str, label: str) -> Optional[str]:
    if not cmd.strip():
        return None
    bash_bin = shutil.which("bash") or "/bin/bash"
    clean_cmd = re.sub(r"\$\{\{[^}]+\}\}", "gh_expr_val", cmd)
    r = subprocess.run([bash_bin, "-n"], input=clean_cmd + "\n", text=True, capture_output=True, check=False)
    if r.returncode != 0:
        return f"Invalid Bash syntax in {label} ({cmd!r}): {r.stderr.strip()}"
    if not bash_command_has_executable_tokens(clean_cmd):
        return f"No-op Bash command in {label} ({cmd!r}) has no executable tokens"
    return None


def validate_bash_command_syntax(cmd: str, label: str) -> None:
    err = check_bash_command_syntax_err(cmd, label)
    if err is not None:
        raise ValueError(err)


def resolve_effective_commands(
    existing_v: str,
    existing_rb: str,
    inferred_v: str,
    inferred_rb: str,
    arg_v: Optional[str] = None,
    arg_fv: Optional[str] = None,
    arg_rb: Optional[str] = None,
) -> Tuple[str, str, str]:
    v_cmd = str(arg_v or existing_v or arg_fv or inferred_v or "true")
    fv_cmd = str(arg_fv or arg_v or existing_v or inferred_v or "true")
    if arg_rb is not None:
        rb_cmd = str(arg_rb)
    elif existing_rb:
        rb_cmd = existing_rb
    elif (arg_fv is not None or arg_v is not None) and not inferred_rb:
        rb_cmd = fv_cmd
    else:
        rb_cmd = inferred_rb or fv_cmd
    return v_cmd, fv_cmd, rb_cmd


def detect_package_manager(target_root: pathlib.Path) -> str:
    if is_safe_repo_file(target_root, target_root / "pnpm-lock.yaml"):
        return "pnpm"
    if is_safe_repo_file(target_root, target_root / "bun.lock") or is_safe_repo_file(target_root, target_root / "bun.lockb"):
        return "bun"
    if is_safe_repo_file(target_root, target_root / "yarn.lock"):
        return "yarn"
    return "npm"


def infer_dependency_setup_command(target_root: pathlib.Path) -> str:
    setup_parts: List[str] = []
    if is_safe_repo_file(target_root, target_root / "package.json"):
        pm = detect_package_manager(target_root)
        if pm == "pnpm":
            setup_parts.append("pnpm install --frozen-lockfile --prefer-offline")
        elif pm == "yarn":
            setup_parts.append("yarn install --frozen-lockfile")
        elif pm == "bun":
            setup_parts.append("bun install --frozen-lockfile")
        elif is_safe_repo_file(target_root, target_root / "package-lock.json"):
            setup_parts.append("npm ci --prefer-offline")
        else:
            setup_parts.append("npm install --prefer-offline --no-audit --no-fund")
    if is_safe_repo_file(target_root, target_root / "src-tauri" / "Cargo.toml"):
        setup_parts.append("cargo fetch --manifest-path src-tauri/Cargo.toml")
    elif is_safe_repo_file(target_root, target_root / "Cargo.toml"):
        setup_parts.append("cargo fetch")
    if is_safe_repo_file(target_root, target_root / "go.mod"):
        setup_parts.append("go mod download")
    if is_safe_repo_file(target_root, target_root / "pyproject.toml") and not setup_parts:
        if is_safe_repo_file(target_root, target_root / "uv.lock"):
            setup_parts.append("uv sync --frozen")
        elif is_safe_repo_file(target_root, target_root / "poetry.lock"):
            setup_parts.append("poetry install --no-interaction")
    return " && ".join(setup_parts) if setup_parts else ":"


def infer_project_commands(target_root: pathlib.Path) -> Tuple[str, str]:
    verify_parts: List[str] = []
    build_parts: List[str] = []

    pkg_json = target_root / "package.json"
    has_tauri = is_safe_repo_file(target_root, target_root / "src-tauri" / "Cargo.toml")
    if is_safe_repo_file(target_root, pkg_json):
        pm = detect_package_manager(target_root)
        run_prefix = f"{pm} run" if pm == "npm" else pm
        try:
            raw_pkg = json.loads(pkg_json.read_text(encoding="utf-8", errors="replace"))
            pkg = raw_pkg if isinstance(raw_pkg, dict) else {}
            raw_scripts = pkg.get("scripts")
            scripts = raw_scripts if isinstance(raw_scripts, dict) else {}
        except (OSError, ValueError):
            scripts = {}

        for check_key in ("typecheck", "check", "lint"):
            if check_key in scripts:
                verify_parts.append(f"{run_prefix} {check_key}")
                break
        if "test:run" in scripts:
            verify_parts.append(f"{run_prefix} test:run")
        elif "test" in scripts and "no test specified" not in str(scripts.get("test", "")):
            raw_test = str(scripts.get("test", "")).strip()
            if raw_test == "vitest":
                verify_parts.append("npx vitest run" if pm == "npm" else f"{pm} vitest run")
            else:
                verify_parts.append(f"{pm} test" if pm != "bun" else "bun test")

        if has_tauri and "tauri" in scripts:
            build_parts.append(f"{run_prefix} tauri build")
        elif "build" in scripts:
            build_parts.append(f"{run_prefix} build")

    if has_tauri:
        verify_parts.append("cargo test --manifest-path src-tauri/Cargo.toml")
        if not build_parts:
            build_parts.append("cargo build --release --manifest-path src-tauri/Cargo.toml")
    elif is_safe_repo_file(target_root, target_root / "Cargo.toml"):
        verify_parts.append("cargo test")
        build_parts.append("cargo build --release")

    if is_safe_repo_file(target_root, target_root / "go.mod"):
        verify_parts.append("go test ./...")
        build_parts.append("go build ./...")

    if is_safe_repo_file(target_root, target_root / "pyproject.toml") and not verify_parts:
        if is_safe_repo_file(target_root, target_root / "uv.lock"):
            verify_parts.append("uv run pytest")
        elif is_safe_repo_file(target_root, target_root / "poetry.lock"):
            verify_parts.append("poetry run pytest")
        else:
            verify_parts.append("pytest")

    makefile = target_root / "Makefile"
    if not verify_parts and is_safe_repo_file(target_root, makefile):
        mtxt = makefile.read_text(encoding="utf-8", errors="replace")
        if re.search(r"^check\s*:", mtxt, re.M):
            verify_parts.append("make check")
        elif re.search(r"^test\s*:", mtxt, re.M):
            verify_parts.append("make test")
        if not build_parts and re.search(r"^build\s*:", mtxt, re.M):
            build_parts.append("make build")

    v_cmd = " && ".join(verify_parts)
    if verify_parts and build_parts:
        rb_cmd = " && ".join(verify_parts + build_parts)
    elif build_parts:
        rb_cmd = " && ".join(build_parts)
    else:
        rb_cmd = v_cmd
    return v_cmd, rb_cmd


def unescape_bash_double_quoted(raw_inner: str) -> str:
    out: List[str] = []
    i = 0
    n = len(raw_inner)
    while i < n:
        ch = raw_inner[i]
        if ch == "\\" and i + 1 < n and raw_inner[i + 1] in ('"', "\\", "$", "`"):
            out.append(raw_inner[i + 1])
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def read_strict_utf8_script(path: pathlib.Path) -> Tuple[Optional[str], Optional[str]]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return None, f"Failed to read {path}: {exc}"
    try:
        return raw.decode("utf-8"), None
    except UnicodeDecodeError as exc:
        return None, f"Invalid UTF-8 byte sequence in {path} ({exc}); convert file to UTF-8 before upgrading"


def extract_bash_assignment(script_text: str, var_name: str) -> Tuple[Optional[str], Optional[str]]:
    raw_assign, val, _ = inspect_bash_var_assignments(script_text, var_name, allow_empty=(var_name == "DEFAULT_PEER_CMD"))
    return raw_assign, val


def _mask_bash_quotes_and_comments_line(
    ln: str,
    in_quote: str,
    var_name: str,
) -> Tuple[str, str, bool]:
    """Mask quoted spans and unquoted comments on one script line while tracking cross-line quotes and ${VAR:=...}."""
    out: List[str] = []
    q = in_quote
    i = 0
    n = len(ln)
    param_assign_re = re.compile(r"\$\{" + re.escape(var_name) + r":?=")
    saw_param_assign = False
    while i < n:
        ch = ln[i]
        if q == "'":
            if ch == "'":
                q = ""
                out.append("Q")
            i += 1
            continue
        if q == '"':
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == "$" and param_assign_re.match(ln, i):
                saw_param_assign = True
            if ch == '"':
                q = ""
                out.append("Q")
            i += 1
            continue
        if ch == "\\" and i + 1 < n:
            out.append("E")
            i += 2
            continue
        if ch in ("'", '"'):
            q = ch
            out.append("Q")
            i += 1
            continue
        if ch == "#" and (i == 0 or ln[i - 1] in (" ", "\t", ";", "&", "|", "(", ")")):
            break
        if ch == "$" and param_assign_re.match(ln, i):
            saw_param_assign = True
        out.append(ch)
        i += 1
    return "".join(out), q, saw_param_assign


def _find_unquoted_bash_heredocs_ex(ln: str) -> List[Tuple[bool, str, bool]]:
    """Extract ordered (strip_tabs, delimiter, delimiter_was_quoted) triples for real unquoted Bash heredocs on one line."""
    heredocs: List[Tuple[bool, str, bool]] = []
    q = ""
    arith_depth = 0
    i = 0
    n = len(ln)
    while i < n:
        ch = ln[i]
        if q == "'":
            if ch == "'":
                q = ""
            i += 1
            continue
        if q == '"':
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                q = ""
            i += 1
            continue
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if ch in ("'", '"'):
            q = ch
            i += 1
            continue
        if ch == "#" and (i == 0 or ln[i - 1] in (" ", "\t", ";", "&", "|", "(", ")")):
            break
        if ln[i : i + 2] == "((":
            arith_depth += 1
            i += 2
            continue
        if arith_depth > 0 and ln[i : i + 2] == "))":
            arith_depth -= 1
            i += 2
            continue
        if arith_depth == 0 and ln[i : i + 2] == "<<":
            if (i > 0 and ln[i - 1] == "<") or (i + 2 < n and ln[i + 2] == "<"):
                while i < n and ln[i] == "<":
                    i += 1
                continue
            j = i + 2
            strip_tabs = False
            if j < n and ln[j] == "-":
                strip_tabs = True
                j += 1
            while j < n and ln[j] in (" ", "\t"):
                j += 1
            delim_chars: List[str] = []
            dq = ""
            was_quoted = False
            while j < n:
                c = ln[j]
                if dq == "'":
                    if c == "'":
                        dq = ""
                    else:
                        delim_chars.append(c)
                    j += 1
                    continue
                if dq == '"':
                    if c == '"':
                        dq = ""
                        j += 1
                        continue
                    if c == "\\" and j + 1 < n and ln[j + 1] in ('"', "\\", "$", "`"):
                        delim_chars.append(ln[j + 1])
                        j += 2
                        continue
                    delim_chars.append(c)
                    j += 1
                    continue
                if c in (" ", "\t", "\r", ";", "&", "|", "(", ")", "<", ">"):
                    break
                if c in ("'", '"'):
                    was_quoted = True
                    dq = c
                    j += 1
                    continue
                if c == "\\" and j + 1 < n:
                    was_quoted = True
                    delim_chars.append(ln[j + 1])
                    j += 2
                    continue
                delim_chars.append(c)
                j += 1
            if delim_chars and dq == "":
                heredocs.append((strip_tabs, "".join(delim_chars), was_quoted))
            i = j
            continue
        i += 1
    return heredocs


def _find_unquoted_bash_heredocs(ln: str) -> List[Tuple[bool, str]]:
    return [(st, dl) for st, dl, _ in _find_unquoted_bash_heredocs_ex(ln)]


def _detect_noncanonical_builtin_var_mutation(script_text: str, var_name: str) -> Optional[str]:
    """Detect export/declare/typeset/readonly/local/eval/let/unset/printf/read mutations of var_name even when quoted."""
    folded = _fold_bash_continuations_and_strip_comments(script_text)
    s, _ = _strip_bash_heredoc_bodies_with_subscripts(folded)
    cmds: List[List[Tuple[str, str, bool]]] = []
    cur: List[Tuple[str, str, bool]] = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch in (" ", "\t", "\r"):
            i += 1
            continue
        if ch in ("\n", ";", "(", ")"):
            if cur:
                cmds.append(cur)
                cur = []
            i += 1
            continue
        if ch == "|":
            if cur:
                cmds.append(cur)
                cur = []
            i += 2 if (i + 1 < n and s[i + 1] in ("|", "&")) else 1
            continue
        if ch == "&" and not (i + 1 < n and s[i + 1] == ">"):
            if cur:
                cmds.append(cur)
                cur = []
            i += 2 if (i + 1 < n and s[i + 1] == "&") else 1
            continue
        m_red = _BASH_REDIR_OP_RE.match(s[i:])
        if m_red:
            i += m_red.end()
            while i < n and s[i] in (" ", "\t"):
                i += 1
            if i < n and s[i] not in ("\r", "\n", ";", "&", "|", "(", ")"):
                i, _, _ = _consume_shell_word_span(s, i)
            continue
        next_i, w_txt, had_q = _consume_shell_word_span(s, i)
        if next_i <= i:
            i += 1
            continue
        cur.append((w_txt, s[i:next_i], had_q))
        i = next_i
    if cur:
        cmds.append(cur)

    kw_skip = {"if", "then", "elif", "else", "do", "while", "until", "!", "{", "}"}
    decl_builtins = {"export", "declare", "typeset", "readonly", "local"}
    var_idx_re = re.compile(r"^" + re.escape(var_name) + r"(?:\[.*\])?(?:\+?=|$)")
    for c_words in cmds:
        idx = 0
        while idx < len(c_words):
            w_txt, raw_w, had_q = c_words[idx]
            if not had_q and w_txt in kw_skip:
                idx += 1
                continue
            if _BASH_UNQUOTED_ASSIGN_PREFIX_RE.match(raw_w):
                idx += 1
                continue
            bname = pathlib.Path(w_txt).name
            if bname in ("builtin", "command"):
                idx += 1
                while idx < len(c_words) and c_words[idx][0].startswith("-") and c_words[idx][0] != "--":
                    if "v" in c_words[idx][0][1:] or "V" in c_words[idx][0][1:]:
                        idx = len(c_words)
                        break
                    idx += 1
                if idx < len(c_words) and c_words[idx][0] == "--":
                    idx += 1
                continue
            break
        if idx >= len(c_words):
            continue
        cmd_name = pathlib.Path(c_words[idx][0]).name
        args_w = [x[0] for x in c_words[idx + 1 :]]
        if cmd_name in decl_builtins:
            for aw in args_w:
                if var_idx_re.match(aw):
                    return f"Non-canonical {cmd_name} mutation of {var_name} detected"
        elif cmd_name in ("eval", "let"):
            joined_a = " ".join(args_w)
            if re.search(r"(?<![A-Za-z0-9_])" + re.escape(var_name) + r"(?![A-Za-z0-9_])", joined_a):
                return f"Non-canonical {cmd_name} mutation of {var_name} detected"
        elif cmd_name == "unset":
            for aw in args_w:
                if aw == var_name or aw.startswith(var_name + "["):
                    return f"Non-canonical unset of {var_name} detected"
        elif cmd_name == "printf":
            for ai, aw in enumerate(args_w):
                if aw == "--":
                    break
                if aw == "-v" and ai + 1 < len(args_w) and (
                    args_w[ai + 1] == var_name or args_w[ai + 1].startswith(var_name + "[")
                ):
                    return f"Non-canonical indirect assignment to {var_name} detected"
                if aw.startswith("-") and not aw.startswith("--") and "v" in aw[1:]:
                    v_pos = aw.find("v", 1)
                    attached = aw[v_pos + 1 :]
                    if attached:
                        if attached == var_name or attached.startswith(var_name + "["):
                            return f"Non-canonical indirect assignment to {var_name} detected"
                    elif ai + 1 < len(args_w) and (
                        args_w[ai + 1] == var_name or args_w[ai + 1].startswith(var_name + "[")
                    ):
                        return f"Non-canonical indirect assignment to {var_name} detected"
        elif cmd_name in ("read", "mapfile", "readarray"):
            for aw in args_w:
                if aw == var_name or aw.startswith(var_name + "["):
                    return f"Non-canonical indirect assignment to {var_name} detected"
    return None


def _fold_bash_logical_lines_preserving_heredocs(script_text: str) -> List[Tuple[str, bool]]:
    """Join Bash backslash-newline continuations outside single quotes and heredoc bodies, returning `(logical_line, had_continuation)`."""
    raw_lines = script_text.split("\n")
    logical_out: List[Tuple[str, bool]] = []
    in_q = ""
    hd_q: List[Tuple[bool, str]] = []
    idx = 0
    total = len(raw_lines)
    while idx < total:
        ln = raw_lines[idx]
        if hd_q:
            strip_t, h_delim = hd_q[0]
            chk = ln.lstrip("\t") if strip_t else ln
            if chk.rstrip("\r") == h_delim:
                hd_q.pop(0)
            logical_out.append((ln, False))
            idx += 1
            continue
        buf: List[str] = []
        had_cont = False
        was_in_q = bool(in_q)
        while True:
            cur_ln = raw_lines[idx]
            i = 0
            n = len(cur_ln)
            cont_here = False
            while i < n:
                ch = cur_ln[i]
                if in_q == "'":
                    if ch == "'":
                        in_q = ""
                    i += 1
                    continue
                if in_q == '"':
                    if ch == "\\":
                        if i + 1 == n and idx + 1 < total:
                            buf.append(cur_ln[:i])
                            cont_here = True
                            break
                        if i + 2 == n and cur_ln[i + 1] == "\r" and idx + 1 < total:
                            buf.append(cur_ln[:i])
                            cont_here = True
                            break
                        i += 2
                        continue
                    if ch == '"':
                        in_q = ""
                    i += 1
                    continue
                if ch == "#" and (i == 0 or cur_ln[i - 1] in (" ", "\t", ";", "&", "|", "(", ")")):
                    break
                if ch == "\\":
                    if i + 1 == n and idx + 1 < total:
                        buf.append(cur_ln[:i])
                        cont_here = True
                        break
                    if i + 2 == n and cur_ln[i + 1] == "\r" and idx + 1 < total:
                        buf.append(cur_ln[:i])
                        cont_here = True
                        break
                    i += 2
                    continue
                if ch in ("'", '"'):
                    in_q = ch
                i += 1
            if cont_here:
                had_cont = True
                idx += 1
                continue
            buf.append(cur_ln)
            break
        full_ln = "".join(buf)
        if not was_in_q and in_q == "":
            hd_q.extend(_find_unquoted_bash_heredocs(full_ln))
        logical_out.append((full_ln, had_cont))
        idx += 1
    return logical_out


def inspect_bash_var_assignments(
    script_text: str,
    var_name: str,
    allow_empty: bool = False,
) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    if "\x00" in script_text:
        return None, None, f"Embedded NUL byte in script affecting {var_name}"
    any_assign_re = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(var_name) + r"\+?=")
    idx_assign_re = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(var_name) + r"\[[^\n\r]*\]\+?=")
    unset_re = re.compile(r"(?:^|[;&|()\s])unset[ \t]+[^;&|\n\r]*\b" + re.escape(var_name) + r"\b")
    printf_v_re = re.compile(r"(?:^|[;&|()\s])printf[ \t]+[^;&|\n\r]*-v[ \t]*" + re.escape(var_name) + r"(?:\[|\b)")
    read_var_re = re.compile(r"(?:^|[;&|()\s])(?:read|mapfile|readarray)[ \t]+(?:-[A-Za-z0-9]+[ \t]+)*" + re.escape(var_name) + r"(?:\[|$|[ \t;&|)])")
    placeholder_re = re.compile(
        r"^" + re.escape(var_name) + r'="<Initializer Agent [^"\n\r]*>"(?:[ \t]+#[^\n\r]*)?[ \t]*$'
    )
    cand_lines: List[str] = []
    in_quote = ""
    heredoc_queue: List[Tuple[bool, str]] = []

    for ln, had_cont in _fold_bash_logical_lines_preserving_heredocs(script_text):
        if heredoc_queue:
            strip_t, h_delim = heredoc_queue[0]
            chk = ln.lstrip("\t") if strip_t else ln
            if chk.rstrip("\r") == h_delim:
                heredoc_queue.pop(0)
            continue
        was_in_quote = bool(in_quote)
        masked, in_quote, saw_param_assign = _mask_bash_quotes_and_comments_line(ln, in_quote, var_name)
        if saw_param_assign:
            return None, None, f"Non-canonical parameter default mutation of {var_name} detected"
        if not was_in_quote and in_quote == "":
            heredoc_queue.extend(_find_unquoted_bash_heredocs(ln))
        if idx_assign_re.search(masked):
            return None, None, f"Non-canonical indexed assignment to {var_name} detected"
        if unset_re.search(masked):
            return None, None, f"Non-canonical unset of {var_name} detected"
        if printf_v_re.search(masked) or read_var_re.search(masked):
            return None, None, f"Non-canonical indirect assignment to {var_name} detected"
        assign_hits = list(any_assign_re.finditer(masked))
        if assign_hits:
            if had_cont or len(assign_hits) > 1 or was_in_quote or in_quote != "":
                return None, None, f"{var_name} assignment could not be parsed canonically"
            cand_lines.append(ln)

    if heredoc_queue:
        return None, None, f"Unclosed heredoc ({heredoc_queue[0][1]!r}) in script affecting {var_name}"
    if in_quote != "":
        return None, None, f"Unclosed quote in script affecting {var_name}"
    builtin_mut_err = _detect_noncanonical_builtin_var_mutation(script_text, var_name)
    if builtin_mut_err is not None:
        return None, None, builtin_mut_err

    if not cand_lines:
        return None, None, None
    if len(cand_lines) == 1 and placeholder_re.match(cand_lines[0]):
        return None, None, None
    if len(cand_lines) > 1:
        return None, None, f"Ambiguous multiple {var_name}=... assignments ({len(cand_lines)} found)"
    ln = cand_lines[0]
    if "\r" in ln:
        return None, None, f"{var_name} assignment contains CR/CRLF byte and could not be parsed canonically"
    pat = re.compile(
        r"^("
        + re.escape(var_name)
        + r"""=(?:"((?:\\[^\n\r]|[^"\\\n\r])*)"|'([^'\n\r]*)'|([^\s"'#;|&()<>]*)))(?:[ \t]+#[^\n\r]*)?[ \t]*$"""
    )
    m = pat.match(ln)
    if not m:
        return None, None, f"{var_name} assignment could not be parsed canonically"
    raw_assign = m.group(1)
    if m.group(2) is not None:
        val = unescape_bash_double_quoted(m.group(2))
    elif m.group(3) is not None:
        val = m.group(3)
    else:
        val = m.group(4) or ""
    if allow_empty:
        if val != "" and val.strip() == "":
            return None, None, f"Existing {var_name} cannot be whitespace-only"
    elif val.strip() == "":
        return None, None, f"Existing {var_name} is empty"
    return raw_assign, val, None


_YAML_DBL_ESCAPE_MAP: Dict[str, str] = {
    "0": "\x00",
    "a": "\x07",
    "b": "\x08",
    "t": "\t",
    "\t": "\t",
    "n": "\n",
    "v": "\x0b",
    "f": "\x0c",
    "r": "\r",
    "e": "\x1b",
    " ": " ",
    '"': '"',
    "/": "/",
    "\\": "\\",
    "N": "\x85",
    "_": "\xa0",
    "L": "\u2028",
    "P": "\u2029",
}


def _unescape_yaml_double_quoted_inner(inner: str) -> Optional[str]:
    out: List[str] = []
    i = 0
    n = len(inner)
    while i < n:
        ch = inner[i]
        if ch == "\\":
            if i + 1 >= n:
                return None
            nxt = inner[i + 1]
            if nxt == "\n":
                i += 2
                while i < n and inner[i] in (" ", "\t"):
                    i += 1
                continue
            if nxt == "\r":
                i += 3 if (i + 2 < n and inner[i + 2] == "\n") else 2
                while i < n and inner[i] in (" ", "\t"):
                    i += 1
                continue
            if nxt in _YAML_DBL_ESCAPE_MAP:
                out.append(_YAML_DBL_ESCAPE_MAP[nxt])
                i += 2
                continue
            if nxt in ("x", "u", "U"):
                hlen = 2 if nxt == "x" else (4 if nxt == "u" else 8)
                hstr = inner[i + 2 : i + 2 + hlen]
                if len(hstr) != hlen or not re.fullmatch(r"[0-9A-Fa-f]+", hstr):
                    return None
                cp = int(hstr, 16)
                if cp > 0x10FFFF or 0xD800 <= cp <= 0xDFFF:
                    return None
                out.append(chr(cp))
                i += 2 + hlen
                continue
            return None
        if ch == "\n":
            j = i + 1
            empty_breaks = 0
            while j < n:
                while j < n and inner[j] in (" ", "\t"):
                    j += 1
                if j < n and inner[j] == "\n":
                    empty_breaks += 1
                    j += 1
                else:
                    break
            while out and out[-1] in (" ", "\t"):
                out.pop()
            out.append("\n" * empty_breaks if empty_breaks > 0 else " ")
            i = j
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _fold_yaml_multiline_flow_text(lines_seg: List[str]) -> str:
    if not lines_seg:
        return ""
    out: List[str] = [lines_seg[0].rstrip(" \t")]
    empty_run = 0
    for seg in lines_seg[1:]:
        st = seg.strip(" \t")
        if st == "":
            empty_run += 1
        else:
            out.append(("\n" * empty_run if empty_run > 0 else " ") + st)
            empty_run = 0
    return "".join(out)


def _strip_yaml_line_comment(raw_line: str) -> str:
    q = ""
    in_plain = False
    i = 0
    n = len(raw_line)
    while i < n:
        ch = raw_line[i]
        if q:
            if q == '"' and ch == "\\" and i + 1 < n:
                i += 2
                continue
            if q == "'" and ch == "'" and i + 1 < n and raw_line[i + 1] == "'":
                i += 2
                continue
            if ch == q:
                q = ""
                in_plain = False
            i += 1
            continue
        if ch == "#" and (i == 0 or raw_line[i - 1] in (" ", "\t")):
            return raw_line[:i].rstrip()
        if ch in (" ", "\t", "\r", "\n"):
            i += 1
            continue
        if ch in ('"', "'") and not in_plain:
            q = ch
            i += 1
            continue
        if ch in (",", "[", "]", "{", "}"):
            in_plain = False
            i += 1
            continue
        if ch in ("-", "?") and not in_plain and (i + 1 >= n or raw_line[i + 1] in (" ", "\t", "\r", "\n")):
            i += 1
            continue
        if ch == ":" and (not in_plain or i + 1 >= n or raw_line[i + 1] in (" ", "\t", "\r", "\n", ",", "[", "]", "{", "}")):
            in_plain = False
            i += 1
            continue
        in_plain = True
        i += 1
    return raw_line.rstrip()


def _strip_yaml_inline_comment_and_quotes(raw_val: str) -> str:
    s = raw_val.strip()
    if not s:
        return ""
    if s[0] in ('"', "'"):
        q = s[0]
        i = 1
        inner_chars: List[str] = []
        while i < len(s):
            if q == '"' and s[i] == "\\" and i + 1 < len(s):
                inner_chars.append(s[i])
                inner_chars.append(s[i + 1])
                i += 2
                continue
            if s[i] == q:
                if q == "'" and i + 1 < len(s) and s[i + 1] == "'":
                    inner_chars.append("'")
                    i += 2
                    continue
                tail = s[i + 1 :].strip()
                if tail and not tail.startswith("#"):
                    return ""
                raw_inner = "".join(inner_chars)
                if q == '"':
                    dec = _unescape_yaml_double_quoted_inner(raw_inner)
                    return dec.strip() if dec is not None else ""
                lines_sq = raw_inner.split("\n")
                return _fold_yaml_multiline_flow_text(lines_sq).strip()
            inner_chars.append(s[i])
            i += 1
        return ""
    s = _fold_yaml_multiline_flow_text([_strip_yaml_line_comment(ln_s) for ln_s in s.split("\n")]).strip()
    return s


def _yaml_line_indent(raw_ln: str) -> int:
    return len(raw_ln[: len(raw_ln) - len(raw_ln.lstrip())].expandtabs(2))


def _consume_yaml_scalar(
    raw_lines: List[str],
    start_idx: int,
    parent_ind: int,
    first_rest_raw: str,
) -> Tuple[str, int]:
    """Consume a YAML scalar (block |/>, quoted '...' / \"...\" single or multiline, wrapped next-line, or multiline plain)."""
    n = len(raw_lines)
    first_no_cmt = _strip_yaml_line_comment(first_rest_raw).strip()

    if first_no_cmt == "":
        j = start_idx + 1
        while j < n:
            rln = raw_lines[j]
            if not rln.strip() or rln.lstrip().startswith("#"):
                j += 1
                continue
            j_ind = _yaml_line_indent(rln)
            if j_ind <= parent_ind:
                return "", j
            j_str = rln.strip()
            if j_str.startswith(("[", "{")) or j_str == "-" or j_str.startswith(("- ", "-\t")):
                return "", j
            if re.match(r"""^(?:'[^']+'|"[^"]+"|[A-Za-z0-9_.-]+)\s*:(?:\s|$)""", _strip_yaml_line_comment(j_str)):
                return "", j
            return _consume_yaml_scalar(raw_lines, j, parent_ind, j_str)
        return "", n

    m_blk = re.match(r"^([|>])([+-]?|[1-9][+-]?|[+-][1-9])(?:\s+#.*)?$", first_rest_raw.strip())
    if m_blk:
        style = m_blk.group(1)
        mods = m_blk.group(2)
        chomp = "+" if "+" in mods else ("-" if "-" in mods else "")
        exp_digits = [c for c in mods if c.isdigit()]
        explicit_ind = (parent_ind + int(exp_digits[0])) if exp_digits else None
        blk_lines: List[str] = []
        j = start_idx + 1
        content_ind: Optional[int] = explicit_ind
        while j < n:
            rln = raw_lines[j]
            exp_rln = rln.expandtabs(2)
            if exp_rln.strip() == "":
                blk_lines.append(exp_rln)
                j += 1
                continue
            l_ind = len(exp_rln) - len(exp_rln.lstrip(" "))
            if l_ind <= parent_ind:
                break
            if content_ind is None:
                content_ind = l_ind
            if l_ind < content_ind:
                break
            blk_lines.append(exp_rln)
            j += 1
        if content_ind is None:
            return "", j
        stripped_blk = [ln[content_ind:] if len(ln) >= content_ind else "" for ln in blk_lines]
        trail_empty = 0
        while stripped_blk and stripped_blk[-1] == "":
            stripped_blk.pop()
            trail_empty += 1
        if style == "|":
            body = "\n".join(stripped_blk)
        else:
            folded_parts: List[str] = []
            idx_b = 0
            while idx_b < len(stripped_blk):
                cur_b = stripped_blk[idx_b]
                if cur_b == "" or cur_b.startswith((" ", "\t")):
                    folded_parts.append(cur_b)
                    idx_b += 1
                    continue
                para = [cur_b]
                idx_b += 1
                while idx_b < len(stripped_blk) and stripped_blk[idx_b] != "" and not stripped_blk[idx_b].startswith((" ", "\t")):
                    para.append(stripped_blk[idx_b])
                    idx_b += 1
                folded_parts.append(" ".join(para))
            body = "\n".join(folded_parts)
        if not body and trail_empty == 0:
            return "", j
        if chomp == "-":
            return body, j
        if chomp == "+":
            return body + ("\n" * (1 + trail_empty)), j
        return (body + "\n") if body else "", j

    s_lead = first_rest_raw.lstrip()
    if s_lead and s_lead[0] in ('"', "'"):
        q = s_lead[0]
        acc = s_lead[1:]
        j = start_idx
        while True:
            i = 0
            while i < len(acc):
                if q == '"' and acc[i] == "\\" and i + 1 < len(acc):
                    i += 2
                    continue
                if acc[i] == q:
                    if q == "'" and i + 1 < len(acc) and acc[i + 1] == "'":
                        i += 2
                        continue
                    tail = acc[i + 1 :].strip()
                    if tail and not tail.startswith("#"):
                        return "", j + 1
                    raw_inner = acc[:i]
                    if q == '"':
                        dec = _unescape_yaml_double_quoted_inner(raw_inner)
                        return (dec if dec is not None else ""), j + 1
                    raw_sq = raw_inner.replace("''", "'")
                    return _fold_yaml_multiline_flow_text(raw_sq.split("\n")), j + 1
                i += 1
            if q == '"' and acc.endswith("\\"):
                pass
            j += 1
            if j >= n:
                return "", n
            nxt_raw = raw_lines[j]
            if nxt_raw.strip() != "" and _yaml_line_indent(nxt_raw) <= parent_ind:
                return "", j
            acc += "\n" + nxt_raw

    if first_no_cmt in ("~", "null"):
        return "", start_idx + 1

    plain_parts: List[str] = [first_no_cmt]
    j = start_idx + 1
    while j < n:
        rln = raw_lines[j]
        if rln.lstrip().startswith("#"):
            j += 1
            continue
        if rln.strip() == "":
            peek = j + 1
            while peek < n and (raw_lines[peek].strip() == "" or raw_lines[peek].lstrip().startswith("#")):
                peek += 1
            if peek >= n or _yaml_line_indent(raw_lines[peek]) <= parent_ind:
                break
            pk_clean = _strip_yaml_line_comment(raw_lines[peek]).strip()
            if pk_clean == "-" or pk_clean.startswith(("- ", "-\t")) or re.match(
                r"""^(?:'[^']+'|"[^"]+"|[A-Za-z0-9_.-]+)\s*:(?:\s|$)""", pk_clean
            ):
                break
            plain_parts.append("")
            j += 1
            continue
        if _yaml_line_indent(rln) <= parent_ind:
            break
        cln = _strip_yaml_line_comment(rln).strip()
        if not cln:
            j += 1
            continue
        if cln == "-" or cln.startswith(("- ", "-\t")) or re.match(
            r"""^(?:'[^']+'|"[^"]+"|[A-Za-z0-9_.-]+)\s*:(?:\s|$)""", cln
        ):
            break
        plain_parts.append(cln)
        j += 1
    return _fold_yaml_multiline_flow_text(plain_parts).strip(), j


def _split_yaml_top_level(inner: str, sep: str = ",") -> List[str]:
    parts: List[str] = []
    cur: List[str] = []
    q = ""
    in_plain = False
    b_depth = 0
    c_depth = 0
    i = 0
    n = len(inner)
    while i < n:
        ch = inner[i]
        if q:
            if q == '"' and ch == "\\" and i + 1 < n:
                cur.append(ch)
                cur.append(inner[i + 1])
                i += 2
                continue
            if q == "'" and ch == "'" and i + 1 < n and inner[i + 1] == "'":
                cur.append("''")
                i += 2
                continue
            if ch == q:
                q = ""
                in_plain = False
            cur.append(ch)
            i += 1
            continue
        if ch == sep and b_depth == 0 and c_depth == 0 and (
            sep != ":" or not in_plain or i + 1 >= n or inner[i + 1] in (" ", "\t", "\r", "\n", ",", "[", "]", "{", "}")
        ):
            parts.append("".join(cur))
            cur = []
            in_plain = False
            i += 1
            continue
        if ch in ('"', "'") and not in_plain:
            q = ch
            cur.append(ch)
        elif ch == "[":
            b_depth += 1
            in_plain = False
            cur.append(ch)
        elif ch == "]":
            b_depth -= 1
            in_plain = False
            cur.append(ch)
        elif ch == "{":
            c_depth += 1
            in_plain = False
            cur.append(ch)
        elif ch == "}":
            c_depth -= 1
            in_plain = False
            cur.append(ch)
        elif ch == ",":
            in_plain = False
            cur.append(ch)
        elif ch == ":" and (not in_plain or i + 1 >= n or inner[i + 1] in (" ", "\t", "\r", "\n", ",", "[", "]", "{", "}")):
            in_plain = False
            cur.append(ch)
        else:
            if ch not in (" ", "\t", "\r", "\n"):
                in_plain = True
            cur.append(ch)
        i += 1
    parts.append("".join(cur))
    return parts


def _strip_yaml_node_props(raw_val: str) -> Tuple[Optional[str], str]:
    """Strip leading YAML 1.2 node properties (`&anchor` and `!<tag>`) from a value expression."""
    s = raw_val.lstrip()
    anchor_name: Optional[str] = None
    for _ in range(2):
        if s.startswith("&"):
            m_a = re.match(r"^&([^\s,\[\]\{\}]+)(?:[ \t]+(.*))?$", s, flags=re.S)
            if not m_a:
                break
            anchor_name = m_a.group(1)
            s = (m_a.group(2) or "").lstrip()
        elif s.startswith("!") and not s.startswith("!="):
            m_t = re.match(r"^!(?:![A-Za-z0-9_-]+|<[^>]+>|[A-Za-z0-9_.-]*)(?:[ \t]+(.*))?$", s, flags=re.S)
            if not m_t:
                break
            s = (m_t.group(1) or "").lstrip()
        else:
            break
    return anchor_name, s


def _extract_yaml_alias_name(raw_val: str) -> Optional[str]:
    s = _strip_yaml_line_comment(raw_val).strip()
    if s.startswith("*"):
        m_al = re.match(r"^\*([^\s,\[\]\{\}#]+)$", s)
        if m_al:
            return m_al.group(1)
    return None


def _split_yaml_flow_seq(inner: str, anchors: Optional[Dict[str, object]] = None) -> List[str]:
    items: List[str] = []
    for raw_part in _split_yaml_top_level(inner, ","):
        p_strip = raw_part.strip()
        if not p_strip:
            continue
        al_nm = _extract_yaml_alias_name(p_strip)
        if al_nm and anchors is not None and al_nm in anchors:
            av = anchors[al_nm]
            if isinstance(av, list):
                items.extend(str(x) for x in av if str(x))
                continue
            if isinstance(av, str) and av:
                items.append(av)
                continue
        anch_nm, rest_part = _strip_yaml_node_props(p_strip)
        tok = _strip_yaml_inline_comment_and_quotes(rest_part)
        if anch_nm and anchors is not None and tok:
            anchors[anch_nm] = tok
        if tok:
            items.append(tok)
    return items


def _consume_balanced_yaml_flow(
    lines: List[str],
    start_idx: int,
    first_rest: str,
    open_ch: str,
    close_ch: str,
) -> Tuple[Optional[str], int]:
    buf: List[str] = []
    q = ""
    in_plain = False
    depth = 0
    started = False
    idx = start_idx
    n = len(lines)
    while idx < n:
        seg = first_rest if idx == start_idx else lines[idx]
        i = 0
        while i < len(seg):
            ch = seg[i]
            if q:
                if q == '"' and ch == "\\" and i + 1 < len(seg):
                    buf.append(ch)
                    buf.append(seg[i + 1])
                    i += 2
                    continue
                if q == "'" and ch == "'" and i + 1 < len(seg) and seg[i + 1] == "'":
                    buf.append("''")
                    i += 2
                    continue
                if ch == q:
                    q = ""
                    in_plain = False
                buf.append(ch)
                i += 1
                continue
            if ch == "#" and (i == 0 or seg[i - 1] in (" ", "\t")):
                break
            if ch in ('"', "'") and not in_plain:
                q = ch
                if started:
                    buf.append(ch)
            elif ch == open_ch:
                depth += 1
                started = True
                in_plain = False
                if depth > 1:
                    buf.append(ch)
            elif ch == close_ch:
                depth -= 1
                in_plain = False
                if depth < 0:
                    return None, n
                if depth == 0 and started:
                    trailing = _strip_yaml_line_comment(seg[i + 1 :]).strip()
                    if trailing:
                        return None, n
                    return "".join(buf), idx + 1
                buf.append(ch)
            elif ch in (",", "[", "]", "{", "}"):
                in_plain = False
                if started:
                    buf.append(ch)
            elif ch == ":" and (not in_plain or i + 1 >= len(seg) or seg[i + 1] in (" ", "\t", "\r", "\n", ",", "[", "]", "{", "}")):
                in_plain = False
                if started:
                    buf.append(ch)
            else:
                if ch not in (" ", "\t", "\r", "\n"):
                    in_plain = True
                if started:
                    buf.append(ch)
            i += 1
        if started:
            buf.append("\n")
        idx += 1
    return None, n


def _parse_yaml_flow_map_entries(flow_inner: str) -> Optional[List[Tuple[str, str]]]:
    entries: List[Tuple[str, str]] = []
    for entry in _split_yaml_top_level(flow_inner, ","):
        s = _strip_yaml_line_comment(entry).strip()
        if not s:
            continue
        parts = _split_yaml_top_level(s, ":")
        if len(parts) < 2:
            _, s_clean = _strip_yaml_node_props(s)
            key = _strip_yaml_inline_comment_and_quotes(s_clean)
            if not key or any(c in key for c in ("{", "}", "[", "]")):
                return None
            entries.append((key, "~"))
            continue
        raw_k = parts[0].strip()
        val_raw = ":".join(parts[1:]).strip()
        _, raw_k_clean = _strip_yaml_node_props(raw_k)
        key = _strip_yaml_inline_comment_and_quotes(raw_k_clean)
        if not key:
            return None
        entries.append((key, val_raw))
    return entries


def _parse_flow_map_push_filters(
    flow_inner: str,
    anchors: Optional[Dict[str, object]] = None,
) -> Tuple[bool, bool, bool, bool, List[str], List[str]]:
    saw_tags = False
    saw_ignore = False
    saw_branches = False
    tag_pats: List[str] = []
    ignore_pats: List[str] = []
    parsed_entries = _parse_yaml_flow_map_entries(flow_inner)
    if parsed_entries is None:
        return False, False, False, False, [], []
    for key, val_raw_orig in parsed_entries:
        if key == "<<":
            al_m = _extract_yaml_alias_name(val_raw_orig)
            if al_m and anchors and isinstance(anchors.get(al_m), dict):
                for mk, mv in anchors[al_m].items():  # type: ignore[union-attr]
                    if mk in ("branches", "branches-ignore"):
                        saw_branches = True
                    elif mk == "tags" and isinstance(mv, list):
                        saw_tags = True
                        tag_pats.extend(str(x) for x in mv)
                    elif mk == "tags-ignore" and isinstance(mv, list):
                        saw_ignore = True
                        ignore_pats.extend(str(x) for x in mv)
            continue
        if key in ("branches", "branches-ignore"):
            saw_branches = True
            continue
        if key not in ("tags", "tags-ignore"):
            continue
        if key == "tags":
            saw_tags = True
            dest = tag_pats
        else:
            saw_ignore = True
            dest = ignore_pats
        al_nm = _extract_yaml_alias_name(val_raw_orig)
        if al_nm and anchors is not None and al_nm in anchors:
            av = anchors[al_nm]
            if isinstance(av, list):
                dest.extend(str(x) for x in av if str(x))
                continue
            if isinstance(av, str) and av:
                dest.append(av)
                continue
        anch_nm, val_raw = _strip_yaml_node_props(val_raw_orig)
        if val_raw.startswith("["):
            inner_seq, _ = _consume_balanced_yaml_flow([val_raw], 0, val_raw, "[", "]")
            if inner_seq is None:
                return False, False, False, False, [], []
            seq_vals = _split_yaml_flow_seq(inner_seq, anchors)
            if anch_nm and anchors is not None:
                anchors[anch_nm] = list(seq_vals)
            dest.extend(seq_vals)
        elif val_raw and val_raw not in ("~", "null"):
            tok = _strip_yaml_inline_comment_and_quotes(val_raw)
            if anch_nm and anchors is not None and tok:
                anchors[anch_nm] = tok
            if tok:
                dest.append(tok)
    if saw_tags and saw_ignore:
        return False, False, False, False, [], []
    if saw_tags or saw_ignore:
        return True, False, saw_tags, saw_ignore, tag_pats, ignore_pats
    if saw_branches:
        return False, False, False, False, [], []
    return True, True, False, False, [], []


def _parse_on_flow_map(
    on_inner: str,
    anchors: Optional[Dict[str, object]] = None,
) -> Tuple[bool, bool, bool, bool, List[str], List[str]]:
    parsed_entries = _parse_yaml_flow_map_entries(on_inner)
    if parsed_entries is None:
        return False, False, False, False, [], []
    for key, p_val_orig in parsed_entries:
        if key == "push":
            al_nm = _extract_yaml_alias_name(p_val_orig)
            if al_nm and anchors is not None and al_nm in anchors:
                av = anchors[al_nm]
                if av in ("", "~", "null"):
                    return True, True, False, False, [], []
                if isinstance(av, str) and av.startswith("{"):
                    p_inner, _ = _consume_balanced_yaml_flow([av], 0, av, "{", "}")
                    return _parse_flow_map_push_filters(p_inner, anchors) if p_inner is not None else (False, False, False, False, [], [])
            _, p_val = _strip_yaml_node_props(p_val_orig)
            if p_val in ("", "~", "null"):
                return True, True, False, False, [], []
            if p_val.startswith("{"):
                p_inner, _ = _consume_balanced_yaml_flow([p_val], 0, p_val, "{", "}")
                if p_inner is None:
                    return False, False, False, False, [], []
                return _parse_flow_map_push_filters(p_inner, anchors)
            return False, False, False, False, [], []
    return False, False, False, False, [], []


def _match_yaml_key_line(clean_str: str) -> Optional[Tuple[str, str]]:
    s = clean_str.strip()
    if not s or s == "-" or s.startswith(("- ", "-\t", "{", "[")):
        return None
    if s[0] in ('"', "'"):
        q = s[0]
        i = 1
        while i < len(s):
            if q == '"' and s[i] == "\\" and i + 1 < len(s):
                i += 2
                continue
            if s[i] == q:
                if q == "'" and i + 1 < len(s) and s[i + 1] == "'":
                    i += 2
                    continue
                after_q = s[i + 1 :].lstrip()
                if not after_q.startswith(":"):
                    return None
                rest = after_q[1:]
                if rest and not rest[0].isspace():
                    return None
                key = _strip_yaml_inline_comment_and_quotes(s[: i + 1])
                return (key, rest.strip()) if key else None
            i += 1
        return None
    m = re.match(r"^([A-Za-z0-9_.-]+)\s*:(?:\s+(.*))?$", s)
    if not m:
        return None
    return m.group(1), (m.group(2) or "").strip()


def _raw_after_colon_without_props(raw_line: str, fallback_clean: str) -> str:
    if ":" not in raw_line:
        _, s = _strip_yaml_node_props(fallback_clean)
        return s
    q = ""
    for ci, ch in enumerate(raw_line):
        if q:
            if q == '"' and ch == "\\":
                continue
            if ch == q:
                q = ""
            continue
        if ch in ('"', "'"):
            q = ch
            continue
        if ch == ":" and (ci + 1 >= len(raw_line) or raw_line[ci + 1].isspace()):
            after_c = raw_line[ci + 1 :].strip()
            _, stripped_p = _strip_yaml_node_props(after_c)
            return stripped_p
    _, s = _strip_yaml_node_props(fallback_clean)
    return s


def _collect_yaml_anchors(raw_lines: List[str]) -> Dict[str, object]:
    """Collect YAML anchors (`&name`) for scalars, flow sequences/mappings, and block sequences/mappings outside block scalars."""
    anchors: Dict[str, object] = {}
    n = len(raw_lines)
    idx = 0
    while idx < n:
        rln = raw_lines[idx]
        if not rln.strip() or rln.lstrip().startswith("#"):
            idx += 1
            continue
        ind = _yaml_line_indent(rln)
        cln = _strip_yaml_line_comment(rln).strip()
        if not cln:
            idx += 1
            continue
        val_part = ""
        raw_val_part = ""
        kv = _match_yaml_key_line(cln)
        if kv:
            val_part = kv[1]
            if ":" in rln:
                raw_val_part = rln.split(":", 1)[1].strip()
        elif cln == "-" or cln.startswith(("- ", "-\t")):
            val_part = cln[1:].strip()
            raw_val_part = rln.lstrip()[1:].strip()
        else:
            val_part = cln
            raw_val_part = rln.strip()

        if val_part and (val_part.startswith(("|", ">")) or re.match(r"^[&!][^\s]+[ \t]+[|>]", val_part)):
            anch_b, after_p = _strip_yaml_node_props(val_part)
            if after_p.startswith(("|", ">")):
                _, raw_after_p = _strip_yaml_node_props(raw_val_part)
                sc_val, next_i = _consume_yaml_scalar(raw_lines, idx, ind, raw_after_p)
                if anch_b:
                    anchors[anch_b] = sc_val
                idx = max(idx + 1, next_i)
                continue

        anch_nm, rest_clean = _strip_yaml_node_props(val_part)
        if not anch_nm:
            idx += 1
            continue
        if rest_clean.startswith("["):
            seq_in, next_i = _consume_balanced_yaml_flow(raw_lines, idx, rest_clean, "[", "]")
            if seq_in is not None:
                anchors[anch_nm] = _split_yaml_flow_seq(seq_in, anchors)
                idx = max(idx + 1, next_i)
                continue
        elif rest_clean.startswith("{"):
            fl_in, next_i = _consume_balanced_yaml_flow(raw_lines, idx, rest_clean, "{", "}")
            if fl_in is not None:
                mp: Dict[str, object] = {}
                for ek, ev in _parse_yaml_flow_map_entries(fl_in) or []:
                    _, ev_c = _strip_yaml_node_props(ev)
                    if ev_c.startswith("["):
                        si, _ = _consume_balanced_yaml_flow([ev_c], 0, ev_c, "[", "]")
                        mp[ek] = _split_yaml_flow_seq(si, anchors) if si is not None else []
                    else:
                        mp[ek] = "" if ev_c in ("~", "null") else _strip_yaml_inline_comment_and_quotes(ev_c)
                anchors[anch_nm] = mp
                idx = max(idx + 1, next_i)
                continue
        elif rest_clean:
            _, raw_after_p = _strip_yaml_node_props(raw_val_part)
            sc_v, next_i = _consume_yaml_scalar(raw_lines, idx, ind, raw_after_p)
            anchors[anch_nm] = sc_v.strip()
            idx = max(idx + 1, next_i)
            continue
        else:
            pk = idx + 1
            while pk < n and (not raw_lines[pk].strip() or raw_lines[pk].lstrip().startswith("#")):
                pk += 1
            if pk < n:
                pk_raw = raw_lines[pk]
                pk_ind = _yaml_line_indent(pk_raw)
                pk_clean = _strip_yaml_line_comment(pk_raw).strip()
                if pk_ind > ind or (pk_ind == ind and (pk_clean == "-" or pk_clean.startswith(("- ", "-\t"))) and kv is not None):
                    if pk_clean.startswith("["):
                        seq_in, next_i = _consume_balanced_yaml_flow(raw_lines, pk, pk_clean, "[", "]")
                        if seq_in is not None:
                            anchors[anch_nm] = _split_yaml_flow_seq(seq_in, anchors)
                            idx = max(pk + 1, next_i)
                            continue
                    if pk_clean.startswith("{"):
                        fl_in, next_i = _consume_balanced_yaml_flow(raw_lines, pk, pk_clean, "{", "}")
                        if fl_in is not None:
                            anchors[anch_nm] = "{" + fl_in + "}"
                            idx = max(pk + 1, next_i)
                            continue
                    if pk_clean == "-" or pk_clean.startswith(("- ", "-\t")):
                        seq_items: List[str] = []
                        si_idx = pk
                        seq_base = pk_ind
                        while si_idx < n:
                            sl_r = raw_lines[si_idx]
                            if not sl_r.strip() or sl_r.lstrip().startswith("#"):
                                si_idx += 1
                                continue
                            sl_i = _yaml_line_indent(sl_r)
                            sl_c = _strip_yaml_line_comment(sl_r).strip()
                            sl_dash = sl_c == "-" or sl_c.startswith(("- ", "-\t"))
                            if sl_i < seq_base or (sl_i == seq_base and not sl_dash):
                                break
                            if sl_dash and sl_i == seq_base:
                                raw_it = sl_r.lstrip()[1:].strip()
                                it_al = _extract_yaml_alias_name(raw_it)
                                if it_al and it_al in anchors:
                                    av = anchors[it_al]
                                    if isinstance(av, list):
                                        seq_items.extend(str(x) for x in av)
                                    elif isinstance(av, str) and av:
                                        seq_items.append(av)
                                    si_idx += 1
                                else:
                                    it_anch, raw_it_np = _strip_yaml_node_props(raw_it)
                                    v_it, nx_si = _consume_yaml_scalar(raw_lines, si_idx, sl_i, raw_it_np)
                                    if v_it.strip():
                                        if it_anch:
                                            anchors[it_anch] = v_it.strip()
                                        seq_items.append(v_it.strip())
                                    si_idx = max(si_idx + 1, nx_si)
                            else:
                                si_idx += 1
                        anchors[anch_nm] = seq_items
                        idx = pk
                        continue
                    if _match_yaml_key_line(pk_clean) is not None:
                        blk_map: Dict[str, object] = {}
                        mi = pk
                        map_ind = pk_ind
                        while mi < n:
                            ml_r = raw_lines[mi]
                            if not ml_r.strip() or ml_r.lstrip().startswith("#"):
                                mi += 1
                                continue
                            ml_i = _yaml_line_indent(ml_r)
                            if ml_i < map_ind:
                                break
                            if ml_i > map_ind:
                                mi += 1
                                continue
                            ml_c = _strip_yaml_line_comment(ml_r).strip()
                            mkv = _match_yaml_key_line(ml_c)
                            if not mkv:
                                break
                            mk_k, mk_rest_orig = mkv
                            _, mk_rest = _strip_yaml_node_props(mk_rest_orig)
                            if mk_rest.startswith("["):
                                si, nx_m = _consume_balanced_yaml_flow(raw_lines, mi, mk_rest, "[", "]")
                                blk_map[mk_k] = _split_yaml_flow_seq(si, anchors) if si is not None else []
                                mi = max(mi + 1, nx_m)
                            elif mk_rest.startswith("{"):
                                fi, nx_m = _consume_balanced_yaml_flow(raw_lines, mi, mk_rest, "{", "}")
                                if fi is not None:
                                    sub_d: Dict[str, str] = {}
                                    for wk, wv in _parse_yaml_flow_map_entries(fi) or []:
                                        _, wv_c = _strip_yaml_node_props(wv)
                                        sub_d[wk] = "" if wv_c in ("~", "null") else _strip_yaml_inline_comment_and_quotes(wv_c)
                                    blk_map[mk_k] = sub_d
                                mi = max(mi + 1, nx_m)
                            else:
                                raw_m_after = _raw_after_colon_without_props(ml_r, mk_rest_orig)
                                if raw_m_after:
                                    mv_s, nx_m = _consume_yaml_scalar(raw_lines, mi, ml_i, raw_m_after)
                                    blk_map[mk_k] = mv_s
                                    mi = max(mi + 1, nx_m)
                                else:
                                    mi += 1
                        anchors[anch_nm] = blk_map
                        idx = pk
                        continue
        idx += 1
    return anchors


def _extract_on_push_tag_filters(
    raw_lines: List[str],
    anchors: Optional[Dict[str, object]] = None,
) -> Tuple[bool, bool, bool, bool, List[str], List[str]]:
    if anchors is None:
        anchors = _collect_yaml_anchors(raw_lines)
    no_match: Tuple[bool, bool, bool, bool, List[str], List[str]] = (False, False, False, False, [], [])
    unrestricted: Tuple[bool, bool, bool, bool, List[str], List[str]] = (True, True, False, False, [], [])
    n = len(raw_lines)
    idx = 0
    while idx < n:
        rln = raw_lines[idx]
        if not rln.strip() or rln.lstrip().startswith("#"):
            idx += 1
            continue
        if _yaml_line_indent(rln) == 0:
            cln = _strip_yaml_line_comment(rln)
            kv = _match_yaml_key_line(cln)
            if kv and kv[0] == "on":
                rest_orig = kv[1]
                on_al = _extract_yaml_alias_name(rest_orig)
                if on_al and on_al in anchors:
                    av_on = anchors[on_al]
                    if av_on == "push":
                        return unrestricted
                    if isinstance(av_on, list):
                        return unrestricted if "push" in av_on else no_match
                _, rest = _strip_yaml_node_props(rest_orig)
                if rest == "push":
                    return unrestricted
                if rest.startswith("["):
                    seq_inner, _ = _consume_balanced_yaml_flow(raw_lines, idx, rest, "[", "]")
                    if seq_inner is None:
                        return no_match
                    events = _split_yaml_flow_seq(seq_inner, anchors)
                    return unrestricted if "push" in events else no_match
                if rest.startswith("{"):
                    on_inner, _ = _consume_balanced_yaml_flow(raw_lines, idx, rest, "{", "}")
                    return _parse_on_flow_map(on_inner, anchors) if on_inner is not None else no_match
                if rest:
                    raw_on_after = _raw_after_colon_without_props(rln, rest_orig)
                    ev_sc, _ = _consume_yaml_scalar(raw_lines, idx, 0, raw_on_after)
                    return unrestricted if ev_sc.strip() == "push" else no_match
                idx += 1
                on_child_ind: Optional[int] = None
                on_is_seq = False
                while idx < n:
                    sub_raw = raw_lines[idx]
                    if not sub_raw.strip() or sub_raw.lstrip().startswith("#"):
                        idx += 1
                        continue
                    sub_ind = _yaml_line_indent(sub_raw)
                    sub_clean = _strip_yaml_line_comment(sub_raw).strip()
                    if not sub_clean:
                        idx += 1
                        continue
                    sub_is_dash = sub_clean == "-" or sub_clean.startswith(("- ", "-\t"))
                    if sub_ind == 0 and not sub_is_dash:
                        break
                    if on_child_ind is None:
                        _, sub_np = _strip_yaml_node_props(sub_clean)
                        if sub_np.startswith("{"):
                            on_inner, _ = _consume_balanced_yaml_flow(raw_lines, idx, sub_np, "{", "}")
                            return _parse_on_flow_map(on_inner, anchors) if on_inner is not None else no_match
                        if sub_np.startswith("["):
                            seq_inner, _ = _consume_balanced_yaml_flow(raw_lines, idx, sub_np, "[", "]")
                            if seq_inner is None:
                                return no_match
                            return unrestricted if "push" in _split_yaml_flow_seq(seq_inner, anchors) else no_match
                        if not sub_is_dash and _match_yaml_key_line(sub_clean) is None:
                            _, raw_sub_np = _strip_yaml_node_props(sub_raw.strip())
                            scalar_on, _ = _consume_yaml_scalar(raw_lines, idx, 0, raw_sub_np)
                            return unrestricted if scalar_on.strip() == "push" else no_match
                        on_child_ind = sub_ind
                        on_is_seq = sub_is_dash
                    if sub_ind < on_child_ind:
                        break
                    if on_is_seq and sub_ind == on_child_ind and not sub_is_dash:
                        break
                    if sub_ind > on_child_ind:
                        idx += 1
                        continue
                    if sub_is_dash:
                        raw_dash_rest = sub_raw.lstrip()[1:]
                        _, raw_dash_np = _strip_yaml_node_props(raw_dash_rest)
                        ev_tok, next_i = _consume_yaml_scalar(raw_lines, idx, sub_ind, raw_dash_np)
                        if ev_tok.strip() == "push":
                            return unrestricted
                        idx = max(idx + 1, next_i)
                        continue
                    p_kv = _match_yaml_key_line(sub_clean)
                    if p_kv and p_kv[0] == "push":
                        push_ind = sub_ind
                        push_rest_orig = p_kv[1]
                        push_al = _extract_yaml_alias_name(push_rest_orig)
                        if push_al and push_al in anchors:
                            av_p = anchors[push_al]
                            if av_p in ("", "~", "null"):
                                return unrestricted
                            if isinstance(av_p, dict):
                                s_t = "tags" in av_p
                                s_i = "tags-ignore" in av_p
                                s_b = "branches" in av_p or "branches-ignore" in av_p
                                if s_t and s_i:
                                    return no_match
                                t_p = [str(x) for x in av_p.get("tags", [])] if isinstance(av_p.get("tags"), list) else ([str(av_p["tags"])] if s_t else [])
                                i_p = [str(x) for x in av_p.get("tags-ignore", [])] if isinstance(av_p.get("tags-ignore"), list) else ([str(av_p["tags-ignore"])] if s_i else [])
                                if s_t or s_i:
                                    return True, False, s_t, s_i, t_p, i_p
                                return no_match if s_b else unrestricted
                        _, push_rest = _strip_yaml_node_props(push_rest_orig)
                        if push_rest in ("~", "null"):
                            return unrestricted
                        if push_rest.startswith("{"):
                            p_inner, _ = _consume_balanced_yaml_flow(raw_lines, idx, push_rest, "{", "}")
                            return _parse_flow_map_push_filters(p_inner, anchors) if p_inner is not None else no_match
                        if push_rest:
                            return no_match
                        saw_tags = False
                        saw_ignore = False
                        saw_branches = False
                        tag_pats: List[str] = []
                        ignore_pats: List[str] = []
                        push_child_ind: Optional[int] = None
                        idx += 1
                        while idx < n:
                            pln_raw = raw_lines[idx]
                            if not pln_raw.strip() or pln_raw.lstrip().startswith("#"):
                                idx += 1
                                continue
                            p_ind = _yaml_line_indent(pln_raw)
                            if p_ind <= push_ind:
                                break
                            p_clean = _strip_yaml_line_comment(pln_raw).strip()
                            if not p_clean:
                                idx += 1
                                continue
                            if push_child_ind is None:
                                _, p_np = _strip_yaml_node_props(p_clean)
                                if p_np.startswith("{"):
                                    p_inner, _ = _consume_balanced_yaml_flow(raw_lines, idx, p_np, "{", "}")
                                    return _parse_flow_map_push_filters(p_inner, anchors) if p_inner is not None else no_match
                                push_child_ind = p_ind
                            if p_ind != push_child_ind:
                                idx += 1
                                continue
                            f_kv = _match_yaml_key_line(p_clean)
                            if not f_kv:
                                idx += 1
                                continue
                            key, k_rest_orig = f_kv
                            if key == "<<":
                                al_m = _extract_yaml_alias_name(k_rest_orig)
                                if al_m and isinstance(anchors.get(al_m), dict):
                                    for mk, mv in anchors[al_m].items():  # type: ignore[union-attr]
                                        if mk in ("branches", "branches-ignore"):
                                            saw_branches = True
                                        elif mk == "tags":
                                            saw_tags = True
                                            tag_pats.extend([str(x) for x in mv] if isinstance(mv, list) else [str(mv)])
                                        elif mk == "tags-ignore":
                                            saw_ignore = True
                                            ignore_pats.extend([str(x) for x in mv] if isinstance(mv, list) else [str(mv)])
                                idx += 1
                                continue
                            if key in ("branches", "branches-ignore"):
                                saw_branches = True
                                idx += 1
                                continue
                            if key not in ("tags", "tags-ignore"):
                                idx += 1
                                continue
                            if key == "tags":
                                saw_tags = True
                                dest = tag_pats
                            else:
                                saw_ignore = True
                                dest = ignore_pats
                            k_al = _extract_yaml_alias_name(k_rest_orig)
                            if k_al and k_al in anchors:
                                av_k = anchors[k_al]
                                if isinstance(av_k, list):
                                    dest.extend(str(x) for x in av_k if str(x))
                                elif isinstance(av_k, str) and av_k:
                                    dest.append(av_k)
                                idx += 1
                                continue
                            _, k_rest = _strip_yaml_node_props(k_rest_orig)
                            if k_rest.startswith("["):
                                seq_inner, next_i = _consume_balanced_yaml_flow(raw_lines, idx, k_rest, "[", "]")
                                if seq_inner is None:
                                    return no_match
                                dest.extend(_split_yaml_flow_seq(seq_inner, anchors))
                                idx = next_i
                            elif k_rest:
                                raw_k_after = _raw_after_colon_without_props(pln_raw, k_rest_orig)
                                v, next_i = _consume_yaml_scalar(raw_lines, idx, p_ind, raw_k_after)
                                if v.strip():
                                    dest.append(v.strip())
                                idx = max(idx + 1, next_i)
                            else:
                                idx += 1
                                peek_i = idx
                                while peek_i < n and (not raw_lines[peek_i].strip() or raw_lines[peek_i].lstrip().startswith("#")):
                                    peek_i += 1
                                if peek_i < n:
                                    pk_raw = raw_lines[peek_i]
                                    pk_ind = _yaml_line_indent(pk_raw)
                                    pk_clean = _strip_yaml_line_comment(pk_raw).strip()
                                    pk_al = _extract_yaml_alias_name(pk_clean)
                                    if pk_ind > p_ind and pk_al and pk_al in anchors:
                                        av_pk = anchors[pk_al]
                                        if isinstance(av_pk, list):
                                            dest.extend(str(x) for x in av_pk if str(x))
                                        elif isinstance(av_pk, str) and av_pk:
                                            dest.append(av_pk)
                                        idx = peek_i + 1
                                        continue
                                    _, pk_np = _strip_yaml_node_props(pk_clean)
                                    if pk_ind > p_ind and pk_np.startswith("["):
                                        seq_inner, next_i = _consume_balanced_yaml_flow(raw_lines, peek_i, pk_np, "[", "]")
                                        if seq_inner is None:
                                            return no_match
                                        dest.extend(_split_yaml_flow_seq(seq_inner, anchors))
                                        idx = next_i
                                        continue
                                    pk_is_dash = pk_clean == "-" or pk_clean.startswith(("- ", "-\t"))
                                    if pk_ind > p_ind and not pk_is_dash and _match_yaml_key_line(pk_clean) is None:
                                        _, pk_raw_np = _strip_yaml_node_props(pk_raw.strip())
                                        v_sc, next_i = _consume_yaml_scalar(raw_lines, peek_i, p_ind, pk_raw_np)
                                        if v_sc.strip():
                                            dest.append(v_sc.strip())
                                        idx = max(peek_i + 1, next_i)
                                        continue
                                while idx < n:
                                    sln_raw = raw_lines[idx]
                                    if not sln_raw.strip() or sln_raw.lstrip().startswith("#"):
                                        idx += 1
                                        continue
                                    s_ind = _yaml_line_indent(sln_raw)
                                    s_clean = _strip_yaml_line_comment(sln_raw).strip()
                                    s_is_dash = s_clean == "-" or s_clean.startswith(("- ", "-\t"))
                                    if s_ind < p_ind or (s_ind == p_ind and not s_is_dash):
                                        break
                                    if s_is_dash:
                                        raw_item_rest = sln_raw.lstrip()[1:]
                                        it_al = _extract_yaml_alias_name(raw_item_rest)
                                        if it_al and it_al in anchors:
                                            av_it = anchors[it_al]
                                            if isinstance(av_it, list):
                                                dest.extend(str(x) for x in av_it if str(x))
                                            elif isinstance(av_it, str) and av_it:
                                                dest.append(av_it)
                                            idx += 1
                                            continue
                                        _, raw_item_np = _strip_yaml_node_props(raw_item_rest)
                                        v, next_i = _consume_yaml_scalar(raw_lines, idx, s_ind, raw_item_np)
                                        if v.strip():
                                            dest.append(v.strip())
                                        idx = max(idx + 1, next_i)
                                    else:
                                        break
                        if saw_tags and saw_ignore:
                            return no_match
                        if saw_tags or saw_ignore:
                            return True, False, saw_tags, saw_ignore, tag_pats, ignore_pats
                        if saw_branches:
                            return no_match
                        return unrestricted
                    idx += 1
                return no_match
        idx += 1
    return no_match


def _gh_ref_pattern_match(tag: str, pat: str) -> bool:
    atoms: List[str] = []
    quantifiable: List[bool] = []
    i = 0
    n = len(pat)
    while i < n:
        if i == 0 and pat.startswith("**/"):
            atoms.append("(?:.*/)?")
            quantifiable.append(False)
            i += 3
        elif pat.startswith("/**/", i):
            atoms.append("/(?:.*/)?")
            quantifiable.append(False)
            i += 4
        elif pat.startswith("**", i):
            atoms.append(".*")
            quantifiable.append(False)
            i += 2
        elif pat[i] == "*":
            atoms.append("[^/]*")
            quantifiable.append(False)
            i += 1
        elif pat[i] in ("?", "+"):
            if atoms and quantifiable[-1]:
                atoms[-1] = atoms[-1] + pat[i]
                quantifiable[-1] = False
            else:
                atoms.append("[^/]?" if pat[i] == "?" else re.escape("+"))
                quantifiable.append(False)
            i += 1
        elif pat[i] == "[":
            j = i + 1
            if j < n and pat[j] in ("!", "^"):
                j += 1
            if j < n and pat[j] == "]":
                j += 1
            while j < n and pat[j] != "]":
                j += 1
            if j < n:
                inner = pat[i + 1 : j]
                if inner.startswith("!"):
                    inner = "^" + inner[1:]
                inner_safe = inner.replace("\\", "\\\\")
                cls_expr = f"[{inner_safe}]"
                try:
                    re.compile(cls_expr)
                    atoms.append(cls_expr)
                    quantifiable.append(True)
                    i = j + 1
                    continue
                except re.error:
                    pass
            atoms.append(re.escape("["))
            quantifiable.append(True)
            i += 1
        elif pat[i] == "\\" and i + 1 < n:
            atoms.append(re.escape(pat[i + 1]))
            quantifiable.append(True)
            i += 2
        else:
            atoms.append(re.escape(pat[i]))
            quantifiable.append(True)
            i += 1
    rx = "^" + "".join(atoms) + "$"
    return re.match(rx, tag) is not None


def _split_gh_expr_top(expr: str, op: str) -> List[str]:
    parts: List[str] = []
    cur: List[str] = []
    q = ""
    p_depth = 0
    i = 0
    n = len(expr)
    op_len = len(op)
    while i < n:
        ch = expr[i]
        if q:
            cur.append(ch)
            if q == "'" and ch == "'" and i + 1 < n and expr[i + 1] == "'":
                cur.append("'")
                i += 2
                continue
            if q == '"' and ch == "\\" and i + 1 < n:
                cur.append(expr[i + 1])
                i += 2
                continue
            if ch == q:
                q = ""
            i += 1
            continue
        if ch in ("'", '"'):
            q = ch
            cur.append(ch)
            i += 1
        elif ch == "(":
            p_depth += 1
            cur.append(ch)
            i += 1
        elif ch == ")":
            p_depth = max(0, p_depth - 1)
            cur.append(ch)
            i += 1
        elif p_depth == 0 and expr.startswith(op, i):
            parts.append("".join(cur))
            cur = []
            i += op_len
        else:
            cur.append(ch)
            i += 1
    parts.append("".join(cur))
    return parts


def _unwrap_gh_expr(raw_expr: str) -> str:
    s = raw_expr.strip()
    if s.startswith("${{") and s.endswith("}}"):
        mid = s[3:-2]
        if "${{" not in mid and "}}" not in mid:
            s = mid.strip()
    while s.startswith("(") and s.endswith(")"):
        depth = 0
        q = ""
        matched_outer = True
        for idx, ch in enumerate(s):
            if q:
                if ch == q:
                    q = ""
                continue
            if ch in ("'", '"'):
                q = ch
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and idx < len(s) - 1:
                    matched_outer = False
                    break
        if matched_outer and depth == 0:
            s = s[1:-1].strip()
        else:
            break
    return s


def _parse_gh_expr_str_lit(tok: str) -> Optional[str]:
    s = tok.strip()
    if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
        inner = s[1:-1]
        if "'" not in inner.replace("''", ""):
            return inner.replace("''", "'")
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        dec = _unescape_yaml_double_quoted_inner(s[1:-1])
        if dec is not None:
            return dec
    return None


def _norm_gh_ctx_ref(raw_tok: str) -> str:
    s = _unwrap_gh_expr(raw_tok)
    s = re.sub(
        r"""\[\s*(?:'([^']*(?:''[^']*)*)'|"([^"\\]*(?:\\.[^"\\]*)*)")\s*\]""",
        lambda m: "." + (
            m.group(1).replace("''", "'")
            if m.group(1) is not None
            else (_unescape_yaml_double_quoted_inner(m.group(2)) or m.group(2))
        ),
        s,
    )
    s = re.sub(r"\s*\.\s*", ".", s)
    return s.strip().lower()


def _resolve_gha_template_str(
    raw_s: str,
    norm_tag: str,
    allow_repo_placeholder: bool = False,
    repo_slug: str = "",
) -> Tuple[str, bool]:
    """Expand deterministic `${{ ... }}` tag-push expressions; replace unknown ones with `__GHA_EXPR__`."""
    if "${{" not in raw_s:
        return raw_s, False
    ctx_always = {
        "github.event_name": "push",
        "github.ref_type": "tag",
        "github.base_ref": "",
        "github.head_ref": "",
    }
    ctx_tag = {
        "github.ref": f"refs/tags/{norm_tag}",
        "github.event.ref": f"refs/tags/{norm_tag}",
        "github.ref_name": norm_tag,
    }
    slug_clean = repo_slug.strip().strip("/")
    if "/" in slug_clean:
        cur_owner, cur_repo_nm = slug_clean.split("/", 1)
        cur_full_repo = f"{cur_owner}/{cur_repo_nm}"
    else:
        cur_owner = "__CURRENT_OWNER__"
        cur_repo_nm = "__CURRENT_REPO_NAME__"
        cur_full_repo = "__CURRENT_REPO__"
    out: List[str] = []
    has_unknown = False
    i = 0
    n = len(raw_s)
    while i < n:
        pos = raw_s.find("${{", i)
        if pos == -1:
            out.append(raw_s[i:])
            break
        out.append(raw_s[i:pos])
        j = pos + 3
        eq = ""
        found_close = False
        while j < n:
            ec = raw_s[j]
            if eq:
                if eq == "'" and ec == "'" and j + 1 < n and raw_s[j + 1] == "'":
                    j += 2
                    continue
                if eq == '"' and ec == "\\" and j + 1 < n:
                    j += 2
                    continue
                if ec == eq:
                    eq = ""
                j += 1
                continue
            if ec in ("'", '"'):
                eq = ec
                j += 1
                continue
            if raw_s.startswith("}}", j):
                inner_expr = raw_s[pos + 3 : j]
                unwrapped_in = _unwrap_gh_expr(inner_expr)
                norm_k = _norm_gh_ctx_ref(inner_expr)
                lit_v = _parse_gh_expr_str_lit(unwrapped_in)
                if norm_k in ctx_always:
                    out.append(ctx_always[norm_k])
                elif norm_k in ctx_tag and norm_tag:
                    out.append(ctx_tag[norm_k])
                elif lit_v is not None:
                    out.append(lit_v)
                elif re.fullmatch(r"[+-]?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", unwrapped_in):
                    out.append(unwrapped_in)
                elif unwrapped_in.lower() in ("null", "true", "false"):
                    out.append("" if unwrapped_in.lower() == "null" else unwrapped_in.lower())
                elif allow_repo_placeholder and norm_k in ("github.repository", "github.event.repository.full_name"):
                    out.append(cur_full_repo)
                elif allow_repo_placeholder and norm_k in ("github.repository_owner", "github.event.repository.owner.login", "github.event.repository.owner.name", "github.actor"):
                    out.append(cur_owner if norm_k != "github.actor" else "octocat")
                elif allow_repo_placeholder and norm_k == "github.event.repository.name":
                    out.append(cur_repo_nm)
                else:
                    out.append("__GHA_EXPR__")
                    has_unknown = True
                i = j + 2
                found_close = True
                break
            j += 1
        if not found_close:
            out.append("__GHA_EXPR__")
            has_unknown = True
            break
    return "".join(out), has_unknown


def _eval_gh_if_tri_on_tag_push(raw_expr: str, tag: str) -> Optional[bool]:
    """Return True/False when GitHub Actions `if:` statically evaluates to truthy/falsy on a push of `tag`, else None."""
    s = _unwrap_gh_expr(raw_expr)
    if not s:
        return None
    if "${{" in s:
        if s.count("${{") == 1 and s.startswith("${{") and s.endswith("}}"):
            s = _unwrap_gh_expr(s)
        else:
            s_clean = re.sub(r"\$\{\{\s*(.*?)\s*\}\}", r"(\1)", s)
            if "${{" not in s_clean and "}}" not in s_clean:
                s = _unwrap_gh_expr(s_clean)

    or_parts = _split_gh_expr_top(s, "||")
    if len(or_parts) > 1:
        vals = [_eval_gh_if_tri_on_tag_push(p, tag) for p in or_parts]
        if any(v is True for v in vals):
            return True
        if all(v is False for v in vals):
            return False
        return None

    and_parts = _split_gh_expr_top(s, "&&")
    if len(and_parts) > 1:
        vals = [_eval_gh_if_tri_on_tag_push(p, tag) for p in and_parts]
        if any(v is False for v in vals):
            return False
        if all(v is True for v in vals):
            return True
        return None

    if s.startswith("!") and not s.startswith("!="):
        sub_v = _eval_gh_if_tri_on_tag_push(s[1:], tag)
        return (not sub_v) if sub_v is not None else None

    low = s.lower()
    if low in ("false", "0", "null"):
        return False
    if low in ("true", "always()", "success()"):
        return True
    lit_self = _parse_gh_expr_str_lit(s)
    if lit_self is not None:
        return bool(lit_self)

    ctx = {
        "github.event_name": "push",
        "github.ref_type": "tag",
        "github.ref": f"refs/tags/{tag}",
        "github.event.ref": f"refs/tags/{tag}",
        "github.ref_name": tag,
        "github.base_ref": "",
        "github.head_ref": "",
    }
    s_ctx_norm = _norm_gh_ctx_ref(s)
    if s_ctx_norm in ctx:
        return bool(ctx[s_ctx_norm])

    for fn_name in ("startswith", "endswith", "contains"):
        if low.startswith(fn_name + "(") and s.endswith(")"):
            arg_inner = s[len(fn_name) + 1 : -1]
            args = _split_gh_expr_top(arg_inner, ",")
            if len(args) == 2:
                a0 = _norm_gh_ctx_ref(args[0])
                a1 = _parse_gh_expr_str_lit(_unwrap_gh_expr(args[1]))
                if a0 in ctx and a1 is not None:
                    hay = ctx[a0].lower()
                    ndl = a1.lower()
                    if fn_name == "startswith":
                        return hay.startswith(ndl)
                    if fn_name == "endswith":
                        return hay.endswith(ndl)
                    return ndl in hay

    for op in ("==", "!="):
        cmp_parts = _split_gh_expr_top(s, op)
        if len(cmp_parts) == 2:
            lhs = _unwrap_gh_expr(cmp_parts[0])
            rhs = _unwrap_gh_expr(cmp_parts[1])
            lhs_l = _norm_gh_ctx_ref(lhs)
            rhs_l = _norm_gh_ctx_ref(rhs)
            lhs_lit = _parse_gh_expr_str_lit(lhs)
            rhs_lit = _parse_gh_expr_str_lit(rhs)
            if lhs_l in ctx and rhs_lit is not None:
                eq = ctx[lhs_l].lower() == rhs_lit.lower()
                return eq if op == "==" else (not eq)
            if rhs_l in ctx and lhs_lit is not None:
                eq = ctx[rhs_l].lower() == lhs_lit.lower()
                return eq if op == "==" else (not eq)
    return None


def _gh_if_excludes_tag_push(if_expr: str, tag: str) -> bool:
    if not if_expr or not if_expr.strip():
        return False
    return _eval_gh_if_tri_on_tag_push(if_expr, tag) is False


def _fold_shell_line_continuations(script: str) -> str:
    out: List[str] = []
    q = ""
    i = 0
    n = len(script)
    while i < n:
        ch = script[i]
        if q == "'":
            out.append(ch)
            if ch == "'":
                q = ""
            i += 1
            continue
        if not q and ch == "#" and (not out or out[-1] in (" ", "\t", "\n", "\r", ";", "&", "|", "(", ")")):
            while i < n and script[i] != "\n":
                out.append(script[i])
                i += 1
            continue
        if ch == "\\":
            if i + 1 < n and script[i + 1] == "\n":
                i += 2
                continue
            if i + 2 < n and script[i + 1] == "\r" and script[i + 2] == "\n":
                i += 3
                continue
            if i + 1 < n:
                out.append(ch)
                out.append(script[i + 1])
                i += 2
                continue
        if ch in ("'", '"') and not q:
            q = ch
        elif ch == '"' and q == '"':
            q = ""
        out.append(ch)
        i += 1
    return "".join(out)


def _extract_balanced_cmd_subst(s: str, open_idx: int) -> Tuple[str, int]:
    """Given `s` with `$(` at `open_idx`, return `(inner_script, next_idx_after_close_paren)`."""
    depth = 1
    q = ""
    i = open_idx + 2
    n = len(s)
    buf: List[str] = []
    while i < n:
        ch = s[i]
        if q == "'":
            buf.append(ch)
            if ch == "'":
                q = ""
            i += 1
            continue
        if q == '"':
            if ch == "\\" and i + 1 < n:
                buf.append(ch)
                buf.append(s[i + 1])
                i += 2
                continue
            if ch == '"':
                q = ""
            elif s.startswith("$(", i) and not s.startswith("$((", i):
                _, next_i = _extract_balanced_cmd_subst(s, i)
                buf.append(s[i:next_i])
                i = next_i
                continue
            buf.append(ch)
            i += 1
            continue
        if ch == "\\" and i + 1 < n:
            buf.append(ch)
            buf.append(s[i + 1])
            i += 2
            continue
        if ch in ("'", '"'):
            q = ch
            buf.append(ch)
            i += 1
            continue
        if ch == "#" and (i == 0 or s[i - 1] in (" ", "\t", "\n", ";", "&", "|", "(")):
            while i < n and s[i] != "\n":
                i += 1
            continue
        if s.startswith("$(", i):
            depth += 1
            buf.append("$(")
            i += 2
            continue
        if ch == "(":
            depth += 1
            buf.append(ch)
            i += 1
            continue
        if ch == ")":
            depth -= 1
            if depth == 0:
                return "".join(buf), i + 1
            buf.append(ch)
            i += 1
            continue
        buf.append(ch)
        i += 1
    return "".join(buf), n


_LIT_DOLLAR = "\ue010"
_LIT_BACKTICK = "\ue011"
_LIT_STAR = "\ue012"
_LIT_QMARK = "\ue013"


def _encode_shell_lit_char(ch: str) -> str:
    if ch == "$":
        return _LIT_DOLLAR
    if ch == "`":
        return _LIT_BACKTICK
    if ch == "*":
        return _LIT_STAR
    if ch == "?":
        return _LIT_QMARK
    return ch


def _restore_shell_lit_chars(s: str) -> str:
    return (
        s.replace(_LIT_DOLLAR, "$")
        .replace(_LIT_BACKTICK, "`")
        .replace(_LIT_STAR, "*")
        .replace(_LIT_QMARK, "?")
    )


def _parse_git_remote_repo_slug(remote_url: str) -> str:
    """Extract `owner/repo` from a remote git URL (HTTPS, SSH, SCP-like), ignoring local filesystem paths."""
    u = remote_url.strip()
    if not u or u.startswith(("/", "./", "../", "~", "file://")) or re.match(r"^[A-Za-z]:[\\/]", u):
        return ""
    path_part = ""
    if "://" in u:
        after_scheme = u.split("://", 1)[1]
        if "/" not in after_scheme:
            return ""
        path_part = after_scheme.split("/", 1)[1]
    elif ":" in u:
        host_p, rhs_p = u.split(":", 1)
        if "/" in host_p or not host_p:
            return ""
        path_part = rhs_p
    else:
        return ""
    path_part = path_part.strip().strip("/")
    if path_part.endswith(".git"):
        path_part = path_part[:-4]
    segs = [sg for sg in path_part.split("/") if sg]
    if len(segs) < 2:
        return ""
    return f"{segs[-2]}/{segs[-1]}"


def _expand_shell_known_vars(tok: str, norm_tag: str, repo_slug: str, env_map: Optional[Dict[str, str]] = None) -> str:
    res = tok
    if norm_tag:
        res = re.sub(r"\$\{GITHUB_REF_NAME\}|\$GITHUB_REF_NAME(?![A-Za-z0-9_])", lambda _: norm_tag, res)
        res = re.sub(r"\$\{GITHUB_REF\}|\$GITHUB_REF(?![A-Za-z0-9_])", lambda _: f"refs/tags/{norm_tag}", res)
    rep_full = repo_slug.strip().strip("/") if "/" in repo_slug.strip().strip("/") else "__CURRENT_REPO__"
    rep_owner = rep_full.split("/", 1)[0] if "/" in rep_full else "__CURRENT_OWNER__"
    res = re.sub(r"\$\{GITHUB_REPOSITORY\}|\$GITHUB_REPOSITORY(?![A-Za-z0-9_])", lambda _: rep_full, res)
    res = re.sub(r"\$\{GITHUB_REPOSITORY_OWNER\}|\$GITHUB_REPOSITORY_OWNER(?![A-Za-z0-9_])", lambda _: rep_owner, res)
    if env_map:
        for ek, ev in env_map.items():
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", ek) and ek not in ("GITHUB_REF_NAME", "GITHUB_REF"):
                ev_clean = _restore_shell_lit_chars(ev)
                res = re.sub(
                    r"\$\{" + re.escape(ek) + r"\}|\$" + re.escape(ek) + r"(?![A-Za-z0-9_])",
                    lambda _, v=ev_clean: v,
                    res,
                )
    return res


def _repo_target_matches_current(
    raw_target: str,
    norm_tag: str,
    repo_slug: str,
    env_map: Optional[Dict[str, str]] = None,
) -> bool:
    if not raw_target:
        return True
    t_res, has_unk = _resolve_gha_template_str(raw_target, norm_tag, allow_repo_placeholder=True, repo_slug=repo_slug)
    if has_unk or "__GHA_EXPR__" in t_res or "__SUBST__" in t_res:
        return True
    t_exp = _expand_shell_known_vars(t_res, norm_tag, repo_slug, env_map)
    if any(mc in t_exp for mc in ("$", "`", "*", "?")):
        return True
    t_lit = _restore_shell_lit_chars(t_exp).strip()
    if not t_lit or t_lit in ("~", "null", "__CURRENT_REPO__", "__CURRENT_OWNER__/__CURRENT_REPO__", "__CURRENT_OWNER__/__CURRENT_REPO_NAME__"):
        return True
    if t_lit.endswith(".git"):
        t_lit = t_lit[:-4]
    t_segs = [sg for sg in t_lit.strip("/").split("/") if sg]
    if len(t_segs) >= 2:
        cand_owner, cand_repo = t_segs[-2], t_segs[-1]
    else:
        return True
    slug_clean = repo_slug.strip().strip("/")
    if not slug_clean or "/" not in slug_clean:
        return True
    cur_owner, cur_repo = slug_clean.split("/", 1)
    owner_ok = cand_owner == "__CURRENT_OWNER__" or cand_owner.lower() == cur_owner.lower()
    repo_ok = cand_repo in ("__CURRENT_REPO__", "__CURRENT_REPO_NAME__") or cand_repo.lower() == cur_repo.lower()
    return owner_ok and repo_ok


def _simple_command_is_gh_release_create(
    words: List[str],
    norm_tag: str = "",
    _depth: int = 0,
    repo_slug: str = "",
    step_env: Optional[Dict[str, str]] = None,
) -> bool:
    idx = 0
    n = len(words)
    eff_env: Dict[str, str] = dict(step_env or {})
    shell_kw_prefix = {"if", "then", "elif", "else", "do", "while", "until", "!", "{"}
    while idx < n:
        w = words[idx]
        w_plain = _restore_shell_lit_chars(w)
        if w_plain in shell_kw_prefix:
            idx += 1
            continue
        m_asg = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)(\+?)=(.*)$", w, flags=re.S)
        if m_asg:
            ak, ap, av = m_asg.group(1), m_asg.group(2), m_asg.group(3)
            av_exp = _restore_shell_lit_chars(_expand_shell_known_vars(av, norm_tag, repo_slug, eff_env))
            eff_env[ak] = (eff_env.get(ak, "") + av_exp) if ap == "+" else av_exp
            idx += 1
            continue
        bname = pathlib.Path(w_plain).name
        if bname == "env":
            idx += 1
            while idx < n:
                ew = words[idx]
                ew_plain = _restore_shell_lit_chars(ew)
                if ew_plain == "--":
                    idx += 1
                    break
                if ew_plain in ("-i", "-", "--ignore-environment"):
                    eff_env.clear()
                    idx += 1
                    continue
                if ew_plain in ("-S", "--split-string"):
                    if idx + 1 >= n:
                        return False
                    sp_src = _restore_shell_lit_chars(_expand_shell_known_vars(words[idx + 1], norm_tag, repo_slug, eff_env))
                    try:
                        sp_toks = shlex.split(sp_src)
                    except ValueError:
                        sp_toks = sp_src.split()
                    return _simple_command_is_gh_release_create(sp_toks + words[idx + 2 :], norm_tag, _depth + 1, repo_slug, eff_env)
                if ew_plain.startswith("-S") and len(ew_plain) > 2:
                    sp_src = _restore_shell_lit_chars(_expand_shell_known_vars(ew[2:], norm_tag, repo_slug, eff_env))
                    try:
                        sp_toks = shlex.split(sp_src)
                    except ValueError:
                        sp_toks = sp_src.split()
                    return _simple_command_is_gh_release_create(sp_toks + words[idx + 1 :], norm_tag, _depth + 1, repo_slug, eff_env)
                if ew_plain.startswith("--split-string="):
                    raw_sp = _restore_shell_lit_chars(_expand_shell_known_vars(ew.split("=", 1)[1], norm_tag, repo_slug, eff_env))
                    try:
                        sp_toks = shlex.split(raw_sp)
                    except ValueError:
                        sp_toks = raw_sp.split()
                    return _simple_command_is_gh_release_create(sp_toks + words[idx + 1 :], norm_tag, _depth + 1, repo_slug, eff_env)
                if ew_plain in ("-u", "--unset"):
                    if idx + 1 < n:
                        eff_env.pop(_restore_shell_lit_chars(words[idx + 1]), None)
                    idx += 2
                elif ew_plain in ("-C", "--chdir"):
                    idx += 2
                elif re.match(r"^([A-Za-z_][A-Za-z0-9_]*)(\+?)=(.*)$", ew, flags=re.S):
                    m_e = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)(\+?)=(.*)$", ew, flags=re.S)
                    if m_e:
                        ek, ep, ev = m_e.group(1), m_e.group(2), m_e.group(3)
                        ev_x = _restore_shell_lit_chars(_expand_shell_known_vars(ev, norm_tag, repo_slug, eff_env))
                        eff_env[ek] = (eff_env.get(ek, "") + ev_x) if ep == "+" else ev_x
                    idx += 1
                elif ew_plain.startswith("-"):
                    idx += 1
                else:
                    break
            continue
        if bname == "command":
            idx += 1
            saw_query_only = False
            while idx < n and _restore_shell_lit_chars(words[idx]).startswith("-"):
                cw = _restore_shell_lit_chars(words[idx])
                if cw == "--":
                    idx += 1
                    break
                if "v" in cw[1:] or "V" in cw[1:]:
                    saw_query_only = True
                idx += 1
            if saw_query_only:
                return False
            continue
        if bname in ("time", "nohup", "exec", "builtin"):
            idx += 1
            while idx < n and _restore_shell_lit_chars(words[idx]).startswith("-"):
                if _restore_shell_lit_chars(words[idx]) == "--":
                    idx += 1
                    break
                idx += 1
            continue
        if bname == "nice":
            idx += 1
            while idx < n and _restore_shell_lit_chars(words[idx]).startswith("-"):
                nw = _restore_shell_lit_chars(words[idx])
                if nw == "--":
                    idx += 1
                    break
                if nw in ("-n", "--adjustment"):
                    idx += 2
                else:
                    idx += 1
            continue
        if bname == "sudo":
            idx += 1
            sudo_two_arg = {"-u", "-g", "-C", "-D", "-R", "-T", "-h", "-p", "-r", "-t"}
            while idx < n and _restore_shell_lit_chars(words[idx]).startswith("-"):
                sw = _restore_shell_lit_chars(words[idx])
                if sw == "--":
                    idx += 1
                    break
                if sw in sudo_two_arg:
                    idx += 2
                else:
                    idx += 1
            continue
        break

    if idx >= n:
        return False
    cmd_bname = pathlib.Path(_restore_shell_lit_chars(words[idx])).name
    if cmd_bname in ("sh", "bash", "dash", "zsh", "ksh", "ash") and _depth <= 8:
        k = idx + 1
        saw_c = False
        while k < n:
            opt_s = _restore_shell_lit_chars(words[k])
            if opt_s == "--":
                k += 1
                break
            if opt_s in ("-o", "+o", "-O", "+O", "--rcfile", "--init-file"):
                k += 2
                continue
            if opt_s.startswith("--"):
                k += 1
                continue
            if len(opt_s) > 1 and opt_s[0] in ("-", "+"):
                if opt_s[0] == "-" and "c" in opt_s[1:]:
                    saw_c = True
                if ("o" in opt_s[1:] or "O" in opt_s[1:]) and opt_s[-1] in ("o", "O"):
                    k += 2
                else:
                    k += 1
                continue
            break
        if saw_c and k < n:
            raw_c_arg = words[k]
            if "__GHA_EXPR__" in raw_c_arg or "__SUBST__" in raw_c_arg:
                return False
            c_expanded = _expand_shell_known_vars(raw_c_arg, norm_tag, repo_slug, eff_env)
            inner_sc = _restore_shell_lit_chars(c_expanded)
            pos_rest = [_restore_shell_lit_chars(_expand_shell_known_vars(x, norm_tag, repo_slug, eff_env)) for x in words[k + 1 :]]
            sub_env = dict(eff_env)
            for p_idx, p_val in enumerate(pos_rest[:10]):
                sub_env[str(p_idx)] = p_val
            return _shell_script_runs_gh_release_create(inner_sc, norm_tag, _depth + 1, repo_slug=repo_slug, step_env=sub_env)
        return False

    if cmd_bname != "gh":
        return False
    explicit_repo: Optional[str] = None
    sub_tokens: List[str] = []
    j = idx + 1
    while j < n and len(sub_tokens) < 2:
        arg_raw = words[j]
        arg = _restore_shell_lit_chars(arg_raw)
        if arg in ("-h", "--help", "--version"):
            return False
        if arg == "--":
            j += 1
            while j < n and len(sub_tokens) < 2:
                sub_tokens.append(_restore_shell_lit_chars(words[j]))
                j += 1
            break
        if arg in ("-R", "--repo"):
            if j + 1 >= n:
                return False
            explicit_repo = words[j + 1]
            j += 2
            continue
        if arg.startswith("--repo="):
            explicit_repo = arg_raw.split("=", 1)[1]
            j += 1
            continue
        if arg in ("-H", "--hostname"):
            j += 2
            continue
        if arg.startswith("--"):
            j += 1
            continue
        if arg.startswith("-") and len(arg) > 1:
            consumed_g = False
            for fi, fc in enumerate(arg[1:]):
                if fc in ("R", "H"):
                    if fc == "R":
                        if fi == len(arg) - 2:
                            if j + 1 >= n:
                                return False
                            explicit_repo = words[j + 1]
                        else:
                            explicit_repo = arg_raw[fi + 2 :]
                    j += 2 if (fi == len(arg) - 2) else 1
                    consumed_g = True
                    break
            if not consumed_g:
                j += 1
            continue
        sub_tokens.append(arg)
        j += 1
    if sub_tokens != ["release", "create"]:
        return False

    create_val_flags = {
        "-R",
        "--repo",
        "-H",
        "--hostname",
        "-F",
        "--notes-file",
        "-n",
        "--notes",
        "-t",
        "--title",
        "--target",
        "--discussion-category",
        "--notes-start-tag",
    }
    create_pos: List[str] = []
    while j < n:
        arg_raw = words[j]
        arg = _restore_shell_lit_chars(arg_raw)
        if arg in ("-h", "--help"):
            return False
        if arg == "--":
            create_pos.extend(words[j + 1 :])
            break
        if arg in ("-R", "--repo"):
            if j + 1 >= n:
                return False
            explicit_repo = words[j + 1]
            j += 2
            continue
        if arg.startswith("--repo="):
            explicit_repo = arg_raw.split("=", 1)[1]
            j += 1
            continue
        if arg in create_val_flags:
            j += 2
            continue
        if arg.startswith("--"):
            j += 1
            continue
        if arg.startswith("-") and len(arg) > 1:
            consumed_short = False
            for fi, fc in enumerate(arg[1:]):
                if fc in ("R", "H", "F", "n", "t"):
                    if fc == "R":
                        if fi == len(arg) - 2:
                            if j + 1 >= n:
                                return False
                            explicit_repo = words[j + 1]
                        else:
                            explicit_repo = arg_raw[fi + 2 :]
                    j += 2 if (fi == len(arg) - 2) else 1
                    consumed_short = True
                    break
            if not consumed_short:
                j += 1
            continue
        create_pos.append(arg_raw)
        j += 1

    eff_repo_target = explicit_repo if explicit_repo is not None else eff_env.get("GH_REPO", "")
    if eff_repo_target and not _repo_target_matches_current(eff_repo_target, norm_tag, repo_slug, eff_env):
        return False

    if not create_pos:
        return False
    if not norm_tag:
        return True
    cand_tag = create_pos[0]
    if "__GHA_EXPR__" in cand_tag or "__SUBST__" in cand_tag:
        return True
    cand_exp = _expand_shell_known_vars(cand_tag, norm_tag, repo_slug, eff_env)
    if any(mc in cand_exp for mc in ("$", "`", "*", "?")):
        return True
    cand_exp = _restore_shell_lit_chars(cand_exp)
    if cand_exp.startswith("refs/tags/"):
        cand_exp = cand_exp[10:]
    return cand_exp == norm_tag


def _shell_script_runs_gh_release_create(
    raw_script: str,
    norm_tag: str = "",
    _depth: int = 0,
    repo_slug: str = "",
    step_env: Optional[Dict[str, str]] = None,
) -> bool:
    if _depth > 8 or not raw_script:
        return False
    pre_s, _ = _resolve_gha_template_str(raw_script, norm_tag, allow_repo_placeholder=True, repo_slug=repo_slug)
    folded = _fold_shell_line_continuations(pre_s)
    if "gh" not in folded or "release" not in folded or "create" not in folded:
        return False
    s, heredoc_subs = _strip_bash_heredoc_bodies_with_subscripts(folded)
    commands: List[List[str]] = []
    cur_cmd: List[str] = []
    cur_word: List[str] = []
    in_word = False
    word_has_quotes = False
    subscripts: List[str] = list(heredoc_subs)
    i = 0
    n = len(s)

    def flush_word() -> None:
        nonlocal cur_word, in_word, word_has_quotes
        if in_word:
            cur_cmd.append("".join(cur_word))
            cur_word = []
            in_word = False
            word_has_quotes = False

    def flush_cmd() -> None:
        nonlocal cur_cmd
        flush_word()
        if cur_cmd:
            commands.append(cur_cmd)
            cur_cmd = []

    def consume_redir_target(pos: int) -> int:
        while pos < n and s[pos] in (" ", "\t"):
            pos += 1
        rq = ""
        while pos < n:
            rch = s[pos]
            if rq == "'":
                if rch == "'":
                    rq = ""
                pos += 1
                continue
            if rq == '"':
                if rch == "\\" and pos + 1 < n:
                    pos += 2
                    continue
                if s.startswith("$(", pos) and not s.startswith("$((", pos):
                    sub_s, next_p = _extract_balanced_cmd_subst(s, pos)
                    subscripts.append(sub_s)
                    pos = next_p
                    continue
                if rch == '"':
                    rq = ""
                pos += 1
                continue
            if rch in ("'", '"'):
                rq = rch
                pos += 1
                continue
            if rch == "\\" and pos + 1 < n:
                pos += 2
                continue
            if rch in (" ", "\t", "\r", "\n", ";", "&", "|", "(", ")", "<", ">"):
                break
            pos += 1
        return pos

    while i < n:
        ch = s[i]
        if ch in (" ", "\t", "\r"):
            flush_word()
            i += 1
            continue
        if ch == "&" and not in_word and i + 1 < n and s[i + 1] == ">":
            i += 3 if (i + 2 < n and s[i + 2] == ">") else 2
            i = consume_redir_target(i)
            continue
        if ch == "\n" or ch in (";", "&", "|", "(", ")"):
            flush_cmd()
            i += 1
            continue
        if ch == "#" and not in_word:
            while i < n and s[i] != "\n":
                i += 1
            continue
        if ch in ("<", ">"):
            if in_word and not word_has_quotes and "".join(cur_word).isdigit():
                cur_word = []
                in_word = False
            else:
                flush_word()
            m_rop = re.match(r"^(?:<<-|<<<|<<|<>|<&|>>|>&|>\||<|>)", s[i:])
            i += m_rop.end() if m_rop else 1
            i = consume_redir_target(i)
            continue
        if ch == "'":
            in_word = True
            word_has_quotes = True
            i += 1
            while i < n and s[i] != "'":
                cur_word.append(_encode_shell_lit_char(s[i]))
                i += 1
            if i < n:
                i += 1
            continue
        if ch == '"':
            in_word = True
            word_has_quotes = True
            i += 1
            while i < n and s[i] != '"':
                if s[i] == "\\" and i + 1 < n:
                    nxt_c = s[i + 1]
                    if nxt_c in ('"', "\\", "$", "`"):
                        cur_word.append(_encode_shell_lit_char(nxt_c))
                    else:
                        cur_word.append("\\")
                        cur_word.append(_encode_shell_lit_char(nxt_c))
                    i += 2
                    continue
                if s.startswith("$(", i) and not s.startswith("$((", i):
                    sub_s, next_i = _extract_balanced_cmd_subst(s, i)
                    subscripts.append(sub_s)
                    cur_word.append("__SUBST__")
                    i = next_i
                    continue
                if s[i] == "`":
                    j = i + 1
                    bt_buf: List[str] = []
                    while j < n and s[j] != "`":
                        if s[j] == "\\" and j + 1 < n:
                            bt_buf.append(s[j + 1])
                            j += 2
                            continue
                        bt_buf.append(s[j])
                        j += 1
                    subscripts.append("".join(bt_buf))
                    cur_word.append("__SUBST__")
                    i = j + 1 if j < n else n
                    continue
                if s[i] in ("*", "?"):
                    cur_word.append(_encode_shell_lit_char(s[i]))
                else:
                    cur_word.append(s[i])
                i += 1
            if i < n:
                i += 1
            continue
        if s.startswith("$(", i) and not s.startswith("$((", i):
            in_word = True
            sub_s, next_i = _extract_balanced_cmd_subst(s, i)
            subscripts.append(sub_s)
            cur_word.append("__SUBST__")
            i = next_i
            continue
        if ch == "`":
            in_word = True
            j = i + 1
            bt_buf2: List[str] = []
            while j < n and s[j] != "`":
                if s[j] == "\\" and j + 1 < n:
                    bt_buf2.append(s[j + 1])
                    j += 2
                    continue
                bt_buf2.append(s[j])
                j += 1
            subscripts.append("".join(bt_buf2))
            cur_word.append("__SUBST__")
            i = j + 1 if j < n else n
            continue
        if ch == "\\" and i + 1 < n:
            in_word = True
            word_has_quotes = True
            cur_word.append(_encode_shell_lit_char(s[i + 1]))
            i += 2
            continue
        in_word = True
        cur_word.append(ch)
        i += 1
    flush_cmd()

    for cmd_words in commands:
        if _simple_command_is_gh_release_create(cmd_words, norm_tag, _depth, repo_slug=repo_slug, step_env=step_env):
            return True
    for sub_sc in subscripts:
        if _shell_script_runs_gh_release_create(sub_sc, norm_tag, _depth + 1, repo_slug=repo_slug, step_env=step_env):
            return True
    return False


def _parse_step_flow_map(
    step_inner: str,
    anchors: Optional[Dict[str, object]] = None,
    inherited_env: Optional[Dict[str, str]] = None,
) -> Dict[str, object]:
    step_env: Dict[str, str] = dict(inherited_env or {})
    step_d: Dict[str, object] = {"if": "", "uses": "", "run": "", "with": {}, "env": step_env}
    entries = _parse_yaml_flow_map_entries(step_inner)
    if not entries:
        return step_d
    for k, v_raw_orig in entries:
        if k == "<<":
            al_m = _extract_yaml_alias_name(v_raw_orig)
            if al_m and anchors and isinstance(anchors.get(al_m), dict):
                for mk, mv in anchors[al_m].items():  # type: ignore[union-attr]
                    if mk in ("if", "uses", "run") and isinstance(mv, str):
                        step_d[mk] = mv
                    elif mk == "with" and isinstance(mv, dict):
                        cur_w = dict(step_d.get("with") or {})  # type: ignore[arg-type]
                        for wk, wv in mv.items():
                            cur_w[str(wk)] = str(wv)
                        step_d["with"] = cur_w
            continue
        _, v_raw = _strip_yaml_node_props(v_raw_orig)
        if k in ("if", "uses", "run"):
            al_v = _extract_yaml_alias_name(v_raw_orig)
            if al_v and anchors and isinstance(anchors.get(al_v), str):
                step_d[k] = str(anchors[al_v])
            else:
                step_d[k] = _strip_yaml_inline_comment_and_quotes(v_raw) if v_raw not in ("~", "null") else ""
        elif k in ("with", "env") and v_raw.startswith("{"):
            w_inner, _ = _consume_balanced_yaml_flow([v_raw], 0, v_raw, "{", "}")
            if w_inner is not None:
                w_entries = _parse_yaml_flow_map_entries(w_inner) or []
                w_dict: Dict[str, str] = {} if k == "with" else step_env
                for wk, wv in w_entries:
                    _, wv_c = _strip_yaml_node_props(wv)
                    w_dict[wk] = "" if wv_c in ("~", "null") else _strip_yaml_inline_comment_and_quotes(wv_c)
                step_d[k] = w_dict
    return step_d


def _parse_steps_flow_seq(
    seq_inner: str,
    anchors: Optional[Dict[str, object]] = None,
    inherited_env: Optional[Dict[str, str]] = None,
) -> List[Dict[str, object]]:
    steps: List[Dict[str, object]] = []
    for item in _split_yaml_top_level(seq_inner, ","):
        s_orig = item.strip()
        al_nm = _extract_yaml_alias_name(s_orig)
        if al_nm and anchors and isinstance(anchors.get(al_nm), dict):
            am = anchors[al_nm]  # type: ignore[assignment]
            st_copy: Dict[str, object] = {
                "if": str(am.get("if") or ""),  # type: ignore[union-attr]
                "uses": str(am.get("uses") or ""),  # type: ignore[union-attr]
                "run": str(am.get("run") or ""),  # type: ignore[union-attr]
                "with": dict(am.get("with") or {}) if isinstance(am.get("with"), dict) else {},  # type: ignore[union-attr]
                "env": dict(inherited_env or {}),
            }
            steps.append(st_copy)
            continue
        _, s = _strip_yaml_node_props(s_orig)
        if s.startswith("{"):
            st_inner, _ = _consume_balanced_yaml_flow([s], 0, s, "{", "}")
            if st_inner is not None:
                steps.append(_parse_step_flow_map(st_inner, anchors, inherited_env))
    return steps


def _extract_top_level_wf_env(raw_lines: List[str], anchors: Dict[str, object]) -> Dict[str, str]:
    wf_env: Dict[str, str] = {}
    n = len(raw_lines)
    idx = 0
    while idx < n:
        rln = raw_lines[idx]
        if not rln.strip() or rln.lstrip().startswith("#"):
            idx += 1
            continue
        if _yaml_line_indent(rln) == 0:
            cln = _strip_yaml_line_comment(rln)
            kv = _match_yaml_key_line(cln)
            if kv and kv[0] == "env":
                e_orig = kv[1]
                e_al = _extract_yaml_alias_name(e_orig)
                if e_al and isinstance(anchors.get(e_al), dict):
                    for ek, ev in anchors[e_al].items():  # type: ignore[union-attr]
                        wf_env[str(ek)] = str(ev)
                    return wf_env
                _, e_rest = _strip_yaml_node_props(e_orig)
                if e_rest.startswith("{"):
                    e_in, _ = _consume_balanced_yaml_flow(raw_lines, idx, e_rest, "{", "}")
                    if e_in is not None:
                        for ek, ev in _parse_yaml_flow_map_entries(e_in) or []:
                            _, ev_c = _strip_yaml_node_props(ev)
                            wf_env[ek] = "" if ev_c in ("~", "null") else _strip_yaml_inline_comment_and_quotes(ev_c)
                    return wf_env
                idx += 1
                e_child: Optional[int] = None
                while idx < n:
                    er = raw_lines[idx]
                    if not er.strip() or er.lstrip().startswith("#"):
                        idx += 1
                        continue
                    ei = _yaml_line_indent(er)
                    if ei == 0:
                        break
                    if e_child is None:
                        e_child = ei
                    if ei != e_child:
                        idx += 1
                        continue
                    ec = _strip_yaml_line_comment(er).strip()
                    ekv = _match_yaml_key_line(ec)
                    if ekv:
                        ek_n, ek_r = ekv
                        raw_ea = _raw_after_colon_without_props(er, ek_r)
                        ev_s, nxi = _consume_yaml_scalar(raw_lines, idx, ei, raw_ea)
                        wf_env[ek_n] = ev_s
                        idx = max(idx + 1, nxi)
                        continue
                    idx += 1
                return wf_env
        idx += 1
    return wf_env


def _extract_workflow_jobs_steps(
    raw_lines: List[str],
    anchors: Optional[Dict[str, object]] = None,
) -> List[Tuple[str, List[Dict[str, object]]]]:
    if anchors is None:
        anchors = _collect_yaml_anchors(raw_lines)
    wf_env = _extract_top_level_wf_env(raw_lines, anchors)
    jobs_out: List[Tuple[str, List[Dict[str, object]]]] = []
    n = len(raw_lines)
    idx = 0
    while idx < n:
        rln = raw_lines[idx]
        if not rln.strip() or rln.lstrip().startswith("#"):
            idx += 1
            continue
        if _yaml_line_indent(rln) == 0:
            cln = _strip_yaml_line_comment(rln)
            kv = _match_yaml_key_line(cln)
            if kv and kv[0] == "jobs":
                j_rest = kv[1]
                if j_rest.startswith("{"):
                    j_inner, _ = _consume_balanced_yaml_flow(raw_lines, idx, j_rest, "{", "}")
                    if j_inner is not None:
                        for _, job_v in _parse_yaml_flow_map_entries(j_inner) or []:
                            if job_v.startswith("{"):
                                jb_in, _ = _consume_balanced_yaml_flow([job_v], 0, job_v, "{", "}")
                                if jb_in is not None:
                                    job_if = ""
                                    job_steps: List[Dict[str, object]] = []
                                    for jk, jv in _parse_yaml_flow_map_entries(jb_in) or []:
                                        if jk == "if" and jv not in ("~", "null"):
                                            job_if = _strip_yaml_inline_comment_and_quotes(jv)
                                        elif jk == "steps" and jv.startswith("["):
                                            st_seq, _ = _consume_balanced_yaml_flow([jv], 0, jv, "[", "]")
                                            if st_seq is not None:
                                                job_steps = _parse_steps_flow_seq(st_seq)
                                    jobs_out.append((job_if, job_steps))
                    return jobs_out

                idx += 1
                jobs_child_ind: Optional[int] = None
                while idx < n:
                    j_raw = raw_lines[idx]
                    if not j_raw.strip() or j_raw.lstrip().startswith("#"):
                        idx += 1
                        continue
                    j_ind = _yaml_line_indent(j_raw)
                    if j_ind == 0:
                        break
                    j_clean = _strip_yaml_line_comment(j_raw).strip()
                    if not j_clean:
                        idx += 1
                        continue
                    if jobs_child_ind is None:
                        if j_clean.startswith("{"):
                            j_inner, _ = _consume_balanced_yaml_flow(raw_lines, idx, j_clean, "{", "}")
                            if j_inner is not None:
                                for _, job_v in _parse_yaml_flow_map_entries(j_inner) or []:
                                    if job_v.startswith("{"):
                                        jb_in, _ = _consume_balanced_yaml_flow([job_v], 0, job_v, "{", "}")
                                        if jb_in is not None:
                                            job_if = ""
                                            job_steps = []
                                            for jk, jv in _parse_yaml_flow_map_entries(jb_in) or []:
                                                if jk == "if" and jv not in ("~", "null"):
                                                    job_if = _strip_yaml_inline_comment_and_quotes(jv)
                                                elif jk == "steps" and jv.startswith("["):
                                                    st_seq, _ = _consume_balanced_yaml_flow([jv], 0, jv, "[", "]")
                                                    if st_seq is not None:
                                                        job_steps = _parse_steps_flow_seq(st_seq)
                                            jobs_out.append((job_if, job_steps))
                            return jobs_out
                        jobs_child_ind = j_ind
                    if j_ind < jobs_child_ind:
                        break
                    if j_ind > jobs_child_ind:
                        idx += 1
                        continue
                    job_kv = _match_yaml_key_line(j_clean)
                    if not job_kv:
                        idx += 1
                        continue
                    job_rest = job_kv[1]
                    if job_rest.startswith("{"):
                        jb_in, next_i = _consume_balanced_yaml_flow(raw_lines, idx, job_rest, "{", "}")
                        if jb_in is not None:
                            job_if = ""
                            job_steps = []
                            for jk, jv in _parse_yaml_flow_map_entries(jb_in) or []:
                                if jk == "if" and jv not in ("~", "null"):
                                    job_if = _strip_yaml_inline_comment_and_quotes(jv)
                                elif jk == "steps" and jv.startswith("["):
                                    st_seq, _ = _consume_balanced_yaml_flow([jv], 0, jv, "[", "]")
                                    if st_seq is not None:
                                        job_steps = _parse_steps_flow_seq(st_seq)
                            jobs_out.append((job_if, job_steps))
                        idx = max(idx + 1, next_i)
                        continue

                    job_ind = j_ind
                    job_prop_ind: Optional[int] = None
                    job_if = ""
                    job_env: Dict[str, str] = {}
                    job_steps = []
                    idx += 1
                    while idx < n:
                        jp_raw = raw_lines[idx]
                        if not jp_raw.strip() or jp_raw.lstrip().startswith("#"):
                            idx += 1
                            continue
                        jp_ind = _yaml_line_indent(jp_raw)
                        if jp_ind <= job_ind:
                            break
                        jp_clean = _strip_yaml_line_comment(jp_raw).strip()
                        if not jp_clean:
                            idx += 1
                            continue
                        if job_prop_ind is None:
                            job_prop_ind = jp_ind
                        if jp_ind != job_prop_ind:
                            idx += 1
                            continue
                        jp_kv = _match_yaml_key_line(jp_clean)
                        if not jp_kv:
                            idx += 1
                            continue
                        pkey, prest_orig = jp_kv
                        _, prest = _strip_yaml_node_props(prest_orig)
                        if pkey == "if":
                            if_al = _extract_yaml_alias_name(prest_orig)
                            if if_al and isinstance(anchors.get(if_al), str):
                                job_if = str(anchors[if_al])
                                idx += 1
                                continue
                            raw_if_after = _raw_after_colon_without_props(jp_raw, prest_orig)
                            job_if, next_i = _consume_yaml_scalar(raw_lines, idx, jp_ind, raw_if_after)
                            idx = max(idx + 1, next_i)
                            continue
                        if pkey == "env":
                            env_al = _extract_yaml_alias_name(prest_orig)
                            if env_al and isinstance(anchors.get(env_al), dict):
                                for ek, ev in anchors[env_al].items():  # type: ignore[union-attr]
                                    job_env[str(ek)] = str(ev)
                                idx += 1
                                continue
                            if prest.startswith("{"):
                                je_in, next_i = _consume_balanced_yaml_flow(raw_lines, idx, prest, "{", "}")
                                if je_in is not None:
                                    for ek, ev in _parse_yaml_flow_map_entries(je_in) or []:
                                        _, ev_c = _strip_yaml_node_props(ev)
                                        job_env[ek] = "" if ev_c in ("~", "null") else _strip_yaml_inline_comment_and_quotes(ev_c)
                                idx = max(idx + 1, next_i)
                                continue
                            idx += 1
                            je_child: Optional[int] = None
                            while idx < n:
                                jer = raw_lines[idx]
                                if not jer.strip() or jer.lstrip().startswith("#"):
                                    idx += 1
                                    continue
                                jei = _yaml_line_indent(jer)
                                if jei <= jp_ind:
                                    break
                                if je_child is None:
                                    je_child = jei
                                if jei != je_child:
                                    idx += 1
                                    continue
                                jec = _strip_yaml_line_comment(jer).strip()
                                jekv = _match_yaml_key_line(jec)
                                if jekv:
                                    jek_n, jek_r = jekv
                                    raw_jea = _raw_after_colon_without_props(jer, jek_r)
                                    jev_s, nxi = _consume_yaml_scalar(raw_lines, idx, jei, raw_jea)
                                    job_env[jek_n] = jev_s
                                    idx = max(idx + 1, nxi)
                                    continue
                                idx += 1
                            continue
                        if pkey == "steps":
                            if prest.startswith("["):
                                st_seq, next_i = _consume_balanced_yaml_flow(raw_lines, idx, prest, "[", "]")
                                if st_seq is not None:
                                    job_steps.extend(_parse_steps_flow_seq(st_seq, anchors, {**wf_env, **job_env}))
                                idx = max(idx + 1, next_i)
                                continue
                            idx += 1
                            peek_s = idx
                            while peek_s < n and (not raw_lines[peek_s].strip() or raw_lines[peek_s].lstrip().startswith("#")):
                                peek_s += 1
                            if peek_s < n and _yaml_line_indent(raw_lines[peek_s]) > jp_ind:
                                pk_s_clean = _strip_yaml_line_comment(raw_lines[peek_s]).strip()
                                _, pk_s_np = _strip_yaml_node_props(pk_s_clean)
                                if pk_s_np.startswith("["):
                                    st_seq, next_i = _consume_balanced_yaml_flow(raw_lines, peek_s, pk_s_np, "[", "]")
                                    if st_seq is not None:
                                        job_steps.extend(_parse_steps_flow_seq(st_seq, anchors, {**wf_env, **job_env}))
                                    idx = max(peek_s + 1, next_i)
                                    continue
                            while idx < n:
                                st_raw = raw_lines[idx]
                                if not st_raw.strip() or st_raw.lstrip().startswith("#"):
                                    idx += 1
                                    continue
                                st_ind = _yaml_line_indent(st_raw)
                                st_clean = _strip_yaml_line_comment(st_raw).strip()
                                st_is_dash = st_clean == "-" or st_clean.startswith(("- ", "-\t"))
                                if st_ind < jp_ind or (st_ind == jp_ind and not st_is_dash):
                                    break
                                if not st_is_dash:
                                    break
                                after_dash_clean = st_clean[1:].strip()
                                if after_dash_clean.startswith("{"):
                                    fl_in, next_i = _consume_balanced_yaml_flow(raw_lines, idx, after_dash_clean, "{", "}")
                                    if fl_in is not None:
                                        job_steps.append(_parse_step_flow_map(fl_in))
                                    idx = max(idx + 1, next_i)
                                    continue
                                if after_dash_clean == "":
                                    pk_f = idx + 1
                                    while pk_f < n and (not raw_lines[pk_f].strip() or raw_lines[pk_f].lstrip().startswith("#")):
                                        pk_f += 1
                                    if pk_f < n and _yaml_line_indent(raw_lines[pk_f]) > st_ind:
                                        pk_f_clean = _strip_yaml_line_comment(raw_lines[pk_f]).strip()
                                        if pk_f_clean.startswith("{"):
                                            fl_in, next_i = _consume_balanced_yaml_flow(raw_lines, pk_f, pk_f_clean, "{", "}")
                                            if fl_in is not None:
                                                job_steps.append(_parse_step_flow_map(fl_in))
                                            idx = max(pk_f + 1, next_i)
                                            continue

                                step_d: Dict[str, object] = {"if": "", "uses": "", "run": "", "with": {}, "env": {}}
                                step_with: Dict[str, str] = {}
                                step_env_d: Dict[str, str] = {}
                                step_key_ind: Optional[int] = None
                                raw_stripped = st_raw.lstrip()
                                raw_after_dash = raw_stripped[1:]
                                st_al = _extract_yaml_alias_name(after_dash_clean)
                                if st_al and anchors and isinstance(anchors.get(st_al), dict):
                                    am = anchors[st_al]  # type: ignore[assignment]
                                    job_steps.append({
                                        "if": str(am.get("if") or ""),  # type: ignore[union-attr]
                                        "uses": str(am.get("uses") or ""),  # type: ignore[union-attr]
                                        "run": str(am.get("run") or ""),  # type: ignore[union-attr]
                                        "with": dict(am.get("with") or {}) if isinstance(am.get("with"), dict) else {},  # type: ignore[union-attr]
                                        "env": {},
                                    })
                                    idx += 1
                                    continue
                                _, after_dash_np = _strip_yaml_node_props(after_dash_clean)
                                if after_dash_np.startswith("{"):
                                    fl_in, next_i = _consume_balanced_yaml_flow(raw_lines, idx, after_dash_np, "{", "}")
                                    if fl_in is not None:
                                        job_steps.append(_parse_step_flow_map(fl_in, anchors))
                                    idx = max(idx + 1, next_i)
                                    continue
                                pad_len = len(raw_after_dash) - len(raw_after_dash.lstrip())
                                first_prop_raw = raw_after_dash.lstrip()
                                _, first_prop_np = _strip_yaml_node_props(first_prop_raw)
                                if after_dash_np:
                                    inline_ind = st_ind + 1 + len(raw_after_dash[:pad_len].expandtabs(2))
                                    synth_line = (" " * inline_ind) + first_prop_np
                                    step_key_ind = inline_ind
                                    cur_lines = raw_lines[:idx] + [synth_line] + raw_lines[idx + 1 :]
                                    sk_idx = idx
                                else:
                                    cur_lines = raw_lines
                                    sk_idx = idx + 1

                                while sk_idx < len(cur_lines):
                                    sk_raw = cur_lines[sk_idx]
                                    if not sk_raw.strip() or sk_raw.lstrip().startswith("#"):
                                        sk_idx += 1
                                        continue
                                    sk_ind = _yaml_line_indent(sk_raw)
                                    if sk_idx > idx and sk_ind <= st_ind:
                                        break
                                    sk_clean = _strip_yaml_line_comment(sk_raw).strip()
                                    if not sk_clean:
                                        sk_idx += 1
                                        continue
                                    if step_key_ind is None:
                                        step_key_ind = sk_ind
                                    if sk_ind != step_key_ind:
                                        sk_idx += 1
                                        continue
                                    sk_kv = _match_yaml_key_line(sk_clean)
                                    if not sk_kv:
                                        sk_idx += 1
                                        continue
                                    s_key, s_rest_orig = sk_kv
                                    if s_key == "<<":
                                        al_m = _extract_yaml_alias_name(s_rest_orig)
                                        if al_m and anchors and isinstance(anchors.get(al_m), dict):
                                            for mk, mv in anchors[al_m].items():  # type: ignore[union-attr]
                                                if mk in ("if", "uses", "run") and not step_d.get(mk) and isinstance(mv, str):
                                                    step_d[mk] = mv
                                                elif mk == "with" and isinstance(mv, dict):
                                                    for wk, wv in mv.items():
                                                        step_with.setdefault(str(wk), str(wv))
                                        sk_idx += 1
                                        continue
                                    s_al = _extract_yaml_alias_name(s_rest_orig)
                                    if s_key in ("if", "uses", "run"):
                                        if s_al and anchors and isinstance(anchors.get(s_al), str):
                                            step_d[s_key] = str(anchors[s_al])
                                            sk_idx += 1
                                            continue
                                        raw_s_after = _raw_after_colon_without_props(sk_raw, s_rest_orig)
                                        val_s, next_si = _consume_yaml_scalar(cur_lines, sk_idx, sk_ind, raw_s_after)
                                        step_d[s_key] = val_s
                                        sk_idx = max(sk_idx + 1, next_si)
                                        continue
                                    if s_key in ("with", "env"):
                                        target_map = step_with if s_key == "with" else step_env_d
                                        if s_al and anchors and isinstance(anchors.get(s_al), dict):
                                            for wk, wv in anchors[s_al].items():  # type: ignore[union-attr]
                                                target_map[str(wk)] = str(wv)
                                            sk_idx += 1
                                            continue
                                        _, s_rest = _strip_yaml_node_props(s_rest_orig)
                                        if s_rest.startswith("{"):
                                            w_in, next_si = _consume_balanced_yaml_flow(cur_lines, sk_idx, s_rest, "{", "}")
                                            if w_in is not None:
                                                for wk, wv in _parse_yaml_flow_map_entries(w_in) or []:
                                                    _, wv_c = _strip_yaml_node_props(wv)
                                                    target_map[wk] = "" if wv_c in ("~", "null") else _strip_yaml_inline_comment_and_quotes(wv_c)
                                            sk_idx = max(sk_idx + 1, next_si)
                                            continue
                                        sk_idx += 1
                                        w_child_ind: Optional[int] = None
                                        while sk_idx < len(cur_lines):
                                            w_raw = cur_lines[sk_idx]
                                            if not w_raw.strip() or w_raw.lstrip().startswith("#"):
                                                sk_idx += 1
                                                continue
                                            w_ind = _yaml_line_indent(w_raw)
                                            if w_ind <= sk_ind:
                                                break
                                            w_clean = _strip_yaml_line_comment(w_raw).strip()
                                            if not w_clean:
                                                sk_idx += 1
                                                continue
                                            if w_child_ind is None:
                                                _, w_np = _strip_yaml_node_props(w_clean)
                                                if w_np.startswith("{"):
                                                    w_in, next_wi = _consume_balanced_yaml_flow(cur_lines, sk_idx, w_np, "{", "}")
                                                    if w_in is not None:
                                                        for wk, wv in _parse_yaml_flow_map_entries(w_in) or []:
                                                            _, wv_c = _strip_yaml_node_props(wv)
                                                            target_map[wk] = "" if wv_c in ("~", "null") else _strip_yaml_inline_comment_and_quotes(wv_c)
                                                    sk_idx = max(sk_idx + 1, next_wi)
                                                    break
                                                w_child_ind = w_ind
                                            if w_ind != w_child_ind:
                                                sk_idx += 1
                                                continue
                                            w_kv = _match_yaml_key_line(w_clean)
                                            if not w_kv:
                                                sk_idx += 1
                                                continue
                                            wk_name, wk_rest_orig = w_kv
                                            wk_al = _extract_yaml_alias_name(wk_rest_orig)
                                            if wk_al and anchors and isinstance(anchors.get(wk_al), str):
                                                target_map[wk_name] = str(anchors[wk_al])
                                                sk_idx += 1
                                                continue
                                            raw_wk_after = _raw_after_colon_without_props(w_raw, wk_rest_orig)
                                            wv_val, next_wi = _consume_yaml_scalar(cur_lines, sk_idx, w_ind, raw_wk_after)
                                            target_map[wk_name] = wv_val
                                            sk_idx = max(sk_idx + 1, next_wi)
                                        continue
                                    sk_idx += 1
                                step_d["with"] = step_with
                                step_d["env"] = step_env_d
                                job_steps.append(step_d)
                                idx = max(idx + 1, sk_idx)
                            continue
                        idx += 1
                    for st_item in job_steps:
                        merged_e = dict(wf_env)
                        merged_e.update(job_env)
                        st_e = st_item.get("env")
                        if isinstance(st_e, dict):
                            merged_e.update({str(k): str(v) for k, v in st_e.items()})
                        st_item["env"] = merged_e
                    jobs_out.append((job_if, job_steps))
                return jobs_out
        idx += 1
    return jobs_out


def _action_tag_input_matches(raw_tn: str, norm_tag: str, expand_tauri_ver: bool = False, repo_slug: str = "") -> bool:
    if not raw_tn or raw_tn in ("~", "null") or not norm_tag:
        return True
    res_tn, has_unk = _resolve_gha_template_str(raw_tn, norm_tag, allow_repo_placeholder=False, repo_slug=repo_slug)
    if has_unk or "__GHA_EXPR__" in res_tn:
        return True
    if expand_tauri_ver:
        ver_no_v = norm_tag[1:] if norm_tag.startswith("v") else norm_tag
        res_tn = res_tn.replace("__VERSION__", ver_no_v)
    if any(mc in res_tn for mc in ("$", "`", "*", "?")):
        return True
    if res_tn.startswith("refs/tags/"):
        res_tn = res_tn[10:]
    return res_tn.strip() == norm_tag


def _step_creates_release_for_tag(step_d: Dict[str, object], norm_tag: str, repo_slug: str = "") -> bool:
    step_if = str(step_d.get("if") or "")
    if _gh_if_excludes_tag_push(step_if, norm_tag):
        return False
    env_raw = step_d.get("env")
    step_env: Dict[str, str] = {str(k): str(v) for k, v in env_raw.items()} if isinstance(env_raw, dict) else {}
    uses_val = str(step_d.get("uses") or "").strip()
    if uses_val:
        w_raw = step_d.get("with")
        w_map = w_raw if isinstance(w_raw, dict) else {}
        if re.search(r"(?:^|/)softprops/action-gh-release(?:@|$)", uses_val):
            rep_soft = str(w_map.get("repository") or "").strip()
            if rep_soft and rep_soft not in ("~", "null") and not _repo_target_matches_current(rep_soft, norm_tag, repo_slug, step_env):
                return False
            tn_soft = str(w_map.get("tag_name") or "").strip()
            return _action_tag_input_matches(tn_soft, norm_tag, expand_tauri_ver=False, repo_slug=repo_slug)
        if re.search(r"(?:^|/)ncipollo/release-action(?:@|$)", uses_val):
            rep_nc = str(w_map.get("repository") or "").strip()
            own_nc = str(w_map.get("owner") or "").strip()
            rnm_nc = str(w_map.get("repo") or "").strip()
            if rep_nc and rep_nc not in ("~", "null") and not _repo_target_matches_current(rep_nc, norm_tag, repo_slug, step_env):
                return False
            if (own_nc and own_nc not in ("~", "null")) or (rnm_nc and rnm_nc not in ("~", "null")):
                comb_nc = f"{own_nc or '__CURRENT_OWNER__'}/{rnm_nc or '__CURRENT_REPO_NAME__'}"
                if not _repo_target_matches_current(comb_nc, norm_tag, repo_slug, step_env):
                    return False
            tn_nc = str(w_map.get("tag") or w_map.get("tag_name") or "").strip()
            return _action_tag_input_matches(tn_nc, norm_tag, expand_tauri_ver=False, repo_slug=repo_slug)
        if re.search(r"(?:^|/)tauri-apps/tauri-action(?:@|$)", uses_val):
            t_owner = str(w_map.get("owner") or "").strip()
            t_repo = str(w_map.get("repo") or "").strip()
            if (t_owner and t_owner not in ("~", "null")) or (t_repo and t_repo not in ("~", "null")):
                comb_t = f"{t_owner or '__CURRENT_OWNER__'}/{t_repo or '__CURRENT_REPO_NAME__'}"
                if not _repo_target_matches_current(comb_t, norm_tag, repo_slug, step_env):
                    return False
            rn = str(w_map.get("releaseName") or "").strip()
            tn = str(w_map.get("tagName") or "").strip()
            rid = str(w_map.get("releaseId") or "").strip()
            if not rn or rn in ("~", "null") or not tn or tn in ("~", "null"):
                return False
            rn_res, rn_unk = _resolve_gha_template_str(rn, norm_tag, allow_repo_placeholder=True, repo_slug=repo_slug)
            if not rn_unk and not rn_res.strip():
                return False
            tn_res, tn_unk = _resolve_gha_template_str(tn, norm_tag, allow_repo_placeholder=True, repo_slug=repo_slug)
            if not tn_unk and not tn_res.strip():
                return False
            if rid and rid not in ("~", "null"):
                rid_res, rid_unk = _resolve_gha_template_str(rid, norm_tag, allow_repo_placeholder=True, repo_slug=repo_slug)
                if rid_unk:
                    return False
                rid_s = rid_res.strip()
                if rid_s:
                    try:
                        rid_num = float(int(rid_s, 0)) if rid_s.lower().startswith(("0x", "0b", "0o")) else float(rid_s)
                        rid_truthy = False if rid_s.lower() in ("nan", "+nan", "-nan") else (rid_num != 0.0)
                    except ValueError:
                        rid_truthy = False
                    if rid_truthy:
                        return False
            return _action_tag_input_matches(tn, norm_tag, expand_tauri_ver=True, repo_slug=repo_slug)
    run_val = str(step_d.get("run") or "")
    if run_val and _shell_script_runs_gh_release_create(run_val, norm_tag, repo_slug=repo_slug, step_env=step_env):
        return True
    return False


def _wf_jobs_create_release_for_tag(
    jobs_steps: List[Tuple[str, List[Dict[str, object]]]],
    norm_tag: str,
    repo_slug: str = "",
) -> bool:
    for job_if, steps in jobs_steps:
        if _gh_if_excludes_tag_push(job_if, norm_tag):
            continue
        for st in steps:
            if _step_creates_release_for_tag(st, norm_tag, repo_slug=repo_slug):
                return True
    return False


def _synthesize_semver_comp_samples(seg_pat: str) -> List[str]:
    p = seg_pat.strip()
    if not p or p in ("*", "**"):
        return ["0", "1"]
    if re.fullmatch(r"0|[1-9][0-9]*", p):
        return [p]
    for cand_i in range(0, 100):
        cs = str(cand_i)
        if _gh_ref_pattern_match(cs, p):
            return [cs]
    out_chars: List[str] = []
    i = 0
    n = len(p)
    while i < n:
        ch = p[i]
        if ch == "*":
            if not out_chars:
                out_chars.append("1")
            i += 1
        elif ch == "?":
            out_chars.append("1")
            i += 1
        elif ch == "[":
            end_b = p.find("]", i + 1)
            if end_b != -1:
                cls_p = p[i : end_b + 1]
                picked = "1"
                for d_ch in "1234567890":
                    if _gh_ref_pattern_match(d_ch, cls_p):
                        picked = d_ch
                        break
                out_chars.append(picked)
                i = end_b + 1
            else:
                out_chars.append("1")
                i += 1
        elif ch.isdigit():
            out_chars.append(ch)
            i += 1
        else:
            i += 1
    cand_s = "".join(out_chars).lstrip("0") or "0"
    return [cand_s]


def workflow_creates_semver_release(
    wtxt: str,
    target_tags: Optional[Tuple[str, ...]] = None,
    repo_slug: str = "",
) -> bool:
    if wtxt.startswith("\ufeff"):
        wtxt = wtxt[1:]
    raw_lines = wtxt.splitlines()
    anchors = _collect_yaml_anchors(raw_lines)
    jobs_steps = _extract_workflow_jobs_steps(raw_lines, anchors=anchors)
    if not jobs_steps:
        return False

    can_run_on_tags, unrestricted_push, saw_tags, saw_ignore, tag_pats, ignore_pats = _extract_on_push_tag_filters(
        raw_lines,
        anchors=anchors,
    )
    if not can_run_on_tags:
        return False
    if not unrestricted_push and not saw_tags and not saw_ignore:
        return False

    def _norm_caller_tag(t: str) -> str:
        return t[10:] if t.startswith("refs/tags/") else t

    if target_tags is None:
        probe_list = [
            "v0.1.0",
            "v0.1.1",
            "v0.1.0-alpha.1",
            "v0.1.0-beta.1",
            "v0.1.0-rc.1",
            "v1.0.0",
            "v1.0.1",
            "v1.2.3",
            "v1.0.0-alpha.1",
            "v1.0.0-beta.1",
            "v1.0.0-beta.1",
            "v1.0.0-rc.1",
            "v2.0.0",
            "v2.0.1",
            "v2.0.0-alpha.1",
            "v2.0.0-beta.1",
            "v2.0.0-rc.1",
            "v3.0.0",
        ]
        probe_list = list(dict.fromkeys(probe_list))
        seen_nums: List[int] = []
        seen_maj_min: List[Tuple[int, int]] = []
        cond_sources: List[str] = []
        for j_if, sts in jobs_steps:
            if j_if:
                cond_sources.append(j_if)
            for st_d in sts:
                st_if_s = str(st_d.get("if") or "")
                if st_if_s:
                    cond_sources.append(st_if_s)
                st_run_s = str(st_d.get("run") or "")
                if st_run_s:
                    cond_sources.append(st_run_s)
                w_d = st_d.get("with")
                if isinstance(w_d, dict):
                    for wv_s in w_d.values():
                        if wv_s:
                            cond_sources.append(str(wv_s))
        for raw_pat in tag_pats + ignore_pats + cond_sources:
            for sv in re.findall(
                r"v?(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:-(?:alpha|beta|rc)\.(?:0|[1-9][0-9]*))?",
                raw_pat,
            ):
                norm_sv = sv if sv.startswith("v") else f"v{sv}"
                if norm_sv not in probe_list:
                    probe_list.append(norm_sv)
                base_sv = norm_sv.split("-", 1)[0]
                for pre_sfx in ("", "-alpha.1", "-beta.1", "-rc.1"):
                    cand_sv = f"{base_sv}{pre_sfx}"
                    if cand_sv not in probe_list:
                        probe_list.append(cand_sv)
        for raw_pat in tag_pats + ignore_pats:
            clean_p = raw_pat[1:] if raw_pat.startswith("!") else raw_pat
            if clean_p.startswith("refs/tags/"):
                clean_p = clean_p[10:]
            p_core = clean_p[1:] if clean_p.startswith(("v", "V")) else clean_p
            dot_segs = p_core.split(".")
            if len(dot_segs) >= 3:
                s_maj = _synthesize_semver_comp_samples(dot_segs[0])
                s_min = _synthesize_semver_comp_samples(dot_segs[1])
                patch_head = dot_segs[2].split("-", 1)[0]
                s_pat = _synthesize_semver_comp_samples(patch_head)
                for ma in s_maj[:2]:
                    for mi in s_min[:2]:
                        for pa in s_pat[:2]:
                            for pre_sfx in ("", "-alpha.1", "-beta.1", "-rc.1"):
                                syn_t = f"v{ma}.{mi}.{pa}{pre_sfx}"
                                if syn_t not in probe_list:
                                    probe_list.append(syn_t)
            for maj_s, min_s in re.findall(r"v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", raw_pat):
                try:
                    mm = (int(maj_s), int(min_s))
                except ValueError:
                    continue
                if 0 <= mm[0] <= 9999 and 0 <= mm[1] <= 9999 and mm not in seen_maj_min:
                    seen_maj_min.append(mm)
                    if len(seen_maj_min) >= 24:
                        break
            for d_str in re.findall(r"\d+", raw_pat):
                try:
                    num = int(d_str)
                except ValueError:
                    continue
                if 0 <= num <= 9999 and num not in seen_nums:
                    seen_nums.append(num)
                    if len(seen_nums) >= 16:
                        break
        for maj_i, min_i in seen_maj_min:
            for cand in (
                f"v{maj_i}.{min_i}.0",
                f"v{maj_i}.{min_i}.1",
                f"v{maj_i}.{min_i}.0-alpha.1",
                f"v{maj_i}.{min_i}.0-beta.1",
                f"v{maj_i}.{min_i}.0-rc.1",
                f"v{maj_i}.{min_i + 1}.0",
                f"v1.{maj_i}.{min_i}",
                f"v0.{maj_i}.{min_i}",
            ):
                if cand not in probe_list:
                    probe_list.append(cand)
        for num in seen_nums:
            for cand in (
                f"v{num}.0.0",
                f"v{num}.0.1",
                f"v{num}.0.0-alpha.1",
                f"v{num}.0.0-beta.1",
                f"v{num}.0.0-rc.1",
                f"v{num + 1}.0.0",
                f"v1.{num}.0",
                f"v0.{num}.0",
                f"v1.0.{num}",
                f"v0.1.{num}",
                f"v1.2.{num}",
                f"v1.0.{num}-rc.1",
                f"v1.0.{num + 1}",
            ):
                if cand not in probe_list:
                    probe_list.append(cand)
        effective_tags: Tuple[str, ...] = tuple(probe_list)
    else:
        effective_tags = tuple(_norm_caller_tag(t) for t in target_tags if t)

    for t in effective_tags:
        if unrestricted_push:
            matched = True
        elif saw_tags:
            if not tag_pats:
                matched = False
            else:
                matched = False
                for raw_p in tag_pats:
                    neg = raw_p.startswith("!")
                    pat = raw_p[1:] if neg else raw_p
                    if not pat:
                        continue
                    if _gh_ref_pattern_match(t, pat):
                        matched = not neg
        else:
            matched = True
        if matched and not unrestricted_push and any(_gh_ref_pattern_match(t, ig) for ig in ignore_pats if ig):
            matched = False
        if matched and _wf_jobs_create_release_for_tag(jobs_steps, t, repo_slug=repo_slug):
            return True
    return False


# Normalized SHA-256 hashes of historical official release-preflight.sh templates.
# Append prior normalized template hashes here whenever a future release changes release-preflight.sh
# so lossless hot-upgrades continue without parsing arbitrary customized Bash.
KNOWN_HISTORICAL_RPF_TEMPLATE_SHA256S: Tuple[str, ...] = ()
_RPF_TEMPLATE_HASH_CACHE: Dict[str, Tuple[str, ...]] = {}

_RPF_CANONICAL_STR_RE = r"""(?:"(?:\\[^\n\r]|[^"\\$`\n\r])*"|'[^'\n\r]*'|[A-Za-z0-9._/-]*)"""
_LPR_VERIFY_LINE_RE = re.compile(r"^DEFAULT_VERIFY_CMD=" + _RPF_CANONICAL_STR_RE + r"(?:[ \t]+#[^\n\r]*)?[ \t]*$", re.M)
_LPR_PEER_LINE_RE = re.compile(r"^DEFAULT_PEER_CMD=" + _RPF_CANONICAL_STR_RE + r"(?:[ \t]+#[^\n\r]*)?[ \t]*$", re.M)
_RPF_BUILD_LINE_RE = re.compile(r"^DEFAULT_RELEASE_BUILD_CMD=" + _RPF_CANONICAL_STR_RE + r"(?:[ \t]+#[^\n\r]*)?[ \t]*$", re.M)
_RPF_PEER_LINE_RE = re.compile(r"^DEFAULT_PEER_CMD=" + _RPF_CANONICAL_STR_RE + r"(?:[ \t]+#[^\n\r]*)?[ \t]*$", re.M)
_RPF_PUB_LINE_RE = re.compile(
    r"""^DEFAULT_RELEASE_ASSET_PUBLISHER=(?:"([A-Za-z0-9._-]*)"|'([A-Za-z0-9._-]*)'|([A-Za-z0-9._-]*))(?:[ \t]+#[^\n\r]*)?[ \t]*$""",
    re.M,
)


def _normalize_canonical_rpf(script_text: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Normalize the 3 canonical DEFAULT_* header lines of an official release-preflight.sh template."""
    if "\x00" in script_text or "\r" in script_text:
        return None, None, "NUL or CR byte not allowed in canonical release-preflight.sh"
    build_matches = list(_RPF_BUILD_LINE_RE.finditer(script_text))
    if len(build_matches) != 1:
        return None, None, f"Expected 1 canonical DEFAULT_RELEASE_BUILD_CMD assignment, found {len(build_matches)}"
    out = (
        script_text[: build_matches[0].start()]
        + 'DEFAULT_RELEASE_BUILD_CMD="<CANONICAL>"'
        + script_text[build_matches[0].end() :]
    )
    peer_matches = list(_RPF_PEER_LINE_RE.finditer(out))
    if len(peer_matches) != 1:
        return None, None, f"Expected 1 canonical DEFAULT_PEER_CMD assignment, found {len(peer_matches)}"
    out = out[: peer_matches[0].start()] + 'DEFAULT_PEER_CMD="<CANONICAL>"' + out[peer_matches[0].end() :]
    pub_matches = list(_RPF_PUB_LINE_RE.finditer(out))
    if len(pub_matches) != 1:
        return None, None, f"Expected 1 canonical DEFAULT_RELEASE_ASSET_PUBLISHER assignment, found {len(pub_matches)}"
    m_pub = pub_matches[0]
    pub_val = (
        m_pub.group(1)
        if m_pub.group(1) is not None
        else (m_pub.group(2) if m_pub.group(2) is not None else (m_pub.group(3) or ""))
    )
    out = out[: m_pub.start()] + 'DEFAULT_RELEASE_ASSET_PUBLISHER="<CANONICAL>"' + out[m_pub.end() :]
    return hashlib.sha256(out.encode("utf-8")).hexdigest(), pub_val, None


def _get_known_rpf_template_hashes(bundle_root: Optional[pathlib.Path] = None) -> Tuple[str, ...]:
    root = bundle_root or resolve_bundle_root()
    cache_key = str(root.resolve())
    cached = _RPF_TEMPLATE_HASH_CACHE.get(cache_key)
    if cached is not None:
        return cached
    hashes: List[str] = list(KNOWN_HISTORICAL_RPF_TEMPLATE_SHA256S)
    for pb_name in (CLI_PLAYBOOK_NAME, ORCA_PLAYBOOK_NAME):
        pb_path = root / pb_name
        if pb_path.is_file():
            rpf_tpl = extract_fenced_blocks_in_section(pb_path.read_text(encoding="utf-8"), r"^#### 2\.5 ")[0]
            digest, _, err = _normalize_canonical_rpf(rpf_tpl)
            if err or not digest:
                raise ValueError(f"Official {pb_name} release-preflight.sh template failed canonical normalization: {err}")
            if digest not in hashes:
                hashes.append(digest)
    result = tuple(hashes)
    _RPF_TEMPLATE_HASH_CACHE[cache_key] = result
    return result


def extract_release_asset_publisher_config(
    script_text: str,
    bundle_root: Optional[pathlib.Path] = None,
) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Preserve DEFAULT_RELEASE_ASSET_PUBLISHER only from canonical official release-preflight.sh templates."""
    supported_hint = "|".join(SUPPORTED_RELEASE_ASSET_PUBLISHERS)
    if "\x00" in script_text:
        return (
            None,
            None,
            f"Embedded NUL byte not allowed in release-preflight.sh; pass --release-asset-publisher <{supported_hint}|clear>",
        )
    known_hashes = _get_known_rpf_template_hashes(bundle_root)
    digest, pub_val, norm_err = _normalize_canonical_rpf(script_text)
    if norm_err is None and digest in known_hashes:
        assert pub_val is not None
        if pub_val != "" and pub_val not in SUPPORTED_RELEASE_ASSET_PUBLISHERS:
            return (
                None,
                pub_val,
                f"Invalid existing DEFAULT_RELEASE_ASSET_PUBLISHER={pub_val!r}: pass --release-asset-publisher <{supported_hint}|clear> to replace it",
            )
        if pub_val == "":
            return 'DEFAULT_RELEASE_ASSET_PUBLISHER=""', "", None
        return f'DEFAULT_RELEASE_ASSET_PUBLISHER="{pub_val}"', pub_val, None

    # Legacy pre-v3.4 / pre-v2.4 release-preflight.sh had no DEFAULT_RELEASE_ASSET_PUBLISHER variable at all.
    # Allow silent upgrade to the fail-closed default ("") only when neither the variable nor its prefix appears;
    # otherwise fail closed so customized scripts never silently revert policy or promote local-explicit.
    if "DEFAULT_RELEASE_ASSET_PUBLISHER" not in script_text and "DEFAULT_RELEASE_ASSET_" not in script_text:
        return None, None, None

    return (
        None,
        None,
        f"Existing release-preflight.sh has custom or non-canonical changes affecting DEFAULT_RELEASE_ASSET_PUBLISHER; pass --release-asset-publisher <{supported_hint}|clear> to confirm the intended distribution policy",
    )


def replace_bash_assignment(script_text: str, var_name: str, replacement_line: str) -> str:
    pat = re.compile(
        r"^"
        + re.escape(var_name)
        + r"""=(?:"(?:\\.|[^"\\])*"|'[^']*'|[^\s"'#]*)(?:[ \t]+#[^\n]*)?[ \t]*$""",
        re.M,
    )
    out, count = pat.subn(lambda _: replacement_line, script_text, count=1)
    if count == 0:
        raise ValueError(f"Assignment {var_name}=... not found in template")
    return out


def escape_bash_double_quoted(val: str) -> str:
    if "\n" in val or "\r" in val or "\x00" in val:
        raise ValueError("Single-line shell command variable cannot contain NUL or newline characters")
    return (
        val.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("$", "\\$")
        .replace("`", "\\`")
    )


def escape_toml_basic_string(val: str) -> str:
    if "\n" in val or "\r" in val:
        raise ValueError("Single-line TOML verify command cannot contain newline characters")
    return val.replace("\\", "\\\\").replace('"', '\\"').replace("\t", "\\t")


def _locate_gate5_run_span(step_txt: str) -> Optional[Tuple[int, int, List[str]]]:
    """Locate the `run:` property line range `(start_line_idx, end_line_idx, body_lines)` inside a single indent-6 YAML step."""
    lines = step_txt.splitlines(True)
    step_item_idxs = [i for i, ln in enumerate(lines) if re.match(r"^      -(?:[ \t]|$)", ln)]
    if len(step_item_idxs) != 1:
        return None
    run_idx = -1
    run_after = ""
    for i in range(step_item_idxs[0], len(lines)):
        ln_no_eol = lines[i].rstrip("\r\n")
        m_r = re.match(r"^(?:      -[ \t]+|        )['\"]?run['\"]?:[ \t]*(.*)$", ln_no_eol)
        if m_r:
            run_idx = i
            run_after = m_r.group(1)
            break
    if run_idx == -1:
        return None
    m_blk = re.match(r"^(?:([|>][0-9+-]*)[ \t]*(?:#.*)?|(?:#.*)?)$", run_after.strip())
    if m_blk:
        end_idx = run_idx + 1
        raw_body: List[str] = []
        while end_idx < len(lines):
            bln = lines[end_idx]
            bstripped = bln.strip()
            if not bstripped:
                raw_body.append(bln)
                end_idx += 1
                continue
            b_ind = len(bln) - len(bln.lstrip(" "))
            if b_ind <= 8:
                break
            raw_body.append(bln)
            end_idx += 1
        while raw_body and not raw_body[-1].strip():
            raw_body.pop()
            end_idx -= 1
        body_lines = [
            x.strip()
            for x in raw_body
            if x.strip() and not x.strip().startswith("#")
        ]
        return run_idx, end_idx, body_lines

    inline_clean = _strip_yaml_inline_comment_and_quotes(run_after)
    body_lines = [inline_clean.strip()] if inline_clean.strip() else []
    return run_idx, run_idx + 1, body_lines


def _is_uninitialized_gate5_step(step_txt: str) -> bool:
    span = _locate_gate5_run_span(step_txt)
    if span is None:
        return False
    _, _, body_lines = span
    if len(body_lines) != 1:
        return False
    only_ln = body_lines[0]
    if re.fullmatch(r"<Initializer Agent [^>\n]+>", only_ln):
        return True
    if re.fullmatch(r"""echo[ \t]+["']<Initializer Agent [^"'>\n]*替换为[^"'>\n]*>["']""", only_ln):
        return True
    return False


def _replace_gate5_step_run_cmd(step_txt: str, cmd_body: str) -> Optional[str]:
    """Replace the `run:` scalar of an existing Gate 5 step while preserving leading comments and sibling YAML step properties."""
    span = _locate_gate5_run_span(step_txt)
    if span is None:
        return None
    run_start, run_end, _ = span
    lines = step_txt.splitlines(True)
    indented_body = format_yaml_run_lines(cmd_body)
    first_ln = lines[run_start]
    is_dash_run = bool(re.match(r"^      -[ \t]+['\"]?run['\"]?:", first_ln))
    new_run_hdr = ("      - run: |2\n" if is_dash_run else "        run: |2\n")
    new_run_blk = f"{new_run_hdr}{indented_body}\n"
    rebuilt = "".join(lines[:run_start]) + new_run_blk + "".join(lines[run_end:])
    has_env = any(re.match(r"^(?:      -[ \t]+|        )['\"]?env['\"]?:(?:[ \t]|$)", ln.rstrip("\r\n")) for ln in lines)
    if not has_env and not is_dash_run:
        r_lines = rebuilt.splitlines(True)
        for ri, rln in enumerate(r_lines):
            if re.match(r"^        run: \|2$", rln.rstrip("\r\n")):
                env_inject = (
                    "        env:\n"
                    "          BASE_SHA: ${{ steps.shas.outputs.base }}\n"
                    "          HEAD_SHA: ${{ steps.shas.outputs.head }}\n"
                )
                r_lines.insert(ri, env_inject)
                rebuilt = "".join(r_lines)
                break
    return rebuilt


def _split_leading_step_comments(step_txt: str) -> Tuple[str, str]:
    """Separate leading blank/`      #` comment lines from the indent-6 YAML step body starting at `      -`."""
    lines = step_txt.splitlines(True)
    for i, ln in enumerate(lines):
        if re.match(r"^      -(?:[ \t]|$)", ln):
            return "".join(lines[:i]), "".join(lines[i:])
    return "", step_txt


def _is_complete_single_line_yaml_scalar(raw_after_colon: str) -> bool:
    """Return True only if `raw_after_colon` is a closed single-line plain or quoted YAML scalar (never block/anchor/unclosed quote)."""
    s = raw_after_colon.strip()
    if not s:
        return False
    if s[0] in ("|", ">", "&", "*", "!", "{", "}", "[", "]", "?", "@", "`", "%", ","):
        return False
    if s[0] == "'":
        i = 1
        while i < len(s):
            if s[i] == "'":
                if i + 1 < len(s) and s[i + 1] == "'":
                    i += 2
                    continue
                tail = s[i + 1 :].strip()
                return tail == "" or tail.startswith("#")
            i += 1
        return False
    if s[0] == '"':
        i = 1
        while i < len(s):
            if s[i] == "\\" and i + 1 < len(s):
                i += 2
                continue
            if s[i] == '"':
                tail = s[i + 1 :].strip()
                return tail == "" or tail.startswith("#")
            i += 1
        return False
    return True


def _format_gate5_if_yaml_scalar(expr: str, flow_style: bool) -> str:
    if flow_style:
        return json.dumps(expr, ensure_ascii=False)
    if ": " in expr or " #" in expr or "\n" in expr or "\r" in expr or expr.endswith(":"):
        return json.dumps(expr, ensure_ascii=False)
    return expr


def _find_gate5_node_in_workflow_doc(root: object, yaml_mod: object, g5_start: int, g5_end: int) -> Optional[object]:
    """Locate the Gate 5 MappingNode inside a full-workflow `yaml.compose` AST matching `[g5_start, g5_end]`."""
    MappingNode = getattr(yaml_mod, "MappingNode")
    SequenceNode = getattr(yaml_mod, "SequenceNode")
    ScalarNode = getattr(yaml_mod, "ScalarNode")
    if not isinstance(root, MappingNode):
        return None
    jobs_node = None
    for jk, jv in root.value:
        if isinstance(jk, ScalarNode) and jk.value == "jobs" and isinstance(jv, MappingNode):
            jobs_node = jv
            break
    if jobs_node is None:
        return None
    for _, job_val in jobs_node.value:
        if not isinstance(job_val, MappingNode):
            continue
        for sk, sv in job_val.value:
            if isinstance(sk, ScalarNode) and sk.value == "steps" and isinstance(sv, SequenceNode):
                for item in sv.value:
                    if isinstance(item, MappingNode):
                        if item.start_mark.index >= g5_start and item.end_mark.index <= g5_end:
                            return item
    return None


def _ensure_gate5_stack_guard(step_txt: str, full_wf_text: str = "") -> Tuple[str, bool]:
    """Attach or merge `steps.shas.outputs.run_gate5 == 'true'` via in-place YAML AST source-span patching.

    Uses PyYAML `yaml.compose()` to locate exact property spans (`start_mark`/`end_mark`) and edits ONLY the `if`
    property span (or inserts a single `if:` line at an exact mapping boundary), never re-serializing `env`, `run`,
    anchors (`&`/`*`), YAML 1.1 scalars (`on`/`off`), comments, or sibling jobs. On minimal hosts lacking PyYAML,
    falls back to a strict canonical-template allowlist and preserves custom steps verbatim with a warning.
    """
    guard_expr = "steps.shas.outputs.run_gate5 == 'true'"
    leading_comments, body_txt = _split_leading_step_comments(step_txt)
    if not body_txt.strip():
        return step_txt, True

    try:
        import yaml as _yaml  # type: ignore
    except ImportError:
        _yaml = None

    if _yaml is not None:
        MappingNode = _yaml.MappingNode
        SequenceNode = _yaml.SequenceNode
        ScalarNode = _yaml.ScalarNode

        step_node = None
        base_off = 0
        used_full_doc = False
        doc_prefix = "steps:\n"
        doc_txt = doc_prefix + body_txt
        try:
            root = _yaml.compose(doc_txt)
            if (
                isinstance(root, MappingNode)
                and len(root.value) == 1
                and isinstance(root.value[0][1], SequenceNode)
                and len(root.value[0][1].value) == 1
                and isinstance(root.value[0][1].value[0], MappingNode)
            ):
                step_node = root.value[0][1].value[0]
                base_off = len(doc_prefix)
        except Exception:
            step_node = None

        if step_node is None and full_wf_text:
            g5_off = full_wf_text.find(body_txt)
            if g5_off != -1:
                try:
                    full_root = _yaml.compose(full_wf_text)
                    found = _find_gate5_node_in_workflow_doc(full_root, _yaml, g5_off, g5_off + len(body_txt))
                    if isinstance(found, MappingNode):
                        step_node = found
                        base_off = g5_off
                        used_full_doc = True
                except Exception:
                    step_node = None

        if step_node is None:
            return step_txt, True

        orig_non_if_count = 0
        if_pairs: List[Tuple[object, object]] = []
        for kn, vn in step_node.value:
            if isinstance(kn, ScalarNode) and kn.value == "if":
                if_pairs.append((kn, vn))
            else:
                orig_non_if_count += 1

        if len(if_pairs) > 1:
            return step_txt, True

        new_body: Optional[str] = None
        expected_if = guard_expr

        if len(if_pairs) == 1:
            if_k, if_v = if_pairs[0]
            if not isinstance(if_v, ScalarNode):
                return step_txt, True
            if if_v.tag == "tag:yaml.org,2002:null" and str(if_v.value) in ("", "~", "null", "Null", "NULL"):
                ex_str = ""
            else:
                ex_str = re.sub(r"[ \t]*\r?\n[ \t]*", " ", str(if_v.value)).strip()
            m_wrap = re.fullmatch(r"\$\{\{\s*(.*?)\s*\}\}", ex_str, flags=re.S)
            if m_wrap:
                ex_str = m_wrap.group(1).strip()
            if re.search(r"steps\.shas\.outputs\.run_gate5\s*==\s*['\"]true['\"]", ex_str):
                return step_txt, False
            expected_if = f"{guard_expr} && ({ex_str})" if ex_str else guard_expr
            yaml_val = _format_gate5_if_yaml_scalar(expected_if, bool(step_node.flow_style))

            in_step_bounds = (
                step_node.start_mark.index <= if_v.start_mark.index <= if_v.end_mark.index <= step_node.end_mark.index
            )
            if in_step_bounds:
                vs = if_v.start_mark.index - base_off
                ve = if_v.end_mark.index - base_off
                if 0 <= vs <= ve <= len(body_txt):
                    if vs == ve:
                        if vs > 0 and body_txt[vs - 1] == ":":
                            new_body = body_txt[:vs] + f" {yaml_val}" + body_txt[ve:]
                        else:
                            # Explicit `? if` without `:` line (implicit null value)
                            step_col = step_node.start_mark.column
                            line_st = body_txt.rfind("\n", 0, vs) + 1
                            nl_pre = "" if (line_st == 0 or body_txt[line_st - 1] == "\n") else "\n"
                            new_body = body_txt[:line_st] + nl_pre + f"{' ' * step_col}: {yaml_val}\n" + body_txt[line_st:]
                    else:
                        raw_slice = body_txt[vs:ve]
                        m_anc = re.match(r"^(&[^\s,\[\]{}]+)[ \t\r\n]+", raw_slice)
                        anc_prefix = (m_anc.group(1) + " ") if m_anc else ""
                        nl_suffix = "\n" if raw_slice.endswith("\n") else ""
                        new_body = body_txt[:vs] + anc_prefix + yaml_val + nl_suffix + body_txt[ve:]
            else:
                # `if: *alias` pointing outside Gate 5: replace only the `*alias` token right after key `if` (skipping `#` comments)
                ke = if_k.end_mark.index - base_off
                if 0 <= ke <= len(body_txt):
                    for m_al in re.finditer(r"#[^\n]*|(\*[^\s,\[\]{}]+)", body_txt[ke:]):
                        if m_al.group(1):
                            as_i = ke + m_al.start(1)
                            ae_i = ke + m_al.end(1)
                            new_body = body_txt[:as_i] + yaml_val + body_txt[ae_i:]
                            break
        else:
            # No existing `if` key: insert ONE single `if:` entry in-place without touching any sibling key/value
            if step_node.flow_style:
                se = step_node.end_mark.index - base_off
                close_i = body_txt.rfind("}", 0, se)
                if close_i != -1:
                    prev_i = close_i - 1
                    while prev_i >= 0 and body_txt[prev_i] in (" ", "\t", "\r", "\n"):
                        prev_i -= 1
                    flow_val = _format_gate5_if_yaml_scalar(guard_expr, True)
                    if prev_i >= 0 and body_txt[prev_i] == "{":
                        ins_txt = f"if: {flow_val}"
                    elif prev_i >= 0 and body_txt[prev_i] == ",":
                        ins_txt = f" if: {flow_val}"
                    else:
                        ins_txt = f", if: {flow_val}"
                    new_body = body_txt[:close_i] + ins_txt + body_txt[close_i:]
            else:
                step_col = step_node.start_mark.column
                ins_line = f"{' ' * step_col}if: {guard_expr}\n"
                inserted = False
                if (
                    len(step_node.value) >= 2
                    and isinstance(step_node.value[0][0], ScalarNode)
                    and step_node.value[0][0].value == "name"
                ):
                    k1 = step_node.value[1][0]
                    k1_idx = k1.start_mark.index - base_off
                    line_st = body_txt.rfind("\n", 0, k1_idx) + 1
                    if 0 <= line_st <= k1_idx and k1.start_mark.column == step_col and body_txt[line_st:k1_idx] == (" " * step_col):
                        new_body = body_txt[:line_st] + ins_line + body_txt[line_st:]
                        inserted = True
                if not inserted:
                    se = step_node.end_mark.index - base_off
                    if 0 <= se <= len(body_txt):
                        nl_pre = "" if (se == 0 or body_txt[se - 1] == "\n") else "\n"
                        new_body = body_txt[:se] + nl_pre + ins_line + body_txt[se:]

        if new_body is None:
            return step_txt, True

        # Post-edit AST verification gate: prove valid YAML, single expected `if`, and zero lost sibling keys
        try:
            if used_full_doc and full_wf_text:
                ver_full = full_wf_text[:base_off] + new_body + full_wf_text[base_off + len(body_txt) :]
                ver_root = _yaml.compose(ver_full)
                ver_step = _find_gate5_node_in_workflow_doc(ver_root, _yaml, base_off, base_off + len(new_body))
            else:
                ver_root = _yaml.compose(doc_prefix + new_body)
                ver_step = (
                    ver_root.value[0][1].value[0]
                    if (
                        isinstance(ver_root, MappingNode)
                        and len(ver_root.value) == 1
                        and isinstance(ver_root.value[0][1], SequenceNode)
                        and len(ver_root.value[0][1].value) == 1
                        and isinstance(ver_root.value[0][1].value[0], MappingNode)
                    )
                    else None
                )
            if isinstance(ver_step, MappingNode):
                v_ifs = [vn for kn, vn in ver_step.value if isinstance(kn, ScalarNode) and kn.value == "if"]
                v_non_ifs = sum(1 for kn, _ in ver_step.value if not (isinstance(kn, ScalarNode) and kn.value == "if"))
                if (
                    len(v_ifs) == 1
                    and isinstance(v_ifs[0], ScalarNode)
                    and v_ifs[0].value == expected_if
                    and v_non_ifs == orig_non_if_count
                ):
                    return leading_comments + new_body, False
        except Exception:
            pass

        return step_txt, True

    # Minimal-host fallback when PyYAML is not installed: strict canonical allowlist (rejects `?` explicit keys, multiline `name:`, custom `if:`)
    body_lines = body_txt.splitlines(True)
    if not body_lines:
        return step_txt, True

    has_explicit_q_key = any(
        re.match(r"^(?:      -[ \t]+|        )\?(?:[ \t]|$)", ln.rstrip("\r\n"))
        for ln in body_lines
    )
    if has_explicit_q_key:
        return step_txt, True

    has_if_key = any(
        re.match(r"^(?:      -[ \t]+|        )['\"]?if['\"]?[ \t]*:", ln.rstrip("\r\n"))
        for ln in body_lines
    )
    if has_if_key:
        if "steps.shas.outputs.run_gate5" in body_txt:
            return step_txt, False
        return step_txt, True

    for ln in body_lines:
        stripped = ln.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if (len(ln) - len(ln.lstrip(" "))) < 6:
            return step_txt, True

    m_name = re.match(r"^      - name:[ \t]+(.+)$", body_lines[0].rstrip("\r\n"))
    if not m_name or not _is_complete_single_line_yaml_scalar(m_name.group(1)):
        return step_txt, True

    next_non_blank: Optional[str] = None
    for ln in body_lines[1:]:
        if ln.strip():
            next_non_blank = ln.rstrip("\r\n")
            break
    if not next_non_blank or not re.match(
        r"^        (?:id|env|run|shell|working-directory|uses|with|timeout-minutes|continue-on-error):(?:[ \t]|$)",
        next_non_blank,
    ):
        return step_txt, True

    first_ln = body_lines[0] if body_lines[0].endswith("\n") else (body_lines[0] + "\n")
    updated = leading_comments + first_ln + f"        if: {guard_expr}\n" + "".join(body_lines[1:])
    return updated, False


def _parse_step_top_name_real_yaml(step_only: str) -> Tuple[bool, bool, Optional[str]]:
    """Parse top-level 'name' scalar of a single workflow step via real YAML AST (PyYAML or Ruby Psych).

    Returns (parser_available, parsed_ok, top_level_name_or_None).
    """
    try:
        import yaml as _yaml  # type: ignore

        try:
            evs = list(_yaml.parse("steps:\n" + step_only))
            depth = 0
            step_maps = 0
            at_key = True
            expect_name = False
            name_val: Optional[str] = None
            seen_steps_key = False
            for ev in evs:
                if isinstance(ev, (_yaml.MappingStartEvent, _yaml.SequenceStartEvent)):
                    depth += 1
                    if depth == 3:
                        if not isinstance(ev, _yaml.MappingStartEvent):
                            return True, False, None
                        step_maps += 1
                        at_key = True
                    elif depth == 4 and expect_name:
                        return True, False, None
                elif isinstance(ev, (_yaml.MappingEndEvent, _yaml.SequenceEndEvent)):
                    if depth == 4 and step_maps == 1:
                        at_key = not at_key
                    depth -= 1
                elif depth == 1 and isinstance(ev, _yaml.ScalarEvent):
                    if ev.value == "steps" and not seen_steps_key:
                        seen_steps_key = True
                    else:
                        return True, False, None
                elif depth == 2 and not isinstance(ev, (_yaml.MappingEndEvent, _yaml.SequenceEndEvent)):
                    return True, False, None
                elif depth == 3 and step_maps == 1:
                    if at_key:
                        expect_name = isinstance(ev, _yaml.ScalarEvent) and ev.value == "name"
                        at_key = False
                    else:
                        if expect_name:
                            if not isinstance(ev, _yaml.ScalarEvent):
                                return True, False, None
                            name_val = str(ev.value).strip()
                            expect_name = False
                        at_key = True
            return (True, True, name_val) if (seen_steps_key and step_maps == 1) else (True, False, None)
        except Exception:
            return True, False, None
    except ImportError:
        pass

    ruby_bin = shutil.which("ruby")
    if ruby_bin:
        try:
            r_rb = subprocess.run(
                [
                    ruby_bin,
                    "-ryaml",
                    "-rjson",
                    "-e",
                    "doc = Psych.parse(STDIN.read); "
                    "seq = doc && doc.root.is_a?(Psych::Nodes::Mapping) && doc.root.children.length == 2 ? doc.root.children[1] : nil; "
                    "m = seq.is_a?(Psych::Nodes::Sequence) && seq.children.length == 1 && seq.children[0].is_a?(Psych::Nodes::Mapping) ? seq.children[0] : nil; "
                    "nm = nil; "
                    "if m; m.children.each_slice(2) { |k, v| if k.is_a?(Psych::Nodes::Scalar) && k.value == 'name' && v.is_a?(Psych::Nodes::Scalar); nm = v.value.strip; break; end }; end; "
                    "puts JSON.generate({'ok' => !m.nil?, 'name' => nm})",
                ],
                input="steps:\n" + step_only,
                text=True,
                capture_output=True,
                timeout=10,
            )
            if r_rb.returncode == 0 and r_rb.stdout.strip():
                obj = json.loads(r_rb.stdout)
                if obj.get("ok"):
                    raw_nm = obj.get("name")
                    return True, True, (str(raw_nm).strip() if isinstance(raw_nm, str) else None)
            return True, False, None
        except Exception:
            return True, False, None
    return False, False, None


def _step_gate_name_status(step_txt: str, gate_pat: str) -> Optional[bool]:
    """Return True/False when step top-level 'name' is deterministically known, or None if ambiguous/unparseable."""
    if "Gate " not in step_txt:
        return False
    _, body_txt = _split_leading_step_comments(step_txt)
    step_only, _ = _split_trailing_non_step_tail(body_txt)
    if not re.match(r"^      -(?:[ \t]|$)", step_only):
        return False
    parser_avail, parsed_ok, parsed_name = _parse_step_top_name_real_yaml(step_only)
    if parser_avail:
        if not parsed_ok:
            return None
        return bool(parsed_name and re.match(gate_pat, parsed_name))

    # No real YAML parser (neither PyYAML nor Ruby): fail-closed on flow mappings or explicit complex keys.
    if re.match(r"^      -[ \t]+(?:\{|\?(?:[ \t]|$))", step_only) or re.search(r"^        \?(?:[ \t]|$)", step_only, flags=re.M):
        return None

    in_block_scalar = False
    for ln in step_only.splitlines():
        if in_block_scalar:
            if ln.strip() and (len(ln) - len(ln.lstrip(" "))) <= 8:
                in_block_scalar = False
            else:
                continue
        m_nm = re.match(r"^(?:      -[ \t]+|        )['\"]?name['\"]?:[ \t]*(.*)$", ln)
        if m_nm:
            raw_nm = m_nm.group(1).strip()
            if not raw_nm or re.match(r"^[|>](?:[+-][0-9]?|[0-9][+-]?)?(?:[ \t]+#.*)?$", raw_nm):
                return None
            nm_val = _strip_yaml_inline_comment_and_quotes(raw_nm)
            if re.match(gate_pat, nm_val):
                return True
        if re.match(r"^(?:      -[ \t]+|        )[^#\n]*:[ \t]*[|>](?:[+-][0-9]?|[0-9][+-]?)?[ \t]*(?:#.*)?$", ln):
            in_block_scalar = True
    return False


def _step_has_gate_name(step_txt: str, gate_pat: str) -> bool:
    return _step_gate_name_status(step_txt, gate_pat) is True


def _split_trailing_non_step_tail(step_txt: str) -> Tuple[str, str]:
    """Detach any subsequent top-level YAML section/job (indent < 6) appended after a Gate 5 step."""
    lines = step_txt.splitlines(True)
    saw_step = False
    for i, ln in enumerate(lines):
        if not saw_step:
            if re.match(r"^      -(?:[ \t]|$)", ln):
                saw_step = True
            continue
        stripped = ln.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if (len(ln) - len(ln.lstrip(" "))) < 6:
            cut = i
            while cut > 0:
                prev = lines[cut - 1]
                p_strip = prev.strip()
                if not p_strip or (p_strip.startswith("#") and (len(prev) - len(prev.lstrip(" "))) < 6):
                    cut -= 1
                else:
                    break
            return "".join(lines[:cut]), "".join(lines[cut:])
    return step_txt, ""


def _split_gate5_tail_parts_checked(wf_text: str, *, include_gate4c: bool = False) -> Tuple[Optional[Tuple[str, str, str]], bool]:
    lines = wf_text.splitlines(True)
    step_starts: List[int] = []
    n = len(lines)
    i = 0
    while i < n:
        ln = lines[i]
        if re.match(
            r"^      -(?:[ \t]+(?:\?(?:[ \t]|$)|\{|['\"]?(?:name|uses|run|id|if|env|with|working-directory|shell|timeout-minutes|continue-on-error)['\"]?:)|[ \t]*$)",
            ln.rstrip("\r\n"),
        ):
            start_i = i
            while start_i > 0:
                prev_ln = lines[start_i - 1]
                if re.match(r"^      #.*$", prev_ln.rstrip("\r\n")):
                    start_i -= 1
                elif not prev_ln.strip() and start_i - 1 > 0 and re.match(r"^      #.*$", lines[start_i - 2].rstrip("\r\n")):
                    if not step_starts or start_i - 2 >= step_starts[-1]:
                        start_i -= 1
                    else:
                        break
                else:
                    break
            if step_starts and start_i < step_starts[-1]:
                start_i = i
            step_starts.append(start_i)
        i += 1
    if not step_starts:
        return None, False
    parts: List[str] = []
    if step_starts[0] > 0:
        parts.append("".join(lines[: step_starts[0]]))
    for idx_s, st_line in enumerate(step_starts):
        end_line = step_starts[idx_s + 1] if idx_s + 1 < len(step_starts) else n
        parts.append("".join(lines[st_line:end_line]))

    gov_pat = r"^Gate (?:0|1|2|3|4|4b|4c)\b" if include_gate4c else r"^Gate (?:0|1|2|3|4|4b)\b"
    last_gov_idx = -1
    for idx, part in enumerate(parts):
        gov_st = _step_gate_name_status(part, gov_pat)
        if gov_st is None:
            return None, True
        if gov_st:
            last_gov_idx = idx
    if last_gov_idx == -1 or last_gov_idx + 1 >= len(parts):
        return None, False
    tail_parts = parts[last_gov_idx + 1 :]
    g5_idx = -1
    for r_idx, tp in enumerate(tail_parts):
        g5_st = _step_gate_name_status(tp, r"^Gate 5\b")
        if g5_st is None:
            return None, True
        if g5_st:
            g5_idx = r_idx
            break
    if g5_idx == -1:
        return None, False
    pre_s = "".join(tail_parts[:g5_idx])
    g5_raw = tail_parts[g5_idx]
    g5_s, trailing_jobs = _split_trailing_non_step_tail(g5_raw)
    post_s = trailing_jobs + "".join(tail_parts[g5_idx + 1 :])
    return (pre_s, g5_s, post_s), False


def _split_gate5_tail_parts(wf_text: str) -> Optional[Tuple[str, str, str]]:
    res, _ = _split_gate5_tail_parts_checked(wf_text)
    return res


def extract_existing_gate5_block(wf_text: str) -> Optional[str]:
    split_res = _split_gate5_tail_parts(wf_text)
    if split_res is None:
        return None
    pre_s, g5_s, post_s = split_res
    if _is_uninitialized_gate5_step(g5_s):
        return None
    return (pre_s + g5_s + post_s).rstrip() + "\n"


TIER_RANKS: Dict[str, int] = {"skip": 0, "docs-skip": 1, "light": 2, "heavy": 3}
TIER_STEP_NAMES: Dict[str, str] = {
    "skip": "Tier: skip — Non-bottom Stack or Draft PR (Deferred)",
    "docs-skip": "Tier: docs-skip — Pure Documentation Change",
    "light": "Tier: light — Fast Lint, Typecheck and Affected Unit Tests",
    "heavy": "Tier: heavy — Full Build, Integration and E2E Suite",
}
SOURCE_REPO_HEAVY_PATH_REGEX = (
    r"^(MULTI_AGENT_BOOTSTRAP_PLAYBOOK\.md|ORCA_FLEET_GOVERNANCE_PLAYBOOK\.md|"
    r"skills/yh-workflow-bootstrap/references/(MULTI_AGENT_BOOTSTRAP|ORCA_FLEET_GOVERNANCE)_PLAYBOOK\.md|"
    r"scripts/(yh-wf|verify-playbooks)\.py|skills/yh-workflow-bootstrap/scripts/yh-wf\.py)$"
)
SOURCE_REPO_DOCS_SKIP_EXCLUDE_REGEX = r"^(skills/.*\.md|\.claude-plugin/|plugins/)"
_HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
_HEAVY_LABEL_RE = re.compile(r"^(?:contract-spine|breaking-change|release-train|full-ci)$")
_PROTECTED_EXEC_PATH_RE = re.compile(
    r"^(?:\.github/|scripts/local-peer-review\.sh$|scripts/release-preflight\.sh$|\.contract-paths$|"
    r"\.agents/skills/ship-(?:stack|release)/|\.claude/commands/ship-(?:stack|release)\.md$)"
)
_GATE4B_EXCLUDED_RE = re.compile(
    r"(?:^|/)docs/|\.md$|(?:^|/)(?:tests?|__tests__|e2e|testdata)/|"
    r"(?:^|/)test_[^/]+\.py$|_test\.(?:go|py|rs)$|\.(?:test|spec)\.[A-Za-z0-9]+$|Tests?\.(?:java|kt|cs)$"
)
_GATE4B_CONTRACT_RE = re.compile(
    r"(?:^|/)migrations/|(?:^|/)alembic/versions/|(?:^|/)schema\.prisma$|(?:^|/)schema\.sql$|"
    r"(?:^|/)drizzle/.*schema\.(?:ts|js)$|(?:^|/)(?:db|database|sql)/schema\.(?:sql|rb|ts|go|rs)$|"
    r"\.proto$|(?:^|/)proto/|\.(?:graphql|gql)$|(?:^|/)(?:openapi|swagger)\.(?:ya?ml|json)$|"
    r"(?:^|/)openapi/|(?:^|/)(?:contracts|api-contracts|shared-types|ipc-contracts)/|"
    r"(?:^|/)src-tauri/(?:capabilities|permissions)/"
)
_PURE_DOCS_FILE_RE = re.compile(
    r"(?:^|/)(?:LICENSE|COPYING|NOTICE)(?:\.(?:md|rst|txt))?$|\.(?:md|mdx|rst)$|^\.(?:gitignore|editorconfig|gitattributes)$"
)
_ATTEST_KEYS = frozenset({"repo", "pr", "head", "base", "basesha", "tested", "mode", "p1", "p2", "wf", "run", "attempt", "tier"})


def tier_rank(tier: str) -> int:
    if not isinstance(tier, str) or tier not in TIER_RANKS:
        raise ValueError(f"Unknown verification tier: {tier!r}")
    return TIER_RANKS[tier]


def _compile_optional_tier_regex(pattern: str, label: str) -> Optional[re.Pattern]:
    if not pattern:
        return None
    if any(c in pattern for c in ("\x00", "\r", "\n")):
        raise ValueError(f"Control character not allowed in {label}")
    try:
        return re.compile(pattern)
    except re.error as exc:
        raise ValueError(f"Invalid regex for {label}: {exc}") from exc


def normalize_contract_bounds(raw_bounds: Sequence[str]) -> List[str]:
    out: List[str] = []
    for raw in raw_bounds:
        s = re.sub(r"^[-*][ \t]+", "", re.sub(r"[ \t]*#.*$", "", str(raw).rstrip("\r\n")).strip()).strip("`").strip().replace("\\", "/")
        s = re.sub(r"/\*\*?$", "/", re.sub(r"^(?:\./|/)+", "", s))
        if s and s != "." and not re.fullmatch(r"\*+/?", s):
            out.append(s)
    return out


def classify_pr_tier(
    event_name: str, default_branch: str, base_ref: str, draft: bool, labels: Sequence[str], changed_files: Sequence[str],
    *, custom_contract_bounds: Sequence[str] = (), heavy_path_regex: str = "", docs_skip_exclude_regex: str = "",
) -> str:
    if event_name in ("push", "merge_group"):
        return "heavy"
    if base_ref != default_branch or bool(draft):
        return "skip"
    heavy_re = _compile_optional_tier_regex(heavy_path_regex, "HEAVY_PATH_REGEX")
    excl_re = _compile_optional_tier_regex(docs_skip_exclude_regex, "DOCS_SKIP_EXCLUDE_REGEX")
    if any(_HEAVY_LABEL_RE.match(str(lb)) for lb in labels):
        return "heavy"
    files = [re.sub(r"^(?:\./)+", "", str(f).replace("\\", "/")) for f in changed_files if str(f).strip()]
    bounds = normalize_contract_bounds(custom_contract_bounds)
    for p in files:
        if _PROTECTED_EXEC_PATH_RE.match(p) or (heavy_re and heavy_re.search(p)):
            return "heavy"
        if not _GATE4B_EXCLUDED_RE.search(p) and (
            _GATE4B_CONTRACT_RE.search(p) or any(p == cb or p.startswith(cb.rstrip("/") + "/") for cb in bounds)
        ):
            return "heavy"
    if files and all(_PURE_DOCS_FILE_RE.search(p) for p in files) and (not excl_re or not any(excl_re.search(p) for p in files)):
        return "docs-skip"
    return "light"


def install_cancellation_handlers() -> None:
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    signal.signal(signal.SIGINT, lambda *_: sys.exit(130))


def github_api_get_json(
    url: str, token: str, *, opener: Optional[Callable[..., object]] = None, sleep_fn: Callable[[float], None] = time.sleep,
    clock_fn: Callable[[], float] = time.monotonic, max_attempts: int = 3, total_budget: float = 35.0,
    connect_timeout: float = 5.0, per_req_timeout: float = 10.0, deadline: Optional[float] = None,
) -> Tuple[str, Optional[dict], dict]:
    if not isinstance(token, str) or not token.strip():
        return "AUTH_FORBIDDEN", None, {"status": 0, "reason": "missing_token"}
    fetch = opener or urllib.request.urlopen
    op_deadline = deadline if deadline is not None else (clock_fn() + total_budget)
    last_code, last_meta = "TRANSIENT_ERROR", {"status": 0}
    for attempt in range(1, max_attempts + 1):
        req_t0 = clock_fn()
        rem = op_deadline - req_t0
        if rem <= 0:
            return last_code, None, last_meta
        req_deadline = min(req_t0 + per_req_timeout, op_deadline)
        req = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {token.strip()}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "yh-project-workflow",
        })
        try:
            with fetch(req, timeout=min(connect_timeout, req_deadline - req_t0)) as resp:  # type: ignore[operator]
                chunks: List[bytes] = []
                while True:
                    rem_req = min(req_deadline, op_deadline) - clock_fn()
                    if rem_req <= 0:
                        raise TimeoutError("request or operation deadline exceeded")
                    sock_obj = getattr(getattr(getattr(resp, "fp", None), "raw", None), "_sock", None)
                    if sock_obj is not None and hasattr(sock_obj, "settimeout"):
                        sock_obj.settimeout(min(connect_timeout, rem_req))
                    chunk = resp.read(16384)
                    if clock_fn() > req_deadline or clock_fn() > op_deadline:
                        raise TimeoutError("request or operation deadline exceeded")
                    if not chunk:
                        break
                    chunks.append(chunk)
                raw_body = b"".join(chunks)
            data = json.loads(raw_body.decode("utf-8", errors="strict"))
            return ("OK_DATA", data, {"status": 200}) if isinstance(data, dict) else ("MALFORMED_RESPONSE", None, {"status": 200})
        except (UnicodeDecodeError, json.JSONDecodeError):
            return "MALFORMED_RESPONSE", None, {"status": 200}
        except urllib.error.HTTPError as exc:
            st = int(exc.code)
            hdrs = {k.lower(): v for k, v in (exc.headers.items() if exc.headers else [])}
            if st == 401 or (st == 403 and hdrs.get("x-ratelimit-remaining") != "0"):
                return "AUTH_FORBIDDEN", None, {"status": st}
            if st == 404:
                return "NOT_FOUND", None, {"status": 404}
            is_rl = st == 429 or (st == 403 and hdrs.get("x-ratelimit-remaining") == "0")
            last_code, last_meta = ("RATE_LIMITED" if is_rl else "TRANSIENT_ERROR"), {"status": st}
            raw_ra = hdrs.get("retry-after", "")
            wait_s = float(raw_ra) if (is_rl and raw_ra.isdigit()) else float(2 * attempt)
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, socket.timeout, OSError):
            last_code, last_meta, wait_s = "TRANSIENT_ERROR", {"status": 0}, float(2 * attempt)
        if attempt >= max_attempts or wait_s < 0 or wait_s >= (op_deadline - clock_fn()):
            return last_code, None, last_meta
        if wait_s > 0:
            sleep_fn(wait_s)
    return last_code, None, last_meta


def resolve_live_pr_metadata(api_base: str, repo: str, pr_number: int, expected_head_sha: str, token: str, **http_kw: object) -> Tuple[str, Optional[dict]]:
    code, data, _ = github_api_get_json(f"{api_base.rstrip('/')}/repos/{repo}/pulls/{pr_number}", token, **http_kw)  # type: ignore[arg-type]
    if code != "OK_DATA" or not isinstance(data, dict):
        return ("TRANSIENT_ERROR" if code == "NOT_FOUND" else code), None
    if not {"head", "base", "draft", "labels"} <= set(data.keys()):
        return "MALFORMED_RESPONSE", None
    head, base, draft, labels = data["head"], data["base"], data["draft"], data["labels"]
    if (
        not isinstance(head, dict) or "sha" not in head or not isinstance(head["sha"], str) or not _HEX40_RE.match(head["sha"])
        or not isinstance(base, dict) or "ref" not in base or "sha" not in base
        or not isinstance(base["ref"], str) or not base["ref"].strip()
        or not isinstance(base["sha"], str) or not _HEX40_RE.match(base["sha"]) or type(draft) is not bool
        or not isinstance(labels, list) or any(not isinstance(x, dict) or "name" not in x or not isinstance(x["name"], str) or not x["name"].strip() for x in labels)
    ):
        return "MALFORMED_RESPONSE", None
    meta = {"pr": int(pr_number), "head_sha": head["sha"], "base_ref": base["ref"], "base_sha": base["sha"], "draft": draft, "labels": [x["name"] for x in labels]}
    return ("SUPERSEDED" if head["sha"] != expected_head_sha else "OK_LIVE"), meta


def parse_verify_attestation_step(step_name: str) -> Optional[Dict[str, str]]:
    m = re.fullmatch(r"Verify Attestation \[([^\]]+)\]", str(step_name).strip())
    if not m:
        return None
    kv: Dict[str, str] = {}
    for tok in m.group(1).split():
        if "=" not in tok:
            return None
        k, v = tok.split("=", 1)
        if k in kv or not v:
            return None
        kv[k] = v
    if set(kv.keys()) != _ATTEST_KEYS or not all(_HEX40_RE.match(kv[k]) for k in ("head", "basesha", "tested")):
        return None
    if kv["tier"] not in TIER_RANKS or not all(kv[k].isdigit() and int(kv[k]) >= 1 for k in ("pr", "run", "attempt")):
        return None
    if kv["mode"] == "merge":
        return kv if (_HEX40_RE.match(kv["p1"]) and _HEX40_RE.match(kv["p2"])) else None
    return kv if (kv["mode"] == "head" and kv["p1"] == "none" and kv["p2"] == "none") else None


def verify_tested_tree_identity(
    tested_sha: str, mode: str, p1: str, p2: str, live_base_sha: str, live_head_sha: str,
    git_parents_fn: Callable[[str], Optional[Tuple[str, ...]]], git_is_ancestor_fn: Callable[[str, str], bool],
) -> bool:
    if mode == "merge":
        return p1 == live_base_sha and p2 == live_head_sha and git_parents_fn(tested_sha) == (live_base_sha, live_head_sha)
    return mode == "head" and tested_sha == live_head_sha and p1 == "none" and p2 == "none" and git_is_ancestor_fn(live_base_sha, live_head_sha)


def _fetch_paginated_github_items(url_base: str, item_key: str, token: str, **http_kw: object) -> Tuple[str, List[dict], bool]:
    clock_fn = http_kw.get("clock_fn", time.monotonic)
    total_budget = float(http_kw.get("total_budget", 35.0))  # type: ignore[arg-type]
    op_deadline = http_kw.get("deadline")
    if op_deadline is None:
        op_deadline = clock_fn() + total_budget  # type: ignore[operator]
    page_kw = {**http_kw, "deadline": op_deadline}
    items: List[dict] = []
    truncated = False
    for page in range(1, 4):
        sep = "&" if "?" in url_base else "?"
        code, data, _ = github_api_get_json(f"{url_base}{sep}per_page=100&page={page}", token, **page_kw)  # type: ignore[arg-type]
        if code != "OK_DATA" or not isinstance(data, dict):
            return code, [], False
        if "total_count" not in data or item_key not in data:
            return "MALFORMED_RESPONSE", [], False
        tc, arr = data["total_count"], data[item_key]
        if type(tc) is not int or tc < 0 or not isinstance(arr, list) or any(not isinstance(x, dict) for x in arr):
            return "MALFORMED_RESPONSE", [], False
        if not arr:
            if len(items) < tc:
                return "MALFORMED_RESPONSE", [], False
            break
        items.extend(arr)
        if len(items) >= tc:
            break
        truncated = page == 3 and len(items) < tc
    return "OK_DATA", items, truncated


def evaluate_gate4c_runs(
    api_base: str, repo: str, pr_number: int, live_meta: dict, required_tier: str, token: str,
    git_parents_fn: Callable[[str], Optional[Tuple[str, ...]]], git_is_ancestor_fn: Callable[[str, str], bool],
    *, expected_wf: str = ".github/workflows/agent-pr-verify.yml", **http_kw: object,
) -> Tuple[str, str, Optional[dict]]:
    req_rank = tier_rank(required_tier)
    if required_tier == "skip":
        return "Satisfied", "skip", None
    base_url = api_base.rstrip("/")
    clock_fn = http_kw.get("clock_fn", time.monotonic)
    sleep_fn = http_kw.get("sleep_fn", time.sleep)
    total_budget = float(http_kw.get("total_budget", 35.0))  # type: ignore[arg-type]
    outer_deadline = http_kw.get("deadline")
    now_r = float(clock_fn())  # type: ignore[operator]
    runs_deadline = min(float(outer_deadline), now_r + total_budget) if outer_deadline is not None else (now_r + total_budget)  # type: ignore[arg-type]
    runs_kw = {**http_kw, "deadline": runs_deadline}
    r_code, raw_runs, runs_trunc = _fetch_paginated_github_items(
        f"{base_url}/repos/{repo}/actions/runs?head_sha={live_meta['head_sha']}&event=pull_request", "workflow_runs", token, **runs_kw
    )
    if r_code != "OK_DATA":
        return ("TRANSIENT_ERROR" if r_code == "NOT_FOUND" else r_code), "runs_api_error", None
    cands: List[dict] = []
    req_run_keys = {"id", "run_attempt", "path", "status", "conclusion", "head_sha"}
    for r in raw_runs:
        if (
            not req_run_keys <= set(r.keys())
            or type(r["id"]) is not int or type(r["run_attempt"]) is not int or r["run_attempt"] < 1
            or not isinstance(r["path"], str) or not isinstance(r["status"], str) or not r["status"]
            or (r["conclusion"] is not None and not isinstance(r["conclusion"], str)) or not isinstance(r["head_sha"], str)
        ):
            return "MALFORMED_RESPONSE", "invalid_run_schema", None
        if r["path"] == expected_wf and r["head_sha"] == live_meta["head_sha"]:
            cands.append(r)
    cands.sort(key=lambda x: x["id"], reverse=True)
    req_job_keys = {"name", "status", "conclusion", "steps"}
    req_step_keys = {"name", "status", "conclusion"}
    for r in cands[:10]:
        j_url = f"{base_url}/repos/{repo}/actions/runs/{r['id']}/attempts/{r['run_attempt']}/jobs"
        now_j = float(clock_fn())  # type: ignore[operator]
        jobs_deadline = min(float(outer_deadline), now_j + total_budget) if outer_deadline is not None else (now_j + total_budget)  # type: ignore[arg-type]
        jobs_kw = {**http_kw, "deadline": jobs_deadline}
        j_code, jobs, j_trunc = _fetch_paginated_github_items(j_url, "jobs", token, **jobs_kw)
        if j_code == "NOT_FOUND" and r["status"] != "completed":
            if jobs_deadline - clock_fn() > 2.0:  # type: ignore[operator]
                sleep_fn(2.0)  # type: ignore[operator]
                j_code, jobs, j_trunc = _fetch_paginated_github_items(j_url, "jobs", token, **jobs_kw)
        if j_code != "OK_DATA":
            return ("ATTEMPT_JOBS_MISSING" if j_code == "NOT_FOUND" else j_code), "attempt_jobs_error", r
        if j_trunc:
            return "PAGINATION_TRUNCATED", "jobs_truncated", r
        for j in jobs:
            if (
                not req_job_keys <= set(j.keys())
                or not isinstance(j["name"], str) or not isinstance(j["status"], str) or not j["status"]
                or (j["conclusion"] is not None and not isinstance(j["conclusion"], str)) or not isinstance(j["steps"], list)
            ):
                return "MALFORMED_RESPONSE", "invalid_job_schema", r
            for s in j["steps"]:
                if (
                    not isinstance(s, dict) or not req_step_keys <= set(s.keys())
                    or not isinstance(s["name"], str) or not isinstance(s["status"], str) or not s["status"]
                    or (s["conclusion"] is not None and not isinstance(s["conclusion"], str))
                ):
                    return "MALFORMED_RESPONSE", "invalid_steps_schema", r
        tv_jobs = [j for j in jobs if j["name"] == "tiered-verify"]
        if len(tv_jobs) > 1:
            return "MALFORMED_RESPONSE", "duplicate_tiered_verify_job", r
        if not tv_jobs:
            return ("ATTEMPT_JOBS_MISSING" if r["status"] == "completed" else "Pending"), "missing_tiered_verify_job", r
        tv = tv_jobs[0]
        steps = tv["steps"]
        att_hits = [(s, parse_verify_attestation_step(s["name"])) for s in steps if s["name"].startswith("Verify Attestation [")]
        # [B3] Exclude candidate run ONLY on completed+successful+identity-bound attestation explicitly proving a different PR!
        if len(att_hits) == 1 and att_hits[0][0]["status"] == "completed" and att_hits[0][0]["conclusion"] == "success" and att_hits[0][1] is not None:
            cand_att = att_hits[0][1]
            if (
                cand_att["repo"] == repo and cand_att["head"] == live_meta["head_sha"] and cand_att["wf"] == expected_wf
                and cand_att["run"] == str(r["id"]) and cand_att["attempt"] == str(r["run_attempt"]) and cand_att["pr"] != str(pr_number)
            ):
                continue
        if any(s["name"].startswith("Tier: ") and s["name"] not in TIER_STEP_NAMES.values() for s in steps):
            return "Failed", "unknown_tier_step", r
        if r["conclusion"] is not None and r["conclusion"] != "success":
            return "Failed", f"run_conclusion_{r['conclusion']}", r
        if tv["conclusion"] is not None and tv["conclusion"] != "success":
            return "Failed", f"job_conclusion_{tv['conclusion']}", r
        if any(s["conclusion"] in ("failure", "cancelled", "timed_out", "action_required") for s in steps):
            return "Failed", "step_failed_or_cancelled", r
        if r["status"] == "completed":
            if r["conclusion"] != "success" or tv["status"] != "completed" or tv["conclusion"] != "success":
                return "Failed", f"completed_bad_conclusion:{r['conclusion']}", r
            if len(att_hits) != 1 or att_hits[0][0]["status"] != "completed" or att_hits[0][0]["conclusion"] != "success" or att_hits[0][1] is None:
                return "Failed", "completed_missing_or_bad_attestation", r
        elif r["status"] != "in_progress":
            return "Pending", f"run_{r['status']}", r
        else:
            if not att_hits or att_hits[0][0]["status"] != "completed":
                return "Pending", "awaiting_attestation", r
            if len(att_hits) != 1 or att_hits[0][0]["conclusion"] != "success" or att_hits[0][1] is None:
                return "Failed", "attestation_step_failed", r
        att = att_hits[0][1]
        if any(att[k] != v for k, v in (("repo", repo), ("pr", str(pr_number)), ("head", live_meta["head_sha"]), ("wf", expected_wf), ("run", str(r["id"])), ("attempt", str(r["run_attempt"])))):
            return "Failed", "attestation_identity_mismatch", r
        tree_ok = verify_tested_tree_identity(att["tested"], att["mode"], att["p1"], att["p2"], live_meta["base_sha"], live_meta["head_sha"], git_parents_fn, git_is_ancestor_fn)
        if att["base"] != live_meta["base_ref"] or att["basesha"] != live_meta["base_sha"] or not tree_ok or tier_rank(att["tier"]) < req_rank:
            return "Insufficient", f"tier={att['tier']}<{required_tier}_or_tree_mismatch", r
        exp_step = TIER_STEP_NAMES[att["tier"]]
        other_active = any(s["name"] in TIER_STEP_NAMES.values() and s["name"] != exp_step and (s["status"] == "in_progress" or s["conclusion"] == "success") for s in steps)
        matching_steps = [s for s in steps if s["name"] == exp_step]
        if other_active or len(matching_steps) != 1:
            return "Failed", "tier_step_duplicate_or_inconsistent", r
        t_step = matching_steps[0]
        if r["status"] == "completed":
            return ("Satisfied", f"completed:{att['tier']}", r) if (t_step["status"] == "completed" and t_step["conclusion"] == "success") else ("Failed", "tier_step_not_success", r)
        if t_step["conclusion"] is not None and t_step["conclusion"] != "success":
            return "Failed", f"tier_step_{t_step['conclusion']}", r
        if t_step["status"] == "queued":
            return "Pending", "attested_setup_in_progress", r
        if tv["status"] == "in_progress" and t_step["status"] == "in_progress":
            return "Satisfied", f"in_progress:{att['tier']}", r
        return "Pending", f"awaiting_job_completion:{t_step['status']}", r
    return ("PAGINATION_TRUNCATED" if runs_trunc else "Pending"), "no_matching_verify_run", None


GATE4C_VERIFY_POLL_BUDGET_SECS = 90.0
GATE4C_SETUP_POLL_BUDGET_SECS = 30.0
GATE4C_POLL_INTERVAL_SECS = 5.0


def run_gate4c_poll_loop(
    api_base: str, repo: str, pr_number: int, live_meta: dict, required_tier: str, token: str,
    action: str, git_parents_fn: Callable[[str], Optional[Tuple[str, ...]]], git_is_ancestor_fn: Callable[[str, str], bool],
    *, clock_fn: Callable[[], float] = time.monotonic, sleep_fn: Callable[[float], None] = time.sleep,
    verify_window_secs: float = GATE4C_VERIFY_POLL_BUDGET_SECS,
    setup_window_secs: float = GATE4C_SETUP_POLL_BUDGET_SECS,
    poll_interval_secs: float = GATE4C_POLL_INTERVAL_SECS,
    **http_kw: object,
) -> Tuple[str, str, Optional[dict]]:
    """Bounded Gate 4c polling loop enforcing strict 90s verify-triggering / 30s setup deadlines across API calls."""
    if required_tier == "skip":
        return "Satisfied", "skip", None
    is_verify_trigger = action in ("opened", "synchronize", "reopened", "ready_for_review")
    t0 = float(clock_fn())
    max_window = verify_window_secs if is_verify_trigger else setup_window_secs
    poll_deadline = t0 + max_window
    while True:
        state, detail, run_obj = evaluate_gate4c_runs(
            api_base, repo, pr_number, live_meta, required_tier, token, git_parents_fn, git_is_ancestor_fn,
            clock_fn=clock_fn, sleep_fn=sleep_fn, deadline=poll_deadline, **http_kw,
        )
        if state != "Pending":
            return state, detail, run_obj
        if is_verify_trigger:
            eff_deadline = t0 + verify_window_secs
        elif detail == "attested_setup_in_progress" or detail.startswith("awaiting_job_completion:"):
            eff_deadline = t0 + setup_window_secs
        else:
            return "Pending", detail, run_obj
        rem = eff_deadline - float(clock_fn())
        if rem <= 0.0:
            return "Pending", f"timeout:{detail}", run_obj
        sleep_fn(min(poll_interval_secs, rem))
        if float(clock_fn()) >= eff_deadline:
            return "Pending", f"timeout:{detail}", run_obj


def _normalize_workflow_yaml_root(doc: object) -> object:
    if isinstance(doc, dict) and True in doc and "on" not in doc:
        doc["on"] = doc.pop(True)
    return doc


def _has_real_yaml_parser() -> bool:
    try:
        import yaml as _yaml  # noqa: F401
        return True
    except ImportError:
        return shutil.which("ruby") is not None


_YAML_DOC_CACHE: Dict[Tuple[Optional[str], str], Tuple[bool, Optional[str]]] = {}


def _load_yaml_doc_best_effort(txt: str, *, force_backend: Optional[str] = None) -> Tuple[bool, Optional[object]]:
    cache_key = (force_backend, hashlib.sha256(txt.encode("utf-8", errors="replace")).hexdigest())
    cached = _YAML_DOC_CACHE.get(cache_key)
    if cached is not None:
        c_ok, c_json = cached
        return (True, json.loads(c_json)) if (c_ok and c_json is not None) else (False, None)
    if force_backend in (None, "pyyaml"):
        try:
            import yaml as _yaml  # type: ignore

            class _StrictGhaYamlLoader(_yaml.SafeLoader):
                pass

            def _construct_strict_mapping(loader: object, node: object, deep: bool = False) -> Dict[str, object]:
                if not isinstance(node, _yaml.MappingNode):
                    raise _yaml.constructor.ConstructorError(None, None, "expected mapping", getattr(node, "start_mark", None))
                mapping: Dict[str, object] = {}
                merged: Dict[str, object] = {}
                explicit_keys: Set[str] = set()
                for key_node, value_node in node.value:
                    if getattr(key_node, "tag", None) == "tag:yaml.org,2002:merge":
                        val = loader.construct_object(value_node, deep=True)  # type: ignore[attr-defined]
                        if isinstance(val, dict):
                            for mk, mv in val.items():
                                merged.setdefault(str(mk), mv)
                        elif isinstance(val, list):
                            for item in val:
                                if not isinstance(item, dict):
                                    raise _yaml.constructor.ConstructorError(None, None, "invalid merge item", value_node.start_mark)
                                for mk, mv in item.items():
                                    merged.setdefault(str(mk), mv)
                        else:
                            raise _yaml.constructor.ConstructorError(None, None, "invalid merge value", value_node.start_mark)
                        continue
                    key = key_node.value if isinstance(key_node, _yaml.ScalarNode) else str(loader.construct_object(key_node, deep=deep))  # type: ignore[attr-defined]
                    if key in explicit_keys:
                        raise _yaml.constructor.ConstructorError(None, None, f"duplicate mapping key {key!r}", key_node.start_mark)
                    explicit_keys.add(key)
                    mapping[key] = loader.construct_object(value_node, deep=deep)  # type: ignore[attr-defined]
                for mk, mv in merged.items():
                    if mk not in mapping:
                        mapping[mk] = mv
                return mapping

            _StrictGhaYamlLoader.add_constructor(_yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_strict_mapping)
            try:
                doc = _normalize_workflow_yaml_root(_yaml.load(txt, Loader=_StrictGhaYamlLoader))
                try:
                    _YAML_DOC_CACHE[cache_key] = (True, json.dumps(doc))
                except TypeError:
                    pass
                return True, doc
            except Exception:
                _YAML_DOC_CACHE[cache_key] = (False, None)
                return False, None
        except ImportError:
            if force_backend == "pyyaml":
                return False, None
    if force_backend in (None, "ruby"):
        ruby_bin = shutil.which("ruby")
        if ruby_bin:
            try:
                rb_code = (
                    "to_ruby = Psych::Visitors::ToRuby.create; "
                    "conv = lambda do |node, anchors| "
                    "  case node "
                    "  when Psych::Nodes::Document then conv.call(node.root, anchors) "
                    "  when Psych::Nodes::Alias then (raise 'unknown alias' unless anchors.key?(node.anchor); anchors[node.anchor]) "
                    "  when Psych::Nodes::Sequence then (arr = []; anchors[node.anchor] = arr if node.anchor; node.children.each { |c| arr << conv.call(c, anchors) }; arr) "
                    "  when Psych::Nodes::Mapping then ("
                    "    h = {}; merged = {}; explicit = {}; anchors[node.anchor] = h if node.anchor; "
                    "    node.children.each_slice(2) do |kn, vn| "
                    "      if kn.is_a?(Psych::Nodes::Scalar) && kn.value == '<<' && !kn.quoted && (kn.tag.nil? || kn.tag == 'tag:yaml.org,2002:merge'); "
                    "        mv = conv.call(vn, anchors); "
                    "        if mv.is_a?(Hash); mv.each { |mk, mval| merged[mk.to_s] = mval unless merged.key?(mk.to_s) }; "
                    "        elsif mv.is_a?(Array); mv.each { |it| raise 'bad merge' unless it.is_a?(Hash); it.each { |mk, mval| merged[mk.to_s] = mval unless merged.key?(mk.to_s) } }; "
                    "        else raise 'bad merge'; end; next; "
                    "      end; "
                    "      k = kn.is_a?(Psych::Nodes::Scalar) ? kn.value.to_s : conv.call(kn, anchors).to_s; "
                    "      raise \"dup key #{k}\" if explicit.key?(k); explicit[k] = true; h[k] = conv.call(vn, anchors) "
                    "    end; "
                    "    merged.each { |mk, mv| h[mk] = mv unless h.key?(mk) }; h) "
                    "  when Psych::Nodes::Scalar then (val = to_ruby.accept(node); anchors[node.anchor] = val if node.anchor; val) "
                    "  else nil end "
                    "end; "
                    "stream = Psych.parse_stream(STDIN.read); docs = stream ? stream.children : []; "
                    "raise 'invalid_doc_count' unless docs.length == 1 && docs[0].root; "
                    "puts JSON.generate(conv.call(docs[0], {}))"
                )
                r = subprocess.run([ruby_bin, "-ryaml", "-rjson", "-e", rb_code], input=txt, text=True, capture_output=True, timeout=10)
                if r.returncode == 0 and r.stdout.strip():
                    doc = _normalize_workflow_yaml_root(json.loads(r.stdout))
                    _YAML_DOC_CACHE[cache_key] = (True, json.dumps(doc))
                    return True, doc
                _YAML_DOC_CACHE[cache_key] = (False, None)
                return False, None
            except Exception:
                return False, None
    return False, None


_LEGACY_CI_TOOL_FAMILIES: Tuple[Tuple[str, re.Pattern], ...] = (
    ("js_test", re.compile(r"\b(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?test\b|\b(?:vitest|jest)\b|\btsc\b[^\n]*--noemit", re.I)),
    ("rust_check", re.compile(r"\bcargo\s+(?:test|clippy|check|build)\b|\brustfmt\b", re.I)),
    ("python_test", re.compile(r"\bpytest\b|\bpython3?\s+-m\s+unittest\b|verify-playbooks\.py", re.I)),
    ("go_test", re.compile(r"\bgo\s+test\b", re.I)),
)
_LEGACY_CI_RECOMMENDATIONS: Dict[str, str] = {
    "parse_error": "Fix invalid YAML syntax before relying on automated CI governance.",
    "missing_bottom_stack_guard": "Gate PR test jobs with: if: github.event_name != 'pull_request' || (github.base_ref == github.event.repository.default_branch && !github.event.pull_request.draft) (or a tier pre-job).",
    "triggers_metadata_events": "Restrict on.pull_request.types to [opened, synchronize, reopened, ready_for_review] so PR body/label edits never re-run heavy CI.",
    "main_cancel_disabled": "Enable trunk push cancellation (cancel-in-progress: ${{ github.event_name != 'push' || !startsWith(github.ref, 'refs/tags/') }}).",
    "unfiltered_pr_ci": "Add frontend/backend path filters or tier routing so unrelated PRs skip unaffected suites.",
    "self_hosted_contention_risk": "Protect self-hosted runner capacity by gating non-bottom PRs and cancelling superseded trunk runs.",
    "overlaps_tiered_verify": "Deduplicate overlapping test commands between this workflow and agent-pr-verify.yml.",
}
_CONTRACT_CAND_SKIP_DIRS = frozenset({".git", "node_modules", "target", "dist", "build", ".wt-meta", ".venv", "venv", "__pycache__", "docs", "tests", "__tests__", "e2e", "testdata", "vendor"})
_CONTRACT_CAND_BASENAME_RE = re.compile(r"^(?:contracts|api-contracts|shared-types|ipc-contracts|proto|openapi|migrations|capabilities|permissions|.*-(?:contracts?|protocol|shared-types))$", re.I)
_CONTRACT_CAND_REL_RE = re.compile(r"^(?:(?:packages|crates|libs)/shared(?:-[^/]+)?|src-tauri/(?:capabilities|permissions)|alembic/versions)$", re.I)
_HEX40_OID_RE = re.compile(r"^[0-9a-f]{40}$")


_CANCEL_MAIN_TRUE_EXPRS = frozenset({
    "true",
    "github.event_name != 'push' || !startswith(github.ref, 'refs/tags/')",
    "!startswith(github.ref, 'refs/tags/') || github.event_name != 'push'",
    "!startswith(github.ref, 'refs/tags/')",
    "github.ref_type != 'tag'",
    "github.event_name != 'push' || github.ref_type != 'tag'",
    "github.ref_type != 'tag' || github.event_name != 'push'",
})


def _cancel_atom_for_trunk(atom: str, eff_trunk: str) -> Optional[bool]:
    if atom in _CANCEL_MAIN_TRUE_EXPRS:
        return True
    if atom in ("false", "github.event_name != 'push'", "github.event_name == 'pull_request'"):
        return False
    m_ref = re.fullmatch(r"github\.ref ([!=]=) 'refs/heads/([^']+)'", atom)
    if m_ref:
        eq = m_ref.group(2) == eff_trunk
        return eq if m_ref.group(1) == "==" else (not eq)
    m_rn = re.fullmatch(r"github\.ref_name ([!=]=) '([^']+)'", atom)
    if m_rn:
        eq = m_rn.group(2) == eff_trunk
        return eq if m_rn.group(1) == "==" else (not eq)
    return None


def _strip_outer_parens(expr: str) -> str:
    s = expr.strip()
    while s.startswith("(") and s.endswith(")"):
        depth, bal = 0, True
        for i, ch in enumerate(s):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and i < len(s) - 1:
                    bal = False
                    break
        if bal and depth == 0:
            s = s[1:-1].strip()
        else:
            break
    return s


def _normalize_gh_expr_access(expr: str) -> str:
    s = re.sub(r"(?<=[A-Za-z0-9_\]\)])\s*\[\s*['\"]([A-Za-z0-9_-]+)['\"]\s*\]", r".\1", expr)
    return re.sub(r"(?<=[A-Za-z0-9_\)])\s*\.\s*(?=[A-Za-z0-9_])", ".", s)


_CONC_GROUP_STABLE_ATOMS = frozenset({
    "github.workflow",
    "github.workflow_ref",
    "github.ref",
    "github.ref_name",
    "github.ref_type",
    "github.head_ref",
    "github.base_ref",
    "github.event_name",
    "github.job",
    "github.repository",
    "github.repository_id",
    "github.repository_owner",
    "github.event.pull_request.number",
    "github.event.number",
    "github.event.pull_request.head.ref",
    "github.event.pull_request.base.ref",
    "github.event.repository.default_branch",
})
_CONC_GROUP_MATRIX_ATOM_RE = re.compile(r"^matrix\.([a-z0-9_-]+)$")
_CONC_GROUP_STR_LIT_RE = re.compile(r"^'[^']*'$")


def _is_static_matrix_scalar(val: object) -> bool:
    if isinstance(val, (int, float, bool)):
        return True
    return isinstance(val, str) and "${{" not in val and "}}" not in val


def _is_proven_static_matrix_dim(job_obj: object, dim: str) -> bool:
    if not isinstance(job_obj, dict):
        return False
    strat = job_obj.get("strategy")
    if not isinstance(strat, dict):
        return False
    mat = strat.get("matrix")
    if not isinstance(mat, dict):
        return False
    mat_ci = {k.lower(): v for k, v in mat.items() if isinstance(k, str) and k.lower() not in ("include", "exclude")}
    found = False
    if dim in mat_ci:
        vals = mat_ci[dim]
        if not isinstance(vals, list) or not vals or not all(_is_static_matrix_scalar(x) for x in vals):
            return False
        found = True
    if "include" in mat and mat["include"] is not None:
        inc = mat["include"]
        if not isinstance(inc, list):
            return False
        for entry in inc:
            if not isinstance(entry, dict):
                return False
            for ek, ev in entry.items():
                if isinstance(ek, str) and ek.lower() == dim:
                    if not _is_static_matrix_scalar(ev):
                        return False
                    found = True
    return found


def _is_stable_main_concurrency_group(raw_group: object, job_obj: object = None) -> bool:
    if not isinstance(raw_group, str) or not raw_group.strip():
        return False
    pos = 0
    while True:
        start = raw_group.find("${{", pos)
        if start == -1:
            return "}}" not in raw_group[pos:]
        if "}}" in raw_group[pos:start]:
            return False
        end = raw_group.find("}}", start + 3)
        if end == -1:
            return False
        inner = _normalize_gh_expr_access(raw_group[start + 3:end].strip().lower())
        if not inner:
            return False
        parts = [_strip_outer_parens(p) for p in _split_top_level_or(re.sub(r"\s*\|\|\s*", " || ", inner))]
        for p in parts:
            if p in _CONC_GROUP_STABLE_ATOMS or _CONC_GROUP_STR_LIT_RE.fullmatch(p):
                continue
            m_mat = _CONC_GROUP_MATRIX_ATOM_RE.fullmatch(p)
            if m_mat and _is_proven_static_matrix_dim(job_obj, m_mat.group(1)):
                continue
            return False
        pos = end + 2


def _eval_cancel_in_progress_expr(conc_obj: object, job_obj: object = None, trunk_name: str = "") -> Tuple[bool, Optional[bool]]:
    if not isinstance(conc_obj, dict) or "cancel-in-progress" not in conc_obj:
        return False, False
    if not _is_stable_main_concurrency_group(conc_obj.get("group"), job_obj=job_obj):
        return False, False
    val = conc_obj.get("cancel-in-progress")
    if isinstance(val, bool):
        return val, val
    if not isinstance(val, str):
        return False, False
    sl = re.sub(r"\s+", " ", val.strip().lower())
    if sl in ("", "false", "0"):
        return False, False
    if sl == "true":
        return True, True
    m_expr = re.fullmatch(r"\$\{\{\s*(.*?)\s*\}\}", sl)
    if not m_expr:
        return False, False
    norm = _strip_outer_parens(_normalize_gh_expr_access(m_expr.group(1).replace('"', "'")))
    norm = re.sub(r"\s*([!=]=|\|\||&&)\s*", r" \1 ", norm)
    norm = re.sub(r"\s+", " ", norm).strip()
    eff_trunk = (trunk_name or "main").lower()
    v0 = _cancel_atom_for_trunk(norm, eff_trunk)
    if v0 is not None:
        return True, v0
    if " || " not in norm:
        vals = [_cancel_atom_for_trunk(_strip_outer_parens(p), eff_trunk) for p in norm.split(" && ")]
        if any(v is False for v in vals):
            return True, False
        if vals and all(v is True for v in vals):
            return True, True
    return True, None


def _gh_branch_glob_match(pat: str, branch: str) -> bool:
    if not pat:
        return False
    out: List[str] = ["^"]
    i, n = 0, len(pat)
    has_prev_atom = False
    while i < n:
        ch = pat[i]
        if ch == "\\" and i + 1 < n:
            out.append(re.escape(pat[i + 1]))
            has_prev_atom = True
            i += 2
        elif ch == "*":
            if i + 1 < n and pat[i + 1] == "*":
                while i < n and pat[i] == "*":
                    i += 1
                out.append(".*")
            else:
                out.append("[^/]*")
                i += 1
            has_prev_atom = False
        elif ch in ("?", "+") and has_prev_atom:
            out.append(ch)
            has_prev_atom = False
            i += 1
        elif ch == "[":
            j = i + 1
            if j < n and pat[j] in ("!", "^"):
                j += 1
            if j < n and pat[j] == "]":
                j += 1
            while j < n and pat[j] != "]":
                j += 1
            if j < n:
                cls_body = pat[i + 1:j]
                if cls_body.startswith("!"):
                    cls_body = "^" + cls_body[1:]
                out.append("[" + cls_body + "]")
                has_prev_atom = True
                i = j + 1
            else:
                out.append(re.escape(ch))
                has_prev_atom = True
                i += 1
        else:
            out.append(re.escape(ch))
            has_prev_atom = True
            i += 1
    out.append("$")
    try:
        return bool(re.match("".join(out), branch))
    except re.error:
        return False


def _gh_branch_filters_match(patterns: List[str], branch: str) -> bool:
    matched = False
    for raw_p in patterns:
        p = str(raw_p)
        if p.startswith("!"):
            if _gh_branch_glob_match(p[1:], branch):
                matched = False
        else:
            if _gh_branch_glob_match(p, branch):
                matched = True
    return matched


def _workflow_triggers_push_trunk(on_val: object, trunk_name: str = "") -> bool:
    if on_val == "push" or (isinstance(on_val, list) and "push" in on_val):
        return True
    if not (isinstance(on_val, dict) and "push" in on_val):
        return False
    pcfg = on_val.get("push")
    if not isinstance(pcfg, dict):
        return True
    branches, tags, b_ign, t_ign = pcfg.get("branches"), pcfg.get("tags"), pcfg.get("branches-ignore"), pcfg.get("tags-ignore")
    if (tags is not None or t_ign is not None) and branches is None and b_ign is None:
        return False
    blist = [str(branches)] if isinstance(branches, str) else ([str(b) for b in branches] if isinstance(branches, list) else None)
    ign = [str(b_ign)] if isinstance(b_ign, str) else ([str(b) for b in b_ign] if isinstance(b_ign, list) else None)
    all_pats = (blist or []) + (ign or [])
    if trunk_name:
        target_trunk = trunk_name
    elif any("master" in p for p in all_pats) and not any("main" in p for p in all_pats):
        target_trunk = "master"
    else:
        target_trunk = "main"
    if blist is not None:
        return _gh_branch_filters_match(blist, target_trunk)
    if ign is not None:
        return not _gh_branch_filters_match(ign, target_trunk)
    return True


def _workflow_extract_tool_families(doc: Dict[str, object]) -> Set[str]:
    fams: Set[str] = set()
    for jv in (doc.get("jobs").values() if isinstance(doc.get("jobs"), dict) else ()):
        for st in (jv.get("steps") if isinstance(jv, dict) and isinstance(jv.get("steps"), list) else ()):
            if isinstance(st, dict) and isinstance(st.get("run"), str):
                fams.update(fn for fn, pat in _LEGACY_CI_TOOL_FAMILIES if pat.search(st["run"]))
    return fams


_GUARD_NON_PR_ATOMS = frozenset({"github.event_name != 'pull_request'"})
_GUARD_DYNAMIC_BASE_ATOMS = frozenset({
    "github.base_ref == github.event.repository.default_branch",
    "github.event.pull_request.base.ref == github.event.repository.default_branch",
})
_GUARD_NON_DRAFT_ATOMS = frozenset({
    "!github.event.pull_request.draft",
    "github.event.pull_request.draft == false",
    "github.event.pull_request.draft != true",
})


def _guard_pr_bottom_conjunctions(trunk_name: str = "") -> Set[str]:
    eff_trunk = (trunk_name or "main").lower()
    base_atoms = set(_GUARD_DYNAMIC_BASE_ATOMS) | {
        f"github.base_ref == '{eff_trunk}'",
        f"github.event.pull_request.base.ref == '{eff_trunk}'",
    }
    return (
        {f"{b} && {d}" for b in base_atoms for d in _GUARD_NON_DRAFT_ATOMS}
        | {f"{d} && {b}" for b in base_atoms for d in _GUARD_NON_DRAFT_ATOMS}
    )


def _split_top_level_op(expr: str, op: str) -> List[str]:
    parts, buf, depth, i, n, olen = [], [], 0, 0, len(expr), len(op)
    while i < n:
        ch = expr[i]
        if ch == "(":
            depth += 1
            buf.append(ch)
            i += 1
        elif ch == ")":
            depth = max(0, depth - 1)
            buf.append(ch)
            i += 1
        elif depth == 0 and expr[i:i + olen] == op:
            parts.append("".join(buf).strip())
            buf = []
            i += olen
        else:
            buf.append(ch)
            i += 1
    parts.append("".join(buf).strip())
    return parts


def _split_top_level_or(expr: str) -> List[str]:
    return _split_top_level_op(expr, " || ")


def _is_canonical_tier_gate_if(raw_if: str, j_needs: List[str], tier_job_ids: Set[str]) -> bool:
    s = re.sub(r"\s+", " ", raw_if.strip().lower())
    if not s or re.search(r"\b(?:always|failure|cancelled)\s*\(", s):
        return False
    m_expr = re.fullmatch(r"\$\{\{\s*(.*?)\s*\}\}", s)
    if m_expr:
        s = m_expr.group(1)
    norm = _strip_outer_parens(s.replace('"', "'"))
    norm = re.sub(r"!\s+(?=github\.|needs\.)", "!", norm)
    norm = re.sub(r"\s*([!=]=|\|\||&&)\s*", r" \1 ", norm)
    norm = _strip_outer_parens(re.sub(r"\s+", " ", norm).strip())
    needs_low = {n.lower() for n in j_needs}
    allowed_atoms: Set[str] = set()
    for tid in tier_job_ids:
        tl = tid.lower()
        if tl in needs_low:
            ref = f"needs.{tl}.outputs.tier"
            for tier_val in ("'light'", "'heavy'"):
                allowed_atoms.add(f"{ref} == {tier_val}")
                allowed_atoms.add(f"{tier_val} == {ref}")
    if not allowed_atoms:
        return False
    or_branches = [_strip_outer_parens(p) for p in _split_top_level_op(norm, " || ")]
    if not or_branches:
        return False
    for br in or_branches:
        conjuncts = [_strip_outer_parens(c) for c in _split_top_level_op(br, " && ")]
        if not any(c in allowed_atoms for c in conjuncts):
            return False
    return True


def _is_canonical_bottom_stack_guard_if(raw_if: str, trunk_name: str = "") -> bool:
    s = re.sub(r"\s+", " ", raw_if.strip().lower())
    if not s:
        return False
    m_expr = re.fullmatch(r"\$\{\{\s*(.*?)\s*\}\}", s)
    if m_expr:
        s = m_expr.group(1)
    norm = _strip_outer_parens(s.replace('"', "'"))
    norm = re.sub(r"!\s+(?=github\.)", "!", norm)
    norm = re.sub(r"\s*([!=]=|\|\||&&)\s*", r" \1 ", norm)
    norm = _strip_outer_parens(re.sub(r"\s+", " ", norm).strip())
    pr_conj = _guard_pr_bottom_conjunctions(trunk_name)
    if norm in pr_conj:
        return True
    branches = [_strip_outer_parens(p) for p in _split_top_level_or(norm)]
    if len(branches) == 2:
        a, b = branches[0], branches[1]
        return (a in _GUARD_NON_PR_ATOMS and b in pr_conj) or (
            b in _GUARD_NON_PR_ATOMS and a in pr_conj
        )
    return False


def _normalize_job_needs(raw_needs: object) -> List[str]:
    if isinstance(raw_needs, str) and raw_needs.strip():
        return [raw_needs.strip()]
    if isinstance(raw_needs, list):
        return [x.strip() for x in raw_needs if isinstance(x, str) and x.strip()]
    return []


def _extract_matrix_runson_strings(val: object) -> Tuple[bool, List[str]]:
    if isinstance(val, str):
        if "${{" in val or "}}" in val:
            return False, []
        return True, [val]
    if isinstance(val, list):
        out: List[str] = []
        ok = True
        for x in val:
            if isinstance(x, str) and "${{" not in x and "}}" not in x:
                out.append(x)
            elif isinstance(x, (int, float, bool)):
                out.append(str(x))
            else:
                ok = False
        return ok, out
    if isinstance(val, (int, float, bool)):
        return True, [str(val)]
    return False, []


def _resolve_job_matrix_runson_dim(jv: Dict[str, object], dim: str) -> Tuple[bool, List[str]]:
    strat = jv.get("strategy")
    if not isinstance(strat, dict):
        return False, []
    mat = strat.get("matrix")
    if not isinstance(mat, dict):
        return False, []
    mat_ci = {k.lower(): v for k, v in mat.items() if isinstance(k, str) and k.lower() not in ("include", "exclude")}
    vals: List[str] = []
    all_ok = True
    found = False
    if dim in mat_ci:
        raw_list = mat_ci[dim]
        if isinstance(raw_list, list) and raw_list:
            found = True
            for item in raw_list:
                ok_i, ss = _extract_matrix_runson_strings(item)
                vals.extend(ss)
                if not ok_i:
                    all_ok = False
        else:
            all_ok = False
    if "include" in mat and mat["include"] is not None:
        inc = mat["include"]
        if not isinstance(inc, list):
            all_ok = False
        else:
            for entry in inc:
                if not isinstance(entry, dict):
                    all_ok = False
                    continue
                for ek, ev in entry.items():
                    if isinstance(ek, str) and ek.lower() == dim:
                        found = True
                        ok_i, ss = _extract_matrix_runson_strings(ev)
                        vals.extend(ss)
                        if not ok_i:
                            all_ok = False
    return (all_ok and found), vals


def _job_uses_self_hosted(jv: Dict[str, object]) -> Optional[bool]:
    ro = jv.get("runs-on")
    if isinstance(ro, dict):
        if ro.get("labels") is not None:
            ro = ro.get("labels")
        elif ro.get("group") is not None:
            return None
        else:
            return False
    items: List[object] = [ro] if isinstance(ro, str) else (list(ro) if isinstance(ro, list) else [])
    if not items:
        return False
    has_undetermined = False
    for raw_item in items:
        if not isinstance(raw_item, str):
            continue
        s = raw_item.strip()
        if "self-hosted" in s.lower():
            return True
        if "${{" not in s and "}}" not in s:
            continue
        m_expr = re.fullmatch(r"\$\{\{\s*(.*?)\s*\}\}", s)
        if not m_expr:
            has_undetermined = True
            continue
        inner = _strip_outer_parens(_normalize_gh_expr_access(m_expr.group(1).strip().lower()))
        parts = [_strip_outer_parens(p) for p in _split_top_level_or(re.sub(r"\s*\|\|\s*", " || ", inner))]
        for p in parts:
            if _CONC_GROUP_STR_LIT_RE.fullmatch(p):
                if "self-hosted" in p[1:-1].lower():
                    return True
                continue
            m_mat = _CONC_GROUP_MATRIX_ATOM_RE.fullmatch(p)
            if not m_mat:
                has_undetermined = True
                continue
            ok_m, m_vals = _resolve_job_matrix_runson_dim(jv, m_mat.group(1))
            if any("self-hosted" in mv.lower() for mv in m_vals):
                return True
            if not ok_m:
                has_undetermined = True
    return None if has_undetermined else False


_CANONICAL_TIER_RESOLVER_RUN_SHA256S = frozenset({
    "177f2833f7d3889eb2352d296421ae1e6e0f78c58a3e28c477b51a209ff2cc99",
})
_CANONICAL_TIER_RESOLVER_ENV_BINDINGS: Dict[str, str] = {
    "GITHUB_TOKEN": "${{ github.token }}",
    "GITHUB_API_URL": "${{ github.api_url }}",
    "GITHUB_REPOSITORY": "${{ github.repository }}",
    "EVENT_NAME": "${{ github.event_name }}",
    "PR_NUMBER": "${{ github.event.pull_request.number }}",
    "EVENT_HEAD_SHA": "${{ github.event.pull_request.head.sha }}",
    "DEFAULT_BRANCH": "${{ github.event.repository.default_branch }}",
}


def _is_valid_tier_resolver_job(jv: Dict[str, object]) -> bool:
    if _job_uses_self_hosted(jv) is not False:
        return False
    outputs = jv.get("outputs")
    if not isinstance(outputs, dict):
        return False
    raw_tier_out = outputs.get("tier")
    if not isinstance(raw_tier_out, str):
        return False
    m_out = re.fullmatch(r"\$\{\{\s*steps\.([A-Za-z0-9_-]+)\.outputs\.tier\s*\}\}", raw_tier_out.strip())
    if not m_out:
        return False
    target_step_id = m_out.group(1)
    steps = jv.get("steps")
    if not isinstance(steps, list):
        return False
    matched_steps = [st for st in steps if isinstance(st, dict) and str(st.get("id") or "").strip() == target_step_id]
    if len(matched_steps) != 1:
        return False
    st = matched_steps[0]
    if st.get("if") is not None and str(st.get("if")).strip():
        return False
    raw_shell = st.get("shell")
    if raw_shell is not None and str(raw_shell).strip().lower() not in ("", "bash", "sh"):
        return False
    st_env = st.get("env")
    if not isinstance(st_env, dict):
        return False
    for ek, expected_expr in _CANONICAL_TIER_RESOLVER_ENV_BINDINGS.items():
        actual_v = st_env.get(ek)
        if not isinstance(actual_v, str) or re.sub(r"\s+", " ", actual_v.strip()) != expected_expr:
            return False
    run_s = st.get("run")
    if not isinstance(run_s, str):
        return False
    run_norm = run_s.replace("\r\n", "\n").strip()
    if hashlib.sha256(run_norm.encode("utf-8")).hexdigest() not in _CANONICAL_TIER_RESOLVER_RUN_SHA256S:
        return False
    for other in steps:
        if not isinstance(other, dict):
            return False
        if other is st:
            continue
        if other.get("run") is not None:
            return False
        uses_s = str(other.get("uses") or "").strip()
        if not uses_s.startswith("actions/checkout@"):
            return False
    return True


def _workflow_has_bottom_stack_guard(doc: Dict[str, object], trunk_name: str = "") -> bool:
    jobs = doc.get("jobs")
    if not isinstance(jobs, dict) or not jobs:
        return False
    norm_jobs: Dict[str, Dict[str, object]] = {}
    for raw_k, jv in jobs.items():
        if not isinstance(jv, dict):
            return False
        sk = str(raw_k)
        if sk in norm_jobs:
            return False
        norm_jobs[sk] = jv
    tier_job_ids: Set[str] = {jid for jid, jv in norm_jobs.items() if _is_valid_tier_resolver_job(jv)}
    non_resolver_ids = [jid for jid in norm_jobs.keys() if jid not in tier_job_ids]
    if not non_resolver_ids:
        return False
    guarded_ids: Set[str] = set()
    used_tier_gate = False
    for jid in non_resolver_ids:
        jv = norm_jobs[jid]
        j_if = str(jv.get("if") or "")
        j_needs = _normalize_job_needs(jv.get("needs"))
        if _is_canonical_bottom_stack_guard_if(j_if, trunk_name=trunk_name):
            guarded_ids.add(jid)
        elif tier_job_ids and _is_canonical_tier_gate_if(j_if, j_needs, tier_job_ids):
            guarded_ids.add(jid)
            used_tier_gate = True
    changed = True
    while changed:
        changed = False
        for jid in non_resolver_ids:
            if jid in guarded_ids:
                continue
            jv = norm_jobs[jid]
            j_if_low = re.sub(r"\s+", " ", str(jv.get("if") or "").strip().lower())
            m_if_expr = re.fullmatch(r"\$\{\{\s*(.*?)\s*\}\}", j_if_low)
            if m_if_expr:
                j_if_low = m_if_expr.group(1).strip()
            preserves_implicit_success = (
                not j_if_low
                or j_if_low == "success()"
                or not re.search(r"\b(?:always|failure|cancelled|success)\s*\(", j_if_low)
            )
            j_needs = _normalize_job_needs(jv.get("needs"))
            if (
                preserves_implicit_success
                and j_needs
                and any(dep in guarded_ids for dep in j_needs)
                and all(dep in guarded_ids or dep in tier_job_ids for dep in j_needs)
            ):
                guarded_ids.add(jid)
                changed = True
    if tier_job_ids and not used_tier_gate:
        return False
    return all(jid in guarded_ids for jid in non_resolver_ids)


def detect_contract_path_candidates(target_root: pathlib.Path) -> List[str]:
    found: List[str] = []
    if not is_safe_repo_dir(target_root, target_root):
        return found
    for cur_dir, dirnames, _ in os.walk(target_root, followlinks=False):
        cur_p = pathlib.Path(cur_dir)
        rel_cur = "" if cur_p == target_root else cur_p.relative_to(target_root).as_posix()
        depth = 0 if not rel_cur else rel_cur.count("/") + 1
        kept: List[str] = []
        for dn in sorted(dirnames):
            cand_p = cur_p / dn
            if dn in _CONTRACT_CAND_SKIP_DIRS or dn.startswith(".") or cand_p.is_symlink() or not is_safe_repo_dir(target_root, cand_p):
                continue
            rel = f"{rel_cur}/{dn}" if rel_cur else dn
            if _CONTRACT_CAND_BASENAME_RE.match(dn) or _CONTRACT_CAND_REL_RE.match(rel):
                found.append(f"{rel}/")
            elif depth + 1 < 3:
                kept.append(dn)
        dirnames[:] = kept
    return sorted(set(found))


def audit_legacy_ci_workflows(target_root: pathlib.Path, *, force_backend: Optional[str] = None) -> Dict[str, object]:
    wf_dir, entries, verify_families = target_root / ".github" / "workflows", [], set()
    av_path = wf_dir / "agent-pr-verify.yml"
    if is_safe_repo_file(target_root, av_path):
        av_ok, av_doc = _load_yaml_doc_best_effort(av_path.read_text(encoding="utf-8", errors="replace"), force_backend=force_backend)
        if av_ok and isinstance(av_doc, dict):
            verify_families = _workflow_extract_tool_families(av_doc)
    repo_trunk = detect_trunk_branch(target_root, True) if (target_root / ".git").exists() else ""
    if is_safe_repo_dir(target_root, wf_dir):
        try:
            wf_names = sorted(os.listdir(wf_dir))
        except OSError:
            wf_names = []
        for fn in wf_names:
            if fn.startswith(".") or fn in ("agent-pr-gate.yml", "agent-pr-verify.yml") or not fn.endswith((".yml", ".yaml")):
                continue
            wf = wf_dir / fn
            if not is_safe_repo_file(target_root, wf):
                continue
            rel = f".github/workflows/{fn}"
            ok, doc = _load_yaml_doc_best_effort(wf.read_text(encoding="utf-8", errors="replace"), force_backend=force_backend)
            if not ok or not isinstance(doc, dict):
                entries.append({"file": rel, "triggers_pull_request": False, "triggers_push_trunk": False, "triggers_metadata_events": False, "has_paths_filter": False, "has_bottom_stack_guard": None, "has_cancel_in_progress": False, "cancels_main_push": None, "uses_self_hosted_runner": False, "overlaps_tiered_verify": False, "parse_status": "error", "risk_flag": "parse_error", "findings": ["parse_error"], "recommendations": [_LEGACY_CI_RECOMMENDATIONS["parse_error"]]})
                continue
            on_val = doc.get("on")
            trig_pr = (on_val == "pull_request") if isinstance(on_val, str) else (("pull_request" in on_val) if isinstance(on_val, (list, dict)) else False)
            trig_push_trunk = _workflow_triggers_push_trunk(on_val, trunk_name=repo_trunk)
            pr_cfg = on_val.get("pull_request") if isinstance(on_val, dict) else None
            has_paths = isinstance(pr_cfg, dict) and bool(pr_cfg.get("paths") or pr_cfg.get("paths-ignore"))
            pr_t = pr_cfg.get("types") if isinstance(pr_cfg, dict) else None
            pr_types = [str(pr_t).lower()] if isinstance(pr_t, str) else ([str(t).lower() for t in pr_t] if isinstance(pr_t, list) else [])
            trig_meta = bool(trig_pr and any(t in ("edited", "labeled", "unlabeled") for t in pr_types))
            jobs = doc.get("jobs") if isinstance(doc.get("jobs"), dict) else {}
            has_top_conc = "concurrency" in doc and doc.get("concurrency") is not None
            top_eval = _eval_cancel_in_progress_expr(doc.get("concurrency"), trunk_name=repo_trunk) if has_top_conc else None
            job_vals = list(jobs.values())
            if job_vals:
                j_evals = []
                if top_eval is not None:
                    j_evals.append(top_eval)
                for jv in job_vals:
                    if not isinstance(jv, dict):
                        j_evals.append((False, False))
                    elif "concurrency" in jv and jv.get("concurrency") is not None:
                        j_evals.append(_eval_cancel_in_progress_expr(jv.get("concurrency"), job_obj=jv, trunk_name=repo_trunk))
                    elif top_eval is not None:
                        j_evals.append(top_eval)
                    else:
                        j_evals.append((False, False))
                has_cancel = all(x[0] for x in j_evals)
                cancels_main_raw = False if any(x[1] is False for x in j_evals) else (True if all(x[1] is True for x in j_evals) else None)
            elif top_eval is not None:
                has_cancel, cancels_main_raw = top_eval
            else:
                has_cancel, cancels_main_raw = False, False
            cancels_main_push: Optional[bool] = cancels_main_raw if trig_push_trunk else None
            has_bottom_guard: Optional[bool] = _workflow_has_bottom_stack_guard(doc, trunk_name=repo_trunk) if trig_pr else None
            sh_evals = [_job_uses_self_hosted(jv) for jv in jobs.values() if isinstance(jv, dict)]
            uses_self_hosted: Optional[bool] = True if any(x is True for x in sh_evals) else (None if any(x is None for x in sh_evals) else False)
            overlaps_verify = bool(trig_pr and verify_families and bool(verify_families & _workflow_extract_tool_families(doc)))
            findings = [f for cond, f in (
                (trig_pr and not has_bottom_guard, "missing_bottom_stack_guard"),
                (trig_meta, "triggers_metadata_events"),
                (trig_push_trunk and cancels_main_push is False, "main_cancel_disabled"),
                (trig_pr and not has_paths and not has_bottom_guard, "unfiltered_pr_ci"),
                (uses_self_hosted is True and ((trig_pr and not has_bottom_guard) or (trig_push_trunk and cancels_main_push is False)), "self_hosted_contention_risk"),
                (overlaps_verify, "overlaps_tiered_verify"),
            ) if cond]
            entries.append({
                "file": rel, "triggers_pull_request": trig_pr, "triggers_push_trunk": trig_push_trunk, "triggers_metadata_events": trig_meta,
                "has_paths_filter": has_paths, "has_bottom_stack_guard": has_bottom_guard, "has_cancel_in_progress": has_cancel,
                "cancels_main_push": cancels_main_push, "uses_self_hosted_runner": uses_self_hosted, "overlaps_tiered_verify": overlaps_verify,
                "parse_status": "ok", "risk_flag": "unfiltered_pr_ci" if (trig_pr and not has_paths) else "none",
                "findings": findings, "recommendations": [_LEGACY_CI_RECOMMENDATIONS[f] for f in findings],
            })
    return {"workflows": entries, "unfiltered_pr_ci_count": sum(1 for e in entries if e["risk_flag"] == "unfiltered_pr_ci"), "actionable_workflows_count": sum(1 for e in entries if e["findings"])}


def summarize_legacy_ci_audit(payload: Optional[Dict[str, object]]) -> Dict[str, object]:
    raw_wfs = (payload.get("legacy_ci_audit") or {}).get("workflows") if isinstance(payload, dict) and isinstance(payload.get("legacy_ci_audit"), dict) else []
    norm = [
        {
            "file": str(it.get("file", "")), "triggers_pull_request": bool(it.get("triggers_pull_request", False)),
            "has_paths_filter": bool(it.get("has_paths_filter", False)), "has_cancel_in_progress": bool(it.get("has_cancel_in_progress", False)),
            "parse_status": it["parse_status"] if isinstance(it.get("parse_status"), str) and it["parse_status"] in ("ok", "error") else "unknown",
            "risk_flag": it["risk_flag"] if isinstance(it.get("risk_flag"), str) and it["risk_flag"] in ("none", "unfiltered_pr_ci", "parse_error") else "unknown_risk",
            "findings": [str(f) for f in it.get("findings", [])] if isinstance(it.get("findings"), list) else [],
            "recommendations": [str(r) for r in it.get("recommendations", [])] if isinstance(it.get("recommendations"), list) else [],
        }
        for it in (raw_wfs if isinstance(raw_wfs, list) else []) if isinstance(it, dict)
    ]
    return {"workflows": norm, "unfiltered_pr_ci_count": sum(1 for x in norm if x["risk_flag"] == "unfiltered_pr_ci"), "parse_error_count": sum(1 for x in norm if x["risk_flag"] == "parse_error"), "unknown_risk_count": sum(1 for x in norm if x["risk_flag"] == "unknown_risk"), "actionable_workflows_count": sum(1 for x in norm if x["findings"])}


def _git_capture(cwd: pathlib.Path, *args: str, input_text: Optional[str] = None) -> Tuple[int, str, str]:
    r = subprocess.run(["git", *args], cwd=str(cwd), input=input_text, text=True, capture_output=True)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def _is_valid_branch_name(cwd: pathlib.Path, bname: str) -> bool:
    if not bname or bname.startswith("-") or any(c.isspace() or ord(c) < 32 for c in bname):
        return False
    return _git_capture(cwd, "check-ref-format", "--branch", bname)[0] == 0


def _read_exact_ref_oid(cwd: pathlib.Path, ref_name: str) -> Tuple[str, str]:
    """Return ('ok', oid), ('missing', ''), or ('error', detail). Requires exact refname match (never prefix-matches child refs)."""
    rc, out, err = _git_capture(cwd, "for-each-ref", "--format=%(refname)%09%(objectname)", ref_name)
    if rc != 0:
        return "error", err or f"for-each-ref failed (rc={rc})"
    if not out:
        return "missing", ""
    exact: List[str] = []
    for ln in out.splitlines():
        if "\t" not in ln:
            return "error", f"malformed ref output for {ref_name}: {ln!r}"
        rn, oid = ln.split("\t", 1)
        if rn.strip() == ref_name:
            exact.append(oid.strip())
    if not exact:
        return "missing", ""
    if len(exact) != 1 or not _HEX40_OID_RE.match(exact[0]):
        return "error", f"malformed ref output for {ref_name}: {out!r}"
    return "ok", exact[0]


_STACK_DATA_UNSET = object()


def _strict_json_loads(raw_txt: str) -> object:
    def _no_dup_pairs(pairs: List[Tuple[str, object]]) -> Dict[str, object]:
        obj: Dict[str, object] = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError(f"malformed_stack_json:duplicate_json_key:{k!r}")
            obj[k] = v
        return obj

    def _reject_const(tok: str) -> object:
        raise ValueError(f"malformed_stack_json:invalid_json_constant:{tok!r}")

    try:
        return json.loads(raw_txt, object_pairs_hook=_no_dup_pairs, parse_constant=_reject_const)
    except json.JSONDecodeError as exc:
        raise ValueError(f"malformed_stack_json:invalid_json:{exc}") from exc


def _detect_stack_trunk(target_root: pathlib.Path, remote: str = "origin") -> str:
    rc, sym, _ = _git_capture(target_root, "symbolic-ref", "--quiet", "--short", f"refs/remotes/{remote}/HEAD")
    if rc == 0 and sym.startswith(f"{remote}/"):
        return sym[len(remote) + 1:]
    for cand in ("main", "master"):
        if _read_exact_ref_oid(target_root, f"refs/remotes/{remote}/{cand}")[0] == "ok":
            return cand
    return "main"


def _load_stack_open_entries(
    target_root: pathlib.Path,
    stack_data: object = _STACK_DATA_UNSET,
    *,
    stack_json_path: str = "",
    effective_trunk: str = "",
    remote: str = "origin",
) -> Tuple[Dict[str, object], List[Dict[str, object]], List[Dict[str, object]], str]:
    if stack_json_path:
        raw_txt = pathlib.Path(stack_json_path).read_text("utf-8")
        stack_data = _strict_json_loads(raw_txt)
    elif stack_data is _STACK_DATA_UNSET:
        r = subprocess.run(["gh", "stack", "view", "--json"], cwd=str(target_root), text=True, capture_output=True)
        if r.returncode != 0:
            raise RuntimeError(f"gh stack view --json failed: {r.stderr.strip() or r.stdout.strip()}")
        stack_data = _strict_json_loads(r.stdout)
    if not isinstance(stack_data, dict):
        raise ValueError("malformed_stack_json:root_not_object")
    json_trunk = ""
    if "trunk" in stack_data:
        raw_trunk = stack_data["trunk"]
        if not isinstance(raw_trunk, str) or raw_trunk != raw_trunk.strip() or not _is_valid_branch_name(target_root, raw_trunk):
            raise ValueError(f"malformed_stack_json:invalid_trunk:{raw_trunk!r}")
        json_trunk = raw_trunk
    resolved_trunk = (effective_trunk or json_trunk or _detect_stack_trunk(target_root, remote)).strip()
    if not _is_valid_branch_name(target_root, resolved_trunk):
        raise ValueError(f"malformed_stack_json:invalid_trunk:{resolved_trunk!r}")
    raw_branches = stack_data.get("branches")
    if not isinstance(raw_branches, list) or not raw_branches:
        raise ValueError("malformed_stack_json:branches_missing_or_empty")
    open_entries: List[Dict[str, object]] = []
    closed_unmerged_entries: List[Dict[str, object]] = []
    seen_names: Set[str] = set()
    for idx, br in enumerate(raw_branches):
        if not isinstance(br, dict):
            raise ValueError(f"malformed_stack_entry:{idx}:not_object")
        raw_name = br.get("name")
        if not isinstance(raw_name, str):
            raise ValueError(f"malformed_stack_entry:{idx}:missing_branch_name")
        if raw_name != raw_name.strip() or not _is_valid_branch_name(target_root, raw_name):
            raise ValueError(f"malformed_stack_entry:{idx}:invalid_branch_name:{raw_name!r}")
        bname = raw_name
        if bname == resolved_trunk or (json_trunk and bname == json_trunk):
            raise ValueError(f"malformed_stack_entry:{idx}:branch_matches_trunk:{bname}")
        if bname in seen_names:
            raise ValueError(f"malformed_stack_entry:{idx}:duplicate_branch:{bname}")
        seen_names.add(bname)
        if "isMerged" in br and not isinstance(br["isMerged"], bool):
            raise ValueError(f"malformed_stack_entry:{idx}:invalid_isMerged")
        if "needsRebase" in br and not isinstance(br["needsRebase"], bool):
            raise ValueError(f"malformed_stack_entry:{idx}:invalid_needsRebase")
        state_up = ""
        if "pr" in br:
            pr_obj = br["pr"]
            if not isinstance(pr_obj, dict):
                raise ValueError(f"malformed_stack_entry:{idx}:invalid_pr")
            if "state" in pr_obj:
                raw_state = pr_obj["state"]
                if not isinstance(raw_state, str) or not raw_state.strip():
                    raise ValueError(f"malformed_stack_entry:{idx}:invalid_pr_state")
                state_up = raw_state.strip().upper()
                if state_up not in ("OPEN", "QUEUED", "MERGED", "CLOSED"):
                    raise ValueError(f"malformed_stack_entry:{idx}:unknown_pr_state:{state_up}")
        is_merged = br.get("isMerged", False)
        if is_merged is True and state_up in ("OPEN", "QUEUED", "CLOSED"):
            raise ValueError(f"malformed_stack_entry:{idx}:contradictory_isMerged_{state_up.lower()}_pr")
        if "isMerged" in br and br["isMerged"] is False and state_up == "MERGED":
            raise ValueError(f"malformed_stack_entry:{idx}:contradictory_unmerged_merged_pr")
        is_confirmed_merged = is_merged is True or state_up == "MERGED"
        is_closed_unmerged = state_up == "CLOSED"
        if (is_confirmed_merged or is_closed_unmerged) and br.get("needsRebase") is True:
            raise ValueError(f"malformed_stack_entry:{idx}:contradictory_merged_needs_rebase")
        if is_confirmed_merged:
            continue
        if is_closed_unmerged:
            closed_unmerged_entries.append(br)
            continue
        open_entries.append(br)
    return stack_data, open_entries, closed_unmerged_entries, resolved_trunk


def _validate_pre_merge_oids_map(target_root: pathlib.Path, pre_oids: Dict[str, str]) -> Dict[str, str]:
    validated: Dict[str, str] = {}
    for raw_bn, raw_sha in pre_oids.items():
        if not isinstance(raw_bn, str) or raw_bn != raw_bn.strip() or not _is_valid_branch_name(target_root, raw_bn):
            raise ValueError(f"Invalid pre-merge OID branch name: {raw_bn!r}")
        if not isinstance(raw_sha, str) or not _HEX40_OID_RE.match(raw_sha):
            raise ValueError(f"Invalid pre-merge OID SHA for {raw_bn!r} (expected 40-char lowercase hex): {raw_sha!r}")
        validated[raw_bn] = raw_sha
    return validated


def snapshot_stack_pre_merge_oids(
    target_root: pathlib.Path,
    *,
    remote: str = "origin",
    trunk: str = "",
    stack_data: object = _STACK_DATA_UNSET,
    stack_json_path: str = "",
) -> Dict[str, str]:
    if not remote or remote.startswith("-"):
        raise ValueError(f"Invalid git remote name: {remote!r}")
    if trunk and (trunk != trunk.strip() or not _is_valid_branch_name(target_root, trunk)):
        raise ValueError(f"Invalid trunk branch name: {trunk!r}")
    _, open_entries, closed_unmerged_entries, _ = _load_stack_open_entries(
        target_root, stack_data, stack_json_path=stack_json_path, effective_trunk=trunk, remote=remote
    )
    if closed_unmerged_entries:
        raise ValueError(f"closed_unmerged_pr:{','.join(str(br['name']) for br in closed_unmerged_entries)}")
    if not open_entries:
        return {}
    bnames: List[str] = [str(br["name"]) for br in open_entries]
    ref_args = [f"refs/heads/{bn}" for bn in bnames]
    rc, out, err = _git_capture(target_root, "ls-remote", "--heads", "--", remote, *ref_args)
    if rc != 0:
        raise RuntimeError(f"git ls-remote failed for {remote}: {err or f'rc={rc}'}")
    live_map: Dict[str, str] = {}
    for ln in out.splitlines():
        parts = ln.split("\t", 1)
        if len(parts) == 2 and _HEX40_OID_RE.match(parts[0].strip()) and parts[1].startswith("refs/heads/"):
            live_map[parts[1][len("refs/heads/"):]] = parts[0].strip()
    missing = [bn for bn in bnames if bn not in live_map]
    if missing:
        raise RuntimeError(f"Live remote {remote} is missing open stack branch(es): {', '.join(missing)}")
    return {bn: live_map[bn] for bn in bnames}


def evaluate_post_merge_stack_sync(
    target_root: pathlib.Path, *, remote: str = "origin", trunk: str = "",
    stack_data: object = _STACK_DATA_UNSET, stack_json_path: str = "",
    pre_merge_oids: Optional[Dict[str, str]] = None,
    fetch_remote: bool = True, align_local: bool = False,
) -> Dict[str, object]:
    if not remote or remote.startswith("-"):
        raise ValueError(f"Invalid git remote name: {remote!r}")
    if trunk and (trunk != trunk.strip() or not _is_valid_branch_name(target_root, trunk)):
        raise ValueError(f"Invalid trunk branch name: {trunk!r}")
    if pre_merge_oids is not None:
        pre_merge_oids = _validate_pre_merge_oids_map(target_root, pre_merge_oids)
    rc_st, st_out, st_err = _git_capture(target_root, "status", "--porcelain")
    if rc_st != 0:
        return {"action": "abort_status_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": [], "reason": st_err or f"git_status_rc_{rc_st}"}
    if st_out:
        return {"action": "abort_dirty", "safe_to_skip_sync": False, "aligned_branches": [], "branches": [], "reason": "dirty_worktree"}
    if fetch_remote:
        rc_f, _, f_err = _git_capture(target_root, "fetch", "--no-prune", "--", remote)
        if rc_f != 0:
            return {"action": "abort_fetch_failed", "safe_to_skip_sync": False, "aligned_branches": [], "branches": [], "reason": f_err or "git_fetch_failed"}
    try:
        stack_data_d, open_entries, closed_unmerged_entries, trunk_name = _load_stack_open_entries(
            target_root, stack_data, stack_json_path=stack_json_path, effective_trunk=trunk, remote=remote
        )
    except (ValueError, json.JSONDecodeError) as exc:
        return {"action": "abort_invalid_stack", "safe_to_skip_sync": False, "aligned_branches": [], "branches": [], "reason": str(exc)}
    if closed_unmerged_entries:
        return {
            "action": "abort_closed_unmerged",
            "safe_to_skip_sync": False,
            "aligned_branches": [],
            "branches": [{"branch": str(br["name"]), "status": "closed_unmerged", "reason": "pr_closed_not_merged"} for br in closed_unmerged_entries],
            "reason": "closed_unmerged_pr",
        }
    if not open_entries:
        return {"action": "stack_complete_prune", "safe_to_skip_sync": True, "aligned_branches": [], "branches": [], "reason": "all_merged"}
    live_remote_oids: Optional[Dict[str, str]] = None
    if fetch_remote:
        live_refs = list(dict.fromkeys([f"refs/heads/{trunk_name}"] + [f"refs/heads/{str(br['name']).strip()}" for br in open_entries]))
        rc_ls, ls_out, ls_err = _git_capture(target_root, "ls-remote", "--heads", "--", remote, *live_refs)
        if rc_ls != 0:
            return {"action": "abort_fetch_failed", "safe_to_skip_sync": False, "aligned_branches": [], "branches": [], "reason": ls_err or f"git_ls_remote_rc_{rc_ls}"}
        live_remote_oids = {}
        for ln in ls_out.splitlines():
            parts = ln.split("\t", 1)
            if len(parts) == 2 and _HEX40_OID_RE.match(parts[0].strip()) and parts[1].startswith("refs/heads/"):
                live_remote_oids[parts[1][len("refs/heads/"):]] = parts[0].strip()
    trunk_ref = f"refs/remotes/{remote}/{trunk_name}"
    t_state, t_oid = _read_exact_ref_oid(target_root, trunk_ref)
    if t_state == "error":
        return {"action": "abort_ref_read_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": [], "reason": t_oid}
    if live_remote_oids is not None:
        if trunk_name not in live_remote_oids:
            t_state, t_oid = "missing", ""
        elif t_state != "ok" or t_oid != live_remote_oids[trunk_name]:
            return {"action": "abort_fetch_failed", "safe_to_skip_sync": False, "aligned_branches": [], "branches": [], "reason": f"stale_remote_tracking_ref:{trunk_ref}"}
    missing_trunk_reason = f"missing_remote_trunk:{trunk_ref}" if t_state == "missing" else ""
    br_reports, prev_remote_oid = [], (t_oid if t_state == "ok" else "")
    for idx, br in enumerate(open_entries):
        bname = str(br["name"]).strip()
        if not _is_valid_branch_name(target_root, bname):
            return {"action": "abort_ref_read_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": f"invalid_branch:{bname}"}
        rem_ref, loc_ref = f"refs/remotes/{remote}/{bname}", f"refs/heads/{bname}"
        r_state, rem_oid = _read_exact_ref_oid(target_root, rem_ref)
        if r_state == "error":
            return {"action": "abort_ref_read_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": rem_oid}
        if live_remote_oids is not None:
            if bname not in live_remote_oids:
                r_state, rem_oid = "missing", ""
            elif r_state != "ok" or rem_oid != live_remote_oids[bname]:
                return {"action": "abort_fetch_failed", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": f"stale_remote_tracking_ref:{rem_ref}"}
        sync_reason: Optional[str] = None
        if br.get("needsRebase") is not False:
            sync_reason = "needs_rebase"
        elif r_state == "missing":
            sync_reason = "remote_branch_missing"
        elif not prev_remote_oid:
            sync_reason = missing_trunk_reason or ("remote_not_on_trunk" if idx == 0 else "remote_chain_broken")
        else:
            rc_anc, _, anc_err = _git_capture(target_root, "merge-base", "--is-ancestor", prev_remote_oid, rem_oid)
            if rc_anc > 1 or rc_anc < 0:
                return {"action": "abort_ref_read_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": anc_err or f"merge_base_rc_{rc_anc}"}
            if rc_anc == 1:
                sync_reason = "remote_not_on_trunk" if idx == 0 else "remote_chain_broken"
        prev_remote_oid = rem_oid if r_state == "ok" else ""
        l_state, loc_oid = _read_exact_ref_oid(target_root, loc_ref)
        if l_state == "error":
            return {"action": "abort_ref_read_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": loc_oid}
        if r_state == "missing":
            if l_state == "ok":
                pre_oid = str((pre_merge_oids or {}).get(bname, "")).strip()
                if not _HEX40_OID_RE.match(pre_oid):
                    br_reports.append({"branch": bname, "status": "unverified_local", "reason": "missing_pre_merge_oid", "local_oid": loc_oid, "remote_oid": ""})
                elif loc_oid != pre_oid:
                    br_reports.append({"branch": bname, "status": "unverified_local", "reason": "local_oid_mismatch", "local_oid": loc_oid, "pre_merge_oid": pre_oid, "remote_oid": ""})
                else:
                    br_reports.append({"branch": bname, "status": "needs_sync", "reason": sync_reason or "remote_branch_missing", "local_oid": loc_oid})
            else:
                br_reports.append({"branch": bname, "status": "needs_sync", "reason": sync_reason or "remote_branch_missing"})
            continue
        if l_state == "missing":
            if sync_reason:
                br_reports.append({"branch": bname, "status": "needs_sync", "reason": sync_reason, "remote_oid": rem_oid})
            else:
                br_reports.append({"branch": bname, "status": "local_missing", "remote_oid": rem_oid})
        elif loc_oid == rem_oid:
            if sync_reason:
                br_reports.append({"branch": bname, "status": "needs_sync", "reason": sync_reason, "local_oid": loc_oid, "remote_oid": rem_oid})
            else:
                br_reports.append({"branch": bname, "status": "already_aligned", "local_oid": loc_oid, "remote_oid": rem_oid})
        else:
            rc_lt, loc_tree, lt_err = _git_capture(target_root, "rev-parse", "--verify", "--quiet", f"{loc_oid}^{{tree}}")
            rc_rt, rem_tree, rt_err = _git_capture(target_root, "rev-parse", "--verify", "--quiet", f"{rem_oid}^{{tree}}")
            if rc_lt != 0 or rc_rt != 0 or not _HEX40_OID_RE.match(loc_tree) or not _HEX40_OID_RE.match(rem_tree):
                return {"action": "abort_ref_read_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": lt_err or rt_err or "tree_read_failed"}
            pre_oid = str((pre_merge_oids or {}).get(bname, "")).strip()
            if not _HEX40_OID_RE.match(pre_oid):
                br_reports.append({"branch": bname, "status": "unverified_local", "reason": "missing_pre_merge_oid", "local_oid": loc_oid, "remote_oid": rem_oid})
            elif loc_oid != pre_oid:
                br_reports.append({"branch": bname, "status": "unverified_local", "reason": "local_oid_mismatch", "local_oid": loc_oid, "pre_merge_oid": pre_oid, "remote_oid": rem_oid})
            elif loc_tree != rem_tree:
                br_reports.append({"branch": bname, "status": "unverified_local", "reason": "tree_mismatch", "local_tree": loc_tree, "remote_tree": rem_tree})
            elif sync_reason:
                br_reports.append({"branch": bname, "status": "needs_sync", "reason": sync_reason, "local_oid": loc_oid, "remote_oid": rem_oid})
            else:
                br_reports.append({"branch": bname, "status": "safe_align_non_ff", "local_oid": loc_oid, "remote_oid": rem_oid, "tree_oid": rem_tree})
    if any(b["status"] == "unverified_local" for b in br_reports):
        return {"action": "abort_unverified_local", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports}
    if any(b["status"] == "needs_sync" for b in br_reports):
        res_sync: Dict[str, object] = {"action": "run_stack_sync", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports}
        if missing_trunk_reason:
            res_sync["reason"] = missing_trunk_reason
        return res_sync
    if all(b["status"] == "already_aligned" for b in br_reports):
        return {"action": "skip_sync_already_aligned", "safe_to_skip_sync": True, "aligned_branches": [], "branches": br_reports}
    aligned: List[str] = []
    if align_local:
        rc_st2, st_out2, st_err2 = _git_capture(target_root, "status", "--porcelain")
        if rc_st2 != 0:
            return {"action": "abort_status_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": st_err2 or f"git_status_recheck_rc_{rc_st2}"}
        if st_out2:
            return {"action": "abort_dirty", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": "dirty_worktree_recheck"}
        tx_lines = ["start", f"verify {trunk_ref} {t_oid}"]
        to_align: List[str] = []
        for b in br_reports:
            rem_b_ref = f"refs/remotes/{remote}/{b['branch']}"
            if rem_b_ref != trunk_ref:
                tx_lines.append(f"verify {rem_b_ref} {b['remote_oid']}")
            if b["status"] == "safe_align_non_ff":
                tx_lines.append(f"update refs/heads/{b['branch']} {b['remote_oid']} {b['local_oid']}")
                to_align.append(str(b["branch"]))
            elif b["status"] == "local_missing":
                tx_lines.append(f"create refs/heads/{b['branch']} {b['remote_oid']}")
                to_align.append(str(b["branch"]))
            elif b["status"] == "already_aligned":
                tx_lines.append(f"verify refs/heads/{b['branch']} {b['local_oid']}")
        tx_lines.extend(["prepare", "commit"])
        rc_tx, _, tx_err = _git_capture(target_root, "update-ref", "--stdin", input_text="\n".join(tx_lines) + "\n")
        if rc_tx != 0:
            return {"action": "abort_concurrent_update", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": tx_err or f"update_ref_rc_{rc_tx}"}
        aligned = to_align
    return {"action": "align_local_skip_sync", "safe_to_skip_sync": True, "aligned_branches": aligned, "branches": br_reports}


def _collect_yaml_anchors_and_aliases(txt: str) -> Tuple[Set[str], Set[str]]:
    try:
        import yaml as _yaml  # type: ignore

        toks = list(_yaml.scan(txt))
        return ({t.value for t in toks if isinstance(t, _yaml.AnchorToken) and t.value}, {t.value for t in toks if isinstance(t, _yaml.AliasToken) and t.value})
    except Exception:
        return set(re.findall(r"(?:^|[\s:\[{,])&([A-Za-z0-9_-]+)\b", txt)), set(re.findall(r"(?:^|[\s:\[{,])\*([A-Za-z0-9_-]+)\b", txt))


def _split_step_chunks_raw(steps_txt: str) -> List[str]:
    if not steps_txt.strip():
        return []
    lines = steps_txt.splitlines(True)
    starts: List[int] = []
    for i, ln in enumerate(lines):
        if re.match(r"^      -(?:[ \t]+(?:\?(?:[ \t]|$)|\{|['\"]?(?:name|uses|run|id|if|env|with|working-directory|shell|timeout-minutes|continue-on-error)['\"]?:)|[ \t]*$)", ln.rstrip("\r\n")):
            si = i
            while si > 0 and re.match(r"^      #.*$", lines[si - 1].rstrip("\r\n")):
                si -= 1
            if starts and si < starts[-1]:
                si = i
            starts.append(si)
    if not starts:
        return [steps_txt]
    out: List[str] = []
    for idx_s, s_i in enumerate(starts):
        e_i = starts[idx_s + 1] if idx_s + 1 < len(starts) else len(lines)
        out.append("".join(lines[s_i:e_i]))
    return out


def classify_gate_workflow_buckets(wf_text: str, *, include_gate4c: bool = True) -> Dict[str, object]:
    split_res, ambig = _split_gate5_tail_parts_checked(wf_text, include_gate4c=include_gate4c)
    res: Dict[str, object] = {"managed_prefix": wf_text, "user_setup": "", "gate5_step": "", "user_post": "", "sibling_jobs": "", "ambiguous": ambig, "migration_safe": False, "migration_block_reason": "", "gate5_parsed": None, "setup_parsed": [], "post_parsed": []}
    if ambig:
        res["migration_block_reason"] = "unparseable_yaml"
        return res
    if split_res is None:
        res["migration_safe"] = True
        return res
    pre_s, g5_s, post_all = split_res
    post_steps, sibling_jobs = _split_trailing_non_step_tail(post_all) if re.match(r"^(?:[ \t]*#.*\n|[ \t]*\n)*      -", post_all) else ("", post_all)
    prefix_end = wf_text.find(pre_s + g5_s)
    managed_prefix = wf_text[:prefix_end] if prefix_end != -1 else ""
    res.update({"managed_prefix": managed_prefix, "user_setup": pre_s, "gate5_step": g5_s, "user_post": post_steps, "sibling_jobs": sibling_jobs})
    ok, doc = _load_yaml_doc_best_effort(wf_text)
    g5_idx, all_steps = -1, []
    if ok and isinstance(doc, dict) and isinstance(doc.get("jobs"), dict) and isinstance(doc["jobs"].get("governance-and-verify"), dict):
        st_list = doc["jobs"]["governance-and-verify"].get("steps")
        if isinstance(st_list, list):
            all_steps = st_list
            for idx_st, s in enumerate(st_list):
                if isinstance(s, dict) and isinstance(s.get("name"), str) and re.match(r"^Gate 5\b", s["name"].strip()):
                    g5_idx = idx_st
                    break
    if g5_idx == -1:
        res.update({"ambiguous": True, "migration_block_reason": "unparseable_yaml"})
        return res
    g5_map = all_steps[g5_idx]
    n_setup = len(_split_step_chunks_raw(pre_s))
    n_post = len(_split_step_chunks_raw(post_steps))
    if g5_idx < n_setup or g5_idx + 1 + n_post > len(all_steps):
        res.update({"ambiguous": True, "migration_block_reason": "unparseable_yaml"})
        return res
    res["gate5_parsed"] = g5_map
    res["setup_parsed"] = all_steps[g5_idx - n_setup : g5_idx]
    res["post_parsed"] = all_steps[g5_idx + 1 : g5_idx + 1 + n_post]
    if "continue-on-error" in g5_map and g5_map["continue-on-error"] is not False:
        res["migration_block_reason"] = "gate5_continue_on_error"
        return res
    m_anc, m_ali = _collect_yaml_anchors_and_aliases(managed_prefix)
    u_anc, u_ali = _collect_yaml_anchors_and_aliases(pre_s + g5_s + post_steps)
    if (m_anc & u_ali) or (u_anc & m_ali):
        res["migration_block_reason"] = "cross_bucket_yaml_anchor"
        return res
    res["migration_safe"] = True
    return res


def _remap_shas_to_tier_exprs(txt: str) -> str:
    return txt.replace("steps.shas.outputs.base", "steps.tier.outputs.base").replace("steps.shas.outputs.head", "steps.tier.outputs.head")


def _unwrap_balanced_parens(expr: str) -> str:
    s = expr.strip()
    while s.startswith("(") and s.endswith(")"):
        depth, q, matched_end = 0, "", -1
        for i, ch in enumerate(s):
            if q:
                if ch == q and (q == "'" or (i == 0 or s[i - 1] != "\\")):
                    q = ""
                continue
            if ch in ("'", '"'):
                q = ch
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    matched_end = i
                    break
        if matched_end == len(s) - 1:
            s = s[1:-1].strip()
        else:
            break
    return s


def _flatten_top_level_and(expr: str) -> Optional[List[str]]:
    s = _unwrap_balanced_parens(expr)
    parts: List[str] = []
    buf: List[str] = []
    depth, q, i, n = 0, "", 0, len(s)
    has_top_or = False
    while i < n:
        ch = s[i]
        if q:
            buf.append(ch)
            if ch == q and (q == "'" or (i == 0 or s[i - 1] != "\\")):
                q = ""
            i += 1
            continue
        if ch in ("'", '"'):
            q = ch
            buf.append(ch)
            i += 1
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return None
        elif depth == 0 and s[i : i + 2] == "||":
            has_top_or = True
        elif depth == 0 and s[i : i + 2] == "&&":
            parts.append("".join(buf).strip())
            buf = []
            i += 2
            continue
        buf.append(ch)
        i += 1
    if depth != 0 or q:
        return None
    parts.append("".join(buf).strip())
    if has_top_or:
        return None if "steps.shas.outputs.run_gate5" in s else [s]
    if len(parts) == 1:
        return [s]
    out: List[str] = []
    for p in parts:
        sub = _flatten_top_level_and(p)
        if sub is None:
            return None
        out.extend(sub)
    return out


def _strip_run_gate5_guard_closed_form(raw_expr: str) -> Optional[str]:
    s = _remap_shas_to_tier_exprs(raw_expr).strip()
    m_w = re.fullmatch(r"\$\{\{\s*(.*?)\s*\}\}", s, flags=re.S)
    conjuncts = _flatten_top_level_and(m_w.group(1) if m_w else s)
    if conjuncts is None:
        return None
    kept: List[str] = []
    for p in conjuncts:
        u = _unwrap_balanced_parens(p)
        if re.fullmatch(r"steps\.shas\.outputs\.run_gate5\s*==\s*['\"]true['\"]", u):
            continue
        if "steps.shas.outputs.run_gate5" in u:
            return None
        if u:
            kept.append(u)
    return " && ".join(f"({u})" if ("||" in u and len(kept) > 1) else u for u in kept)


def _patch_step_condition_closed_form(
    step_txt: str, step_map: object, target_fence: str, *, require_fence: bool, rename_to: Optional[str] = None, remap_non_if_run_gate5: bool = False
) -> Tuple[Optional[str], Optional[str]]:
    if not isinstance(step_map, dict):
        return None, None
    _, s_body = _split_leading_step_comments(step_txt)
    if re.match(r"^      -[ \t]+\{", s_body):
        return None, None
    out = _remap_shas_to_tier_exprs(step_txt)
    if remap_non_if_run_gate5:
        out = "".join(
            ln if re.match(r"^(?:      -[ \t]+|        )['\"]?if['\"]?:", ln) else re.sub(
                r"steps\.shas\.outputs\.run_gate5\s*==\s*['\"]true['\"]",
                "(steps.tier.outputs.tier == 'light' || steps.tier.outputs.tier == 'heavy')",
                ln,
            )
            for ln in out.splitlines(True)
        )
    if rename_to is not None:
        out, n_cnt = re.subn(
            r"^((?:      -[ \t]+|        )['\"]?name['\"]?:[ \t]*).*$",
            lambda m: m.group(1) + json.dumps(rename_to, ensure_ascii=False),
            out, count=1, flags=re.M,
        )
        if n_cnt != 1:
            return None, None
    raw_if = step_map.get("if")
    if raw_if is None:
        if not require_fence:
            return out, None
        if re.match(r"^      -[^\n]*:[ \t]*[|>]", s_body):
            return None, None
        patched_no_if = re.sub(r"^(      -[^\n]*\n)", lambda m: m.group(1) + "        if: " + _format_gate5_if_yaml_scalar(target_fence, False) + "\n", out, count=1, flags=re.M)
        return patched_no_if, target_fence
    m_if = re.search(r"^(?:      -[ \t]+|        )['\"]?if['\"]?:[ \t]*([^\n]*)(?:\n|$)", out, flags=re.M)
    if m_if is None or not m_if.group(1).strip() or re.match(r"^[|>]", m_if.group(1).strip()):
        return None, None
    rest_after_if = out[m_if.end() :]
    if rest_after_if and re.match(r"^[ \t]{9,}\S", rest_after_if) and not re.match(r"^[ \t]+#", rest_after_if):
        return None, None
    if_s = ("true" if raw_if else "false") if isinstance(raw_if, bool) else str(raw_if).strip()
    if not require_fence and "steps.shas.outputs.run_gate5" not in if_s:
        return out, None
    cleaned = _strip_run_gate5_guard_closed_form(if_s)
    if cleaned is None:
        return None, None
    fenced = f"({target_fence})" if ("||" in target_fence and cleaned) else target_fence
    new_if = f"{fenced} && ({cleaned})" if cleaned else target_fence
    patched, cnt = re.subn(
        r"^((?:      -[ \t]+|        )['\"]?if['\"]?:[ \t]*).*$",
        lambda m: m.group(1) + _format_gate5_if_yaml_scalar(new_if, False),
        out, count=1, flags=re.M,
    )
    return (patched, new_if) if cnt == 1 else (None, None)


def migrate_gate5_buckets_to_verify_steps(buckets: Dict[str, object]) -> Tuple[bool, Dict[str, str], str]:
    if not buckets.get("migration_safe"):
        return False, {}, str(buckets.get("migration_block_reason") or "unsafe_migration")
    g5_raw, g5_map = str(buckets.get("gate5_step") or ""), buckets.get("gate5_parsed")
    if not g5_raw.strip() or not isinstance(g5_map, dict):
        return False, {}, "no_gate5_step"
    _, g5_body = _split_leading_step_comments(g5_raw)
    if re.match(r"^      -[ \t]+\{", g5_body):
        return False, {}, "flow_style_gate5_unsupported"
    heavy_step, exp_heavy_if = _patch_step_condition_closed_form(g5_raw, g5_map, "steps.tier.outputs.tier == 'heavy'", require_fence=True, rename_to=TIER_STEP_NAMES["heavy"])
    if heavy_step is None:
        return False, {}, "unmergeable_gate5_if"
    setup_fence = "steps.tier.outputs.tier == 'light' || steps.tier.outputs.tier == 'heavy'"
    setup_chunks = _split_step_chunks_raw(str(buckets.get("user_setup") or ""))
    setup_parsed = buckets.get("setup_parsed") if isinstance(buckets.get("setup_parsed"), list) else []
    if len(setup_chunks) != len(setup_parsed):
        return False, {}, "unparseable_setup_steps"
    mig_setup_parts: List[str] = []
    exp_ifs: List[Optional[str]] = []
    for ch, mp in zip(setup_chunks, setup_parsed):
        ps, e_if = _patch_step_condition_closed_form(ch, mp, setup_fence, require_fence=True, remap_non_if_run_gate5=True)
        if ps is None:
            return False, {}, "unmergeable_setup_if"
        mig_setup_parts.append(ps)
        exp_ifs.append(e_if)
    exp_ifs.append(exp_heavy_if)
    post_chunks = _split_step_chunks_raw(str(buckets.get("user_post") or ""))
    post_parsed = buckets.get("post_parsed") if isinstance(buckets.get("post_parsed"), list) else []
    if len(post_chunks) != len(post_parsed):
        return False, {}, "unparseable_post_steps"
    mig_post_parts: List[str] = []
    for ch, mp in zip(post_chunks, post_parsed):
        pp, e_if = _patch_step_condition_closed_form(ch, mp, setup_fence, require_fence=False, remap_non_if_run_gate5=True)
        if pp is None:
            return False, {}, "unmergeable_post_if"
        mig_post_parts.append(pp)
        exp_ifs.append(e_if)
    mig_setup, mig_post = "".join(mig_setup_parts), "".join(mig_post_parts)
    combined = mig_setup + heavy_step + mig_post
    if "steps.shas.outputs.run_gate5" in combined:
        return False, {}, "residual_run_gate5_ref"
    ok_post, post_doc = _load_yaml_doc_best_effort("steps:\n" + combined)
    if not ok_post or not isinstance(post_doc, dict) or not isinstance(post_doc.get("steps"), list) or len(post_doc["steps"]) != len(exp_ifs):
        return False, {}, "post_migration_yaml_invalid"
    for st_obj, e_if in zip(post_doc["steps"], exp_ifs):
        if e_if is not None and (not isinstance(st_obj, dict) or st_obj.get("if") != e_if):
            return False, {}, "post_migration_if_mismatch"
    return True, {"user_setup": mig_setup, "heavy_step": heavy_step, "user_post": mig_post, "sibling_jobs": str(buckets.get("sibling_jobs") or "")}, ""


UNCONFIGURED_LIGHT_VERIFY_STUB = (
    'echo "ERROR: Light Verify command is not configured; re-run yh-wf.py apply --light-verify-cmd <cmd>" >&2\n'
    "exit 1"
)
UNCONFIGURED_HEAVY_VERIFY_STUB = (
    'echo "ERROR: Heavy Verify command is not configured; re-run yh-wf.py apply --heavy-verify-cmd <cmd>" >&2\n'
    "exit 1"
)
REQUIRED_DUAL_CHECK_CONTEXTS: Tuple[str, str] = ("governance-and-verify", "tiered-verify")
_FAST_ONLY_VERIFY_RE = re.compile(
    r"(?:^|[\s;|&])(?:--fast\b|FAST_ONLY=1\b|(?:test|verify):fast\b|lint-only\b)"
)
_NOOP_EXEC_TOKENS = frozenset({"", "true", ":", "echo", "printf"})
_SHELL_PREAMBLE_TOKENS = frozenset(
    {"set", "shopt", "cd", "pushd", "popd", "export", "unset", "ulimit", "umask", "mkdir", "pwd", "source", "."}
)


def _split_simple_shell_segments(cmd: str) -> List[str]:
    segs: List[str] = []
    buf: List[str] = []
    q = ""
    i, n = 0, len(cmd)
    while i < n:
        ch = cmd[i]
        if q:
            buf.append(ch)
            if ch == "\\" and q == '"' and i + 1 < n:
                buf.append(cmd[i + 1])
                i += 2
                continue
            if ch == q:
                q = ""
            i += 1
            continue
        if ch in ("'", '"'):
            q = ch
            buf.append(ch)
            i += 1
            continue
        if ch == "#" and (not buf or buf[-1] in (" ", "\t", "\n")):
            while i < n and cmd[i] != "\n":
                i += 1
            continue
        if ch == "\\" and i + 1 < n and cmd[i + 1] == "\n":
            i += 2
            continue
        if ch in ("\n", ";"):
            s = "".join(buf).strip()
            if s:
                segs.append(s)
            buf = []
            i += 1
            continue
        if cmd[i : i + 2] in ("&&", "||"):
            s = "".join(buf).strip()
            if s:
                segs.append(s)
            buf = []
            i += 2
            continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        segs.append(tail)
    return segs


def _segment_exec_tokens(seg: str) -> List[str]:
    try:
        toks = shlex.split(seg)
    except ValueError:
        toks = seg.split()
    idx = 0
    while idx < len(toks):
        t = toks[idx]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t):
            idx += 1
            continue
        if pathlib.Path(t).name == "env":
            idx += 1
            while idx < len(toks):
                et = toks[idx]
                if et == "--":
                    idx += 1
                    break
                if et in ("-u", "--unset", "-C", "--chdir"):
                    idx += 2
                elif et.startswith("-") or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", et):
                    idx += 1
                else:
                    break
            continue
        break
    return toks[idx:]


def is_noop_verify_cmd(cmd: str) -> bool:
    s = str(cmd or "").strip()
    if not s:
        return True
    segs = _split_simple_shell_segments(s)
    if not segs:
        return True
    for seg in segs:
        if re.fullmatch(r"<Initializer Agent [^>\n]+>", seg.strip()):
            continue
        toks = _segment_exec_tokens(seg)
        if not toks:
            continue
        head = pathlib.Path(toks[0]).name.lower()
        if head in _NOOP_EXEC_TOKENS or head in _SHELL_PREAMBLE_TOKENS:
            continue
        if head == "exit" and (len(toks) == 1 or toks[1] == "0"):
            continue
        return False
    return True


def is_fast_only_verify_cmd(cmd: str) -> bool:
    segs = _split_simple_shell_segments(str(cmd or ""))
    real_segs = [seg for seg in segs if not is_noop_verify_cmd(seg)]
    if not real_segs:
        return False
    return all(bool(_FAST_ONLY_VERIFY_RE.search(seg)) for seg in real_segs)


def validate_heavy_verify_cmd(cmd: str, label: str) -> None:
    if not str(cmd or "").strip():
        raise ValueError(f"{label} cannot be empty or whitespace-only")
    validate_bash_command_syntax(str(cmd), label)
    if is_noop_verify_cmd(str(cmd)):
        raise ValueError(
            f"Refusing no-op or placeholder command for Heavy Verify in {label} ({cmd!r}); "
            "pass a real full build/test command via --heavy-verify-cmd or --full-verify-cmd "
            "(or pass --allow-unconfigured-verify for an empty repo before tests exist)."
        )
    if is_fast_only_verify_cmd(str(cmd)):
        raise ValueError(
            f"Refusing fast-only command for Heavy Verify in {label} ({cmd!r}); "
            "pass a full build/test command via --heavy-verify-cmd or --full-verify-cmd."
        )


def validate_light_verify_cmd(cmd: str, label: str) -> None:
    if not str(cmd or "").strip():
        raise ValueError(f"{label} cannot be empty or whitespace-only")
    validate_bash_command_syntax(str(cmd), label)
    if is_noop_verify_cmd(str(cmd)):
        raise ValueError(
            f"Refusing no-op or placeholder command for Light Verify in {label} ({cmd!r}); "
            "pass a real verification command via --light-verify-cmd."
        )


def _is_uninitialized_or_stub_tier_run(run_val: Optional[str]) -> bool:
    if not run_val or not str(run_val).strip():
        return True
    s = str(run_val).strip()
    if s in (UNCONFIGURED_LIGHT_VERIFY_STUB.strip(), UNCONFIGURED_HEAVY_VERIFY_STUB.strip()):
        return True
    if "Verify command is not configured; re-run yh-wf.py apply" in s:
        return True
    body_lines = [ln.strip() for ln in s.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if len(body_lines) == 1:
        only_ln = body_lines[0]
        if re.fullmatch(r"<Initializer Agent [^>\n]+>", only_ln):
            return True
        if re.fullmatch(r"""echo[ \t]+["']<Initializer Agent [^"'>\n]*替换为[^"'>\n]*>["']""", only_ln):
            return True
    return False


def _replace_yaml_env_scalar(wf_text: str, env_key: str, val: str) -> str:
    quoted = json.dumps(val, ensure_ascii=False)
    pat = re.compile(r"^([ \t]+" + re.escape(env_key) + r":[ \t]*).*$", re.M)
    out, cnt = pat.subn(lambda m: m.group(1) + quoted, wf_text, count=1)
    if cnt != 1:
        raise ValueError(f"Expected env key {env_key} in workflow template")
    return out


def _extract_env_regexes_from_wf(wf_text: str, job_name: str, step_prefix: str) -> Tuple[str, str]:
    ok, doc = _load_yaml_doc_best_effort(wf_text)
    if not ok or not isinstance(doc, dict):
        return "", ""
    jobs = doc.get("jobs")
    if not isinstance(jobs, dict) or not isinstance(jobs.get(job_name), dict):
        return "", ""
    steps = jobs[job_name].get("steps")
    if not isinstance(steps, list):
        return "", ""
    for st in steps:
        if isinstance(st, dict) and isinstance(st.get("name"), str) and st["name"].startswith(step_prefix):
            env_d = st.get("env")
            if isinstance(env_d, dict):
                h_re = str(env_d.get("HEAVY_PATH_REGEX") or "")
                d_re = str(env_d.get("DOCS_SKIP_EXCLUDE_REGEX") or "")
                return h_re, d_re
    return "", ""


def _locate_managed_job_bounds(wf_text: str, managed_job_name: str) -> Tuple[Optional[int], int, bool]:
    """Locate (job_start_offset, trailing_siblings_offset, has_leading_siblings) under top-level jobs:."""
    lines = wf_text.splitlines(True)
    offsets: List[int] = []
    pos = 0
    for ln in lines:
        offsets.append(pos)
        pos += len(ln)

    in_jobs = False
    job_start: Optional[int] = None
    has_leading = False
    for idx, ln in enumerate(lines):
        stripped = ln.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(ln) - len(ln.lstrip(" "))
        if not in_jobs:
            if indent == 0 and re.match(r"^['\"]?jobs['\"]?:\s*(?:#.*)?$", stripped):
                in_jobs = True
            continue
        if indent == 0:
            break
        if indent == 2 and re.match(r"^['\"]?[A-Za-z0-9_.-]+['\"]?:\s*(?:#.*)?$", stripped):
            key_nm = stripped.split(":", 1)[0].strip().strip("'\"")
            if job_start is None:
                if key_nm == managed_job_name:
                    job_start = offsets[idx]
                else:
                    has_leading = True
                continue
            cut = idx
            while cut > 0:
                prev = lines[cut - 1]
                ps = prev.strip()
                if not ps or (ps.startswith("#") and (len(prev) - len(prev.lstrip(" "))) <= 2):
                    cut -= 1
                else:
                    break
            return job_start, offsets[cut], has_leading
    return job_start, len(wf_text), has_leading


def _extract_sibling_jobs_after_managed_job(wf_text: str, managed_job_name: str) -> str:
    """Extract raw YAML text of any sibling jobs defined after managed_job_name under jobs:."""
    job_start, sib_start, _ = _locate_managed_job_bounds(wf_text, managed_job_name)
    if job_start is None or sib_start >= len(wf_text):
        return ""
    return wf_text[sib_start:]


def _extract_existing_verify_wf_state(wf_text: str) -> Dict[str, object]:
    res: Dict[str, object] = {
        "exists": False,
        "parse_ok": False,
        "structure_valid": False,
        "heavy_path_regex": "",
        "docs_skip_exclude_regex": "",
        "light_run": None,
        "heavy_run": None,
        "light_step_raw": "",
        "heavy_step_raw": "",
        "heavy_uses_action": False,
        "tier_continue_on_error_bad": [],
        "user_setup_raw": "",
        "user_before_light_raw": "",
        "user_between_light_heavy_raw": "",
        "user_post_raw": "",
        "sibling_jobs_raw": "",
    }
    if not wf_text.strip():
        return res
    res["exists"] = True
    h_re, d_re = _extract_env_regexes_from_wf(wf_text, "tiered-verify", "Resolve Verification Tier")
    res["heavy_path_regex"] = h_re
    res["docs_skip_exclude_regex"] = d_re

    job_start, sib_start, has_leading_siblings = _locate_managed_job_bounds(wf_text, "tiered-verify")
    if job_start is None:
        return res
    managed_slice = wf_text[job_start:sib_start]
    m_steps = re.search(r"^    steps:\s*\n", managed_slice, re.M)
    if not m_steps:
        return res
    tail = managed_slice[m_steps.end() :]
    chunks = _split_step_chunks_raw(tail)
    if not chunks:
        return res
    last_clean, _ = _split_trailing_non_step_tail(chunks[-1])
    chunks[-1] = last_clean
    res["sibling_jobs_raw"] = wf_text[sib_start:] if sib_start < len(wf_text) else ""

    ok, doc = _load_yaml_doc_best_effort(wf_text)
    parsed_names: Optional[List[str]] = None
    bad_coe: List[str] = []
    if ok and isinstance(doc, dict) and isinstance(doc.get("jobs"), dict) and isinstance(doc["jobs"].get("tiered-verify"), dict):
        st_list = doc["jobs"]["tiered-verify"].get("steps")
        if isinstance(st_list, list):
            res["parse_ok"] = True
            if len(st_list) == len(chunks):
                parsed_names = [str(st.get("name") or "") if isinstance(st, dict) else "" for st in st_list]
            for st in st_list:
                if not isinstance(st, dict):
                    continue
                nm = str(st.get("name") or "")
                if nm == TIER_STEP_NAMES["light"]:
                    if "continue-on-error" in st and st["continue-on-error"] is not False:
                        bad_coe.append("Tier: light")
                    if isinstance(st.get("run"), str) and not _is_uninitialized_or_stub_tier_run(st["run"]):
                        res["light_run"] = st["run"].rstrip("\n")
                elif nm == TIER_STEP_NAMES["heavy"]:
                    if "continue-on-error" in st and st["continue-on-error"] is not False:
                        bad_coe.append("Tier: heavy")
                    if isinstance(st.get("run"), str):
                        if not _is_uninitialized_or_stub_tier_run(st["run"]):
                            res["heavy_run"] = st["run"].rstrip("\n")
                    elif isinstance(st.get("uses"), str) and st["uses"].strip():
                        res["heavy_uses_action"] = True
    res["tier_continue_on_error_bad"] = bad_coe

    att_idx = skip_idx = docs_skip_idx = light_idx = heavy_idx = -1
    for idx, ch in enumerate(chunks):
        if parsed_names is not None:
            nm = parsed_names[idx]
        else:
            _, body = _split_leading_step_comments(ch)
            m_nm = re.search(r"^(?:      -[ \t]+|        )['\"]?name['\"]?:[ \t]*(.+)$", body, re.M)
            nm = _strip_yaml_inline_comment_and_quotes(m_nm.group(1)) if m_nm else ""
        if nm.startswith("Verify Attestation ["):
            att_idx = idx
        elif nm == TIER_STEP_NAMES["skip"]:
            skip_idx = idx
        elif nm == TIER_STEP_NAMES["docs-skip"]:
            docs_skip_idx = idx
        elif nm == TIER_STEP_NAMES["light"]:
            light_idx = idx
        elif nm == TIER_STEP_NAMES["heavy"]:
            heavy_idx = idx

    parser_avail = _has_real_yaml_parser()
    # Closed-form structural guard ([B1]): fail-closed if leading sibling jobs precede tiered-verify
    # or if custom steps were injected into the unsupported middle slot between Tier: skip and Tier: docs-skip.
    res["structure_valid"] = bool(
        (res["parse_ok"] or not parser_avail)
        and not has_leading_siblings
        and 0 <= att_idx < skip_idx
        and docs_skip_idx == skip_idx + 1
        and docs_skip_idx < light_idx < heavy_idx
    )
    if light_idx != -1:
        res["light_step_raw"] = chunks[light_idx]
    if heavy_idx != -1:
        res["heavy_step_raw"] = chunks[heavy_idx]
    if att_idx != -1 and skip_idx > att_idx:
        res["user_setup_raw"] = "".join(chunks[att_idx + 1 : skip_idx])
    if docs_skip_idx != -1 and light_idx > docs_skip_idx:
        res["user_before_light_raw"] = "".join(chunks[docs_skip_idx + 1 : light_idx])
    if light_idx != -1 and heavy_idx > light_idx:
        res["user_between_light_heavy_raw"] = "".join(chunks[light_idx + 1 : heavy_idx])
    if heavy_idx != -1:
        res["user_post_raw"] = "".join(chunks[heavy_idx + 1 :])
    return res


def validate_verify_workflow_yaml_content(
    wf_text: str,
    label: str,
    *,
    allow_unconfigured_stub: bool = False,
) -> Tuple[bool, str]:
    """Validate that an agent-pr-verify.yml document is structurally sound, non-swallowing, and has valid Light/Heavy commands."""
    # Reject duplicate top-level job keys under jobs: (YAML safe_load silently deduplicates keys, while actionlint fails!)
    in_jobs = False
    seen_job_keys: Set[str] = set()
    for ln in wf_text.splitlines():
        st_ln = ln.strip()
        if not st_ln or st_ln.startswith("#"):
            continue
        ind = len(ln) - len(ln.lstrip(" "))
        if not in_jobs:
            if ind == 0 and re.match(r"^['\"]?jobs['\"]?:\s*(?:#.*)?$", st_ln):
                in_jobs = True
            continue
        if ind == 0:
            break
        if ind == 2 and re.match(r"^['\"]?[A-Za-z0-9_.-]+['\"]?:\s*(?:#.*)?$", st_ln):
            jk = st_ln.split(":", 1)[0].strip().strip("'\"")
            if jk in seen_job_keys:
                return False, f"{label}: duplicate job key {jk!r} under jobs:"
            seen_job_keys.add(jk)

    ok, doc = _load_yaml_doc_best_effort(wf_text)
    if not ok or not isinstance(doc, dict):
        return False, f"{label}: invalid or unparseable YAML"
    on_cfg = doc.get("on")
    pr_cfg = on_cfg.get("pull_request") if isinstance(on_cfg, dict) else None
    pr_types = pr_cfg.get("types") if isinstance(pr_cfg, dict) else None
    expected_pr_types = {"opened", "synchronize", "reopened", "ready_for_review"}
    if not isinstance(pr_types, list) or set(pr_types) != expected_pr_types:
        return False, f"{label}: pull_request.types must equal {sorted(expected_pr_types)}, got {pr_types!r}"
    jobs = doc.get("jobs")
    tv = jobs.get("tiered-verify") if isinstance(jobs, dict) else None
    if not isinstance(tv, dict):
        return False, f"{label}: missing jobs.tiered-verify"
    runs_on = tv.get("runs-on")
    has_valid_runs_on = (isinstance(runs_on, str) and bool(runs_on.strip())) or (
        isinstance(runs_on, (list, dict)) and len(runs_on) > 0
    )
    if not has_valid_runs_on:
        return False, f"{label}: jobs.tiered-verify missing valid runs-on"
    steps = tv.get("steps")
    if not isinstance(steps, list):
        return False, f"{label}: missing jobs.tiered-verify.steps"
    heavy_steps = [s for s in steps if isinstance(s, dict) and s.get("name") == TIER_STEP_NAMES["heavy"]]
    light_steps = [s for s in steps if isinstance(s, dict) and s.get("name") == TIER_STEP_NAMES["light"]]
    if len(heavy_steps) != 1 or len(light_steps) != 1:
        return False, f"{label}: expected exactly 1 Tier: light and 1 Tier: heavy step"
    for lbl_s, st in (("Tier: light", light_steps[0]), ("Tier: heavy", heavy_steps[0])):
        if "continue-on-error" in st and st["continue-on-error"] is not False:
            return False, f"{label}: {lbl_s} must not set continue-on-error={st['continue-on-error']!r}"
    l_st = light_steps[0]
    if isinstance(l_st.get("run"), str):
        l_run = l_st["run"].rstrip("\n")
        if l_run.strip() == UNCONFIGURED_LIGHT_VERIFY_STUB.strip():
            if not allow_unconfigured_stub:
                return False, f"{label}: Tier: light still uses unconfigured fail-closed stub"
        else:
            try:
                validate_light_verify_cmd(l_run, f"{label} Tier: light")
            except ValueError as exc:
                return False, str(exc)
    elif not (isinstance(l_st.get("uses"), str) and l_st["uses"].strip()):
        return False, f"{label}: Tier: light has neither run nor uses"
    h_st = heavy_steps[0]
    if isinstance(h_st.get("run"), str):
        h_run = h_st["run"].rstrip("\n")
        if h_run.strip() == UNCONFIGURED_HEAVY_VERIFY_STUB.strip():
            if not allow_unconfigured_stub:
                return False, f"{label}: Tier: heavy still uses unconfigured fail-closed stub"
        else:
            try:
                validate_heavy_verify_cmd(h_run, f"{label} Tier: heavy")
            except ValueError as exc:
                return False, str(exc)
    elif not (isinstance(h_st.get("uses"), str) and h_st["uses"].strip()):
        return False, f"{label}: Tier: heavy has neither run nor uses"
    return True, "ok"


def _replace_tier_step_run_cmd(step_txt: str, cmd_body: str, tier_name: str) -> str:
    replaced = _replace_gate5_step_run_cmd(step_txt, cmd_body)
    if replaced is not None:
        return replaced.replace("steps.shas.outputs.base", "steps.tier.outputs.base").replace(
            "steps.shas.outputs.head", "steps.tier.outputs.head"
        )
    indented = format_yaml_run_lines(cmd_body)
    step_label = json.dumps(TIER_STEP_NAMES[tier_name], ensure_ascii=False)
    return (
        f"      - name: {step_label}\n"
        f"        if: steps.tier.outputs.tier == '{tier_name}'\n"
        "        env:\n"
        "          BASE_SHA: ${{ steps.tier.outputs.base }}\n"
        "          HEAD_SHA: ${{ steps.tier.outputs.head }}\n"
        "        run: |2\n"
        f"{indented}\n"
    )


def _render_tiered_verify_workflow(
    verify_tpl: str,
    trunk: str,
    heavy_path_regex: str,
    docs_skip_exclude_regex: str,
    light_verify_cmd: str,
    heavy_verify_cmd: str,
    existing_verify: Dict[str, object],
    migrated_parts: Optional[Dict[str, str]] = None,
    *,
    explicit_light_override: bool = False,
    explicit_heavy_override: bool = False,
) -> str:
    rendered = verify_tpl
    if trunk and trunk != "main":
        rendered = re.sub(
            r"^(  push:\n    branches:\s*)\[main\]",
            lambda m: f"{m.group(1)}[{json.dumps(trunk, ensure_ascii=False)}]",
            rendered,
            count=1,
            flags=re.M,
        )
    rendered = _replace_yaml_env_scalar(rendered, "HEAVY_PATH_REGEX", heavy_path_regex)
    rendered = _replace_yaml_env_scalar(rendered, "DOCS_SKIP_EXCLUDE_REGEX", docs_skip_exclude_regex)

    user_setup = ""
    user_before_light = ""
    user_between_lh = ""
    user_post = ""
    sibling_jobs = ""
    heavy_step_override: Optional[str] = None
    light_step_override: Optional[str] = None

    if existing_verify.get("exists"):
        user_setup = str(existing_verify.get("user_setup_raw") or "")
        user_before_light = str(existing_verify.get("user_before_light_raw") or "")
        user_between_lh = str(existing_verify.get("user_between_light_heavy_raw") or "")
        user_post = str(existing_verify.get("user_post_raw") or "")
        sibling_jobs = str(existing_verify.get("sibling_jobs_raw") or "")
        ex_light_raw = str(existing_verify.get("light_step_raw") or "")
        if ex_light_raw:
            if explicit_light_override or not existing_verify.get("light_run"):
                light_step_override = _replace_tier_step_run_cmd(ex_light_raw, light_verify_cmd, "light")
            else:
                light_step_override = ex_light_raw
        ex_heavy_raw = str(existing_verify.get("heavy_step_raw") or "")
        if ex_heavy_raw:
            if explicit_heavy_override or (not existing_verify.get("heavy_run") and not existing_verify.get("heavy_uses_action")):
                heavy_step_override = _replace_tier_step_run_cmd(ex_heavy_raw, heavy_verify_cmd, "heavy")
            else:
                heavy_step_override = ex_heavy_raw
    elif migrated_parts is not None:
        # Never copy Bucket 5 sibling_jobs from agent-pr-gate.yml into agent-pr-verify.yml (keeps needs: governance-and-verify intact!)
        user_setup = migrated_parts.get("user_setup", "")
        user_post = migrated_parts.get("user_post", "")
        mig_heavy = migrated_parts.get("heavy_step", "")
        if mig_heavy:
            if explicit_heavy_override:
                heavy_step_override = _replace_tier_step_run_cmd(mig_heavy, heavy_verify_cmd, "heavy")
            else:
                heavy_step_override = mig_heavy

    if light_step_override is None:
        light_step_override = _replace_tier_step_run_cmd("", light_verify_cmd, "light")
    if heavy_step_override is None:
        heavy_step_override = _replace_tier_step_run_cmd("", heavy_verify_cmd, "heavy")

    if user_setup.strip():
        skip_marker = f'      - name: {json.dumps(TIER_STEP_NAMES["skip"], ensure_ascii=False)}\n'
        rendered = rendered.replace(skip_marker, user_setup.rstrip("\n") + "\n\n" + skip_marker, 1)

    light_block_body = light_step_override.rstrip("\n") + "\n"
    if user_before_light.strip():
        light_block_body = user_before_light.rstrip("\n") + "\n\n" + light_block_body
    if user_between_lh.strip():
        light_block_body = light_block_body + "\n" + user_between_lh.rstrip("\n") + "\n"

    light_pat = (
        r"      - name: "
        + re.escape(json.dumps(TIER_STEP_NAMES["light"], ensure_ascii=False))
        + r"\n.*?(?=\n      - name: "
        + re.escape(json.dumps(TIER_STEP_NAMES["heavy"], ensure_ascii=False))
        + r"\n)"
    )
    rendered, l_cnt = re.subn(light_pat, lambda _: light_block_body, rendered, count=1, flags=re.S)
    if l_cnt != 1:
        raise ValueError("Failed to substitute Tier: light step in agent-pr-verify.yml template")

    heavy_pat = (
        r"      - name: "
        + re.escape(json.dumps(TIER_STEP_NAMES["heavy"], ensure_ascii=False))
        + r"\n.*\Z"
    )
    tail_block = heavy_step_override.rstrip("\n") + "\n"
    if user_post.strip():
        tail_block += "\n" + user_post.rstrip("\n") + "\n"
    if sibling_jobs.strip():
        tail_block += "\n" + sibling_jobs.lstrip("\n").rstrip("\n") + "\n"
    rendered, h_cnt = re.subn(heavy_pat, lambda _: tail_block, rendered, count=1, flags=re.S)
    if h_cnt != 1:
        raise ValueError("Failed to substitute Tier: heavy step in agent-pr-verify.yml template")

    ok_v, doc_v = _load_yaml_doc_best_effort(rendered)
    if ok_v and not isinstance(doc_v, dict):
        raise ValueError("Rendered agent-pr-verify.yml failed YAML preflight validation")
    return rendered


def _make_default_gh_runner() -> Optional[Callable[[List[str]], Tuple[int, str, str]]]:
    gh_bin = shutil.which("gh", path=build_host_search_path())
    if not gh_bin:
        return None

    def _default_runner(gh_args: List[str]) -> Tuple[int, str, str]:
        try:
            r = subprocess.run([gh_bin, *gh_args], text=True, capture_output=True, check=False, timeout=15)
            return r.returncode, r.stdout, r.stderr
        except (OSError, subprocess.TimeoutExpired) as exc:
            return 124, "", str(exc)

    return _default_runner


def _is_gh_http_403_or_404(err_text: str) -> bool:
    low = err_text.lower()
    return any(tok in low for tok in ("http 403", "http 404", "403 forbidden", "404 not found", "not found", "upgrade to github pro"))


def check_remote_dual_enforcement(
    target_root: pathlib.Path,
    trunk: str,
    *,
    api_runner: Optional[Callable[[List[str]], Tuple[int, str, str]]] = None,
) -> Tuple[str, str]:
    """Live readback via GitHub effective branch rules API + classic branch protection confirming BOTH required checks."""
    owner, repo = detect_github_remote(target_root, True)
    if not owner or not repo:
        return "offline_or_unauth", "no_github_remote"
    nwo = f"{owner}/{repo}"
    runner = api_runner or _make_default_gh_runner()
    if runner is None:
        return "offline_or_unauth", "gh_not_installed"

    rc_auth, _, err_auth = runner(["auth", "status"])
    if rc_auth != 0:
        return "offline_or_unauth", f"gh_unauthenticated:{err_auth.strip()[:120]}"

    required = set(REQUIRED_DUAL_CHECK_CONTEXTS)
    enforced_contexts: Set[str] = set()
    saw_transient_error = False
    trunk_enc = urllib.parse.quote(trunk, safe="")

    # Closed-form effective branch rules endpoint: GitHub evaluates ~DEFAULT_BRANCH, ~ALL, wildcards & excludes server-side!
    rc_br, out_br, err_br = runner(["api", f"repos/{nwo}/rules/branches/{trunk_enc}"])
    if rc_br == 0:
        try:
            rules_list = json.loads(out_br)
        except ValueError:
            rules_list = None
        if isinstance(rules_list, list):
            for rule in rules_list:
                if isinstance(rule, dict) and rule.get("type") == "required_status_checks":
                    params = rule.get("parameters")
                    checks = params.get("required_status_checks") if isinstance(params, dict) else None
                    if isinstance(checks, list):
                        for ch in checks:
                            if isinstance(ch, dict) and isinstance(ch.get("context"), str):
                                enforced_contexts.add(ch["context"].strip())
        else:
            saw_transient_error = True
    elif not _is_gh_http_403_or_404(err_br):
        saw_transient_error = True

    if required <= enforced_contexts:
        return "confirmed", "effective_branch_rules"

    rc_bp, out_bp, err_bp = runner(["api", f"repos/{nwo}/branches/{trunk_enc}/protection/required_status_checks"])
    if rc_bp == 0:
        try:
            bp = json.loads(out_bp)
        except ValueError:
            bp = None
        if isinstance(bp, dict):
            if isinstance(bp.get("checks"), list):
                for ch in bp["checks"]:
                    if isinstance(ch, dict) and isinstance(ch.get("context"), str):
                        enforced_contexts.add(ch["context"].strip())
            if isinstance(bp.get("contexts"), list):
                for ctx in bp["contexts"]:
                    if isinstance(ctx, str):
                        enforced_contexts.add(ctx.strip())
        else:
            saw_transient_error = True
    elif not _is_gh_http_403_or_404(err_bp):
        saw_transient_error = True

    if required <= enforced_contexts:
        return "confirmed", "branch_protection"
    if saw_transient_error:
        return "offline_or_unauth", "api_transient_or_network_error"
    return "missing_or_forbidden", f"enforced={sorted(enforced_contexts)}"


def check_remote_trunk_verify_workflow(
    target_root: pathlib.Path,
    trunk: str,
    *,
    api_runner: Optional[Callable[[List[str]], Tuple[int, str, str]]] = None,
) -> Tuple[str, str]:
    """Verify .github/workflows/agent-pr-verify.yml is actually deployed and valid on remote trunk."""
    owner, repo = detect_github_remote(target_root, True)
    if not owner or not repo:
        return "offline_or_unauth", "no_github_remote"
    nwo = f"{owner}/{repo}"
    runner = api_runner or _make_default_gh_runner()
    if runner is None:
        return "offline_or_unauth", "gh_not_installed"
    rc_auth, _, err_auth = runner(["auth", "status"])
    if rc_auth != 0:
        return "offline_or_unauth", f"gh_unauthenticated:{err_auth.strip()[:120]}"
    trunk_enc = urllib.parse.quote(trunk, safe="")
    rc_c, out_c, err_c = runner(["api", f"repos/{nwo}/contents/.github/workflows/agent-pr-verify.yml?ref={trunk_enc}"])
    if rc_c != 0:
        if _is_gh_http_403_or_404(err_c):
            return "missing_or_invalid", f"remote_verify_workflow_absent_on_{trunk}"
        return "offline_or_unauth", f"remote_verify_fetch_error:{err_c.strip()[:120]}"
    try:
        obj = json.loads(out_c)
        if not isinstance(obj, dict) or obj.get("encoding") != "base64" or not isinstance(obj.get("content"), str):
            return "missing_or_invalid", "invalid_contents_api_payload"
        raw_wf = base64.b64decode(obj["content"].encode("ascii")).decode("utf-8", errors="strict")
    except Exception as exc:
        return "missing_or_invalid", f"decode_error:{exc}"
    ok_wf, wf_msg = validate_verify_workflow_yaml_content(raw_wf, f"remote {trunk}:agent-pr-verify.yml", allow_unconfigured_stub=False)
    if not ok_wf:
        return "missing_or_invalid", wf_msg
    return "confirmed", "remote_trunk_verify_valid"


def build_host_search_path() -> str:
    home = pathlib.Path.home()
    extra_dirs: List[str] = [
        str(home / ".local" / "bin"),
        "/opt/homebrew/bin",
        "/usr/local/bin",
        str(home / ".cargo" / "bin"),
        str(home / ".bun" / "bin"),
        str(home / ".volta" / "bin"),
        str(home / ".npm-global" / "bin"),
        str(home / "Library" / "pnpm"),
        str(home / ".local" / "share" / "pnpm"),
        str(home / ".asdf" / "shims"),
        str(home / ".local" / "share" / "mise" / "shims"),
    ]
    nvm_root = home / ".nvm" / "versions" / "node"
    if nvm_root.is_dir():
        nvm_bins = sorted(nvm_root.glob("*/bin"))
        for nb in reversed(nvm_bins):
            extra_dirs.append(str(nb))

    search_path = os.environ.get("PATH", "")
    cur_parts = [p for p in search_path.split(os.pathsep) if p]
    for d in extra_dirs:
        if os.path.isdir(d) and d not in cur_parts:
            cur_parts.append(d)
    return os.pathsep.join(cur_parts)


def detect_host_tools() -> Dict[str, bool]:
    search_path = build_host_search_path()
    found: Dict[str, bool] = {}
    for tool in ("git", "gh", "wt", "agy", "claude", "codex", "opencode", "brew", "cargo", "npx"):
        found[tool] = shutil.which(tool, path=search_path) is not None

    gh_bin = shutil.which("gh", path=search_path)
    gh_authed = False
    if gh_bin:
        try:
            r_auth = subprocess.run(
                [gh_bin, "auth", "status"],
                text=True,
                capture_output=True,
                check=False,
                timeout=5,
            )
            gh_authed = r_auth.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            gh_authed = False
    found["gh_authenticated"] = gh_authed

    has_gh_stack = shutil.which("gh-stack", path=search_path) is not None
    if not has_gh_stack and gh_bin:
        try:
            r = subprocess.run(
                [gh_bin, "extension", "list"],
                text=True,
                capture_output=True,
                check=False,
                timeout=5,
            )
            has_gh_stack = bool(re.search(r"\bgh-stack\b", r.stdout))
        except (OSError, subprocess.TimeoutExpired):
            has_gh_stack = False
    found["gh-stack"] = has_gh_stack
    return found


def _load_claude_enabled_plugins_strict(home: pathlib.Path) -> Optional[Dict[str, object]]:
    """Load ~/.claude/settings.json enabledPlugins fail-closed:
    returns {} when settings.json is absent, dict when valid, or None if malformed/unreadable."""
    settings_json = home / ".claude" / "settings.json"
    if not (settings_json.exists() or settings_json.is_symlink()):
        return {}
    if not settings_json.is_file():
        return None
    try:
        raw_set = json.loads(settings_json.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(raw_set, dict):
        return None
    if "enabledPlugins" not in raw_set:
        return {}
    if not isinstance(raw_set["enabledPlugins"], dict):
        return None
    return raw_set["enabledPlugins"]


def _detect_claude_installed_yh_plugin(
    home: pathlib.Path,
    has_both_skills: Callable[[pathlib.Path], bool],
    enabled_map: Optional[Dict[str, object]] = None,
) -> bool:
    """Verify Claude Code has an active global yh-project-workflow plugin via
    ~/.claude/plugins/installed_plugins.json + ~/.claude/settings.json
    (never treating added marketplace clones or orphan cache folders as installed)."""
    if enabled_map is None:
        enabled_map = _load_claude_enabled_plugins_strict(home)
        if enabled_map is None:
            return False
    installed_json = home / ".claude" / "plugins" / "installed_plugins.json"
    if not installed_json.is_file():
        return False
    try:
        raw_inst = json.loads(installed_json.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(raw_inst, dict):
        return False
    plugins_map = raw_inst.get("plugins") if isinstance(raw_inst.get("plugins"), dict) else raw_inst

    for plugin_key, records in plugins_map.items():
        if not isinstance(plugin_key, str):
            continue
        low_key = plugin_key.strip().lower()
        if low_key != "yh-project-workflow" and not low_key.startswith("yh-project-workflow@"):
            continue
        if plugin_key in enabled_map and enabled_map.get(plugin_key) is not True:
            continue
        rec_list = records if isinstance(records, list) else ([records] if isinstance(records, dict) else [])
        for rec in rec_list:
            if not isinstance(rec, dict):
                continue
            scope = rec.get("scope")
            if scope is not None and str(scope).strip().lower() not in ("user", "global"):
                continue
            inst_path_raw = rec.get("installPath")
            if not isinstance(inst_path_raw, str) or not inst_path_raw.strip():
                continue
            inst_dir = pathlib.Path(inst_path_raw).expanduser()
            if inst_dir.is_dir() and has_both_skills(inst_dir / "skills"):
                return True
    return False


def detect_host_plugins() -> Dict[str, bool]:
    home = pathlib.Path.home()
    sp_paths = [
        home / ".gemini" / "config" / "plugins" / "superpowers",
        home / ".agents" / "skills" / "superpowers",
        home / ".agents" / "skills" / "test-driven-development",
        home / ".agents" / "vendor" / "superpowers",
    ]
    ce_paths = [
        home / ".gemini" / "config" / "plugins" / "compound-engineering",
        home / ".agents" / "skills" / "compound-engineering",
        home / ".agents" / "skills" / "ce-compound",
        home / ".agents" / "vendor" / "compound-engineering",
    ]
    claude_plugins_dir = home / ".claude" / "plugins"
    has_sp = any(p.exists() for p in sp_paths)
    has_ce = any(p.exists() for p in ce_paths)

    def _has_both_skills(base_dir: pathlib.Path) -> bool:
        return (base_dir / "ship-stack" / "SKILL.md").is_file() and (base_dir / "ship-release" / "SKILL.md").is_file()

    has_yh_agents = _has_both_skills(home / ".gemini" / "config" / "plugins" / "yh-project-workflow" / "skills") or _has_both_skills(
        home / ".agents" / "skills"
    )
    claude_enabled_map = _load_claude_enabled_plugins_strict(home)
    has_yh_claude = claude_enabled_map is not None and (
        (
            (home / ".claude" / "commands" / "ship-stack.md").is_file()
            and (home / ".claude" / "commands" / "ship-release.md").is_file()
        )
        or _detect_claude_installed_yh_plugin(home, _has_both_skills, enabled_map=claude_enabled_map)
    )
    if claude_plugins_dir.is_dir():
        try:
            for d in claude_plugins_dir.rglob("*"):
                if not d.is_dir():
                    continue
                low = d.name.lower()
                if "superpowers" in low:
                    has_sp = True
                if "compound-engineering" in low:
                    has_ce = True
        except OSError:
            pass
    return {
        "superpowers": has_sp,
        "compound_engineering": has_ce,
        "yh_project_workflow": has_yh_agents or has_yh_claude,
        "yh_project_workflow_agents": has_yh_agents,
        "yh_project_workflow_claude": has_yh_claude,
    }


def resolve_global_reviewer_env_path() -> pathlib.Path:
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    base = (pathlib.Path(xdg).expanduser() if xdg else (pathlib.Path.home() / ".config")).resolve()
    return base / "yh-workflow" / "reviewer.env"


def is_safe_regular_reviewer_env(conf_path: pathlib.Path, target_root: Optional[pathlib.Path] = None) -> bool:
    try:
        if target_root is not None:
            ensure_no_symlink_dir_escape(target_root, conf_path)
        if conf_path.parent.is_symlink() or conf_path.is_symlink():
            return False
        return conf_path.is_file()
    except (OSError, RuntimeError, ValueError):
        return False


def parse_reviewer_env_file(conf_path: pathlib.Path, target_root: Optional[pathlib.Path] = None) -> Dict[str, str]:
    parsed: Dict[str, str] = {}
    if not is_safe_regular_reviewer_env(conf_path, target_root):
        return parsed
    try:
        raw_lines = conf_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return parsed

    for raw in raw_lines:
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("export ") or s.startswith("export\t"):
            s = s[7:].strip()
        if "=" not in s:
            continue
        key, val = s.split("=", 1)
        key = key.strip()
        if key not in ALLOWED_PEER_KEYS:
            continue
        val = val.strip()
        if val and val[0] in ('"', "'"):
            q = val[0]
            endq = -1
            i = 1
            while i < len(val):
                if val[i] == "\\" and q == '"' and i + 1 < len(val):
                    i += 2
                    continue
                if val[i] == q:
                    endq = i
                    break
                i += 1
            if endq == -1:
                continue
            rest = val[endq + 1 :].strip()
            if rest and not rest.startswith("#"):
                continue
            val = val[1:endq]
        else:
            if val.startswith("#"):
                val = ""
            else:
                val = re.sub(r"[ \t]+#.*$", "", val).strip()
        if key == "PEER_FALLBACK_ORDER":
            val = re.sub(r"[ \t]+", "", val)
        if UNSAFE_PEER_META_RE.search(val) or not SAFE_PEER_VALUE_RE.match(val):
            continue
        if val == "":
            parsed.pop(key, None)
        else:
            parsed[key] = val
    return parsed


def resolve_primary_worktree_root(target_root: pathlib.Path) -> Optional[pathlib.Path]:
    rc, out = run_git(target_root, ["-c", "core.quotepath=false", "worktree", "list", "--porcelain"])
    if rc != 0 or not out:
        return None
    wt_str = ""
    for line in out.splitlines():
        if line.startswith("worktree ") and not wt_str:
            wt_str = line[9:]
            continue
        if wt_str and line == "bare":
            return None
        if wt_str and line == "":
            break
    if not wt_str:
        return None
    p = pathlib.Path(wt_str)
    if p.is_symlink() or not p.is_dir():
        return None
    try:
        p_res = p.resolve()
        if p_res == target_root.resolve():
            return None
        return p_res
    except OSError:
        return None


def infer_model_vendor_family(model_id: str) -> str:
    m = model_id.strip().lower()
    if not m:
        return "unknown"
    if any(tok in m for tok in ("anthropic", "claude", "opus", "sonnet", "haiku", "fable")):
        return "anthropic"
    if any(tok in m for tok in ("openai", "gpt", "codex", "chatgpt")) or re.search(r"(?:^|[/.:])o[1-9]", m):
        return "openai"
    g_tok = "gemin" + "i"
    if g_tok in m or "gemma" in m or m.startswith("google/") or "/google/" in m:
        return "google"
    if "deepseek" in m:
        return "deepseek"
    if "qwen" in m or "qwq" in m:
        return "qwen"
    if "zhipu" in m or "chatglm" in m or re.search(r"(?:^|[/.:-])glm", m):
        return "glm"
    if "moonshot" in m or "kimi" in m:
        return "moonshot"
    if "xai" in m or "grok" in m:
        return "xai"
    if "llama" in m or m.startswith("meta/") or "/meta/" in m or "meta.llama" in m:
        return "meta"
    if any(tok in m for tok in ("mistral", "codestral", "pixtral", "ministral")):
        return "mistral"
    return "unknown"


def _resolve_owned_layered_nonempty(
    layers: Tuple[Dict[str, str], ...],
    owner_layer: Dict[str, int],
    keys: Tuple[str, ...],
    default: str = "",
) -> str:
    for layer_idx, layer_d in enumerate(layers):
        for k in keys:
            if owner_layer.get(k) == layer_idx:
                v = layer_d.get(k, "")
                if v:
                    return v
    return default


def inspect_reviewer_config(target_root: Optional[pathlib.Path] = None) -> Dict[str, object]:
    global_path = resolve_global_reviewer_env_path()
    local_path = (target_root / ".wt-meta" / "reviewer.env") if target_root else None
    primary_wt = resolve_primary_worktree_root(target_root) if target_root is not None else None
    primary_local_path = (primary_wt / ".wt-meta" / "reviewer.env") if primary_wt is not None else None

    global_vals = parse_reviewer_env_file(global_path)
    primary_local_vals = (
        parse_reviewer_env_file(primary_local_path, primary_wt) if primary_local_path is not None else {}
    )
    local_vals = parse_reviewer_env_file(local_path, target_root) if local_path is not None else {}

    env_vals: Dict[str, str] = {}
    for key in ALLOWED_PEER_KEYS_ORDER:
        raw_env = os.environ.get(key, "")
        if raw_env == "":
            continue
        env_v = re.sub(r"[ \t]+", "", raw_env) if key == "PEER_FALLBACK_ORDER" else raw_env
        if not env_v or UNSAFE_PEER_META_RE.search(env_v) or not SAFE_PEER_VALUE_RE.match(env_v):
            # Non-empty invalid process env still owns Layer 1 in Bash (${KEY:+x}) and fails runtime validation
            env_vals[key] = "<invalid-env-value>"
        else:
            env_vals[key] = env_v

    if os.environ.get("PEER_REVIEW_MODE", "") == "" and os.environ.get("ALLOW_SELF_REVIEW", "") == "1":
        env_vals["PEER_REVIEW_MODE"] = "self"

    effective: Dict[str, str] = {}
    for layer_d in (global_vals, primary_local_vals, local_vals, env_vals):
        for k, v in layer_d.items():
            effective[k] = v

    layers = (env_vals, local_vals, primary_local_vals, global_vals)
    owner_layer: Dict[str, int] = {}
    for idx, layer_d in enumerate(layers):
        for k in layer_d:
            if k not in owner_layer:
                owner_layer[k] = idx

    eff_mode = _resolve_owned_layered_nonempty(layers, owner_layer, ("PEER_REVIEW_MODE",), "self")
    return {
        "global_config_path": str(global_path),
        "global_config_exists": is_safe_regular_reviewer_env(global_path),
        "primary_worktree_config_path": str(primary_local_path) if primary_local_path else "",
        "primary_worktree_config_exists": bool(
            primary_local_path and is_safe_regular_reviewer_env(primary_local_path, primary_wt)
        ),
        "local_config_path": str(local_path) if local_path else "",
        "local_config_exists": bool(local_path and is_safe_regular_reviewer_env(local_path, target_root)),
        "effective_mode": eff_mode,
        "effective_agent": _resolve_owned_layered_nonempty(layers, owner_layer, ("PEER_AGENT",), "auto"),
        "effective_fallback_order": _resolve_owned_layered_nonempty(
            layers, owner_layer, ("PEER_FALLBACK_ORDER",), "claude,codex,agy,opencode"
        ),
        "effective_efforts": {
            "FAST": _resolve_owned_layered_nonempty(layers, owner_layer, ("PEER_EFFORT_FAST", "PEER_EFFORT"), "medium"),
            "STANDARD": _resolve_owned_layered_nonempty(
                layers, owner_layer, ("PEER_EFFORT_STANDARD", "PEER_EFFORT"), "high"
            ),
            "DEEP": _resolve_owned_layered_nonempty(layers, owner_layer, ("PEER_EFFORT_DEEP", "PEER_EFFORT"), "xhigh"),
        },
        "settings": effective,
    }


def detect_version_manifests(target_root: pathlib.Path) -> List[str]:
    manifests: List[str] = []
    for rel in (
        "package.json",
        "package-lock.json",
        "Cargo.toml",
        "Cargo.lock",
        "src-tauri/Cargo.toml",
        "src-tauri/Cargo.lock",
        "src-tauri/tauri.conf.json",
    ):
        if is_safe_repo_file(target_root, target_root / rel):
            manifests.append(rel)
    tauri_dir = target_root / "src-tauri"
    if is_safe_repo_dir(target_root, tauri_dir):
        try:
            entries = sorted(os.listdir(tauri_dir))
        except OSError:
            entries = []
        for fname in entries:
            if fname.startswith("tauri.") and fname.endswith(".conf.json") and fname != "tauri.conf.json":
                cand = tauri_dir / fname
                if is_safe_repo_file(target_root, cand):
                    rel_p = f"src-tauri/{fname}"
                    if rel_p not in manifests:
                        manifests.append(rel_p)
    if is_safe_repo_file(target_root, target_root / "tauri.conf.json"):
        manifests.append("tauri.conf.json")
    try:
        root_entries = sorted(os.listdir(target_root))
    except OSError:
        root_entries = []
    for fname in root_entries:
        if fname.startswith("tauri.") and fname.endswith(".conf.json") and fname != "tauri.conf.json":
            cand = target_root / fname
            if is_safe_repo_file(target_root, cand) and fname not in manifests:
                manifests.append(fname)
    if is_safe_repo_file(target_root, target_root / "pyproject.toml"):
        manifests.append("pyproject.toml")
    return manifests


def detect_is_linked_worktree(target_root: pathlib.Path, is_git: bool) -> bool:
    if not is_git:
        return False
    rc1, git_dir = run_git(target_root, ["rev-parse", "--git-dir"])
    rc2, common_dir = run_git(target_root, ["rev-parse", "--git-common-dir"])
    if rc1 != 0 or rc2 != 0 or not git_dir or not common_dir:
        return False
    gd = (target_root / git_dir).resolve()
    cd = (target_root / common_dir).resolve()
    return gd != cd


def validate_and_format_codeowners_actors(raw_owner: str) -> str:
    cleaned = raw_owner.strip()
    if not cleaned:
        return ""
    if "\n" in cleaned or "\r" in cleaned:
        raise ValueError("Invalid --owner: newline characters are not allowed")
    tokens = [t.strip() for t in re.split(r"[\s,]+", cleaned) if t.strip()]
    actor_re = re.compile(r"^[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)?$")
    email_re = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    formatted: List[str] = []
    for tok in tokens:
        if tok == PLACEHOLDER_OWNER or tok == f"@{PLACEHOLDER_OWNER}":
            continue
        if email_re.match(tok) and not tok.startswith("@"):
            formatted.append(tok)
            continue
        handle = tok.lstrip("@")
        if not actor_re.match(handle):
            raise ValueError(
                f"Invalid GitHub CODEOWNERS actor {tok!r}: expected <username>, <org>/<team>, or email"
            )
        formatted.append(f"@{handle}")
    return " ".join(formatted)


def normalize_codeowners_pattern(pat: str) -> str:
    cleaned = pat.strip("/")
    return f"/{cleaned}" if cleaned else "/"


def detect_existing_codeowners_owner(co_text: str) -> str:
    primary_gov_keys = {
        "/AGENTS.md",
        "/REVIEW.md",
        "/scripts/local-peer-review.sh",
        "/scripts/release-preflight.sh",
    }
    secondary_gov_keys = {"/.github"}
    email_re = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    secondary_owner = ""
    fallback_owner = ""
    for ln in co_text.splitlines():
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        parts = s.split()
        if len(parts) < 2:
            continue
        pat_key = normalize_codeowners_pattern(parts[0])
        line_actors: List[str] = []
        for tok in parts[1:]:
            if tok.startswith("#"):
                break
            if tok.startswith("@"):
                cand = tok.lstrip("@")
                if cand and cand != PLACEHOLDER_OWNER and not cand.startswith("<"):
                    line_actors.append(f"@{cand}")
            elif email_re.match(tok):
                line_actors.append(tok)
        if not line_actors:
            continue
        joined = line_actors[0].lstrip("@") if (len(line_actors) == 1 and line_actors[0].startswith("@")) else " ".join(line_actors)
        if pat_key in primary_gov_keys:
            return joined
        if pat_key in secondary_gov_keys and not secondary_owner:
            secondary_owner = joined
        if not fallback_owner:
            fallback_owner = joined
    return secondary_owner or fallback_owner


def _normalize_inspect_tag(raw_tag: str) -> str:
    cleaned = raw_tag.strip()
    if not cleaned:
        return ""
    if cleaned.startswith("refs/tags/"):
        cleaned = cleaned[10:]
    if re.match(r"^(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:-(?:rc|alpha|beta)\.(?:0|[1-9][0-9]*))?$", cleaned):
        cleaned = "v" + cleaned
    if not STRICT_RELEASE_TAG_RE.fullmatch(cleaned):
        raise ValueError(
            f"Invalid --tag {raw_tag!r}: expected strict SemVer release tag vX.Y.Z or vX.Y.Z-(rc|alpha|beta).N"
        )
    return cleaned


def inspect_target(
    target: str,
    flavor_arg: str,
    include_host_probes: bool = True,
    target_tag: str = "",
) -> Dict[str, object]:
    norm_tag = _normalize_inspect_tag(target_tag) if target_tag is not None and target_tag != "" else ""
    bundle_root = resolve_bundle_root()
    target_root, is_git = resolve_target_root(target)

    orca_cfg_p = target_root / "orca.yaml"
    resolved_flavor = flavor_arg
    if resolved_flavor == "auto":
        resolved_flavor = "orca" if is_safe_repo_file(target_root, orca_cfg_p) else "cli"

    pb_path = bundle_root / (ORCA_PLAYBOOK_NAME if resolved_flavor == "orca" else CLI_PLAYBOOK_NAME)
    pb_text = pb_path.read_text(encoding="utf-8")
    target_pb_ver = parse_playbook_version(pb_text)

    remote_owner, repo_name = detect_github_remote(target_root, is_git)
    co_path = target_root / ".github" / "CODEOWNERS"
    co_owner = ""
    if is_safe_repo_file(target_root, co_path):
        co_owner = detect_existing_codeowners_owner(co_path.read_text(encoding="utf-8", errors="replace"))
    owner = co_owner or remote_owner

    trunk = detect_trunk_branch(target_root, is_git)
    rc_cur, cur_branch = run_git(target_root, ["branch", "--show-current"]) if is_git else (1, "")
    rc_st, st_out = run_git(target_root, ["status", "--porcelain"]) if is_git else (0, "")
    rc_hd, _ = run_git(target_root, ["rev-parse", "--verify", "HEAD"]) if is_git else (1, "")

    lpr_path = target_root / "scripts" / "local-peer-review.sh"
    rpf_path = target_root / "scripts" / "release-preflight.sh"
    gate_path = target_root / ".github" / "workflows" / "agent-pr-gate.yml"

    installed_ver: Optional[str] = None
    existing_verify_cmd: Optional[str] = None
    existing_verify_cmd_err: Optional[str] = None
    existing_peer_cmd: Optional[str] = None
    existing_peer_cmd_err: Optional[str] = None
    lpr_lmode = None if has_symlink_dir_escape(target_root, lpr_path) else _lstat_mode_or_none(lpr_path)
    if has_symlink_dir_escape(target_root, lpr_path):
        installed_ver = "legacy-installed"
        existing_verify_cmd_err = f"Refusing to traverse symlinked directory escaping target root for {lpr_path}"
    elif lpr_lmode is not None and stat.S_ISLNK(lpr_lmode):
        installed_ver = "legacy-installed"
        existing_verify_cmd_err = f"Refusing to read symlinked {lpr_path}"
    elif lpr_lmode is not None and not stat.S_ISREG(lpr_lmode):
        installed_ver = "legacy-installed"
        existing_verify_cmd_err = f"Refusing to read non-regular file {lpr_path}"
    elif lpr_lmode is not None and stat.S_ISREG(lpr_lmode):
        lpr_txt, lpr_utf8_err = read_strict_utf8_script(lpr_path)
        if lpr_txt is not None and lpr_utf8_err is None:
            vm = re.search(r"local-peer-review\.sh.*?\(([^()\n]+)\)", lpr_txt)
            installed_ver = vm.group(1).strip() if vm else "legacy-installed"
            raw_lpr_v, val_lpr_v, err_lpr_v = inspect_bash_var_assignments(lpr_txt, "DEFAULT_VERIFY_CMD", allow_empty=False)
            if err_lpr_v is not None:
                existing_verify_cmd_err = err_lpr_v
            elif raw_lpr_v:
                if "\x00" in raw_lpr_v or "\r" in raw_lpr_v or "\n" in raw_lpr_v or not _LPR_VERIFY_LINE_RE.fullmatch(raw_lpr_v):
                    existing_verify_cmd_err = "DEFAULT_VERIFY_CMD is non-canonical or contains unescaped shell expansions"
                else:
                    v_syn_err = check_bash_command_syntax_err(val_lpr_v or "", "DEFAULT_VERIFY_CMD")
                    if v_syn_err is not None:
                        existing_verify_cmd_err = v_syn_err
                    else:
                        existing_verify_cmd = val_lpr_v
            raw_lpr_p, val_lpr_p, err_lpr_p = inspect_bash_var_assignments(lpr_txt, "DEFAULT_PEER_CMD", allow_empty=True)
            if err_lpr_p is not None:
                existing_peer_cmd_err = err_lpr_p
            elif raw_lpr_p is not None:
                if should_preserve_peer_cmd(val_lpr_p):
                    if "\x00" in raw_lpr_p or "\r" in raw_lpr_p or "\n" in raw_lpr_p or not _LPR_PEER_LINE_RE.fullmatch(raw_lpr_p):
                        existing_peer_cmd_err = "DEFAULT_PEER_CMD is non-canonical or contains unescaped shell expansions"
                    else:
                        p_syn_err = check_bash_command_syntax_err(val_lpr_p or "", "DEFAULT_PEER_CMD")
                        if p_syn_err is not None:
                            existing_peer_cmd_err = p_syn_err
                        else:
                            existing_peer_cmd = val_lpr_p
                else:
                    existing_peer_cmd = val_lpr_p
        else:
            installed_ver = "legacy-installed"
            existing_verify_cmd_err = lpr_utf8_err or f"Failed to decode {lpr_path}"

    existing_release_build_cmd: Optional[str] = None
    existing_release_build_cmd_err: Optional[str] = None
    rpf_peer_cmd_err: Optional[str] = None
    existing_release_asset_publisher: Optional[str] = None
    existing_release_asset_publisher_err: Optional[str] = None
    rpf_lmode = None if has_symlink_dir_escape(target_root, rpf_path) else _lstat_mode_or_none(rpf_path)
    if has_symlink_dir_escape(target_root, rpf_path):
        existing_release_build_cmd_err = f"Refusing to traverse symlinked directory escaping target root for {rpf_path}"
        existing_release_asset_publisher_err = existing_release_build_cmd_err
    elif rpf_lmode is not None and stat.S_ISLNK(rpf_lmode):
        existing_release_build_cmd_err = f"Refusing to read symlinked {rpf_path}"
        existing_release_asset_publisher_err = f"Refusing to read symlinked {rpf_path}"
    elif rpf_lmode is not None and not stat.S_ISREG(rpf_lmode):
        existing_release_build_cmd_err = f"Refusing to read non-regular file {rpf_path}"
        existing_release_asset_publisher_err = f"Refusing to read non-regular file {rpf_path}"
    elif rpf_lmode is not None and stat.S_ISREG(rpf_lmode):
        rpf_txt, rpf_utf8_err = read_strict_utf8_script(rpf_path)
        if rpf_txt is not None and rpf_utf8_err is None:
            raw_rpf_rb, val_rpf_rb, err_rpf_rb = inspect_bash_var_assignments(
                rpf_txt, "DEFAULT_RELEASE_BUILD_CMD", allow_empty=False
            )
            if err_rpf_rb is not None:
                existing_release_build_cmd_err = err_rpf_rb
            elif raw_rpf_rb:
                if "\x00" in raw_rpf_rb or "\r" in raw_rpf_rb or "\n" in raw_rpf_rb or not _RPF_BUILD_LINE_RE.fullmatch(raw_rpf_rb):
                    existing_release_build_cmd_err = (
                        "DEFAULT_RELEASE_BUILD_CMD is non-canonical or contains unescaped shell expansions"
                    )
                else:
                    rb_syn_err = check_bash_command_syntax_err(val_rpf_rb or "", "DEFAULT_RELEASE_BUILD_CMD")
                    if rb_syn_err is not None:
                        existing_release_build_cmd_err = rb_syn_err
                    else:
                        existing_release_build_cmd = val_rpf_rb
            raw_rpf_p, val_rpf_p, err_rpf_p = inspect_bash_var_assignments(rpf_txt, "DEFAULT_PEER_CMD", allow_empty=True)
            if err_rpf_p is not None:
                rpf_peer_cmd_err = err_rpf_p
            elif raw_rpf_p is not None and should_preserve_peer_cmd(val_rpf_p):
                if "\x00" in raw_rpf_p or "\r" in raw_rpf_p or "\n" in raw_rpf_p or not _RPF_PEER_LINE_RE.fullmatch(raw_rpf_p):
                    rpf_peer_cmd_err = "DEFAULT_PEER_CMD in release-preflight.sh is non-canonical or contains unescaped shell expansions"
                else:
                    rp_syn_err = check_bash_command_syntax_err(val_rpf_p or "", "DEFAULT_PEER_CMD in release-preflight.sh")
                    if rp_syn_err is not None:
                        rpf_peer_cmd_err = rp_syn_err
            _, existing_release_asset_publisher, existing_release_asset_publisher_err = (
                extract_release_asset_publisher_config(rpf_txt, bundle_root=bundle_root)
            )
        else:
            existing_release_build_cmd_err = rpf_utf8_err or f"Failed to decode {rpf_path}"
            existing_release_asset_publisher_err = rpf_utf8_err or f"Failed to decode {rpf_path}"

    existing_gate5_block: Optional[str] = None
    if is_safe_repo_file(target_root, gate_path):
        existing_gate5_block = extract_existing_gate5_block(
            gate_path.read_text(encoding="utf-8", errors="replace")
        )

    if (not has_symlink_dir_escape(target_root, lpr_path)) and (lpr_path.is_symlink() or lpr_path.is_file()):
        mode = "hot-upgrade"
    elif is_git and rc_hd == 0:
        mode = "legacy"
    else:
        mode = "fresh"

    raw_suggested_verify, raw_suggested_rb = infer_project_commands(target_root)
    suggested_verify = raw_suggested_verify or "true"
    suggested_release_build = raw_suggested_rb or "true"
    eff_v_resolved, _, eff_rb_resolved = resolve_effective_commands(
        str(existing_verify_cmd or ""),
        str(existing_release_build_cmd or ""),
        raw_suggested_verify,
        raw_suggested_rb,
    )

    agents_path = target_root / "AGENTS.md"
    claude_path = target_root / "CLAUDE.md"
    agents_txt = (
        agents_path.read_text(encoding="utf-8", errors="replace")
        if is_safe_repo_file(target_root, agents_path)
        else ""
    )
    has_solutions_3 = all(
        k in agents_txt for k in ("docs/solutions/", "problem_type", "module", "tags")
    )
    has_hardcoded_ver = bool(
        re.search(r"(当前版本|current\s+version)\s*[:：]\s*v?\d+\.\d+\.\d+", agents_txt, re.I)
    )

    detected_repo_slug = ""
    if is_git:
        rc_ro, out_ro = run_git(target_root, ["config", "--get", "remote.origin.url"])
        if rc_ro == 0 and out_ro:
            detected_repo_slug = _parse_git_remote_repo_slug(out_ro)
        if not detected_repo_slug:
            rc_rl, out_rl = run_git(target_root, ["remote"])
            if rc_rl == 0 and out_rl:
                for r_nm in out_rl.splitlines():
                    r_nm = r_nm.strip()
                    if r_nm and r_nm != "origin":
                        rc_ru, out_ru = run_git(target_root, ["config", "--get", f"remote.{r_nm}.url"])
                        if rc_ru == 0 and out_ru:
                            detected_repo_slug = _parse_git_remote_repo_slug(out_ru)
                            if detected_repo_slug:
                                break

    ci_release_files: List[str] = []
    wf_dir = target_root / ".github" / "workflows"
    probe_arg: Optional[Tuple[str, ...]] = (norm_tag,) if norm_tag else None
    if is_safe_repo_dir(target_root, wf_dir):
        try:
            wf_entries = sorted(os.listdir(wf_dir))
        except OSError:
            wf_entries = []
        for wf_name in wf_entries:
            if wf_name.startswith(".") or wf_name == "agent-pr-gate.yml" or not (wf_name.endswith(".yml") or wf_name.endswith(".yaml")):
                continue
            wf = wf_dir / wf_name
            if not is_safe_repo_file(target_root, wf):
                continue
            wtxt = wf.read_text(encoding="utf-8", errors="replace")
            if workflow_creates_semver_release(wtxt, target_tags=probe_arg, repo_slug=detected_repo_slug):
                ci_release_files.append(f".github/workflows/{wf_name}")

    ci_creates_rel = len(ci_release_files) > 0
    existing_pub = (existing_release_asset_publisher or "").strip()
    if existing_release_asset_publisher_err:
        eff_pub = "<invalid-repo-config>"
        pub_source = "invalid"
    elif existing_pub in SUPPORTED_RELEASE_ASSET_PUBLISHERS:
        eff_pub = existing_pub
        pub_source = "repo_config"
    elif existing_pub:
        eff_pub = "<invalid-repo-config>"
        pub_source = "invalid"
    elif ci_creates_rel:
        eff_pub = "ci-workflow"
        pub_source = "ci_workflow_detected"
    else:
        eff_pub = "unspecified"
        pub_source = "default_fail_closed"

    host_plugins_d = detect_host_plugins() if include_host_probes else {}
    agents_repo_copies = [
        rel
        for rel in (".agents/skills/ship-stack/SKILL.md", ".agents/skills/ship-release/SKILL.md")
        if is_safe_repo_file(target_root, target_root / rel)
    ]
    claude_repo_copies = [
        rel
        for rel in (".claude/commands/ship-stack.md", ".claude/commands/ship-release.md")
        if is_safe_repo_file(target_root, target_root / rel)
    ]
    repo_skill_copies = agents_repo_copies + claude_repo_copies
    dup_surfaces: List[str] = []
    if host_plugins_d.get("yh_project_workflow_agents") and agents_repo_copies:
        dup_surfaces.append("agents")
    if host_plugins_d.get("yh_project_workflow_claude") and claude_repo_copies:
        dup_surfaces.append("claude")
    recommended_skills_mode = "plugin" if host_plugins_d.get("yh_project_workflow") else "repo"

    combined_peer_err = existing_peer_cmd_err or rpf_peer_cmd_err
    return {
        "target_root": str(target_root),
        "is_git_repo": is_git,
        "is_linked_worktree": detect_is_linked_worktree(target_root, is_git),
        "is_source_repository": is_workflow_source_repo(target_root),
        "github_owner": owner,
        "github_remote_owner": remote_owner,
        "github_repo": repo_name,
        "trunk_branch": trunk,
        "current_branch": cur_branch if rc_cur == 0 else "",
        "is_clean_worktree": (st_out == ""),
        "flavor": resolved_flavor,
        "playbook_file": pb_path.name,
        "target_playbook_version": target_pb_ver,
        "mode": mode,
        "installed_version": installed_ver,
        "commands": {
            "existing_verify_cmd": existing_verify_cmd,
            "existing_verify_cmd_error": existing_verify_cmd_err,
            "existing_peer_cmd": existing_peer_cmd,
            "existing_peer_cmd_error": combined_peer_err,
            "existing_release_build_cmd": existing_release_build_cmd,
            "existing_release_build_cmd_error": existing_release_build_cmd_err,
            "has_existing_gate5_block": existing_gate5_block is not None,
            "inferred_verify_cmd": raw_suggested_verify,
            "inferred_release_build_cmd": raw_suggested_rb,
            "suggested_verify_cmd": suggested_verify,
            "suggested_release_build_cmd": suggested_release_build,
            "effective_verify_cmd": "<invalid-repo-config>" if existing_verify_cmd_err else eff_v_resolved,
            "effective_release_build_cmd": (
                "<invalid-repo-config>" if existing_release_build_cmd_err else eff_rb_resolved
            ),
        },
        "governance_files": {
            "exists_agents_md": is_safe_repo_file(target_root, agents_path),
            "agents_md_lines": len(agents_txt.splitlines()) if agents_txt else 0,
            "agents_has_solutions_3_elements": has_solutions_3,
            "agents_has_hardcoded_version": has_hardcoded_ver,
            "exists_claude_md": is_safe_repo_file(target_root, claude_path),
            "exists_project_context": is_safe_repo_file(target_root, target_root / "docs" / "PROJECT_CONTEXT.md"),
            "exists_golden_journeys": is_safe_repo_file(target_root, target_root / "docs" / "GOLDEN_JOURNEYS.md"),
            "exists_contract_paths": is_safe_repo_file(target_root, target_root / ".contract-paths"),
            "exists_wt_toml": is_safe_repo_file(target_root, target_root / ".config" / "wt.toml"),
            "exists_orca_yaml": is_safe_repo_file(target_root, orca_cfg_p),
            "exists_codeowners": is_safe_repo_file(target_root, co_path),
        },
        "version_manifests": detect_version_manifests(target_root),
        "ci_creates_release": ci_creates_rel,
        "ci_release_workflows": ci_release_files,
        "legacy_ci_audit": audit_legacy_ci_workflows(target_root),
        "suggested_contract_paths": [] if is_safe_repo_file(target_root, target_root / ".contract-paths") else detect_contract_path_candidates(target_root),
        "repo_skill_copies": repo_skill_copies,
        "duplicate_skill_surfaces": dup_surfaces,
        "duplicate_skills_detected": len(dup_surfaces) > 0,
        "recommended_skills_mode": recommended_skills_mode,
        "release_distribution": {
            "inspected_tag": norm_tag,
            "ci_creates_release": ci_creates_rel,
            "existing_asset_publisher": existing_pub,
            "effective_asset_publisher": eff_pub,
            "asset_publisher_source": pub_source,
            "local_asset_upload_allowed": (eff_pub == "local-explicit"),
        },
        "host_tools": detect_host_tools() if include_host_probes else {},
        "host_plugins": host_plugins_d,
        "reviewer_config": inspect_reviewer_config(target_root) if include_host_probes else {},
    }


def merge_lines_idempotent(existing_text: str, required_text: str) -> str:
    if not existing_text.strip():
        return required_text.rstrip() + "\n"
    existing_lines = existing_text.splitlines()

    existing_all = {ln.strip() for ln in existing_lines if ln.strip()}
    existing_rules = {ln.strip() for ln in existing_lines if ln.strip() and not ln.strip().startswith("#")}
    appended: List[str] = []
    pending_comments: List[str] = []

    for ln in required_text.splitlines():
        s = ln.strip()
        if not s:
            continue
        if s.startswith("#"):
            if s not in existing_all:
                pending_comments.append(ln)
            continue
        if s not in existing_rules:
            if pending_comments:
                appended.extend(pending_comments)
                pending_comments = []
            appended.append(ln)
            existing_rules.add(s)
        else:
            pending_comments = []

    if not appended:
        return existing_text if existing_text.endswith("\n") else existing_text + "\n"
    base = existing_text.rstrip("\n")
    return base + "\n\n" + "\n".join(appended) + "\n"


def merge_codeowners_idempotent(existing_text: str, tpl_raw: str, formatted_owners: str) -> str:
    working_lines: List[str] = []
    existing_patterns: set = set()

    for ln in existing_text.splitlines():
        s = ln.strip()
        if not s:
            working_lines.append(ln)
            continue
        if s.startswith("#"):
            um = re.match(r"^#\s*(/\S+)\s+@<set-github-owner>\s*$", s)
            if um and formatted_owners:
                pat_key = normalize_codeowners_pattern(um.group(1))
                working_lines.append(f"{um.group(1):<33} {formatted_owners}")
                existing_patterns.add(pat_key)
            else:
                working_lines.append(ln)
            continue
        parts = s.split()
        pat_key = normalize_codeowners_pattern(parts[0])
        if formatted_owners and f"@{PLACEHOLDER_OWNER}" in ln:
            ln = ln.replace(f"@{PLACEHOLDER_OWNER}", formatted_owners)
        working_lines.append(ln)
        existing_patterns.add(pat_key)

    appended: List[str] = []
    for raw_ln in tpl_raw.splitlines():
        s = raw_ln.strip()
        if not s or s.startswith("#"):
            continue
        parts = s.split()
        pat_key = normalize_codeowners_pattern(parts[0])
        if pat_key in existing_patterns:
            continue
        if formatted_owners:
            rendered = raw_ln.replace("@<填入仓库所有者GitHub用户名>", formatted_owners)
        else:
            rendered = f"# {parts[0]} @<set-github-owner>"
        if rendered.strip() not in {x.strip() for x in working_lines}:
            appended.append(rendered)
            existing_patterns.add(pat_key)

    if not working_lines:
        return "\n".join(appended).rstrip() + "\n"
    if not appended:
        return "\n".join(working_lines).rstrip("\n") + "\n"
    base = "\n".join(working_lines).rstrip("\n")
    return base + "\n" + "\n".join(appended) + "\n"


def _new_tx_token() -> str:
    return f"{os.getpid()}-{time.time_ns()}-{os.urandom(4).hex()}"


def _lstat_mode_or_none(path: pathlib.Path) -> Optional[int]:
    try:
        return os.lstat(path).st_mode
    except FileNotFoundError:
        return None


def ensure_no_symlink_parents(target_root: pathlib.Path, path: pathlib.Path) -> None:
    """Reject ANY symlink ancestor inside target_root (in-repo OR out-of-repo),
    preventing deletion transactions from removing files inside a symlinked user directory."""
    root_resolved = target_root.resolve()
    rel = path.relative_to(target_root)
    cur = target_root
    for part in rel.parts[:-1]:
        cur = cur / part
        mode = _lstat_mode_or_none(cur)
        if mode is None:
            continue
        if stat.S_ISLNK(mode):
            raise ValueError(f"Refusing to traverse symlink parent directory during deletion: {cur}")
    parent_res = path.parent.resolve()
    if parent_res != root_resolved and root_resolved not in parent_res.parents:
        raise ValueError(f"Refusing to delete path escaping target repository: {path}")


def preflight_write_destination(target_root: pathlib.Path, path: pathlib.Path) -> None:
    ensure_no_symlink_dir_escape(target_root, path)
    rel = path.relative_to(target_root)
    cur = target_root
    for part in rel.parts[:-1]:
        cur = cur / part
        p_mode = _lstat_mode_or_none(cur)
        if p_mode is None:
            continue
        if stat.S_ISLNK(p_mode):
            if not cur.is_dir():
                raise NotADirectoryError(f"Parent path component is not a directory: {cur}")
        elif not stat.S_ISDIR(p_mode):
            raise NotADirectoryError(f"Parent path component is not a directory: {cur}")
    leaf_mode = _lstat_mode_or_none(path)
    if leaf_mode is not None:
        if stat.S_ISDIR(leaf_mode):
            raise IsADirectoryError(f"Expected file path but found directory: {path}")
        if not (stat.S_ISREG(leaf_mode) or stat.S_ISLNK(leaf_mode)):
            raise ValueError(f"Refusing to overwrite non-regular special file: {path}")


def _atomic_write_bytes_zero_gap(path: pathlib.Path, data: bytes, target_mode: Optional[int] = None) -> None:
    tx_tok = _new_tx_token()
    tmp_p = path.parent / f".yh-wf-tmp-{tx_tok}-{path.name}"
    fd = os.open(str(tmp_p), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
    try:
        mv = memoryview(data)
        written = 0
        while written < len(mv):
            written += os.write(fd, mv[written:])
        if target_mode is not None:
            os.fchmod(fd, target_mode)
    except BaseException:
        os.close(fd)
        try:
            os.unlink(tmp_p)
        except OSError:
            pass
        raise
    else:
        os.close(fd)
    try:
        os.replace(tmp_p, path)
    except BaseException:
        try:
            os.unlink(tmp_p)
        except OSError:
            pass
        raise


def write_or_record(
    target_root: pathlib.Path,
    path: pathlib.Path,
    content: str,
    executable: bool,
    dry_run: bool,
    actions: List[Dict[str, str]],
) -> None:
    preflight_write_destination(target_root, path)
    leaf_mode = _lstat_mode_or_none(path)
    was_symlink = leaf_mode is not None and stat.S_ISLNK(leaf_mode)
    was_reg = leaf_mode is not None and stat.S_ISREG(leaf_mode)
    existed = was_symlink or was_reg
    new_bytes = content.encode("utf-8")
    preserved_mode: Optional[int] = None
    if was_reg:
        old_mode = stat.S_IMODE(os.lstat(path).st_mode)
        target_mode = (old_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH) if executable else old_mode
        old_bytes = path.read_bytes()
        if old_bytes == new_bytes:
            if target_mode != old_mode and not dry_run:
                path.chmod(target_mode)
            actions.append({"file": str(path), "status": "unchanged"})
            return
        preserved_mode = target_mode
    if not dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
        eff_mode = preserved_mode
        if eff_mode is None and executable:
            eff_mode = 0o755
        _atomic_write_bytes_zero_gap(path, new_bytes, eff_mode)
    actions.append({"file": str(path), "status": "updated" if existed else "created"})


def format_yaml_run_lines(cmd_block: str, indent: int = 10) -> str:
    pad = " " * indent
    lines = [f"{pad}{ln}" if ln.strip() else "" for ln in cmd_block.splitlines()]
    return "\n".join(lines) if lines else f"{pad}true"


def should_preserve_peer_cmd(peer_val: Optional[str]) -> bool:
    if not peer_val or not peer_val.strip():
        return False
    try:
        toks = shlex.split(peer_val.strip())
    except ValueError:
        toks = peer_val.strip().split()
    idx = 0
    while idx < len(toks):
        t = toks[idx]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t):
            idx += 1
            continue
        if pathlib.Path(t).name == "env":
            idx += 1
            while idx < len(toks):
                et = toks[idx]
                if et == "--":
                    idx += 1
                    break
                if et in ("-S", "--split-string"):
                    if idx + 1 >= len(toks):
                        return False
                    rest_s = toks[idx + 1]
                    if idx + 2 < len(toks):
                        rest_s = rest_s + " " + " ".join(shlex.quote(x) for x in toks[idx + 2 :])
                    return should_preserve_peer_cmd(rest_s)
                if et.startswith("-S") and len(et) > 2:
                    rest_s = et[2:]
                    if idx + 1 < len(toks):
                        rest_s = rest_s + " " + " ".join(shlex.quote(x) for x in toks[idx + 1 :])
                    return should_preserve_peer_cmd(rest_s)
                if et.startswith("--split-string="):
                    rest_s = et.split("=", 1)[1]
                    if idx + 1 < len(toks):
                        rest_s = rest_s + " " + " ".join(shlex.quote(x) for x in toks[idx + 1 :])
                    return should_preserve_peer_cmd(rest_s)
                if et in ("-u", "--unset", "-C", "--chdir"):
                    idx += 2
                elif et.startswith("-") or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", et):
                    idx += 1
                else:
                    break
            continue
        break
    if idx >= len(toks):
        return False
    base_bin = pathlib.Path(toks[idx]).name.lower()
    # Clear retired legacy CLI and hardcoded 4-family CLIs so v3.4 dynamic self/cross/3-tier routing takes over
    if base_bin in SUPPORTED_PEER_CLIS or base_bin.startswith("gemin"):
        return False
    return True


def normalize_release_asset_publisher(raw: str) -> str:
    val = raw.strip()
    if val in ("", "auto", "default", "clear", "unset"):
        return ""
    if val not in SUPPORTED_RELEASE_ASSET_PUBLISHERS:
        raise ValueError(
            f"Invalid --release-asset-publisher {raw!r}: supported values are "
            f"{', '.join(SUPPORTED_RELEASE_ASSET_PUBLISHERS)} (or 'clear' to reset to fail-closed default)"
        )
    return val


def apply_playbook(args: argparse.Namespace) -> Dict[str, object]:
    light_arg = getattr(args, "light_verify_cmd", None)
    heavy_arg = getattr(args, "heavy_verify_cmd", None)
    gate5_arg = getattr(args, "gate5_cmd", None)
    docs_excl_arg = getattr(args, "docs_skip_exclude", None)
    heavy_re_arg = getattr(args, "heavy_path_regex", None)
    allow_unconfigured = bool(getattr(args, "allow_unconfigured_verify", False))
    contract_gate5_flag = bool(getattr(args, "contract_gate5", False))

    for flag_lbl, flag_val in (
        ("--verify-cmd", args.verify_cmd),
        ("--full-verify-cmd", args.full_verify_cmd),
        ("--release-build-cmd", args.release_build_cmd),
        ("--light-verify-cmd", light_arg),
        ("--heavy-verify-cmd", heavy_arg),
        ("--gate5-cmd", gate5_arg),
    ):
        if flag_val is not None:
            if not str(flag_val).strip():
                raise ValueError(f"{flag_lbl} cannot be empty or whitespace-only")
            validate_bash_command_syntax(str(flag_val), flag_lbl)

    if heavy_arg is not None and gate5_arg is not None and str(heavy_arg).strip() != str(gate5_arg).strip():
        raise ValueError("--heavy-verify-cmd and --gate5-cmd are aliases and cannot have conflicting values")
    explicit_heavy_arg = str(heavy_arg) if heavy_arg is not None else (str(gate5_arg) if gate5_arg is not None else None)
    if explicit_heavy_arg is not None:
        validate_heavy_verify_cmd(explicit_heavy_arg, "--heavy-verify-cmd" if heavy_arg is not None else "--gate5-cmd")
    if args.full_verify_cmd is not None:
        validate_heavy_verify_cmd(str(args.full_verify_cmd), "--full-verify-cmd")
    if light_arg is not None:
        validate_light_verify_cmd(str(light_arg), "--light-verify-cmd")
    if docs_excl_arg is not None and str(docs_excl_arg) != "":
        _compile_optional_tier_regex(str(docs_excl_arg), "--docs-skip-exclude")
    if heavy_re_arg is not None and str(heavy_re_arg) != "":
        _compile_optional_tier_regex(str(heavy_re_arg), "--heavy-path-regex")

    explicit_asset_publisher: Optional[str] = None
    if args.release_asset_publisher is not None:
        explicit_asset_publisher = normalize_release_asset_publisher(str(args.release_asset_publisher))

    info = inspect_target(args.target, args.flavor, include_host_probes=False)
    target_root = pathlib.Path(str(info["target_root"]))
    is_source_repo = is_workflow_source_repo(target_root)
    if is_source_repo and not bool(getattr(args, "allow_self_dogfood", False)):
        raise ValueError(
            f"Refusing to run 'apply' on the yh-project-workflow source repository itself ({target_root}). "
            "Pass --target /path/to/your-project, or pass --allow-self-dogfood to explicitly bootstrap this "
            "source repository itself (skipping duplicate .agents/skills and .claude/commands)."
        )
    if is_source_repo and heavy_re_arg is not None and str(heavy_re_arg) == "":
        raise ValueError("Cannot clear mandatory HEAVY_PATH_REGEX on the yh-project-workflow source repository")

    flavor = str(info["flavor"])
    trunk = str(info.get("trunk_branch") or "main")
    bundle_root = resolve_bundle_root()
    pb_path = bundle_root / (ORCA_PLAYBOOK_NAME if flavor == "orca" else CLI_PLAYBOOK_NAME)
    pb_text = pb_path.read_text(encoding="utf-8")

    cmds = info["commands"]
    assert isinstance(cmds, dict)

    raw_owner = (args.owner or str(info["github_owner"]) or "").strip()
    formatted_owners = validate_and_format_codeowners_actors(raw_owner)
    owner_display = formatted_owners.lstrip("@") if formatted_owners.count(" ") == 0 else formatted_owners

    existing_v = str(cmds.get("existing_verify_cmd") or "")
    existing_rb = str(cmds.get("existing_release_build_cmd") or "")
    inferred_v = str(cmds.get("inferred_verify_cmd") or "")
    inferred_rb = str(cmds.get("inferred_release_build_cmd") or "")

    verify_cmd, full_verify_cmd, release_build_cmd = resolve_effective_commands(
        existing_v,
        existing_rb,
        inferred_v,
        inferred_rb,
        arg_v=args.verify_cmd,
        arg_fv=args.full_verify_cmd,
        arg_rb=args.release_build_cmd,
    )

    # Pre-read existing workflows so unified Light/Heavy command & regex resolution and lifecycle barriers run before any write
    wf_path = target_root / ".github" / "workflows" / "agent-pr-gate.yml"
    verify_wf_path = target_root / ".github" / "workflows" / "agent-pr-verify.yml"
    ensure_no_symlink_dir_escape(target_root, wf_path)
    ensure_no_symlink_dir_escape(target_root, verify_wf_path)
    existing_wf_text = (
        wf_path.read_text(encoding="utf-8", errors="replace")
        if (not wf_path.is_symlink() and wf_path.is_file())
        else ""
    )
    existing_verify_text = (
        verify_wf_path.read_text(encoding="utf-8", errors="replace")
        if (not verify_wf_path.is_symlink() and verify_wf_path.is_file())
        else ""
    )
    existing_verify_state = _extract_existing_verify_wf_state(existing_verify_text)
    if existing_verify_state.get("exists"):
        if not existing_verify_state.get("structure_valid"):
            raise ValueError(
                f"Existing {verify_wf_path} is unparseable or missing canonical tiered-verify steps; "
                "refusing to overwrite or contract without lossless structure."
            )
        if existing_verify_state.get("tier_continue_on_error_bad"):
            raise ValueError(
                f"Existing {verify_wf_path} declares non-false continue-on-error on "
                f"{existing_verify_state['tier_continue_on_error_bad']}; remove continue-on-error before upgrading or contracting."
            )
    existing_split: Optional[Tuple[str, str, str]] = None
    existing_split_ambiguous = False
    existing_buckets: Optional[Dict[str, object]] = None
    if existing_wf_text:
        existing_split, existing_split_ambiguous = _split_gate5_tail_parts_checked(existing_wf_text, include_gate4c=True)
        existing_buckets = classify_gate_workflow_buckets(existing_wf_text, include_gate4c=True)

    # Extract existing Gate 5 command (if customized & present) for Heavy command precedence step 4
    existing_gate5_run_cmd: Optional[str] = None
    existing_gate5_uses_action = False
    if existing_buckets and isinstance(existing_buckets.get("gate5_parsed"), dict):
        g5_map = existing_buckets["gate5_parsed"]
        if isinstance(g5_map.get("run"), str) and not _is_uninitialized_or_stub_tier_run(g5_map["run"]):
            existing_gate5_run_cmd = g5_map["run"].rstrip("\n")
        elif isinstance(g5_map.get("uses"), str) and g5_map["uses"].strip():
            existing_gate5_uses_action = True

    # Resolve Heavy Verify command (strict unified validator across ALL sources — zero silent noop/fast-only downgrade!)
    heavy_is_unconfigured = False
    heavy_verify_cmd = ""
    if explicit_heavy_arg is not None:
        heavy_verify_cmd = explicit_heavy_arg
    elif args.full_verify_cmd is not None:
        heavy_verify_cmd = str(args.full_verify_cmd)
    elif existing_verify_state.get("heavy_run"):
        heavy_verify_cmd = str(existing_verify_state["heavy_run"])
        validate_heavy_verify_cmd(heavy_verify_cmd, "existing Tier: heavy in agent-pr-verify.yml")
    elif existing_verify_state.get("heavy_uses_action"):
        heavy_verify_cmd = UNCONFIGURED_HEAVY_VERIFY_STUB
    elif existing_gate5_run_cmd is not None and not existing_verify_state.get("exists"):
        if allow_unconfigured and (is_noop_verify_cmd(existing_gate5_run_cmd) or is_fast_only_verify_cmd(existing_gate5_run_cmd)):
            heavy_verify_cmd = UNCONFIGURED_HEAVY_VERIFY_STUB
            heavy_is_unconfigured = True
        else:
            validate_heavy_verify_cmd(existing_gate5_run_cmd, "existing Gate 5 in agent-pr-gate.yml")
            heavy_verify_cmd = existing_gate5_run_cmd
    elif existing_gate5_uses_action and not existing_verify_state.get("exists"):
        heavy_verify_cmd = UNCONFIGURED_HEAVY_VERIFY_STUB
    else:
        cand_heavy = str(args.verify_cmd or existing_v or inferred_v or "").strip()
        if cand_heavy:
            if allow_unconfigured and (is_noop_verify_cmd(cand_heavy) or is_fast_only_verify_cmd(cand_heavy)):
                heavy_verify_cmd = UNCONFIGURED_HEAVY_VERIFY_STUB
                heavy_is_unconfigured = True
            else:
                validate_heavy_verify_cmd(cand_heavy, "verify/inferred Heavy Verify candidate")
                heavy_verify_cmd = cand_heavy
        elif allow_unconfigured:
            heavy_verify_cmd = UNCONFIGURED_HEAVY_VERIFY_STUB
            heavy_is_unconfigured = True
        else:
            raise ValueError(
                "No valid Heavy Verify command could be resolved; pass --heavy-verify-cmd <cmd> or --full-verify-cmd <cmd> "
                "(or pass --allow-unconfigured-verify for an empty repo before tests exist)."
            )

    # Resolve Light Verify command (allows --fast, rejects no-op; falls back to Heavy or explicit fail-closed stub)
    if light_arg is not None:
        light_verify_cmd = str(light_arg)
    elif existing_verify_state.get("light_run"):
        light_verify_cmd = str(existing_verify_state["light_run"])
        validate_light_verify_cmd(light_verify_cmd, "existing Tier: light in agent-pr-verify.yml")
    else:
        cand_light = str(args.verify_cmd or existing_v or "").strip()
        if cand_light and not is_noop_verify_cmd(cand_light) and check_bash_command_syntax_err(cand_light, "light") is None:
            light_verify_cmd = cand_light
        elif not heavy_is_unconfigured and not existing_verify_state.get("heavy_uses_action") and not existing_gate5_uses_action:
            light_verify_cmd = heavy_verify_cmd
        else:
            light_verify_cmd = UNCONFIGURED_LIGHT_VERIFY_STUB

    # Resolve HEAVY_PATH_REGEX & DOCS_SKIP_EXCLUDE_REGEX (preserving existing values across repeat apply)
    gate_h_re, gate_d_re = _extract_env_regexes_from_wf(existing_wf_text, "governance-and-verify", "Gate 4c") if existing_wf_text else ("", "")
    prev_heavy_re = str(existing_verify_state.get("heavy_path_regex") or "") or gate_h_re
    prev_docs_excl = str(existing_verify_state.get("docs_skip_exclude_regex") or "") or gate_d_re
    if heavy_re_arg is not None:
        effective_heavy_re = str(heavy_re_arg)
    elif is_source_repo:
        effective_heavy_re = prev_heavy_re or SOURCE_REPO_HEAVY_PATH_REGEX
    else:
        effective_heavy_re = prev_heavy_re
    if docs_excl_arg is not None:
        effective_docs_excl = str(docs_excl_arg)
    elif is_source_repo:
        effective_docs_excl = prev_docs_excl or SOURCE_REPO_DOCS_SKIP_EXCLUDE_REGEX
    else:
        effective_docs_excl = prev_docs_excl

    # Lifecycle barrier: Legacy -> Expanded -> DualEnforced -> Contracted (zero silent downgrade!)
    warnings: List[str] = []
    already_contracted = bool(
        existing_wf_text
        and existing_verify_state.get("exists")
        and existing_split is None
        and not existing_split_ambiguous
    )
    target_contracted = False
    if contract_gate5_flag:
        if not _has_real_yaml_parser():
            raise ValueError(
                "Cannot run --contract-gate5 without a real YAML parser (PyYAML or Ruby); install PyYAML or Ruby first."
            )
        if not existing_verify_state.get("exists") or not existing_verify_state.get("structure_valid"):
            raise ValueError(
                "Cannot run --contract-gate5 before Expanded phase is deployed on trunk: "
                "valid .github/workflows/agent-pr-verify.yml does not exist locally yet. Run 'apply' in Expanded mode first, "
                "merge and verify tiered-verify green, then enable dual-check Ruleset before contracting."
            )
        if heavy_is_unconfigured:
            raise ValueError("Cannot run --contract-gate5 with an unconfigured Heavy Verify stub")
        if existing_buckets and not existing_buckets.get("migration_safe"):
            raise ValueError(
                f"Cannot run --contract-gate5: existing agent-pr-gate.yml migration blocked ({existing_buckets.get('migration_block_reason')})"
            )
        rem_wf_status, rem_wf_detail = check_remote_trunk_verify_workflow(target_root, trunk)
        if rem_wf_status != "confirmed":
            raise ValueError(
                f"Refusing --contract-gate5: valid .github/workflows/agent-pr-verify.yml was not confirmed on remote "
                f"{trunk!r} (status={rem_wf_status}, detail={rem_wf_detail}). Deploy & merge Expand PR first."
            )
        enf_status, enf_detail = check_remote_dual_enforcement(target_root, trunk)
        if enf_status != "confirmed":
            raise ValueError(
                f"Refusing --contract-gate5: active remote dual-check enforcement (governance-and-verify + tiered-verify) "
                f"was not confirmed on {trunk!r} (status={enf_status}, detail={enf_detail}). "
                "Repository remains in Expanded mode retaining Gate 5 for zero-downgrade safety."
            )
        target_contracted = True
    elif already_contracted:
        if args.dry_run:
            target_contracted = True
            warnings.append(
                "offline dry-run: live dual-enforcement readback skipped (mutating apply still enforces live readback)"
            )
        else:
            enf_status, enf_detail = check_remote_dual_enforcement(target_root, trunk)
            if enf_status != "confirmed":
                raise ValueError(
                    f"Refusing mutating apply on Contracted repository: active remote dual-check enforcement "
                    f"(governance-and-verify + tiered-verify) was not confirmed on {trunk!r} "
                    f"(status={enf_status}, detail={enf_detail}). Refusing disk mutation; restore dual-check Ruleset "
                    f"or inspect via --dry-run."
                )
            target_contracted = True

    effective_wt_verify_cmd = full_verify_cmd if not is_noop_verify_cmd(full_verify_cmd) else heavy_verify_cmd
    if "\n" in effective_wt_verify_cmd:
        effective_wt_verify_cmd = full_verify_cmd

    actions: List[Dict[str, str]] = []
    pending_writes: List[Tuple[pathlib.Path, str, bool]] = []
    pending_deletes: List[pathlib.Path] = []
    skills_mode = str(getattr(args, "skills_mode", "repo") or "repo")
    if skills_mode not in ("repo", "plugin"):
        raise ValueError(f"Invalid --skills-mode {skills_mode!r}: expected 'repo' or 'plugin'")

    def record(dst: pathlib.Path, text_content: str, executable: bool = False) -> None:
        pending_writes.append((dst, text_content, executable))

    # 2.2 .worktreeinclude & .gitignore
    sec22 = extract_fenced_blocks_in_section(pb_text, r"^#### 2\.2 ")
    wti_path = target_root / ".worktreeinclude"
    ensure_no_symlink_dir_escape(target_root, wti_path)
    wti_existing = (
        wti_path.read_text(encoding="utf-8", errors="replace")
        if (not wti_path.is_symlink() and wti_path.is_file())
        else ""
    )
    record(wti_path, merge_lines_idempotent(wti_existing, sec22[0]))

    gi_path = target_root / ".gitignore"
    ensure_no_symlink_dir_escape(target_root, gi_path)
    gi_existing = (
        gi_path.read_text(encoding="utf-8", errors="replace")
        if (not gi_path.is_symlink() and gi_path.is_file())
        else ""
    )
    record(gi_path, merge_lines_idempotent(gi_existing, sec22[1]))

    # 2.3 Workspace isolation config (.config/wt.toml or orca.yaml)
    sec23 = extract_fenced_blocks_in_section(pb_text, r"^#### 2\.3 ")[0]
    if flavor == "cli":
        ws_cfg_path = target_root / ".config" / "wt.toml"
        ensure_no_symlink_dir_escape(target_root, ws_cfg_path)
        if not ws_cfg_path.is_symlink() and ws_cfg_path.is_file() and not args.overwrite_workspace_config:
            actions.append({"file": str(ws_cfg_path), "status": "preserved"})
        else:
            rendered_wt = re.sub(
                r'verify\s*=\s*"<Initializer Agent[^>]*>"',
                lambda _: f'verify = "{escape_toml_basic_string(effective_wt_verify_cmd)}"',
                sec23,
            )
            record(ws_cfg_path, rendered_wt)
    else:
        ws_cfg_path = target_root / "orca.yaml"
        ensure_no_symlink_dir_escape(target_root, ws_cfg_path)
        if not ws_cfg_path.is_symlink() and ws_cfg_path.is_file() and not args.overwrite_workspace_config:
            actions.append({"file": str(ws_cfg_path), "status": "preserved"})
        else:
            dep_setup_cmd = infer_dependency_setup_command(target_root)
            rendered_orca = re.sub(
                r"<Initializer Agent[^>]*>",
                lambda _: dep_setup_cmd,
                sec23,
            )
            m_setup = re.search(r"^\s*setup:\s*\|\s*\n((?: {4}.*\n|\s*\n)+)", rendered_orca, flags=re.M)
            if m_setup:
                setup_script = "\n".join(
                    ln[4:] if ln.startswith("    ") else ln for ln in m_setup.group(1).splitlines()
                )
                validate_bash_command_syntax(setup_script, "orca.yaml scripts.setup")
            record(ws_cfg_path, rendered_orca)

    # 2.4 scripts/local-peer-review.sh (losslessly preserve existing DEFAULT_VERIFY_CMD & active DEFAULT_PEER_CMD)
    lpr_tpl = extract_fenced_blocks_in_section(pb_text, r"^#### 2\.4 ")[0]
    lpr_path = target_root / "scripts" / "local-peer-review.sh"
    ensure_no_symlink_dir_escape(target_root, lpr_path)
    if lpr_path.is_symlink():
        raise ValueError(f"Refusing to read symlinked {lpr_path}; replace with a regular file before upgrading")
    raw_v_line: Optional[str] = None
    raw_v_val: Optional[str] = None
    raw_v_err: Optional[str] = None
    raw_p_line: Optional[str] = None
    raw_p_val: Optional[str] = None
    raw_p_err: Optional[str] = None
    if lpr_path.is_file():
        old_lpr, lpr_decode_err = read_strict_utf8_script(lpr_path)
        if lpr_decode_err or old_lpr is None:
            raise ValueError(lpr_decode_err or f"Failed to decode {lpr_path}")
        raw_v_line, raw_v_val, raw_v_err = inspect_bash_var_assignments(old_lpr, "DEFAULT_VERIFY_CMD", allow_empty=False)
        raw_p_line, raw_p_val, raw_p_err = inspect_bash_var_assignments(old_lpr, "DEFAULT_PEER_CMD", allow_empty=True)

    if args.verify_cmd is not None:
        new_v_line = f'DEFAULT_VERIFY_CMD="{escape_bash_double_quoted(verify_cmd)}"'
    elif raw_v_err:
        raise ValueError(
            f"Existing DEFAULT_VERIFY_CMD in {lpr_path} could not be parsed canonically ({raw_v_err}); "
            "pass --verify-cmd <cmd> to replace it safely"
        )
    elif raw_v_line:
        if "\x00" in raw_v_line or "\r" in raw_v_line or "\n" in raw_v_line or not _LPR_VERIFY_LINE_RE.fullmatch(raw_v_line):
            raise ValueError(
                f"Existing DEFAULT_VERIFY_CMD in {lpr_path} is non-canonical or contains unescaped shell expansions; "
                "pass --verify-cmd <cmd> to replace it safely"
            )
        v_syn_err = check_bash_command_syntax_err(raw_v_val or "", "existing DEFAULT_VERIFY_CMD")
        if v_syn_err is not None:
            raise ValueError(f"{v_syn_err} (in {lpr_path}); pass --verify-cmd <cmd> to replace it safely")
        new_v_line = raw_v_line
    else:
        new_v_line = f'DEFAULT_VERIFY_CMD="{escape_bash_double_quoted(verify_cmd)}"'
    lpr_rendered = replace_bash_assignment(lpr_tpl, "DEFAULT_VERIFY_CMD", new_v_line)
    if raw_p_err:
        raise ValueError(
            f"Existing DEFAULT_PEER_CMD in {lpr_path} could not be parsed canonically ({raw_p_err}); "
            "clear or fix DEFAULT_PEER_CMD in scripts/local-peer-review.sh before upgrading"
        )
    if raw_p_line and should_preserve_peer_cmd(raw_p_val):
        if "\x00" in raw_p_line or "\r" in raw_p_line or "\n" in raw_p_line or not _LPR_PEER_LINE_RE.fullmatch(raw_p_line):
            raise ValueError(
                f"Existing DEFAULT_PEER_CMD in {lpr_path} is non-canonical or contains unescaped shell expansions; "
                "clear or fix DEFAULT_PEER_CMD in scripts/local-peer-review.sh before upgrading"
            )
        p_syn_err = check_bash_command_syntax_err(raw_p_val or "", "existing DEFAULT_PEER_CMD")
        if p_syn_err is not None:
            raise ValueError(
                f"{p_syn_err} (in {lpr_path}); clear or fix DEFAULT_PEER_CMD in scripts/local-peer-review.sh before upgrading"
            )
        lpr_rendered = replace_bash_assignment(lpr_rendered, "DEFAULT_PEER_CMD", raw_p_line)
    record(lpr_path, lpr_rendered, executable=True)

    # 2.5 scripts/release-preflight.sh (losslessly preserve existing DEFAULT_RELEASE_BUILD_CMD, DEFAULT_RELEASE_ASSET_PUBLISHER & active DEFAULT_PEER_CMD)
    rpf_tpl = extract_fenced_blocks_in_section(pb_text, r"^#### 2\.5 ")[0]
    rpf_path = target_root / "scripts" / "release-preflight.sh"
    ensure_no_symlink_dir_escape(target_root, rpf_path)
    if rpf_path.is_symlink():
        raise ValueError(f"Refusing to read symlinked {rpf_path}; replace with a regular file before upgrading")
    raw_rb_line: Optional[str] = None
    raw_rb_val: Optional[str] = None
    raw_rb_err: Optional[str] = None
    raw_ap_line: Optional[str] = None
    raw_ap_val: Optional[str] = None
    raw_ap_err: Optional[str] = None
    raw_rp_line: Optional[str] = None
    raw_rp_val: Optional[str] = None
    raw_rp_err: Optional[str] = None
    if rpf_path.is_file():
        old_rpf_opt, rpf_decode_err = read_strict_utf8_script(rpf_path)
        if rpf_decode_err or old_rpf_opt is None:
            raise ValueError(rpf_decode_err or f"Failed to decode {rpf_path}")
        raw_rb_line, raw_rb_val, raw_rb_err = inspect_bash_var_assignments(old_rpf_opt, "DEFAULT_RELEASE_BUILD_CMD", allow_empty=False)
        raw_ap_line, raw_ap_val, raw_ap_err = extract_release_asset_publisher_config(old_rpf_opt, bundle_root=bundle_root)
        raw_rp_line, raw_rp_val, raw_rp_err = inspect_bash_var_assignments(old_rpf_opt, "DEFAULT_PEER_CMD", allow_empty=True)

    if args.release_build_cmd is not None:
        new_rb_line = f'DEFAULT_RELEASE_BUILD_CMD="{escape_bash_double_quoted(release_build_cmd)}"'
    elif raw_rb_err:
        raise ValueError(
            f"Existing DEFAULT_RELEASE_BUILD_CMD in {rpf_path} is non-canonical or could not be parsed ({raw_rb_err}); "
            "pass --release-build-cmd <cmd> to replace it safely"
        )
    elif raw_rb_line:
        if "\x00" in raw_rb_line or "\r" in raw_rb_line or "\n" in raw_rb_line or not _RPF_BUILD_LINE_RE.fullmatch(raw_rb_line):
            raise ValueError(
                f"Existing DEFAULT_RELEASE_BUILD_CMD in {rpf_path} is non-canonical or contains unescaped shell expansions; "
                "pass --release-build-cmd <cmd> to replace it safely"
            )
        rb_syn_err = check_bash_command_syntax_err(raw_rb_val or "", "existing DEFAULT_RELEASE_BUILD_CMD")
        if rb_syn_err is not None:
            raise ValueError(f"{rb_syn_err} (in {rpf_path}); pass --release-build-cmd <cmd> to replace it safely")
        new_rb_line = raw_rb_line
    else:
        new_rb_line = f'DEFAULT_RELEASE_BUILD_CMD="{escape_bash_double_quoted(release_build_cmd)}"'
    rpf_rendered = replace_bash_assignment(rpf_tpl, "DEFAULT_RELEASE_BUILD_CMD", new_rb_line)

    effective_written_asset_pub = ""
    if explicit_asset_publisher is not None:
        effective_written_asset_pub = explicit_asset_publisher
        rpf_rendered = replace_bash_assignment(
            rpf_rendered,
            "DEFAULT_RELEASE_ASSET_PUBLISHER",
            f'DEFAULT_RELEASE_ASSET_PUBLISHER="{effective_written_asset_pub}"',
        )
    elif raw_ap_err:
        raise ValueError(f"{raw_ap_err} (in {rpf_path})")
    elif raw_ap_line and raw_ap_val in SUPPORTED_RELEASE_ASSET_PUBLISHERS:
        effective_written_asset_pub = str(raw_ap_val)
        rpf_rendered = replace_bash_assignment(rpf_rendered, "DEFAULT_RELEASE_ASSET_PUBLISHER", raw_ap_line)

    if raw_rp_err:
        raise ValueError(
            f"Existing DEFAULT_PEER_CMD in {rpf_path} could not be parsed canonically ({raw_rp_err}); "
            "clear or fix DEFAULT_PEER_CMD in scripts/release-preflight.sh before upgrading"
        )
    if raw_rp_line and should_preserve_peer_cmd(raw_rp_val):
        if "\x00" in raw_rp_line or "\r" in raw_rp_line or "\n" in raw_rp_line or not _RPF_PEER_LINE_RE.fullmatch(raw_rp_line):
            raise ValueError(
                f"Existing DEFAULT_PEER_CMD in {rpf_path} is non-canonical or contains unescaped shell expansions; "
                "clear or fix DEFAULT_PEER_CMD in scripts/release-preflight.sh before upgrading"
            )
        rp_syn_err = check_bash_command_syntax_err(raw_rp_val or "", "existing DEFAULT_PEER_CMD")
        if rp_syn_err is not None:
            raise ValueError(
                f"{rp_syn_err} (in {rpf_path}); clear or fix DEFAULT_PEER_CMD in scripts/release-preflight.sh before upgrading"
            )
        rpf_rendered = replace_bash_assignment(rpf_rendered, "DEFAULT_PEER_CMD", raw_rp_line)

    rendered_digest, _, rendered_norm_err = _normalize_canonical_rpf(rpf_rendered)
    if rendered_norm_err or rendered_digest not in _get_known_rpf_template_hashes(bundle_root):
        raise ValueError(
            f"Rendered {rpf_path} failed canonical template verification ({rendered_norm_err or 'digest mismatch'})"
        )
    record(rpf_path, rpf_rendered, executable=True)

    # 3.2 /ship-stack & 3.3 /ship-release & 3.4 REVIEW.md
    # When self-dogfooding the yh-project-workflow plugin source repo itself, skip duplicate
    # .agents/skills/ and .claude/commands/ copies because canonical root skills/ already exist.
    # Under explicit --skills-mode plugin, skip/prune ONLY client surfaces with verified global plugin replacements!
    if not is_source_repo:
        ship_stack_md = extract_fenced_blocks_in_section(pb_text, r"^#### 3\.2 ")[0]
        ship_release_md = extract_fenced_blocks_in_section(pb_text, r"^#### 3\.3 ")[0]
        prune_agents = False
        prune_claude = False
        if skills_mode == "plugin":
            host_p = detect_host_plugins()
            prune_agents = bool(host_p.get("yh_project_workflow_agents"))
            prune_claude = bool(host_p.get("yh_project_workflow_claude"))
            if not prune_agents and not prune_claude:
                raise ValueError(
                    "Refusing --skills-mode plugin: no global yh-project-workflow plugin or skills detected on host "
                    "(checked ~/.gemini/config/plugins/yh-project-workflow, ~/.agents/skills, ~/.claude/plugins, ~/.claude/commands). "
                    "Use --skills-mode repo or install the global plugin first."
                )

        agents_targets = (
            (target_root / ".agents" / "skills" / "ship-stack" / "SKILL.md", ship_stack_md),
            (target_root / ".agents" / "skills" / "ship-release" / "SKILL.md", ship_release_md),
        )
        claude_targets = (
            (target_root / ".claude" / "commands" / "ship-stack.md", ship_stack_md),
            (target_root / ".claude" / "commands" / "ship-release.md", ship_release_md),
        )
        for dst_a, content_a in agents_targets:
            if prune_agents:
                ensure_no_symlink_parents(target_root, dst_a)
                if _lstat_mode_or_none(dst_a) is not None:
                    pending_deletes.append(dst_a)
            elif skills_mode == "plugin" and _lstat_mode_or_none(dst_a) is not None:
                preflight_write_destination(target_root, dst_a)
                actions.append({"file": str(dst_a), "status": "preserved"})
            else:
                record(dst_a, content_a)
        for dst_c, content_c in claude_targets:
            if prune_claude:
                ensure_no_symlink_parents(target_root, dst_c)
                if _lstat_mode_or_none(dst_c) is not None:
                    pending_deletes.append(dst_c)
            elif skills_mode == "plugin" and _lstat_mode_or_none(dst_c) is not None:
                preflight_write_destination(target_root, dst_c)
                actions.append({"file": str(dst_c), "status": "preserved"})
            else:
                record(dst_c, content_c)

    review_md = extract_fenced_blocks_in_section(pb_text, r"^#### 3\.4 ")[0]
    record(target_root / "REVIEW.md", review_md)

    # 3.5 docs/solutions/.gitkeep (only when docs/solutions has no files yet) & docs/agent-playbooks/01..05
    sol_dir = target_root / "docs" / "solutions"
    gitkeep = sol_dir / ".gitkeep"
    ensure_no_symlink_dir_escape(target_root, gitkeep)
    has_existing_solutions = (
        not sol_dir.is_symlink()
        and sol_dir.is_dir()
        and any(is_safe_repo_file(target_root, p) for p in sol_dir.rglob("*"))
    )
    if not has_existing_solutions:
        record(gitkeep, "")

    tactical_blocks = extract_fenced_blocks_in_section(pb_text, r"^#### 3\.5 ")
    tactical_names = [
        "01-daily-feature-and-bugfix.md",
        "02-large-module-waves.md",
        "03-large-refactoring.md",
        "04-pr-governance-and-rework.md",
        "05-release-and-versioning.md",
    ]
    if len(tactical_blocks) != 5:
        raise ValueError(f"Expected 5 tactical playbooks in 3.5, got {len(tactical_blocks)}")
    for fname, content in zip(tactical_names, tactical_blocks):
        record(target_root / "docs" / "agent-playbooks" / fname, content)

    # 4.1 PULL_REQUEST_TEMPLATE.md, release.yml, CODEOWNERS
    sec41 = extract_fenced_blocks_in_section(pb_text, r"^#### 4\.1 ")
    record(target_root / ".github" / "PULL_REQUEST_TEMPLATE.md", sec41[0])

    rel_yml_path = target_root / ".github" / "release.yml"
    ensure_no_symlink_dir_escape(target_root, rel_yml_path)
    if not rel_yml_path.is_symlink() and rel_yml_path.is_file() and not args.overwrite_release_yml:
        actions.append({"file": str(rel_yml_path), "status": "preserved"})
    else:
        record(rel_yml_path, sec41[1])

    co_path = target_root / ".github" / "CODEOWNERS"
    ensure_no_symlink_dir_escape(target_root, co_path)
    co_existing = (
        co_path.read_text(encoding="utf-8", errors="replace")
        if (not co_path.is_symlink() and co_path.is_file())
        else ""
    )
    co_merged = merge_codeowners_idempotent(co_existing, sec41[2], formatted_owners)
    record(co_path, co_merged)

    # 4.2 .github/workflows/agent-pr-gate.yml & 4.2b .github/workflows/agent-pr-verify.yml
    wf_tpl_raw = extract_fenced_blocks_in_section(pb_text, r"^#### 4\.2 ")[0]
    wf_tpl = _replace_yaml_env_scalar(
        _replace_yaml_env_scalar(wf_tpl_raw, "HEAVY_PATH_REGEX", effective_heavy_re),
        "DOCS_SKIP_EXCLUDE_REGEX",
        effective_docs_excl,
    )
    verify_tpl = extract_fenced_blocks_in_section(pb_text, r"^#### 4\.2b ")[0]

    def _render_gate5_step(cmd_body: str) -> str:
        indented_body = format_yaml_run_lines(cmd_body)
        return (
            "      - name: Gate 5 — Project Build, Lint and Automated Tests\n"
            "        if: steps.shas.outputs.run_gate5 == 'true'\n"
            "        env:\n"
            "          BASE_SHA: ${{ steps.shas.outputs.base }}\n"
            "          HEAD_SHA: ${{ steps.shas.outputs.head }}\n"
            "        run: |2\n"
            f"{indented_body}\n"
        )

    gate5_custom_guard_skipped = False
    gate5_unparseable_preserved = False
    migration_blocked_reason = ""
    migrated_parts: Optional[Dict[str, str]] = None
    skip_verify_write_due_to_block = False

    if existing_wf_text and existing_split is None and existing_split_ambiguous:
        gate5_unparseable_preserved = True
        wf_rendered = existing_wf_text
        if not existing_verify_state.get("exists"):
            skip_verify_write_due_to_block = True
    elif (
        existing_buckets is not None
        and not existing_buckets.get("migration_safe")
        and existing_buckets.get("migration_block_reason") in ("gate5_continue_on_error", "cross_bucket_yaml_anchor")
    ):
        migration_blocked_reason = str(existing_buckets.get("migration_block_reason"))
        wf_rendered = existing_wf_text
        skip_verify_write_due_to_block = True
    else:
        if not existing_verify_state.get("exists") and existing_buckets is not None and existing_buckets.get("gate5_step"):
            if not _is_uninitialized_gate5_step(str(existing_buckets["gate5_step"])):
                ok_mig, m_parts, m_err = migrate_gate5_buckets_to_verify_steps(existing_buckets)
                if ok_mig:
                    migrated_parts = m_parts
                else:
                    migration_blocked_reason = m_err
        if target_contracted:
            sibling_tail = _extract_sibling_jobs_after_managed_job(existing_wf_text, "governance-and-verify") if existing_wf_text else ""
            wf_rendered = re.sub(
                r"\n      - name: Gate 5 — Project Build, Lint and Automated Tests\n.*?\Z",
                "\n",
                wf_tpl,
                flags=re.S,
            )
            if sibling_tail.strip():
                wf_rendered = wf_rendered.rstrip("\n") + "\n\n" + sibling_tail.lstrip("\n").rstrip("\n") + "\n"
        else:
            if explicit_heavy_arg is not None:
                if existing_split is not None:
                    pre_s, g5_s_old, post_s = existing_split
                    g5_replaced = _replace_gate5_step_run_cmd(g5_s_old, explicit_heavy_arg) or _render_gate5_step(explicit_heavy_arg)
                    wf_ctx = existing_wf_text.replace(g5_s_old, g5_replaced, 1) if g5_s_old in existing_wf_text else existing_wf_text
                    g5_patched, gate5_custom_guard_skipped = _ensure_gate5_stack_guard(g5_replaced, full_wf_text=wf_ctx)
                    g5_replacement = (pre_s + g5_patched + post_s).rstrip() + "\n"
                else:
                    g5_replacement = _render_gate5_step(explicit_heavy_arg)
            elif existing_split is not None:
                pre_s, g5_s, post_s = existing_split
                if _is_uninitialized_gate5_step(g5_s):
                    g5_replaced = _replace_gate5_step_run_cmd(g5_s, heavy_verify_cmd) or _render_gate5_step(heavy_verify_cmd)
                    wf_ctx = existing_wf_text.replace(g5_s, g5_replaced, 1) if g5_s in existing_wf_text else existing_wf_text
                    g5_patched, gate5_custom_guard_skipped = _ensure_gate5_stack_guard(g5_replaced, full_wf_text=wf_ctx)
                    g5_replacement = (pre_s + g5_patched + post_s).rstrip() + "\n"
                else:
                    g5_patched, gate5_custom_guard_skipped = _ensure_gate5_stack_guard(g5_s, full_wf_text=existing_wf_text)
                    g5_replacement = (pre_s + g5_patched + post_s).rstrip() + "\n"
            else:
                g5_replacement = _render_gate5_step(heavy_verify_cmd)

            wf_rendered = re.sub(
                r"      - name: Gate 5 — Project Build, Lint and Automated Tests\n.*?\Z",
                lambda _: g5_replacement,
                wf_tpl,
                flags=re.S,
            )
    record(wf_path, wf_rendered)

    if not skip_verify_write_due_to_block:
        verify_wf_rendered = _render_tiered_verify_workflow(
            verify_tpl,
            trunk,
            effective_heavy_re,
            effective_docs_excl,
            light_verify_cmd,
            heavy_verify_cmd,
            existing_verify_state,
            migrated_parts=migrated_parts,
            explicit_light_override=(light_arg is not None),
            explicit_heavy_override=(
                explicit_heavy_arg is not None
                or args.full_verify_cmd is not None
                or heavy_is_unconfigured
            ),
        )
        if _has_real_yaml_parser() or target_contracted or contract_gate5_flag:
            ok_vr, vr_msg = validate_verify_workflow_yaml_content(
                verify_wf_rendered,
                "rendered agent-pr-verify.yml",
                allow_unconfigured_stub=heavy_is_unconfigured,
            )
            if not ok_vr:
                raise ValueError(f"Rendered agent-pr-verify.yml failed verification gate: {vr_msg}")
        record(verify_wf_path, verify_wf_rendered)

    # Preflight all destinations (writes & deletes) and git config target before mutating git config or disk
    for dst, _, _ in pending_writes:
        preflight_write_destination(target_root, dst)
    for del_p in pending_deletes:
        ensure_no_symlink_parents(target_root, del_p)
        preflight_write_destination(target_root, del_p)

    git_cfg_pairs = (
        ("rerere.enabled", "true"),
        ("rerere.autoupdate", "false"),
        ("core.quotepath", "false"),
    )
    git_to_apply: List[Tuple[str, str]] = []
    git_cfg_path: Optional[pathlib.Path] = None
    git_cfg_existed = False
    gcfg_m: Optional[int] = None
    def _read_local_git_cfg_exact(key_name: str) -> Optional[List[Optional[str]]]:
        try:
            r_gc = subprocess.run(
                ["git", "-C", str(target_root), "config", "--local", "--null", "--get-regexp", f"^{re.escape(key_name.lower())}$"],
                capture_output=True,
                check=False,
            )
        except OSError:
            return None
        if r_gc.returncode != 0:
            return [] if r_gc.returncode == 1 else None
        recs: List[Optional[str]] = []
        for raw_rec in r_gc.stdout.split(b"\x00"):
            if not raw_rec:
                continue
            if b"\n" not in raw_rec:
                recs.append(None)
            else:
                _, val_b = raw_rec.split(b"\n", 1)
                recs.append(val_b.decode("utf-8", errors="surrogateescape"))
        return recs

    if args.git_config and bool(info["is_git_repo"]):
        for gk, gv in git_cfg_pairs:
            exact_vals = _read_local_git_cfg_exact(gk)
            if exact_vals != [gv]:
                git_to_apply.append((gk, gv))
        if git_to_apply:
            rc_gp, gp_out = run_git(target_root, ["rev-parse", "--git-path", "config"])
            if rc_gp != 0 or not gp_out:
                raise RuntimeError("Failed to resolve local .git/config path")
            raw_gp = pathlib.Path(gp_out)
            git_cfg_path = raw_gp if raw_gp.is_absolute() else (target_root / raw_gp)
            gcfg_m = _lstat_mode_or_none(git_cfg_path)
            if gcfg_m is not None and stat.S_ISLNK(gcfg_m):
                raise ValueError(f"Refusing to modify symlinked git config: {git_cfg_path}")
            if gcfg_m is not None and not stat.S_ISREG(gcfg_m):
                raise ValueError(f"Refusing to modify non-regular git config: {git_cfg_path}")
            git_cfg_existed = gcfg_m is not None

    if args.dry_run:
        for dst, text_content, executable in pending_writes:
            write_or_record(target_root, dst, text_content, executable, True, actions)
        for del_p in pending_deletes:
            actions.append({"file": str(del_p), "status": "deleted"})
    else:
        created_dirs: List[pathlib.Path] = []
        staged_temps: List[pathlib.Path] = []
        owned_baks: List[pathlib.Path] = []
        swapped_files: List[Tuple[pathlib.Path, Optional[pathlib.Path]]] = []
        deleted_files: List[Tuple[pathlib.Path, pathlib.Path]] = []
        chmod_applied: List[Tuple[pathlib.Path, int]] = []
        git_cfg_bak: Optional[pathlib.Path] = None
        git_cfg_mutated = False
        tx_id = _new_tx_token()
        try:
            write_plan: List[Tuple[pathlib.Path, str, Optional[pathlib.Path], bool, Optional[Tuple[int, int]]]] = []
            for idx, (dst, text_content, executable) in enumerate(pending_writes):
                leaf_m = _lstat_mode_or_none(dst)
                was_symlink = leaf_m is not None and stat.S_ISLNK(leaf_m)
                was_reg = leaf_m is not None and stat.S_ISREG(leaf_m)
                existed = was_symlink or was_reg
                new_bytes = text_content.encode("utf-8")
                preserved_mode: Optional[int] = None
                if was_reg:
                    old_mode = stat.S_IMODE(leaf_m)  # type: ignore[arg-type]
                    target_mode = (old_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH) if executable else old_mode
                    if dst.read_bytes() == new_bytes:
                        chmod_delta = (old_mode, target_mode) if target_mode != old_mode else None
                        write_plan.append((dst, "unchanged", None, existed, chmod_delta))
                        continue
                    preserved_mode = target_mode

                rel_parts = dst.relative_to(target_root).parts[:-1]
                cur_d = target_root
                for part in rel_parts:
                    cur_d = cur_d / part
                    if not cur_d.exists() and not cur_d.is_symlink():
                        created_dirs.append(cur_d)
                        cur_d.mkdir(parents=False, exist_ok=False)

                tmp_new = dst.parent / f".yh-wf-new-{tx_id}-{idx}-{dst.name}"
                staged_temps.append(tmp_new)
                fd = os.open(str(tmp_new), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
                try:
                    mv = memoryview(new_bytes)
                    written = 0
                    while written < len(mv):
                        written += os.write(fd, mv[written:])
                    if preserved_mode is not None:
                        os.fchmod(fd, preserved_mode)
                finally:
                    os.close(fd)
                if preserved_mode is None and executable:
                    cur_m = stat.S_IMODE(tmp_new.stat().st_mode)
                    os.chmod(tmp_new, cur_m | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                write_plan.append((dst, "updated" if existed else "created", tmp_new, existed, None))

            if git_to_apply and git_cfg_existed and git_cfg_path is not None and gcfg_m is not None:
                git_cfg_bak = git_cfg_path.parent / f".yh-wf-gitcfg-bak-{tx_id}"
                cfg_bytes = git_cfg_path.read_bytes()
                cfg_mode = stat.S_IMODE(gcfg_m)
                cfd = os.open(str(git_cfg_bak), os.O_WRONLY | os.O_CREAT | os.O_EXCL, cfg_mode)
                try:
                    os.fchmod(cfd, cfg_mode)
                    cmv = memoryview(cfg_bytes)
                    cw = 0
                    while cw < len(cmv):
                        cw += os.write(cfd, cmv[cw:])
                finally:
                    os.close(cfd)

            for idx, (dst, status_str, tmp_new, existed, chmod_delta) in enumerate(write_plan):
                if tmp_new is None:
                    if chmod_delta is not None:
                        chmod_applied.append((dst, chmod_delta[0]))
                        dst.chmod(chmod_delta[1])
                    actions.append({"file": str(dst), "status": status_str})
                    continue
                cur_dst_m = _lstat_mode_or_none(dst)
                if existed and cur_dst_m is not None:
                    bak_p = dst.parent / f".yh-wf-bak-{tx_id}-{idx}-{dst.name}"
                    if not (stat.S_ISLNK(cur_dst_m) or stat.S_ISREG(cur_dst_m)):
                        raise ValueError(f"Refusing to overwrite non-regular special file: {dst}")
                    owned_baks.append(bak_p)
                    if stat.S_ISLNK(cur_dst_m):
                        os.symlink(os.readlink(dst), bak_p)
                    else:
                        try:
                            os.link(dst, bak_p)
                        except OSError:
                            b_bytes = dst.read_bytes()
                            b_mode = stat.S_IMODE(cur_dst_m)
                            bfd = os.open(str(bak_p), os.O_WRONLY | os.O_CREAT | os.O_EXCL, b_mode)
                            bak_ok = False
                            try:
                                os.fchmod(bfd, b_mode)
                                bmv = memoryview(b_bytes)
                                bw = 0
                                while bw < len(bmv):
                                    bw += os.write(bfd, bmv[bw:])
                                bak_ok = True
                            finally:
                                os.close(bfd)
                                if not bak_ok:
                                    try:
                                        os.unlink(bak_p)
                                    except OSError:
                                        pass
                    swapped_files.append((dst, bak_p))
                else:
                    swapped_files.append((dst, None))
                # Zero-gap atomic POSIX rename directly over dst (no intermediate ENOENT window)
                os.replace(tmp_new, dst)
                if tmp_new in staged_temps:
                    staged_temps.remove(tmp_new)
                actions.append({"file": str(dst), "status": status_str})

            for del_idx, del_p in enumerate(pending_deletes):
                ensure_no_symlink_parents(target_root, del_p)
                del_m = _lstat_mode_or_none(del_p)
                if del_m is None:
                    continue
                if not (stat.S_ISLNK(del_m) or stat.S_ISREG(del_m)):
                    raise ValueError(f"Refusing to delete non-regular special file: {del_p}")
                del_bak = del_p.parent / f".yh-wf-delbak-{tx_id}-{del_idx}-{del_p.name}"
                owned_baks.append(del_bak)
                os.replace(del_p, del_bak)
                deleted_files.append((del_p, del_bak))
                actions.append({"file": str(del_p), "status": "deleted"})

            if git_to_apply:
                git_cfg_mutated = True
                for gk, gv in git_to_apply:
                    grc_set, _ = run_git(target_root, ["config", "--local", "--replace-all", gk, gv])
                    if grc_set != 0:
                        raise RuntimeError(f"Failed to set git config {gk}={gv}")
        except BaseException as exc:
            rollback_errors: List[str] = []
            git_cfg_cleanup_ok = not git_cfg_mutated
            if git_cfg_mutated and git_cfg_path is not None:
                try:
                    if git_cfg_existed and git_cfg_bak is not None and git_cfg_bak.exists():
                        os.replace(git_cfg_bak, git_cfg_path)
                        git_cfg_cleanup_ok = True
                    elif not git_cfg_existed and (git_cfg_path.is_symlink() or git_cfg_path.exists()):
                        git_cfg_path.unlink()
                        git_cfg_cleanup_ok = True
                    elif not git_cfg_existed:
                        git_cfg_cleanup_ok = True
                except OSError as rb_err:
                    bak_note = f" (backup retained at {git_cfg_bak})" if git_cfg_bak is not None else ""
                    rollback_errors.append(f"git config rollback ({git_cfg_path}): {rb_err}{bak_note}")
            if git_cfg_cleanup_ok and git_cfg_bak is not None:
                try:
                    if git_cfg_bak.is_symlink() or git_cfg_bak.exists():
                        git_cfg_bak.unlink()
                except OSError:
                    pass
            for c_dst, old_m in reversed(chmod_applied):
                try:
                    c_dst.chmod(old_m)
                except OSError as rb_err:
                    rollback_errors.append(f"chmod rollback ({c_dst}): {rb_err}")
            retained_failed_baks: Set[pathlib.Path] = set()
            for d_dst, d_bak in reversed(deleted_files):
                try:
                    if d_bak.is_symlink() or d_bak.exists():
                        os.replace(d_bak, d_dst)
                        if d_bak.is_symlink() or d_bak.exists():
                            d_bak.unlink()
                except OSError as rb_err:
                    if d_bak.is_symlink() or d_bak.exists():
                        retained_failed_baks.add(d_bak)
                        rollback_errors.append(f"delete rollback ({d_dst}): {rb_err} (backup retained at {d_bak})")
                    else:
                        rollback_errors.append(f"delete rollback ({d_dst}): {rb_err}")
            for s_dst, s_bak in reversed(swapped_files):
                try:
                    if s_bak is not None:
                        if s_bak.is_symlink() or s_bak.exists():
                            os.replace(s_bak, s_dst)
                            if s_bak.is_symlink() or s_bak.exists():
                                s_bak.unlink()
                    elif s_dst.is_symlink() or s_dst.exists():
                        s_dst.unlink()
                except OSError as rb_err:
                    if s_bak is not None and (s_bak.is_symlink() or s_bak.exists()):
                        retained_failed_baks.add(s_bak)
                        rollback_errors.append(f"file rollback ({s_dst}): {rb_err} (backup retained at {s_bak})")
                    else:
                        rollback_errors.append(f"file rollback ({s_dst}): {rb_err}")
            for b_rem in reversed(owned_baks):
                if b_rem in retained_failed_baks:
                    continue
                try:
                    if b_rem.is_symlink() or b_rem.exists():
                        b_rem.unlink()
                except OSError:
                    pass
            for t_rem in list(staged_temps):
                try:
                    if t_rem.is_symlink() or t_rem.exists():
                        t_rem.unlink()
                except OSError:
                    pass
            for cd in reversed(created_dirs):
                try:
                    if not cd.is_symlink() and cd.is_dir():
                        cd.rmdir()
                except OSError:
                    pass
            if rollback_errors:
                raise RuntimeError(
                    f"apply failed ({exc}) and rollback encountered errors: {'; '.join(rollback_errors)}"
                ) from exc
            raise
        else:
            for _, d_bak in deleted_files:
                try:
                    if d_bak.is_symlink() or d_bak.exists():
                        d_bak.unlink()
                except OSError:
                    pass
            if deleted_files:
                del_parents: Set[pathlib.Path] = set()
                for d_dst, _ in deleted_files:
                    cur_p = d_dst.parent
                    while cur_p != target_root and target_root in cur_p.parents:
                        del_parents.add(cur_p)
                        cur_p = cur_p.parent
                for empty_cand in sorted(del_parents, key=lambda p: len(p.parts), reverse=True):
                    try:
                        if not empty_cand.is_symlink() and empty_cand.is_dir():
                            empty_cand.rmdir()
                    except OSError:
                        pass
            for _, s_bak in swapped_files:
                if s_bak is not None:
                    try:
                        s_bak.unlink()
                    except OSError:
                        pass
            for b_rem in owned_baks:
                try:
                    if b_rem.is_symlink() or b_rem.exists():
                        b_rem.unlink()
                except OSError:
                    pass
            if git_cfg_bak is not None:
                try:
                    if git_cfg_bak.exists():
                        git_cfg_bak.unlink()
                except OSError:
                    pass

    if not formatted_owners:
        warnings.append(
            "GitHub owner could not be inferred; CODEOWNERS entries were written as comments. "
            "Re-run with --owner <github_username> once the remote owner is known."
        )
    if gate5_custom_guard_skipped:
        warnings.append(
            "Custom Gate 5 step in .github/workflows/agent-pr-gate.yml was preserved verbatim without auto-injecting "
            "`if: steps.shas.outputs.run_gate5 == 'true'`. Add that condition manually to skip Gate 5 on non-bottom stack PRs and Drafts."
        )
    if gate5_unparseable_preserved:
        warnings.append(
            "Existing .github/workflows/agent-pr-gate.yml contains flow/non-canonical YAML steps that could not be safely parsed "
            "without PyYAML or Ruby; preserved verbatim to prevent overwriting custom steps. Install PyYAML (or Ruby) and re-run apply."
        )
    if migration_blocked_reason:
        warnings.append(
            f"Legacy Gate 5 migration to .github/workflows/agent-pr-verify.yml blocked ({migration_blocked_reason}); "
            "existing agent-pr-gate.yml was preserved safely. Resolve continue-on-error, cross-bucket anchors, or custom syntax before contracting Gate 5."
        )

    return {
        "target_root": str(target_root),
        "flavor": flavor,
        "playbook_version": info["target_playbook_version"],
        "mode": info["mode"],
        "self_dogfood": is_source_repo,
        "skills_mode": skills_mode,
        "owner": owner_display,
        "verify_cmd": verify_cmd,
        "light_verify_cmd": light_verify_cmd,
        "heavy_verify_cmd": heavy_verify_cmd,
        "lifecycle_state": "Contracted" if target_contracted else "Expanded",
        "release_build_cmd": release_build_cmd,
        "release_asset_publisher": effective_written_asset_pub,
        "dry_run": bool(args.dry_run),
        "warnings": warnings,
        "actions": actions,
    }


def normalize_cli_choice(raw: str, flag_name: str) -> str:
    val = raw.strip()
    if val in ("", "auto", "default", "clear"):
        return ""
    if val not in SUPPORTED_PEER_CLIS:
        raise ValueError(
            f"Invalid {flag_name} {raw!r}: supported reviewer CLIs are {', '.join(SUPPORTED_PEER_CLIS)} (or 'auto' to clear)"
        )
    return val


def normalize_effort_choice(raw: str, flag_name: str) -> str:
    val = raw.strip()
    if val in ("", "default", "clear"):
        return ""
    if val not in SUPPORTED_PEER_EFFORTS:
        raise ValueError(
            f"Invalid {flag_name} {raw!r}: supported efforts are {', '.join(SUPPORTED_PEER_EFFORTS)}"
        )
    return val


def normalize_model_choice(raw: str, flag_name: str) -> str:
    val = raw.strip()
    if val in ("", "default", "clear"):
        return ""
    if UNSAFE_PEER_META_RE.search(val) or not SAFE_PEER_VALUE_RE.match(val):
        raise ValueError(
            f"Invalid {flag_name} {raw!r}: model identifier contains unsupported or unsafe characters"
        )
    return val


def configure_reviewer(args: argparse.Namespace) -> Dict[str, object]:
    target_root: Optional[pathlib.Path] = None
    if args.local or args.target != ".":
        target_root, _ = resolve_target_root(args.target)
    elif pathlib.Path(".").resolve().is_dir():
        try:
            target_root, _ = resolve_target_root(".")
        except ValueError:
            target_root = None

    if args.local:
        if target_root is None:
            raise ValueError("--local requires a valid working directory target (--target)")
        cfg_file = target_root / ".wt-meta" / "reviewer.env"
        ensure_no_symlink_dir_escape(target_root, cfg_file)
        scope = "local"
    else:
        cfg_file = resolve_global_reviewer_env_path()
        scope = "global"

    if cfg_file.parent.is_symlink():
        raise ValueError(f"Refusing to read or write reviewer config under symlinked directory: {cfg_file.parent}")
    cfg_lmode = _lstat_mode_or_none(cfg_file)
    if cfg_lmode is not None:
        if stat.S_ISLNK(cfg_lmode):
            raise ValueError(f"Refusing to read or write symlinked reviewer config: {cfg_file}")
        if not stat.S_ISREG(cfg_lmode):
            raise ValueError(f"Refusing to read or write non-regular reviewer config: {cfg_file}")

    existing = {} if args.reset else parse_reviewer_env_file(cfg_file, target_root if args.local else None)
    updates: Dict[str, Optional[str]] = {}

    if args.mode is not None:
        mval = args.mode.strip()
        if mval in ("off", "none", "disable", "disabled", "false", "0"):
            raise ValueError(
                f"Invalid --mode {args.mode!r}: turning review 'off' is disabled by design to keep the workflow loop closed; "
                "use 'self' (default single-client stateless review) or 'cross' (heterogeneous cross-agent review)."
            )
        if mval not in ("self", "cross"):
            raise ValueError(f"Invalid --mode {args.mode!r}: expected 'self' or 'cross'")
        updates["PEER_REVIEW_MODE"] = mval

    cli_flags = (
        ("--agent", args.agent, "PEER_AGENT"),
        ("--for-agy", args.for_agy, "PEER_FOR_AGY"),
        ("--for-claude", args.for_claude, "PEER_FOR_CLAUDE"),
        ("--for-codex", args.for_codex, "PEER_FOR_CODEX"),
        ("--for-opencode", args.for_opencode, "PEER_FOR_OPENCODE"),
    )
    for flag_lbl, raw_v, env_k in cli_flags:
        if raw_v is not None:
            updates[env_k] = normalize_cli_choice(raw_v, flag_lbl)

    if args.fallback_order is not None:
        raw_fb = args.fallback_order.strip()
        if raw_fb in ("", "default", "clear"):
            updates["PEER_FALLBACK_ORDER"] = ""
        else:
            toks = [t.strip() for t in raw_fb.split(",") if t.strip()]
            if not toks:
                raise ValueError("Invalid --fallback-order: expected comma-separated CLI list")
            for tok in toks:
                if tok not in SUPPORTED_PEER_CLIS:
                    raise ValueError(
                        f"Invalid CLI {tok!r} in --fallback-order: supported CLIs are {', '.join(SUPPORTED_PEER_CLIS)}"
                    )
            updates["PEER_FALLBACK_ORDER"] = ",".join(toks)

    if args.strict is not None:
        if args.strict not in ("0", "1"):
            raise ValueError("Invalid --strict: expected '0' or '1'")
        updates["PEER_STRICT"] = args.strict

    effort_flags = (
        ("--effort", args.effort, "PEER_EFFORT"),
        ("--fast-effort", args.fast_effort, "PEER_EFFORT_FAST"),
        ("--standard-effort", args.standard_effort, "PEER_EFFORT_STANDARD"),
        ("--deep-effort", args.deep_effort, "PEER_EFFORT_DEEP"),
    )
    for flag_lbl, raw_v, env_k in effort_flags:
        if raw_v is not None:
            updates[env_k] = normalize_effort_choice(raw_v, flag_lbl)

    model_flags = (
        ("--model", args.model, "PEER_MODEL"),
        ("--agy-model", args.agy_model, "PEER_AGY_MODEL"),
        ("--agy-fast-model", args.agy_fast_model, "PEER_AGY_FAST_MODEL"),
        ("--agy-deep-model", args.agy_deep_model, "PEER_AGY_DEEP_MODEL"),
        ("--claude-model", args.claude_model, "PEER_CLAUDE_MODEL"),
        ("--claude-fast-model", args.claude_fast_model, "PEER_CLAUDE_FAST_MODEL"),
        ("--claude-deep-model", args.claude_deep_model, "PEER_CLAUDE_DEEP_MODEL"),
        ("--codex-model", args.codex_model, "PEER_CODEX_MODEL"),
        ("--codex-fast-model", args.codex_fast_model, "PEER_CODEX_FAST_MODEL"),
        ("--codex-deep-model", args.codex_deep_model, "PEER_CODEX_DEEP_MODEL"),
        ("--opencode-model", args.opencode_model, "PEER_OPENCODE_MODEL"),
        ("--opencode-fast-model", args.opencode_fast_model, "PEER_OPENCODE_FAST_MODEL"),
        ("--opencode-deep-model", args.opencode_deep_model, "PEER_OPENCODE_DEEP_MODEL"),
    )
    for flag_lbl, raw_v, env_k in model_flags:
        if raw_v is not None:
            updates[env_k] = normalize_model_choice(raw_v, flag_lbl)

    if args.opencode_effort_variant is not None:
        if args.opencode_effort_variant not in ("0", "1"):
            raise ValueError("Invalid --opencode-effort-variant: expected '0' or '1'")
        updates["PEER_OPENCODE_EFFORT_VARIANT"] = args.opencode_effort_variant

    should_write = bool(updates) or bool(args.reset)
    if args.show and should_write:
        raise ValueError("--show is read-only and cannot be combined with update or --reset flags")
    if not should_write:
        return {
            "scope": scope,
            "config_file": str(cfg_file),
            "written": False,
            "reviewer_config": inspect_reviewer_config(target_root),
        }

    merged = {k: v for k, v in existing.items() if v != ""}
    for k, v in updates.items():
        if not v:
            merged.pop(k, None)
        else:
            merged[k] = v

    if scope == "local" and args.reset and not merged:
        if cfg_file.exists():
            cfg_file.unlink()
    else:
        if "PEER_REVIEW_MODE" in merged and merged["PEER_REVIEW_MODE"] not in ("self", "cross"):
            raise ValueError(
                f"Invalid existing PEER_REVIEW_MODE={merged['PEER_REVIEW_MODE']!r} in {cfg_file}: "
                "pass --mode self|cross or --reset to replace it (turning review 'off' is disabled by design)."
            )
        for cli_k in ("PEER_AGENT", "PEER_FOR_AGY", "PEER_FOR_CLAUDE", "PEER_FOR_CODEX", "PEER_FOR_OPENCODE"):
            if cli_k in merged and merged[cli_k] not in SUPPORTED_PEER_CLIS:
                raise ValueError(f"Invalid existing {cli_k}={merged[cli_k]!r} in {cfg_file}")
        for eff_k in ("PEER_EFFORT", "PEER_EFFORT_FAST", "PEER_EFFORT_STANDARD", "PEER_EFFORT_DEEP"):
            if eff_k in merged and merged[eff_k] not in SUPPORTED_PEER_EFFORTS:
                raise ValueError(f"Invalid existing {eff_k}={merged[eff_k]!r} in {cfg_file}")
        if "PEER_FALLBACK_ORDER" in merged:
            fb_toks = [t.strip() for t in merged["PEER_FALLBACK_ORDER"].split(",") if t.strip()]
            if not fb_toks or any(t not in SUPPORTED_PEER_CLIS for t in fb_toks):
                raise ValueError(f"Invalid existing PEER_FALLBACK_ORDER={merged['PEER_FALLBACK_ORDER']!r} in {cfg_file}")
            merged["PEER_FALLBACK_ORDER"] = ",".join(fb_toks)
        for bool_k in ("PEER_STRICT", "PEER_OPENCODE_EFFORT_VARIANT"):
            if bool_k in merged and merged[bool_k] not in ("0", "1"):
                raise ValueError(f"Invalid existing {bool_k}={merged[bool_k]!r} in {cfg_file}")

        check_layers_list: List[Dict[str, str]] = [merged]
        if scope == "local":
            if target_root is not None:
                p_wt = resolve_primary_worktree_root(target_root)
                if p_wt is not None:
                    check_layers_list.append(
                        {
                            k: v
                            for k, v in parse_reviewer_env_file(p_wt / ".wt-meta" / "reviewer.env", p_wt).items()
                            if v != ""
                        }
                    )
            check_layers_list.append(
                {k: v for k, v in parse_reviewer_env_file(resolve_global_reviewer_env_path()).items() if v != ""}
            )
        check_layers = tuple(check_layers_list)
        check_owner: Dict[str, int] = {}
        for l_idx, l_dict in enumerate(check_layers):
            for k in l_dict:
                if k not in check_owner:
                    check_owner[k] = l_idx

        effective_mode_candidate = _resolve_owned_layered_nonempty(
            check_layers, check_owner, ("PEER_REVIEW_MODE",), "self"
        )
        if effective_mode_candidate == "cross":
            agent_layer = check_owner.get("PEER_AGENT")
            for host_cli, host_key, host_vendor in (
                ("agy", "PEER_FOR_AGY", "unknown"),
                ("claude", "PEER_FOR_CLAUDE", "anthropic"),
                ("codex", "PEER_FOR_CODEX", "openai"),
                ("opencode", "PEER_FOR_OPENCODE", "unknown"),
            ):
                host_key_layer = check_owner.get(host_key)
                if host_key_layer is not None and (agent_layer is None or host_key_layer <= agent_layer):
                    cand_v = check_layers[host_key_layer].get(host_key, "")
                else:
                    cand_v = ""
                if cand_v == host_cli:
                    raise ValueError(
                        f"Invalid {host_key}={cand_v!r} under --mode cross: reviewer cannot match host generator"
                    )
                if cand_v and host_vendor != "unknown":
                    cand_up = cand_v.upper()
                    for prof_keys in (
                        (f"PEER_{cand_up}_FAST_MODEL", f"PEER_{cand_up}_MODEL", "PEER_MODEL"),
                        (f"PEER_{cand_up}_MODEL", "PEER_MODEL"),
                        (f"PEER_{cand_up}_DEEP_MODEL", f"PEER_{cand_up}_MODEL", "PEER_MODEL"),
                    ):
                        resolved_m = _resolve_owned_layered_nonempty(check_layers, check_owner, prof_keys, "")
                        cand_vendor = (
                            infer_model_vendor_family(resolved_m)
                            if resolved_m
                            else ("anthropic" if cand_v == "claude" else ("openai" if cand_v == "codex" else "unknown"))
                        )
                        if cand_vendor != "unknown" and cand_vendor == host_vendor:
                            raise ValueError(
                                f"Invalid {host_key}={cand_v!r} with model {resolved_m or cand_v!r} under --mode cross: "
                                f"reviewer model family ({cand_vendor}) cannot match host generator ({host_vendor})"
                            )
        if scope == "global" and "PEER_REVIEW_MODE" not in merged:
            merged["PEER_REVIEW_MODE"] = "self"
        out_lines = [
            "# yh-project-workflow reviewer & multimodal judge configuration (v3.4+)",
            "# Modes: 'self' (default stateless review) | 'cross' (heterogeneous review; 'off' is disabled)",
        ]
        for key in ALLOWED_PEER_KEYS_ORDER:
            if key in merged and merged[key] != "":
                out_lines.append(f'{key}="{merged[key]}"')
        cfg_file.parent.mkdir(parents=True, exist_ok=True)
        existing_cfg_m = _lstat_mode_or_none(cfg_file)
        keep_cfg_m = stat.S_IMODE(existing_cfg_m) if (existing_cfg_m is not None and stat.S_ISREG(existing_cfg_m)) else None
        _atomic_write_bytes_zero_gap(cfg_file, ("\n".join(out_lines) + "\n").encode("utf-8"), keep_cfg_m)

    return {
        "scope": scope,
        "config_file": str(cfg_file),
        "written": should_write,
        "reviewer_config": inspect_reviewer_config(target_root),
    }


def resolve_skills_source_dir() -> pathlib.Path:
    here = pathlib.Path(__file__).resolve().parent
    if (here.parent / "skills").is_dir():
        return (here.parent / "skills").resolve()
    if (here.parent / "SKILL.md").is_file() and here.parent.parent.is_dir():
        return here.parent.parent.resolve()
    raise FileNotFoundError(f"Cannot locate skills/ directory near {here}")


def ensure_skill_scripts_executable(skill_dir: pathlib.Path) -> None:
    scr = skill_dir / "scripts"
    if not scr.is_dir():
        return
    for p in scr.iterdir():
        if p.is_file() and p.suffix in (".py", ".sh"):
            mode = p.stat().st_mode
            p.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def install_local_skills(dest_dir: str, claude_commands_dir: Optional[str]) -> Dict[str, object]:
    skills_src = resolve_skills_source_dir()
    dest = pathlib.Path(dest_dir).expanduser().resolve()
    dest.mkdir(parents=True, exist_ok=True)
    installed: List[str] = []

    for skill_folder in sorted(skills_src.iterdir()):
        if not skill_folder.is_dir() or not (skill_folder / "SKILL.md").is_file():
            continue
        target_skill = dest / skill_folder.name
        if target_skill.exists() and target_skill.resolve() == skill_folder.resolve():
            ensure_skill_scripts_executable(target_skill)
            installed.append(f"{target_skill} (in-place)")
            continue
        if target_skill.exists() or target_skill.is_symlink():
            if target_skill.is_symlink() or target_skill.is_file():
                target_skill.unlink()
            else:
                shutil.rmtree(target_skill)
        shutil.copytree(skill_folder, target_skill)
        ensure_skill_scripts_executable(target_skill)
        installed.append(str(target_skill))

    if claude_commands_dir:
        cdir = pathlib.Path(claude_commands_dir).expanduser().resolve()
        cdir.mkdir(parents=True, exist_ok=True)
        for skill_folder in sorted(skills_src.iterdir()):
            sm = skill_folder / "SKILL.md"
            if skill_folder.is_dir() and sm.is_file():
                cmd_file = cdir / f"{skill_folder.name}.md"
                if cmd_file.exists() and cmd_file.resolve() == sm.resolve():
                    continue
                shutil.copy2(sm, cmd_file)
                installed.append(str(cmd_file))

    return {"installed": installed}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="yh-wf.py",
        description="Deterministic inspector, compiler & reviewer configurator for yh-project-workflow (Pure-CLI v3.4 & Orca v2.4).",
    )
    sub = p.add_subparsers(dest="subcmd", required=True)

    p_ins = sub.add_parser("inspect", help="Stage 1 read-only inspection of a target repository")
    p_ins.add_argument("--target", default=".", help="Target repository path (default: current directory)")
    p_ins.add_argument("--flavor", choices=["auto", "cli", "orca"], default="auto")
    p_ins.add_argument("--tag", default="", help="Optional target SemVer tag (vX.Y.Z) for exact CI release workflow matching")

    p_app = sub.add_parser("apply", help="Stage 2-4.2 deterministic installation / lossless hot-upgrade")
    p_app.add_argument("--target", default=".", help="Target repository path")
    p_app.add_argument("--flavor", choices=["auto", "cli", "orca"], default="auto")
    p_app.add_argument("--owner", default="", help="GitHub owner/org for CODEOWNERS (auto-detected if omitted)")
    p_app.add_argument("--verify-cmd", default=None, help="Override fast verify command in local-peer-review.sh")
    p_app.add_argument("--full-verify-cmd", default=None, help="Override full verify command in wt.toml / Gate 5 / Tier: heavy")
    p_app.add_argument("--light-verify-cmd", default=None, help="Override Light CI verify command in agent-pr-verify.yml (Tier: light)")
    p_app.add_argument("--heavy-verify-cmd", default=None, help="Override Heavy CI verify command in agent-pr-verify.yml (Tier: heavy) and Gate 5 (alias: --gate5-cmd)")
    p_app.add_argument("--docs-skip-exclude", default=None, help="Optional regex of paths excluded from docs-skip in tiered CI (pass '' to clear)")
    p_app.add_argument("--heavy-path-regex", default=None, help="Optional regex of paths forced into heavy tier in tiered CI (pass '' to clear)")
    p_app.add_argument(
        "--allow-unconfigured-verify",
        action="store_true",
        help="Allow bootstrapping an empty repo without a test command yet by writing explicit fail-closed stubs (never 'true')",
    )
    p_app.add_argument(
        "--contract-gate5",
        action="store_true",
        help="Transition Expanded -> Contracted (remove legacy Gate 5 from agent-pr-gate.yml) ONLY after live gh api readback confirms both governance-and-verify and tiered-verify are actively enforced on trunk",
    )
    p_app.add_argument("--release-build-cmd", default=None, help="Override release build command in release-preflight.sh")
    p_app.add_argument(
        "--release-asset-publisher",
        default=None,
        help="Asset distribution publisher policy in release-preflight.sh (external-deploy|ci-workflow|local-explicit|source-only|clear; preserved on hot-upgrade when omitted)",
    )
    p_app.add_argument("--gate5-cmd", default=None, help="Alias of --heavy-verify-cmd: override Heavy CI / Gate 5 script body")
    p_app.add_argument("--overwrite-workspace-config", action="store_true", help="Overwrite existing wt.toml / orca.yaml")
    p_app.add_argument("--overwrite-release-yml", action="store_true", help="Overwrite existing .github/release.yml")
    p_app.add_argument("--git-config", action="store_true", help="Apply Stage 2.1 git rerere & quotepath config")
    p_app.add_argument(
        "--allow-self-dogfood",
        action="store_true",
        help="Explicitly allow applying governance harness to the yh-project-workflow source repo itself (skipping duplicate .agents/skills & .claude/commands)",
    )
    p_app.add_argument(
        "--skills-mode",
        choices=["repo", "plugin"],
        default="repo",
        help="Skill copy mode: 'repo' (default, write repo-local .agents/skills & .claude/commands) or 'plugin' (skip/prune redundant repo copies ONLY on client surfaces with verified global yh-project-workflow plugin replacements)",
    )
    p_app.add_argument("--dry-run", action="store_true", help="Compute file changes without writing to disk")

    p_cfg = sub.add_parser(
        "configure-reviewer",
        help="Inspect or update global (~/.config/yh-workflow/reviewer.env) or local (.wt-meta/reviewer.env) reviewer settings",
    )
    p_cfg.add_argument("--show", action="store_true", help="Show effective reviewer configuration without modifying files")
    p_cfg.add_argument("--local", action="store_true", help="Write to <target>/.wt-meta/reviewer.env instead of user-global config")
    p_cfg.add_argument("--target", default=".", help="Target repository path when using --local or inspecting effective config")
    p_cfg.add_argument("--reset", action="store_true", help="Reset target config file before applying new flags")
    p_cfg.add_argument("--mode", default=None, help="Review mode: 'self' (default) or 'cross' ('off' is rejected)")
    p_cfg.add_argument("--agent", default=None, help="Preferred reviewer CLI: agy, claude, codex, opencode, or auto")
    p_cfg.add_argument("--for-agy", default=None, help="Reviewer CLI when host is agy (in cross mode)")
    p_cfg.add_argument("--for-claude", default=None, help="Reviewer CLI when host is claude (in cross mode)")
    p_cfg.add_argument("--for-codex", default=None, help="Reviewer CLI when host is codex (in cross mode)")
    p_cfg.add_argument("--for-opencode", default=None, help="Reviewer CLI when host is opencode (in cross mode)")
    p_cfg.add_argument("--fallback-order", default=None, help="Comma-separated fallback order (default: claude,codex,agy,opencode)")
    p_cfg.add_argument("--strict", default=None, help="Set '1' to disable fallback when preferred reviewer CLI is missing")
    p_cfg.add_argument("--effort", default=None, help="Global effort override across all tiers (minimal|low|medium|high|xhigh|max)")
    p_cfg.add_argument("--fast-effort", default=None, help="FAST tier effort for plan/r3 (default: medium)")
    p_cfg.add_argument("--standard-effort", default=None, help="STANDARD tier effort for r1/r2/judge (default: high)")
    p_cfg.add_argument("--deep-effort", default=None, help="DEEP tier effort for contract-spec/contract-r1 (default: xhigh)")
    p_cfg.add_argument("--model", default=None, help="One-shot global model override across CLIs")
    p_cfg.add_argument("--agy-model", default=None, help="Default model for agy reviewer")
    p_cfg.add_argument("--agy-fast-model", default=None, help="FAST tier model for agy reviewer")
    p_cfg.add_argument("--agy-deep-model", default=None, help="DEEP tier model for agy reviewer")
    p_cfg.add_argument("--claude-model", default=None, help="Default model for claude reviewer")
    p_cfg.add_argument("--claude-fast-model", default=None, help="FAST tier model for claude reviewer")
    p_cfg.add_argument("--claude-deep-model", default=None, help="DEEP tier model for claude reviewer")
    p_cfg.add_argument("--codex-model", default=None, help="Default model for codex reviewer")
    p_cfg.add_argument("--codex-fast-model", default=None, help="FAST tier model for codex reviewer")
    p_cfg.add_argument("--codex-deep-model", default=None, help="DEEP tier model for codex reviewer")
    p_cfg.add_argument("--opencode-model", default=None, help="Default model for opencode reviewer")
    p_cfg.add_argument("--opencode-fast-model", default=None, help="FAST tier model for opencode reviewer")
    p_cfg.add_argument("--opencode-deep-model", default=None, help="DEEP tier model for opencode reviewer")
    p_cfg.add_argument("--opencode-effort-variant", default=None, help="Set '1' (default) or '0' for opencode #variant suffix")

    p_s2 = sub.add_parser("render-stage2-script", help="Print Stage 2.0 bare-machine dependency auto-install bash script")
    p_s2.add_argument("--target", default=".", help="Optional target repository path for auto flavor detection")
    p_s2.add_argument("--flavor", choices=["auto", "cli", "orca"], default="auto")

    p_agt = sub.add_parser("render-agents-template", help="Print Stage 3.1 <85-line AGENTS.md reference skeleton")
    p_agt.add_argument("--target", default=".", help="Optional target repository path for auto flavor detection")
    p_agt.add_argument("--flavor", choices=["auto", "cli", "orca"], default="auto")

    p_s4 = sub.add_parser("render-stage4-script", help="Print Stage 4.3 labels/PR/Ruleset reference bash script")
    p_s4.add_argument("--target", default=".", help="Optional target repository path for auto flavor detection")
    p_s4.add_argument("--flavor", choices=["auto", "cli", "orca"], default="auto")

    p_sk = sub.add_parser("install-skills", help="Install skills locally to ~/.agents/skills")
    p_sk.add_argument("--dest", default="~/.agents/skills", help="Destination skills directory")
    p_sk.add_argument("--claude-commands", default="", help="Optional ~/.claude/commands directory")

    p_pm = sub.add_parser(
        "post-merge-sync-check",
        help="Closed-form post-merge stack sync check (skip redundant gh stack sync push when server already cascaded with matching tree and pre-merge OID)",
    )
    p_pm.add_argument("--target", default=".", help="Target repository path (default: current directory)")
    p_pm.add_argument("--remote", default="origin", help="Git tracking remote (default: origin)")
    p_pm.add_argument("--trunk", default="", help="Trunk branch name (auto-detected if omitted)")
    p_pm.add_argument("--stack-json", default="", help="Optional JSON file from gh stack view --json")
    p_pm.add_argument("--pre-merge-oids", action="append", default=[], help="Pre-merge branch=sha pair(s), comma-separated or repeatable")
    p_pm.add_argument("--pre-merge-baseline", default="", help="Optional JSON file mapping branch -> pre-merge OID")
    p_pm.add_argument("--no-fetch", action="store_true", help="Skip git fetch before checking")
    p_pm.add_argument("--align-local", action="store_true", help="Safely align non-FF local branches ONLY when all closed-form proofs pass")
    p_pm.add_argument("--snapshot-baseline", default="", help="Capture pre-merge branch -> OID JSON to path (or '-' for stdout) before gh stack merge")

    return p


def resolve_render_flavor(flavor_arg: str, target_arg: str) -> str:
    if flavor_arg in ("cli", "orca"):
        return flavor_arg
    target_root, _ = resolve_target_root(target_arg)
    orca_p = target_root / "orca.yaml"
    return "orca" if (not orca_p.is_symlink() and orca_p.is_file()) else "cli"


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        if args.subcmd == "post-merge-sync-check":
            target_root, _ = resolve_target_root(args.target)
            if args.snapshot_baseline:
                snap = snapshot_stack_pre_merge_oids(target_root, remote=args.remote, trunk=args.trunk, stack_json_path=args.stack_json)
                txt = json.dumps(snap, ensure_ascii=False, indent=2) + "\n"
                if args.snapshot_baseline == "-":
                    sys.stdout.write(txt)
                else:
                    pathlib.Path(args.snapshot_baseline).write_text(txt, encoding="utf-8")
                    print(json.dumps({"snapshot_path": args.snapshot_baseline, "branches": snap}, ensure_ascii=False, indent=2))
            else:
                pre_oids: Dict[str, str] = {}
                if args.pre_merge_baseline:
                    raw_b = _strict_json_loads(pathlib.Path(args.pre_merge_baseline).read_text("utf-8"))
                    if not isinstance(raw_b, dict):
                        raise ValueError("--pre-merge-baseline must be a JSON object mapping branch -> sha")
                    for rk, rv in raw_b.items():
                        if not isinstance(rk, str) or rk != rk.strip() or not _is_valid_branch_name(target_root, rk):
                            raise ValueError(f"Invalid --pre-merge-baseline branch name: {rk!r}")
                        if not isinstance(rv, str) or not _HEX40_OID_RE.match(rv):
                            raise ValueError(f"Invalid --pre-merge-baseline SHA for {rk!r}: {rv!r}")
                        pre_oids[rk] = rv
                for item in args.pre_merge_oids:
                    raw_parts = str(item).split(",")
                    if not raw_parts or any(not p.strip() for p in raw_parts):
                        raise ValueError(f"Invalid empty --pre-merge-oids entry: {item!r}")
                    for raw_part in raw_parts:
                        part = raw_part.strip()
                        if "=" not in part:
                            raise ValueError(f"Invalid --pre-merge-oids entry (expected branch=sha): {part!r}")
                        bn, sha = part.split("=", 1)
                        bn_s, sha_s = bn.strip(), sha.strip()
                        if not bn_s or not _is_valid_branch_name(target_root, bn_s):
                            raise ValueError(f"Invalid --pre-merge-oids branch name: {bn_s!r}")
                        if not _HEX40_OID_RE.match(sha_s):
                            raise ValueError(f"Invalid --pre-merge-oids SHA (expected 40-char lowercase hex): {bn_s}={sha_s!r}")
                        if bn_s in pre_oids:
                            raise ValueError(f"Duplicate/conflicting pre-merge OID for branch {bn_s!r}")
                        pre_oids[bn_s] = sha_s
                if pre_oids:
                    pre_oids = _validate_pre_merge_oids_map(target_root, pre_oids)
                res = evaluate_post_merge_stack_sync(
                    target_root,
                    remote=args.remote,
                    trunk=args.trunk,
                    stack_json_path=args.stack_json,
                    pre_merge_oids=pre_oids or None,
                    fetch_remote=not args.no_fetch,
                    align_local=args.align_local,
                )
                print(json.dumps(res, ensure_ascii=False, indent=2))
            return
        bundle_root = resolve_bundle_root()
        if args.subcmd == "inspect":
            res = inspect_target(args.target, args.flavor, target_tag=args.tag)
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif args.subcmd == "apply":
            res = apply_playbook(args)
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif args.subcmd == "configure-reviewer":
            res = configure_reviewer(args)
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif args.subcmd == "render-stage2-script":
            flv = resolve_render_flavor(args.flavor, args.target)
            pb = (bundle_root / (ORCA_PLAYBOOK_NAME if flv == "orca" else CLI_PLAYBOOK_NAME)).read_text("utf-8")
            sys.stdout.write(extract_fenced_blocks_in_section(pb, r"^#### 2\.0 ")[0])
        elif args.subcmd == "render-agents-template":
            flv = resolve_render_flavor(args.flavor, args.target)
            pb = (bundle_root / (ORCA_PLAYBOOK_NAME if flv == "orca" else CLI_PLAYBOOK_NAME)).read_text("utf-8")
            sys.stdout.write(extract_fenced_blocks_in_section(pb, r"^#### 3\.1 ")[0])
        elif args.subcmd == "render-stage4-script":
            flv = resolve_render_flavor(args.flavor, args.target)
            pb = (bundle_root / (ORCA_PLAYBOOK_NAME if flv == "orca" else CLI_PLAYBOOK_NAME)).read_text("utf-8")
            sys.stdout.write(extract_fenced_blocks_in_section(pb, r"^#### 4\.3 ")[0])
        elif args.subcmd == "install-skills":
            res = install_local_skills(args.dest, args.claude_commands or None)
            print(json.dumps(res, ensure_ascii=False, indent=2))
    except (OSError, ValueError, RuntimeError) as exc:
        sys.stderr.write(f"[ERROR] {exc}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
