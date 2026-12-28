#!/usr/bin/env python3
"""Deterministic inspector, compiler, reviewer configurator, and lossless hot-upgrader for yh-project-workflow.

Single source of truth: compiles governance scripts, skills, playbooks, and CI gates
directly from MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md (Pure-CLI v3.4) or
ORCA_FLEET_GOVERNANCE_PLAYBOOK.md (Orca Fleet v2.4). Zero third-party dependencies
(Python 3.9+ stdlib only) and zero MCP runtime overhead.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import pathlib
import re
import shlex
import shutil
import stat
import subprocess
import sys
from typing import Dict, List, Optional, Tuple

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


def check_bash_command_syntax_err(cmd: str, label: str) -> Optional[str]:
    if not cmd.strip():
        return None
    bash_bin = shutil.which("bash") or "/bin/bash"
    clean_cmd = re.sub(r"\$\{\{[^}]+\}\}", "gh_expr_val", cmd)
    r = subprocess.run([bash_bin, "-n"], input=clean_cmd + "\n", text=True, capture_output=True, check=False)
    if r.returncode != 0:
        return f"Invalid Bash syntax in {label} ({cmd!r}): {r.stderr.strip()}"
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


def inspect_bash_var_assignments(
    script_text: str,
    var_name: str,
    allow_empty: bool = False,
) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    if "\x00" in script_text:
        return None, None, f"Embedded NUL byte in script affecting {var_name}"
    cand_re = re.compile(
        r"^[ \t]*(?:(?:export|readonly|local|declare|typeset)(?:[ \t]+-[A-Za-z]+)*[ \t]+)*"
        + re.escape(var_name)
        + r"\+?=",
    )
    unset_re = re.compile(r"^[ \t]*unset[ \t]+[^#\n\r]*\b" + re.escape(var_name) + r"\b")
    placeholder_re = re.compile(
        r"^" + re.escape(var_name) + r'="<Initializer Agent [^"\n\r]*>"(?:[ \t]+#[^\n\r]*)?[ \t]*$'
    )
    cand_lines: List[str] = []
    for ln in script_text.split("\n"):
        if unset_re.match(ln):
            return None, None, f"Non-canonical unset of {var_name} detected"
        if cand_re.match(ln):
            cand_lines.append(ln)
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
        + r"""=(?:"((?:\\[^\n\r]|[^"\\\n\r])*)"|'([^'\n\r]*)'|([^\s"'#]*)))(?:[ \t]+#[^\n\r]*)?[ \t]*$"""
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
    if not allow_empty and val.strip() == "":
        return None, None, f"Existing {var_name} is empty"
    return raw_assign, val, None


def _strip_yaml_line_comment(raw_line: str) -> str:
    q = ""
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
            i += 1
            continue
        if ch in ('"', "'"):
            q = ch
        elif ch == "#" and (i == 0 or raw_line[i - 1] in (" ", "\t")):
            return raw_line[:i].rstrip()
        i += 1
    return raw_line.rstrip()


def _strip_yaml_inline_comment_and_quotes(raw_val: str) -> str:
    s = raw_val.strip()
    if not s:
        return ""
    if s[0] in ('"', "'"):
        q = s[0]
        i = 1
        out: List[str] = []
        while i < len(s):
            if q == '"' and s[i] == "\\" and i + 1 < len(s):
                out.append(s[i + 1])
                i += 2
                continue
            if s[i] == q:
                if q == "'" and i + 1 < len(s) and s[i + 1] == "'":
                    out.append("'")
                    i += 2
                    continue
                tail = s[i + 1 :].strip()
                if tail and not tail.startswith("#"):
                    return ""
                return "".join(out).strip()
            out.append(s[i])
            i += 1
        return ""
    s = _strip_yaml_line_comment(s).strip()
    return s


def _split_yaml_top_level(inner: str, sep: str = ",") -> List[str]:
    parts: List[str] = []
    cur: List[str] = []
    q = ""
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
            cur.append(ch)
            i += 1
            continue
        if ch in ('"', "'"):
            q = ch
            cur.append(ch)
        elif ch == "[":
            b_depth += 1
            cur.append(ch)
        elif ch == "]":
            b_depth -= 1
            cur.append(ch)
        elif ch == "{":
            c_depth += 1
            cur.append(ch)
        elif ch == "}":
            c_depth -= 1
            cur.append(ch)
        elif ch == sep and b_depth == 0 and c_depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        i += 1
    parts.append("".join(cur))
    return parts


