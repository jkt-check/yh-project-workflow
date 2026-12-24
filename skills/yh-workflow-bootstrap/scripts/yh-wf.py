#!/usr/bin/env python3
"""Deterministic inspector, compiler, and lossless hot-upgrader for yh-project-workflow.

Single source of truth: compiles governance scripts, skills, playbooks, and CI gates
directly from MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md (Pure-CLI v3.3) or
ORCA_FLEET_GOVERNANCE_PLAYBOOK.md (Orca Fleet v2.3). Zero third-party dependencies
(Python 3.9+ stdlib only) and zero MCP runtime overhead.
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
from typing import Dict, List, Optional, Tuple

CLI_PLAYBOOK_NAME = "MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md"
ORCA_PLAYBOOK_NAME = "ORCA_FLEET_GOVERNANCE_PLAYBOOK.md"
PLACEHOLDER_OWNER = "YOUR_GITHUB_USERNAME"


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


def detect_package_manager(target_root: pathlib.Path) -> str:
    if (target_root / "pnpm-lock.yaml").is_file():
        return "pnpm"
    if (target_root / "bun.lock").is_file() or (target_root / "bun.lockb").is_file():
        return "bun"
    if (target_root / "yarn.lock").is_file():
        return "yarn"
    return "npm"


def infer_project_commands(target_root: pathlib.Path) -> Tuple[str, str]:
    verify_parts: List[str] = []
    build_parts: List[str] = []

    pkg_json = target_root / "package.json"
    has_tauri = (target_root / "src-tauri" / "Cargo.toml").is_file()
    if pkg_json.is_file():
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
    elif (target_root / "Cargo.toml").is_file():
        verify_parts.append("cargo test")
        build_parts.append("cargo build --release")

    if (target_root / "go.mod").is_file():
        verify_parts.append("go test ./...")
        build_parts.append("go build ./...")

    if (target_root / "pyproject.toml").is_file() and not verify_parts:
        if (target_root / "uv.lock").is_file():
            verify_parts.append("uv run pytest")
        elif (target_root / "poetry.lock").is_file():
            verify_parts.append("poetry run pytest")
        else:
            verify_parts.append("pytest")

    makefile = target_root / "Makefile"
    if not verify_parts and makefile.is_file():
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


def extract_bash_assignment(script_text: str, var_name: str) -> Tuple[Optional[str], Optional[str]]:
    pat = re.compile(
        r"^("
        + re.escape(var_name)
        + r"""=(?:"((?:\\.|[^"\\])*)"|'([^']*)'|([^\s"'#]*)))(?:[ \t]+#[^\n]*)?[ \t]*$""",
        re.M,
    )
    m = pat.search(script_text)
    if not m:
        return None, None
    raw_assign = m.group(1)
    if m.group(2) is not None:
        val = unescape_bash_double_quoted(m.group(2))
    elif m.group(3) is not None:
        val = m.group(3)
    else:
        val = m.group(4) or ""
    if "<Initializer Agent" in val:
        return None, None
    return raw_assign, val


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
    if "\n" in val or "\r" in val:
        raise ValueError("Single-line shell command variable cannot contain newline characters")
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
    if "Gate 5" not in tail or "<Initializer Agent" in tail:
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
    for tool in ("git", "gh", "wt", "claude", "codex", "gemini", "agy"):
        found[tool] = shutil.which(tool, path=search_path) is not None

    has_gh_stack = shutil.which("gh-stack", path=search_path) is not None
    if not has_gh_stack:
        gh_bin = shutil.which("gh", path=search_path)
        if gh_bin:
            try:
                r = subprocess.run(
                    [gh_bin, "extension", "list"],
                    text=True,
                    capture_output=True,
                    check=False,
                )
                has_gh_stack = bool(re.search(r"\bgh-stack\b", r.stdout))
            except OSError:
                has_gh_stack = False
    found["gh-stack"] = has_gh_stack
    return found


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
        if (target_root / rel).is_file():
            manifests.append(rel)
    tauri_dir = target_root / "src-tauri"
    if tauri_dir.is_dir():
        for p in sorted(tauri_dir.glob("tauri.*.conf.json")):
            rel_p = f"src-tauri/{p.name}"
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