def _split_yaml_flow_seq(inner: str) -> List[str]:
    items: List[str] = []
    for raw_part in _split_yaml_top_level(inner, ","):
        if not raw_part.strip():
            continue
        tok = _strip_yaml_inline_comment_and_quotes(raw_part)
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
    depth = 0
    started = False
    idx = start_idx
    n = len(lines)
    while idx < n:
        seg = first_rest if idx == start_idx else lines[idx].strip()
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
                buf.append(ch)
                i += 1
                continue
            if ch in ('"', "'"):
                q = ch
                buf.append(ch)
            elif ch == open_ch:
                depth += 1
                started = True
                if depth > 1:
                    buf.append(ch)
            elif ch == close_ch:
                depth -= 1
                if depth < 0:
                    return None, n
                if depth == 0 and started:
                    trailing = seg[i + 1 :].strip()
                    if trailing:
                        return None, n
                    return " ".join("".join(buf).splitlines()), idx + 1
                buf.append(ch)
            else:
                if started:
                    buf.append(ch)
            i += 1
        buf.append("\n")
        idx += 1
    return None, n


def _parse_flow_map_push_filters(flow_inner: str) -> Tuple[bool, bool, bool, bool, List[str], List[str]]:
    saw_tags = False
    saw_ignore = False
    saw_branches = False
    tag_pats: List[str] = []
    ignore_pats: List[str] = []
    for entry in _split_yaml_top_level(flow_inner, ","):
        s = entry.strip()
        if not s:
            continue
        m = re.match(r"""^(?:'([^']+)'|"([^"]+)"|([A-Za-z0-9_-]+))\s*:(.*)$""", s, re.S)
        if not m:
            return False, False, False, False, [], []
        key = m.group(1) or m.group(2) or m.group(3) or ""
        val_raw = m.group(4).strip()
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
        if val_raw.startswith("["):
            inner_seq, _ = _consume_balanced_yaml_flow([val_raw], 0, val_raw, "[", "]")
            if inner_seq is None:
                return False, False, False, False, [], []
            dest.extend(_split_yaml_flow_seq(inner_seq))
        elif val_raw and val_raw not in ("~", "null"):
            tok = _strip_yaml_inline_comment_and_quotes(val_raw)
            if tok:
                dest.append(tok)
    if saw_tags and saw_ignore:
        return False, False, False, False, [], []
    if saw_tags or saw_ignore:
        return True, False, saw_tags, saw_ignore, tag_pats, ignore_pats
    if saw_branches:
        return False, False, False, False, [], []
    return True, True, False, False, [], []


def _parse_on_flow_map(on_inner: str) -> Tuple[bool, bool, bool, bool, List[str], List[str]]:
    for entry in _split_yaml_top_level(on_inner, ","):
        es = entry.strip()
        if not es:
            continue
        mp = re.match(r"""^(?:push|'push'|"push")\s*:(.*)$""", es, re.S)
        if mp:
            p_val = mp.group(1).strip()
            if p_val in ("", "~", "null"):
                return True, True, False, False, [], []
            if p_val.startswith("{"):
                p_inner, _ = _consume_balanced_yaml_flow([p_val], 0, p_val, "{", "}")
                if p_inner is None:
                    return False, False, False, False, [], []
                return _parse_flow_map_push_filters(p_inner)
            return False, False, False, False, [], []
    return False, False, False, False, [], []


def _extract_on_push_tag_filters(clean_lines: List[str]) -> Tuple[bool, bool, bool, bool, List[str], List[str]]:
    no_match: Tuple[bool, bool, bool, bool, List[str], List[str]] = (False, False, False, False, [], [])
    unrestricted: Tuple[bool, bool, bool, bool, List[str], List[str]] = (True, True, False, False, [], [])
    n = len(clean_lines)
    idx = 0
    while idx < n:
        ln = clean_lines[idx]
        if not ln.strip():
            idx += 1
            continue
        ind = len(ln[: len(ln) - len(ln.lstrip())].expandtabs(2))
        if ind == 0:
            m_on = re.match(r"""^(?:on|'on'|"on")\s*:(.*)$""", ln.strip())
            if m_on:
                on_rest = m_on.group(1).strip()
                if on_rest.startswith("{"):
                    on_inner, _ = _consume_balanced_yaml_flow(clean_lines, idx, on_rest, "{", "}")
                    return _parse_on_flow_map(on_inner) if on_inner is not None else no_match
                if on_rest.startswith("["):
                    seq_inner, _ = _consume_balanced_yaml_flow(clean_lines, idx, on_rest, "[", "]")
                    if seq_inner is None:
                        return no_match
                    return unrestricted if "push" in _split_yaml_flow_seq(seq_inner) else no_match
                if on_rest:
                    scalar_on = _strip_yaml_inline_comment_and_quotes(on_rest)
                    return unrestricted if scalar_on == "push" else no_match
                idx += 1
                on_child_ind: Optional[int] = None
                while idx < n:
                    sub = clean_lines[idx]
                    if not sub.strip():
                        idx += 1
                        continue
                    sub_ind = len(sub[: len(sub) - len(sub.lstrip())].expandtabs(2))
                    if sub_ind == 0:
                        break
                    sub_str = sub.strip()
                    if on_child_ind is None:
                        if sub_str.startswith("{"):
                            on_inner, _ = _consume_balanced_yaml_flow(clean_lines, idx, sub_str, "{", "}")
                            return _parse_on_flow_map(on_inner) if on_inner is not None else no_match
                        if sub_str.startswith("["):
                            seq_inner, _ = _consume_balanced_yaml_flow(clean_lines, idx, sub_str, "[", "]")
                            if seq_inner is None:
                                return no_match
                            return unrestricted if "push" in _split_yaml_flow_seq(seq_inner) else no_match
                        on_child_ind = sub_ind
                    if sub_ind > on_child_ind:
                        idx += 1
                        continue
                    if sub_ind < on_child_ind:
                        break
                    if sub_str == "-" or sub_str.startswith(("- ", "-\t")):
                        ev_tok = _strip_yaml_inline_comment_and_quotes(sub_str[1:].strip())
                        if ev_tok == "push":
                            return unrestricted
                        idx += 1
                        continue
                    m_push = re.match(r"""^(?:push|'push'|"push")\s*:(.*)$""", sub_str)
                    if m_push:
                        push_ind = sub_ind
                        push_rest = m_push.group(1).strip()
                        if push_rest in ("~", "null"):
                            return unrestricted
                        if push_rest.startswith("{"):
                            p_inner, _ = _consume_balanced_yaml_flow(clean_lines, idx, push_rest, "{", "}")
                            return _parse_flow_map_push_filters(p_inner) if p_inner is not None else no_match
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
                            pln = clean_lines[idx]
                            if not pln.strip():
                                idx += 1
                                continue
                            p_ind = len(pln[: len(pln) - len(pln.lstrip())].expandtabs(2))
                            if p_ind <= push_ind:
                                break
                            p_str = pln.strip()
                            if push_child_ind is None:
                                if p_str.startswith("{"):
                                    p_inner, _ = _consume_balanced_yaml_flow(clean_lines, idx, p_str, "{", "}")
                                    return _parse_flow_map_push_filters(p_inner) if p_inner is not None else no_match
                                push_child_ind = p_ind
                            if p_ind != push_child_ind:
                                idx += 1
                                continue
                            mk = re.match(
                                r"""^(?:'([^']+)'|"([^"]+)"|([A-Za-z0-9_-]+))\s*:(.*)$""",
                                p_str,
                            )
                            if not mk:
                                idx += 1
                                continue
                            key = mk.group(1) or mk.group(2) or mk.group(3) or ""
                            k_rest = mk.group(4).strip()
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
                            if k_rest.startswith("["):
                                seq_inner, next_i = _consume_balanced_yaml_flow(clean_lines, idx, k_rest, "[", "]")
                                if seq_inner is None:
                                    return no_match
                                dest.extend(_split_yaml_flow_seq(seq_inner))
                                idx = next_i
                            elif k_rest:
                                if k_rest not in ("~", "null"):
                                    v = _strip_yaml_inline_comment_and_quotes(k_rest)
                                    if v:
                                        dest.append(v)
                                idx += 1
                            else:
                                idx += 1
                                peek_i = idx
                                while peek_i < n and not clean_lines[peek_i].strip():
                                    peek_i += 1
                                if peek_i < n:
                                    pk_ln = clean_lines[peek_i]
                                    pk_ind = len(pk_ln[: len(pk_ln) - len(pk_ln.lstrip())].expandtabs(2))
                                    pk_str = pk_ln.strip()
                                    if pk_ind > p_ind and pk_str.startswith("["):
                                        seq_inner, next_i = _consume_balanced_yaml_flow(
                                            clean_lines, peek_i, pk_str, "[", "]"
                                        )
                                        if seq_inner is None:
                                            return no_match
                                        dest.extend(_split_yaml_flow_seq(seq_inner))
                                        idx = next_i
                                        continue
                                while idx < n:
                                    sln = clean_lines[idx]
                                    if not sln.strip():
                                        idx += 1
                                        continue
                                    s_ind = len(sln[: len(sln) - len(sln.lstrip())].expandtabs(2))
                                    s_str = sln.strip()
                                    if s_ind < p_ind or (
                                        s_ind == p_ind and not (s_str == "-" or s_str.startswith(("- ", "-\t")))
                                    ):
                                        break
                                    if s_str == "-" or s_str.startswith(("- ", "-\t")):
                                        v = _strip_yaml_inline_comment_and_quotes(s_str[1:].strip())
                                        if v:
                                            dest.append(v)
                                        idx += 1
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


def _flow_map_has_nonempty_key(flow_inner: str, target_key: str) -> bool:
    for entry in _split_yaml_top_level(flow_inner, ","):
        s = entry.strip()
        if not s:
            continue
        m = re.match(r"""^(?:'([^']+)'|"([^"]+)"|([A-Za-z0-9_-]+))\s*:(.*)$""", s, re.S)
        if not m:
            continue
        k = m.group(1) or m.group(2) or m.group(3) or ""
        if k == target_key:
            raw_v = m.group(4).strip()
            if raw_v in ("", "~", "null"):
                return False
            val = _strip_yaml_inline_comment_and_quotes(raw_v)
            return bool(val and val not in ("~", "null"))
    return False