def inspect_target(target: str, flavor_arg: str) -> Dict[str, object]:
    bundle_root = resolve_bundle_root()
    target_root, is_git = resolve_target_root(target)

    resolved_flavor = flavor_arg
    if resolved_flavor == "auto":
        resolved_flavor = "orca" if (target_root / "orca.yaml").is_file() else "cli"

    pb_path = bundle_root / (ORCA_PLAYBOOK_NAME if resolved_flavor == "orca" else CLI_PLAYBOOK_NAME)
    pb_text = pb_path.read_text(encoding="utf-8")
    target_pb_ver = parse_playbook_version(pb_text)

    remote_owner, repo_name = detect_github_remote(target_root, is_git)
    co_path = target_root / ".github" / "CODEOWNERS"
    co_owner = ""
    if co_path.is_file():
        co_owner = detect_existing_codeowners_owner(co_path.read_text(encoding="utf-8", errors="replace"))
    # Prefer existing governance CODEOWNERS owner (e.g. @org/team) over bare org remote handle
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
    existing_peer_cmd: Optional[str] = None
    if lpr_path.is_file():
        lpr_txt = lpr_path.read_text(encoding="utf-8", errors="replace")
        vm = re.search(r"local-peer-review\.sh.*?\(([^()\n]+)\)", lpr_txt)
        installed_ver = vm.group(1).strip() if vm else "legacy-installed"
        _, existing_verify_cmd = extract_bash_assignment(lpr_txt, "DEFAULT_VERIFY_CMD")
        _, existing_peer_cmd = extract_bash_assignment(lpr_txt, "DEFAULT_PEER_CMD")

    existing_release_build_cmd: Optional[str] = None
    if rpf_path.is_file():
        rpf_txt = rpf_path.read_text(encoding="utf-8", errors="replace")
        _, existing_release_build_cmd = extract_bash_assignment(rpf_txt, "DEFAULT_RELEASE_BUILD_CMD")

    existing_gate5_block: Optional[str] = None
    if gate_path.is_file():
        existing_gate5_block = extract_existing_gate5_block(
            gate_path.read_text(encoding="utf-8", errors="replace")
        )

    if lpr_path.is_file():
        mode = "hot-upgrade"
    elif is_git and rc_hd == 0:
        mode = "legacy"
    else:
        mode = "fresh"

    raw_suggested_verify, raw_suggested_rb = infer_project_commands(target_root)
    suggested_verify = raw_suggested_verify or "true"
    suggested_release_build = raw_suggested_rb or "true"

    agents_path = target_root / "AGENTS.md"
    claude_path = target_root / "CLAUDE.md"
    agents_txt = agents_path.read_text(encoding="utf-8", errors="replace") if agents_path.is_file() else ""
    has_solutions_3 = all(
        k in agents_txt for k in ("docs/solutions/", "problem_type", "module", "tags")
    )
    has_hardcoded_ver = bool(
        re.search(r"(当前版本|current\s+version)\s*[:：]\s*v?\d+\.\d+\.\d+", agents_txt, re.I)
    )

    ci_release_files: List[str] = []
    wf_dir = target_root / ".github" / "workflows"
    if wf_dir.is_dir():
        for wf in sorted(wf_dir.glob("*.y*ml")):
            if wf.name == "agent-pr-gate.yml":
                continue
            wtxt = wf.read_text(encoding="utf-8", errors="replace")
            if any(
                k in wtxt
                for k in ("softprops/action-gh-release", "gh release create", "tauri-apps/tauri-action")
            ):
                ci_release_files.append(f".github/workflows/{wf.name}")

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
            "existing_peer_cmd": existing_peer_cmd,
            "existing_release_build_cmd": existing_release_build_cmd,
            "has_existing_gate5_block": existing_gate5_block is not None,
            "inferred_verify_cmd": raw_suggested_verify,
            "inferred_release_build_cmd": raw_suggested_rb,
            "suggested_verify_cmd": suggested_verify,
            "suggested_release_build_cmd": suggested_release_build,
            "effective_verify_cmd": existing_verify_cmd or suggested_verify,
            "effective_release_build_cmd": existing_release_build_cmd or suggested_release_build,
        },
        "governance_files": {
            "exists_agents_md": agents_path.is_file(),
            "agents_md_lines": len(agents_txt.splitlines()) if agents_txt else 0,
            "agents_has_solutions_3_elements": has_solutions_3,
            "agents_has_hardcoded_version": has_hardcoded_ver,
            "exists_claude_md": claude_path.is_file(),
            "exists_project_context": (target_root / "docs" / "PROJECT_CONTEXT.md").is_file(),
            "exists_golden_journeys": (target_root / "docs" / "GOLDEN_JOURNEYS.md").is_file(),
            "exists_contract_paths": (target_root / ".contract-paths").is_file(),
            "exists_wt_toml": (target_root / ".config" / "wt.toml").is_file(),
            "exists_orca_yaml": (target_root / "orca.yaml").is_file(),
            "exists_codeowners": co_path.is_file(),
        },
        "version_manifests": detect_version_manifests(target_root),
        "ci_creates_release": len(ci_release_files) > 0,
        "ci_release_workflows": ci_release_files,
        "host_tools": detect_host_tools(),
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
                    f"Refusing to write through symlinked directory escaping target root: {cur} -> {resolved_dir}"
                )
            if not cur.exists():
                raise ValueError(f"Refusing to traverse broken symlink directory: {cur}")