def _wf_has_release_creator(clean_lines: List[str]) -> bool:
    wclean = "\n".join(clean_lines)
    if re.search(
        r"""(?:^|[\s,{])(?:-\s*)?(?:uses|'uses'|"uses")\s*:\s*['"]?[^'"\s,#}]*(?:softprops/action-gh-release|ncipollo/release-action)\b""",
        wclean,
        re.M,
    ):
        return True

    n = len(clean_lines)
    idx = 0
    while idx < n:
        ln = clean_lines[idx]
        s = ln.strip()
        if not s:
            idx += 1
            continue
        ind = len(ln[: len(ln) - len(ln.lstrip())].expandtabs(2))
        m_run = re.match(r"""^(-[ \t]+)?(?:run|'run'|"run")\s*:(.*)$""", s)
        if m_run:
            key_ind = ind + (len(m_run.group(1).expandtabs(2)) if m_run.group(1) else 0)
            run_rest = m_run.group(2).strip()
            if run_rest not in ("", "|", "|-", "|+", ">", ">-", ">+") and re.search(
                r"\bgh\s+release\s+create\b", run_rest
            ):
                return True
            j = idx + 1
            while j < n:
                rln = clean_lines[j]
                if not rln.strip():
                    j += 1
                    continue
                r_ind = len(rln[: len(rln) - len(rln.lstrip())].expandtabs(2))
                if r_ind <= key_ind:
                    break
                if re.search(r"\bgh\s+release\s+create\b", rln):
                    return True
                j += 1
        idx += 1

    if "tauri-apps/tauri-action" in wclean:
        for fm in re.finditer(r"\{[^{}]*tauri-apps/tauri-action[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", wclean, re.S):
            wm = re.search(r"(?:with|'with'|\"with\")\s*:\s*\{([^{}]*)\}", fm.group(0), re.S)
            if wm and _flow_map_has_nonempty_key(wm.group(1), "releaseName"):
                return True
        idx = 0
        while idx < n:
            ln = clean_lines[idx]
            if not ln.strip():
                idx += 1
                continue
            ind = len(ln[: len(ln) - len(ln.lstrip())].expandtabs(2))
            stripped = ln.lstrip()
            if stripped == "-" or stripped.startswith(("- ", "-\t")):
                step_lines: List[Tuple[int, str]] = []
                first_after = stripped[1:]
                first_pad = len(first_after) - len(first_after.lstrip())
                first_txt = first_after.lstrip()
                if first_txt:
                    step_lines.append((ind + 1 + len(first_after[:first_pad].expandtabs(2)), first_txt))
                j = idx + 1
                while j < n:
                    sln = clean_lines[j]
                    if not sln.strip():
                        j += 1
                        continue
                    s_ind = len(sln[: len(sln) - len(sln.lstrip())].expandtabs(2))
                    if s_ind <= ind:
                        break
                    step_lines.append((s_ind, sln.strip()))
                    j += 1
                if step_lines:
                    key_ind = step_lines[0][0]
                    is_tauri = False
                    has_rel_name = False
                    k = 0
                    while k < len(step_lines):
                        k_ind, k_txt = step_lines[k]
                        if k_ind == key_ind:
                            mu = re.match(r"""^(?:uses|'uses'|"uses")\s*:(.*)$""", k_txt)
                            if mu and "tauri-apps/tauri-action" in mu.group(1):
                                is_tauri = True
                            mw = re.match(r"""^(?:with|'with'|"with")\s*:(.*)$""", k_txt)
                            if mw:
                                w_rest = mw.group(1).strip()
                                if w_rest.startswith("{"):
                                    raw_w = [w_rest] + [x[1] for x in step_lines[k + 1 :] if x[0] > key_ind]
                                    w_inner, _ = _consume_balanced_yaml_flow(raw_w, 0, w_rest, "{", "}")
                                    if w_inner is not None and _flow_map_has_nonempty_key(w_inner, "releaseName"):
                                        has_rel_name = True
                                elif not w_rest:
                                    w_child_ind: Optional[int] = None
                                    wk = k + 1
                                    while wk < len(step_lines) and step_lines[wk][0] > key_ind:
                                        wc_ind, wc_txt = step_lines[wk]
                                        if w_child_ind is None:
                                            if wc_txt.startswith("{"):
                                                raw_w2 = [x[1] for x in step_lines[wk:] if x[0] > key_ind]
                                                w_in2, _ = _consume_balanced_yaml_flow(raw_w2, 0, wc_txt, "{", "}")
                                                if w_in2 is not None and _flow_map_has_nonempty_key(w_in2, "releaseName"):
                                                    has_rel_name = True
                                                break
                                            w_child_ind = wc_ind
                                        if wc_ind == w_child_ind:
                                            mrn = re.match(
                                                r"""^(?:releaseName|'releaseName'|"releaseName")\s*:(.*)$""",
                                                wc_txt,
                                            )
                                            if mrn:
                                                rn_rest = mrn.group(1).strip()
                                                if rn_rest in ("|", "|-", "|+", ">", ">-", ">+"):
                                                    if wk + 1 < len(step_lines) and step_lines[wk + 1][0] > w_child_ind:
                                                        has_rel_name = True
                                                elif rn_rest not in ("", "~", "null"):
                                                    rn_v = _strip_yaml_inline_comment_and_quotes(rn_rest)
                                                    if rn_v and rn_v not in ("~", "null"):
                                                        has_rel_name = True
                                        wk += 1
                        k += 1
                    if is_tauri and has_rel_name:
                        return True
                idx = j
                continue
            idx += 1
    return False