def write_or_record(
    target_root: pathlib.Path,
    path: pathlib.Path,
    content: str,
    executable: bool,
    dry_run: bool,
    actions: List[Dict[str, str]],
) -> None:
    ensure_no_symlink_dir_escape(target_root, path)
    was_symlink = path.is_symlink()
    if not was_symlink and path.exists() and path.is_dir():
        raise IsADirectoryError(f"Expected file path but found directory: {path}")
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


def validate_bash_command_syntax(cmd: str, label: str) -> None:
    if not cmd.strip():
        return
    bash_bin = shutil.which("bash") or "/bin/bash"
    clean_cmd = re.sub(r"\$\{\{[^}]+\}\}", "gh_expr_val", cmd)
    r = subprocess.run([bash_bin, "-n"], input=clean_cmd + "\n", text=True, capture_output=True, check=False)
    if r.returncode != 0:
        raise ValueError(f"Invalid Bash syntax in {label} ({cmd!r}): {r.stderr.strip()}")


def apply_playbook(args: argparse.Namespace) -> Dict[str, object]:
    for flag_lbl, flag_val in (
        ("--verify-cmd", args.verify_cmd),
        ("--full-verify-cmd", args.full_verify_cmd),
        ("--release-build-cmd", args.release_build_cmd),
        ("--gate5-cmd", args.gate5_cmd),
    ):
        if flag_val:
            validate_bash_command_syntax(str(flag_val), flag_lbl)

    info = inspect_target(args.target, args.flavor)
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

    verify_cmd = str(args.verify_cmd or existing_v or args.full_verify_cmd or inferred_v or "true")
    full_verify_cmd = str(args.full_verify_cmd or args.verify_cmd or existing_v or inferred_v or "true")
    if args.release_build_cmd:
        release_build_cmd = str(args.release_build_cmd)
    elif existing_rb:
        release_build_cmd = existing_rb
    elif (args.full_verify_cmd or args.verify_cmd) and not inferred_rb:
        release_build_cmd = full_verify_cmd
    else:
        release_build_cmd = inferred_rb or full_verify_cmd

    actions: List[Dict[str, str]] = []

    def record(dst: pathlib.Path, text_content: str, executable: bool = False) -> None:
        write_or_record(target_root, dst, text_content, executable, args.dry_run, actions)

    if args.git_config and bool(info["is_git_repo"]) and not args.dry_run:
        run_git(target_root, ["config", "rerere.enabled", "true"])
        run_git(target_root, ["config", "rerere.autoupdate", "true"])
        run_git(target_root, ["config", "core.quotepath", "false"])

    # 2.2 .worktreeinclude & .gitignore
    sec22 = extract_fenced_blocks_in_section(pb_text, r"^#### 2\.2 ")
    wti_path = target_root / ".worktreeinclude"
    wti_existing = wti_path.read_text(encoding="utf-8", errors="replace") if wti_path.is_file() else ""
    record(wti_path, merge_lines_idempotent(wti_existing, sec22[0]))

    gi_path = target_root / ".gitignore"
    gi_existing = gi_path.read_text(encoding="utf-8", errors="replace") if gi_path.is_file() else ""
    record(gi_path, merge_lines_idempotent(gi_existing, sec22[1]))

    # 2.3 Workspace isolation config (.config/wt.toml or orca.yaml)
    sec23 = extract_fenced_blocks_in_section(pb_text, r"^#### 2\.3 ")[0]
    if flavor == "cli":
        ws_cfg_path = target_root / ".config" / "wt.toml"
        if ws_cfg_path.is_file() and not args.overwrite_workspace_config:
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
        if ws_cfg_path.is_file() and not args.overwrite_workspace_config:
            actions.append({"file": str(ws_cfg_path), "status": "preserved"})
        else:
            record(ws_cfg_path, sec23)

    # 2.4 scripts/local-peer-review.sh (losslessly preserve existing DEFAULT_VERIFY_CMD & DEFAULT_PEER_CMD)
    lpr_tpl = extract_fenced_blocks_in_section(pb_text, r"^#### 2\.4 ")[0]
    lpr_path = target_root / "scripts" / "local-peer-review.sh"
    raw_v_line: Optional[str] = None
    raw_p_line: Optional[str] = None
    if lpr_path.is_file():
        old_lpr = lpr_path.read_text(encoding="utf-8", errors="replace")
        raw_v_line, _ = extract_bash_assignment(old_lpr, "DEFAULT_VERIFY_CMD")
        raw_p_line, _ = extract_bash_assignment(old_lpr, "DEFAULT_PEER_CMD")

    if args.verify_cmd or not raw_v_line:
        new_v_line = f'DEFAULT_VERIFY_CMD="{escape_bash_double_quoted(verify_cmd)}"'
    else:
        new_v_line = raw_v_line
    lpr_rendered = replace_bash_assignment(lpr_tpl, "DEFAULT_VERIFY_CMD", new_v_line)
    if raw_p_line:
        lpr_rendered = replace_bash_assignment(lpr_rendered, "DEFAULT_PEER_CMD", raw_p_line)
    record(lpr_path, lpr_rendered, executable=True)

    # 2.5 scripts/release-preflight.sh (losslessly preserve existing DEFAULT_RELEASE_BUILD_CMD & DEFAULT_PEER_CMD)
    rpf_tpl = extract_fenced_blocks_in_section(pb_text, r"^#### 2\.5 ")[0]
    rpf_path = target_root / "scripts" / "release-preflight.sh"
    raw_rb_line: Optional[str] = None
    raw_rp_line: Optional[str] = None
    if rpf_path.is_file():
        old_rpf = rpf_path.read_text(encoding="utf-8", errors="replace")
        raw_rb_line, _ = extract_bash_assignment(old_rpf, "DEFAULT_RELEASE_BUILD_CMD")
        raw_rp_line, _ = extract_bash_assignment(old_rpf, "DEFAULT_PEER_CMD")

    if args.release_build_cmd or not raw_rb_line:
        new_rb_line = f'DEFAULT_RELEASE_BUILD_CMD="{escape_bash_double_quoted(release_build_cmd)}"'
    else:
        new_rb_line = raw_rb_line
    rpf_rendered = replace_bash_assignment(rpf_tpl, "DEFAULT_RELEASE_BUILD_CMD", new_rb_line)
    if raw_rp_line:
        rpf_rendered = replace_bash_assignment(rpf_rendered, "DEFAULT_PEER_CMD", raw_rp_line)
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
    has_existing_solutions = sol_dir.is_dir() and any(p.is_file() for p in sol_dir.rglob("*"))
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
    if rel_yml_path.is_file() and not args.overwrite_release_yml:
        actions.append({"file": str(rel_yml_path), "status": "preserved"})
    else:
        record(rel_yml_path, sec41[1])

    co_path = target_root / ".github" / "CODEOWNERS"
    co_existing = co_path.read_text(encoding="utf-8", errors="replace") if co_path.is_file() else ""
    co_merged = merge_codeowners_idempotent(co_existing, sec41[2], formatted_owners)
    record(co_path, co_merged)

    # 4.2 .github/workflows/agent-pr-gate.yml (preserve custom Gate 5 block on hot-upgrade)
    wf_tpl = extract_fenced_blocks_in_section(pb_text, r"^#### 4\.2 ")[0]
    wf_path = target_root / ".github" / "workflows" / "agent-pr-gate.yml"
    existing_g5: Optional[str] = None
    if wf_path.is_file():
        existing_g5 = extract_existing_gate5_block(wf_path.read_text(encoding="utf-8", errors="replace"))

    if args.gate5_cmd:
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
        "dry_run": bool(args.dry_run),
        "warnings": warnings,
        "actions": actions,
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
        description="Deterministic inspector & compiler for yh-project-workflow (Pure-CLI v3.3 & Orca v2.3).",
    )
    sub = p.add_subparsers(dest="subcmd", required=True)

    p_ins = sub.add_parser("inspect", help="Stage 1 read-only inspection of a target repository")
    p_ins.add_argument("--target", default=".", help="Target repository path (default: current directory)")
    p_ins.add_argument("--flavor", choices=["auto", "cli", "orca"], default="auto")

    p_app = sub.add_parser("apply", help="Stage 2-4.2 deterministic installation / lossless hot-upgrade")
    p_app.add_argument("--target", default=".", help="Target repository path")
    p_app.add_argument("--flavor", choices=["auto", "cli", "orca"], default="auto")
    p_app.add_argument("--owner", default="", help="GitHub owner/org for CODEOWNERS (auto-detected if omitted)")
    p_app.add_argument("--verify-cmd", default="", help="Override fast verify command in local-peer-review.sh")
    p_app.add_argument("--full-verify-cmd", default="", help="Override full verify command in wt.toml / Gate 5")
    p_app.add_argument("--release-build-cmd", default="", help="Override release build command in release-preflight.sh")
    p_app.add_argument("--gate5-cmd", default="", help="Override Gate 5 script body in agent-pr-gate.yml")
    p_app.add_argument("--overwrite-workspace-config", action="store_true", help="Overwrite existing wt.toml / orca.yaml")
    p_app.add_argument("--overwrite-release-yml", action="store_true", help="Overwrite existing .github/release.yml")
    p_app.add_argument("--git-config", action="store_true", help="Apply Stage 2.1 git rerere & quotepath config")
    p_app.add_argument("--dry-run", action="store_true", help="Compute file changes without writing to disk")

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
    return "orca" if (target_root / "orca.yaml").is_file() else "cli"


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        bundle_root = resolve_bundle_root()
        if args.subcmd == "inspect":
            res = inspect_target(args.target, args.flavor)
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif args.subcmd == "apply":
            res = apply_playbook(args)
            print(json.dumps(res, ensure_ascii=False, indent=2))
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
    except (OSError, ValueError) as exc:
        sys.stderr.write(f"[ERROR] {exc}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