def workflow_creates_semver_release(
    wtxt: str,
    target_tags: Optional[Tuple[str, ...]] = None,
) -> bool:
    clean_lines = [_strip_yaml_line_comment(ln) for ln in wtxt.splitlines() if not ln.lstrip().startswith("#")]
    if not _wf_has_release_creator(clean_lines):
        return False

    can_run_on_tags, unrestricted_push, saw_tags, saw_ignore, tag_pats, ignore_pats = _extract_on_push_tag_filters(
        clean_lines
    )
    if not can_run_on_tags:
        return False
    if unrestricted_push:
        return True
    if not saw_tags and not saw_ignore:
        return False

    def _norm_caller_tag(t: str) -> str:
        return t[10:] if t.startswith("refs/tags/") else t

    if target_tags is None:
        probe_list = [
            "v0.1.0",
            "v0.1.0-alpha.1",
            "v0.1.0-beta.1",
            "v0.1.0-rc.1",
            "v1.0.0",
            "v1.0.0-alpha.1",
            "v1.0.0-beta.1",
            "v1.0.0-rc.1",
            "v2.0.0",
            "v2.0.0-alpha.1",
            "v2.0.0-beta.1",
            "v2.0.0-rc.1",
            "v3.0.0",
        ]
        seen_nums: List[int] = []
        for raw_pat in tag_pats + ignore_pats:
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
            for d_str in re.findall(r"\d+", raw_pat):
                try:
                    num = int(d_str)
                except ValueError:
                    continue
                if 0 <= num <= 9999 and num not in seen_nums:
                    seen_nums.append(num)
                    if len(seen_nums) >= 12:
                        break
        for num in seen_nums:
            for cand in (
                f"v{num}.0.0",
                f"v{num}.0.0-alpha.1",
                f"v{num}.0.0-beta.1",
                f"v{num}.0.0-rc.1",
                f"v{num + 1}.0.0",
            ):
                if cand not in probe_list:
                    probe_list.append(cand)
        effective_tags: Tuple[str, ...] = tuple(probe_list)
    else:
        effective_tags = tuple(_norm_caller_tag(t) for t in target_tags if t)

    for t in effective_tags:
        if saw_tags:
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
        if matched and any(_gh_ref_pattern_match(t, ig) for ig in ignore_pats if ig):
            matched = False
        if matched:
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


def extract_existing_gate5_block(wf_text: str) -> Optional[str]:
    parts = re.split(
        r"(?=(?:^      #[^\n]*\n)*^      - (?:name|uses|run|id): )",
        wf_text,
        flags=re.M,
    )
    last_gov_idx = -1
    for idx, part in enumerate(parts):
        if re.search(r"^      - name: Gate (?:0|1|2|3|4|4b)\b", part, flags=re.M):
            last_gov_idx = idx
    if last_gov_idx == -1 or last_gov_idx + 1 >= len(parts):
        return None
    tail = "".join(parts[last_gov_idx + 1 :]).rstrip() + "\n"
    if "Gate 5" not in tail or re.search(r"<Initializer Agent [^>\n]*>", tail):
        return None
    return tail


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
    if claude_plugins_dir.is_dir():
        try:
            entries = " ".join(p.name.lower() for p in claude_plugins_dir.rglob("*") if p.is_dir())
            has_sp = has_sp or ("superpowers" in entries)
            has_ce = has_ce or ("compound-engineering" in entries)
        except OSError:
            pass
    return {
        "superpowers": has_sp,
        "compound_engineering": has_ce,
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
        "pyproject.toml",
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
    if has_symlink_dir_escape(target_root, lpr_path):
        installed_ver = "legacy-installed"
        existing_verify_cmd_err = f"Refusing to traverse symlinked directory escaping target root for {lpr_path}"
    elif lpr_path.is_symlink():
        installed_ver = "legacy-installed"
        existing_verify_cmd_err = f"Refusing to read symlinked {lpr_path}"
    elif lpr_path.is_file():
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
                if should_preserve_peer_cmd(val_lpr_p) and (
                    "\x00" in raw_lpr_p or "\r" in raw_lpr_p or "\n" in raw_lpr_p or not _LPR_PEER_LINE_RE.fullmatch(raw_lpr_p)
                ):
                    existing_peer_cmd_err = "DEFAULT_PEER_CMD is non-canonical or contains unescaped shell expansions"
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
    if has_symlink_dir_escape(target_root, rpf_path):
        existing_release_build_cmd_err = f"Refusing to traverse symlinked directory escaping target root for {rpf_path}"
        existing_release_asset_publisher_err = existing_release_build_cmd_err
    elif rpf_path.is_symlink():
        existing_release_build_cmd_err = f"Refusing to read symlinked {rpf_path}"
        existing_release_asset_publisher_err = f"Refusing to read symlinked {rpf_path}"
    elif rpf_path.is_file():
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
            elif raw_rpf_p is not None and should_preserve_peer_cmd(val_rpf_p) and (
                "\x00" in raw_rpf_p or "\r" in raw_rpf_p or "\n" in raw_rpf_p or not _RPF_PEER_LINE_RE.fullmatch(raw_rpf_p)
            ):
                rpf_peer_cmd_err = "DEFAULT_PEER_CMD in release-preflight.sh is non-canonical or contains unescaped shell expansions"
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
            if workflow_creates_semver_release(wtxt, target_tags=probe_arg):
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

    combined_peer_err = existing_peer_cmd_err or rpf_peer_cmd_err
    return {
        "target_root": str(target_root),
        "is_git_repo": is_git,
        "is_linked_worktree": detect_is_linked_worktree(target_root, is_git),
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
        "release_distribution": {
            "inspected_tag": norm_tag,
            "ci_creates_release": ci_creates_rel,
            "existing_asset_publisher": existing_pub,
            "effective_asset_publisher": eff_pub,
            "asset_publisher_source": pub_source,
            "local_asset_upload_allowed": (eff_pub == "local-explicit"),
        },
        "host_tools": detect_host_tools() if include_host_probes else {},
        "host_plugins": detect_host_plugins() if include_host_probes else {},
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


def preflight_write_destination(target_root: pathlib.Path, path: pathlib.Path) -> None:
    ensure_no_symlink_dir_escape(target_root, path)
    rel = path.relative_to(target_root)
    cur = target_root
    for part in rel.parts[:-1]:
        cur = cur / part
        if cur.is_symlink():
            if not cur.is_dir():
                raise NotADirectoryError(f"Parent path component is not a directory: {cur}")
        elif cur.exists() and not cur.is_dir():
            raise NotADirectoryError(f"Parent path component is not a directory: {cur}")
    was_symlink = path.is_symlink()
    if not was_symlink and path.exists() and path.is_dir():
        raise IsADirectoryError(f"Expected file path but found directory: {path}")


def write_or_record(
    target_root: pathlib.Path,
    path: pathlib.Path,
    content: str,
    executable: bool,
    dry_run: bool,
    actions: List[Dict[str, str]],
) -> None:
    preflight_write_destination(target_root, path)
    was_symlink = path.is_symlink()
    existed = was_symlink or path.is_file()
    new_bytes = content.encode("utf-8")
    if not was_symlink and path.is_file():
        old_bytes = path.read_bytes()
        if old_bytes == new_bytes:
            if executable and not dry_run:
                mode = path.stat().st_mode
                path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            actions.append({"file": str(path), "status": "unchanged"})
            return
    if not dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
        if was_symlink:
            path.unlink()
        path.write_bytes(new_bytes)
        if executable:
            mode = path.stat().st_mode
            path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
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
                if et in ("-u", "--unset", "-C", "--chdir", "-S", "--split-string"):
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
    for flag_lbl, flag_val in (
        ("--verify-cmd", args.verify_cmd),
        ("--full-verify-cmd", args.full_verify_cmd),
        ("--release-build-cmd", args.release_build_cmd),
        ("--gate5-cmd", args.gate5_cmd),
    ):
        if flag_val is not None:
            if not str(flag_val).strip():
                raise ValueError(f"{flag_lbl} cannot be empty or whitespace-only")
            validate_bash_command_syntax(str(flag_val), flag_lbl)

    explicit_asset_publisher: Optional[str] = None
    if args.release_asset_publisher is not None:
        explicit_asset_publisher = normalize_release_asset_publisher(str(args.release_asset_publisher))

    info = inspect_target(args.target, args.flavor, include_host_probes=False)
    target_root = pathlib.Path(str(info["target_root"]))
    if (
        (target_root / CLI_PLAYBOOK_NAME).is_file()
        and (target_root / ORCA_PLAYBOOK_NAME).is_file()
        and (target_root / "scripts" / "yh-wf.py").is_file()
        and (target_root / "scripts" / "verify-playbooks.py").is_file()
    ):
        raise ValueError(
            f"Refusing to run 'apply' on the yh-project-workflow source repository itself ({target_root}). "
            "Pass --target /path/to/your-project."
        )
    flavor = str(info["flavor"])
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

    actions: List[Dict[str, str]] = []
    pending_writes: List[Tuple[pathlib.Path, str, bool]] = []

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
                lambda _: f'verify = "{escape_toml_basic_string(full_verify_cmd)}"',
                sec23,
            )
            record(ws_cfg_path, rendered_wt)
    else:
        ws_cfg_path = target_root / "orca.yaml"
        ensure_no_symlink_dir_escape(target_root, ws_cfg_path)
        if not ws_cfg_path.is_symlink() and ws_cfg_path.is_file() and not args.overwrite_workspace_config:
            actions.append({"file": str(ws_cfg_path), "status": "preserved"})
        else:
            record(ws_cfg_path, sec23)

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
        rpf_rendered = replace_bash_assignment(rpf_rendered, "DEFAULT_PEER_CMD", raw_rp_line)

    rendered_digest, _, rendered_norm_err = _normalize_canonical_rpf(rpf_rendered)
    if rendered_norm_err or rendered_digest not in _get_known_rpf_template_hashes(bundle_root):
        raise ValueError(
            f"Rendered {rpf_path} failed canonical template verification ({rendered_norm_err or 'digest mismatch'})"
        )
    record(rpf_path, rpf_rendered, executable=True)

    # 3.2 /ship-stack & 3.3 /ship-release & 3.4 REVIEW.md
    ship_stack_md = extract_fenced_blocks_in_section(pb_text, r"^#### 3\.2 ")[0]
    record(target_root / ".agents" / "skills" / "ship-stack" / "SKILL.md", ship_stack_md)
    record(target_root / ".claude" / "commands" / "ship-stack.md", ship_stack_md)

    ship_release_md = extract_fenced_blocks_in_section(pb_text, r"^#### 3\.3 ")[0]
    record(target_root / ".agents" / "skills" / "ship-release" / "SKILL.md", ship_release_md)
    record(target_root / ".claude" / "commands" / "ship-release.md", ship_release_md)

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

    # 4.2 .github/workflows/agent-pr-gate.yml (preserve custom Gate 5 block on hot-upgrade)
    wf_tpl = extract_fenced_blocks_in_section(pb_text, r"^#### 4\.2 ")[0]
    wf_path = target_root / ".github" / "workflows" / "agent-pr-gate.yml"
    ensure_no_symlink_dir_escape(target_root, wf_path)
    existing_g5: Optional[str] = None
    if not wf_path.is_symlink() and wf_path.is_file():
        existing_g5 = extract_existing_gate5_block(wf_path.read_text(encoding="utf-8", errors="replace"))

    if args.gate5_cmd is not None:
        indented_lines = format_yaml_run_lines(str(args.gate5_cmd))
        g5_replacement = (
            "      - name: Gate 5 — Project Build, Lint and Automated Tests\n"
            "        env:\n"
            "          BASE_SHA: ${{ steps.shas.outputs.base }}\n"
            "          HEAD_SHA: ${{ steps.shas.outputs.head }}\n"
            "        run: |\n"
            f"{indented_lines}\n"
        )
    elif existing_g5:
        g5_replacement = existing_g5
    else:
        indented_default = format_yaml_run_lines(full_verify_cmd)
        g5_replacement = (
            "      - name: Gate 5 — Project Build, Lint and Automated Tests\n"
            "        env:\n"
            "          BASE_SHA: ${{ steps.shas.outputs.base }}\n"
            "          HEAD_SHA: ${{ steps.shas.outputs.head }}\n"
            "        run: |\n"
            f"{indented_default}\n"
        )

    wf_rendered = re.sub(
        r"      - name: Gate 5 — Project Build, Lint and Automated Tests\n.*?\Z",
        lambda _: g5_replacement,
        wf_tpl,
        flags=re.S,
    )
    record(wf_path, wf_rendered)

    # Preflight all destinations (both dry-run and real apply) before mutating git config or disk
    for dst, _, _ in pending_writes:
        preflight_write_destination(target_root, dst)

    if args.dry_run:
        for dst, text_content, executable in pending_writes:
            write_or_record(target_root, dst, text_content, executable, True, actions)
    else:
        git_cfg_pairs = (
            ("rerere.enabled", "true"),
            ("rerere.autoupdate", "false"),
            ("core.quotepath", "false"),
        )
        created_dirs: List[pathlib.Path] = []
        staged_temps: List[pathlib.Path] = []
        swapped_files: List[Tuple[pathlib.Path, Optional[pathlib.Path]]] = []
        chmod_applied: List[Tuple[pathlib.Path, int]] = []
        git_cfg_path: Optional[pathlib.Path] = None
        git_cfg_bak: Optional[pathlib.Path] = None
        git_cfg_existed = False
        git_cfg_mutated = False
        pid_tag = os.getpid()
        try:
            write_plan: List[Tuple[pathlib.Path, str, Optional[pathlib.Path], bool, Optional[Tuple[int, int]]]] = []
            for idx, (dst, text_content, executable) in enumerate(pending_writes):
                was_symlink = dst.is_symlink()
                existed = was_symlink or dst.is_file()
                new_bytes = text_content.encode("utf-8")
                preserved_mode: Optional[int] = None
                if not was_symlink and dst.is_file():
                    old_mode = stat.S_IMODE(dst.stat().st_mode)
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

                tmp_new = dst.parent / f".yh-wf-new-{pid_tag}-{idx}-{dst.name}"
                if tmp_new.is_symlink() or tmp_new.exists():
                    tmp_new.unlink()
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

            git_to_apply: List[Tuple[str, str]] = []
            if args.git_config and bool(info["is_git_repo"]):
                for gk, gv in git_cfg_pairs:
                    grc_all, gout_all = run_git(target_root, ["config", "--local", "--get-all", gk])
                    if grc_all != 0 or gout_all.splitlines() != [gv]:
                        git_to_apply.append((gk, gv))
                if git_to_apply:
                    rc_gp, gp_out = run_git(target_root, ["rev-parse", "--git-path", "config"])
                    if rc_gp != 0 or not gp_out:
                        raise RuntimeError("Failed to resolve local .git/config path")
                    raw_gp = pathlib.Path(gp_out)
                    git_cfg_path = raw_gp if raw_gp.is_absolute() else (target_root / raw_gp)
                    git_cfg_existed = git_cfg_path.is_symlink() or git_cfg_path.is_file()
                    if git_cfg_path.is_symlink():
                        raise ValueError(f"Refusing to modify symlinked git config: {git_cfg_path}")
                    if git_cfg_existed:
                        git_cfg_bak = git_cfg_path.parent / f".yh-wf-gitcfg-bak-{pid_tag}"
                        if git_cfg_bak.is_symlink() or git_cfg_bak.exists():
                            git_cfg_bak.unlink()
                        cfg_bytes = git_cfg_path.read_bytes()
                        cfg_mode = stat.S_IMODE(git_cfg_path.stat().st_mode)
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
                if existed and (dst.is_symlink() or dst.exists()):
                    bak_p = dst.parent / f".yh-wf-bak-{pid_tag}-{idx}-{dst.name}"
                    if bak_p.is_symlink() or bak_p.exists():
                        bak_p.unlink()
                    swapped_files.append((dst, bak_p))
                    os.replace(dst, bak_p)
                else:
                    swapped_files.append((dst, None))
                os.replace(tmp_new, dst)
                if tmp_new in staged_temps:
                    staged_temps.remove(tmp_new)
                actions.append({"file": str(dst), "status": status_str})

            if git_to_apply:
                git_cfg_mutated = True
                for gk, gv in git_to_apply:
                    grc_set, _ = run_git(target_root, ["config", "--local", gk, gv])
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
            for s_dst, s_bak in reversed(swapped_files):
                try:
                    if s_bak is not None:
                        if s_bak.is_symlink() or s_bak.exists():
                            os.replace(s_bak, s_dst)
                    elif s_dst.is_symlink() or s_dst.exists():
                        s_dst.unlink()
                except OSError as rb_err:
                    rollback_errors.append(f"file rollback ({s_dst}): {rb_err}")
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
            for _, s_bak in swapped_files:
                if s_bak is not None:
                    try:
                        s_bak.unlink()
                    except OSError:
                        pass
            if git_cfg_bak is not None:
                try:
                    if git_cfg_bak.exists():
                        git_cfg_bak.unlink()
                except OSError:
                    pass

    warnings: List[str] = []
    if not formatted_owners:
        warnings.append(
            "GitHub owner could not be inferred; CODEOWNERS entries were written as comments. "
            "Re-run with --owner <github_username> once the remote owner is known."
        )

    return {
        "target_root": str(target_root),
        "flavor": flavor,
        "playbook_version": info["target_playbook_version"],
        "mode": info["mode"],
        "owner": owner_display,
        "verify_cmd": verify_cmd,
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
    if cfg_file.is_symlink():
        raise ValueError(f"Refusing to read or write symlinked reviewer config: {cfg_file}")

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
        cfg_file.write_bytes(("\n".join(out_lines) + "\n").encode("utf-8"))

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
    p_app.add_argument("--full-verify-cmd", default=None, help="Override full verify command in wt.toml / Gate 5")
    p_app.add_argument("--release-build-cmd", default=None, help="Override release build command in release-preflight.sh")
    p_app.add_argument(
        "--release-asset-publisher",
        default=None,
        help="Asset distribution publisher policy in release-preflight.sh (external-deploy|ci-workflow|local-explicit|source-only|clear; preserved on hot-upgrade when omitted)",
    )
    p_app.add_argument("--gate5-cmd", default=None, help="Override Gate 5 script body in agent-pr-gate.yml")
    p_app.add_argument("--overwrite-workspace-config", action="store_true", help="Overwrite existing wt.toml / orca.yaml")
    p_app.add_argument("--overwrite-release-yml", action="store_true", help="Overwrite existing .github/release.yml")
    p_app.add_argument("--git-config", action="store_true", help="Apply Stage 2.1 git rerere & quotepath config")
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
