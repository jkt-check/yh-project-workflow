#!/usr/bin/env python3
"""Zero-dependency static, structural, skill-packaging, privacy, and E2E compiler verifier for yh-project-workflow.

Compatible with Python 3.9+ and macOS / Linux /bin/bash 3.2+.
Run before every commit (automatically wired into .git/hooks/pre-commit and CI):
    python3 scripts/verify-playbooks.py
    python3 scripts/verify-playbooks.py --sync-bundle
"""
import argparse
import ast
import builtins
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from typing import Optional, Tuple

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
CLI_PB = REPO_ROOT / "MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md"
ORCA_PB = REPO_ROOT / "ORCA_FLEET_GOVERNANCE_PLAYBOOK.md"
YH_WF = REPO_ROOT / "scripts" / "yh-wf.py"
BUNDLE_DIR = REPO_ROOT / "skills" / "yh-workflow-bootstrap"
ICON_PNG = REPO_ROOT / "assets" / "icon.png"
BUILTIN_NAMES = set(dir(builtins))

CHECKS = 0


def check(cond: bool, msg: str) -> None:
    global CHECKS
    if not cond:
        sys.stderr.write(f"[FAIL] {msg}\n")
        sys.exit(1)
    CHECKS += 1


def sync_skill_bundle() -> None:
    ref_dir = BUNDLE_DIR / "references"
    scr_dir = BUNDLE_DIR / "scripts"
    ref_dir.mkdir(parents=True, exist_ok=True)
    scr_dir.mkdir(parents=True, exist_ok=True)
    YH_WF.chmod(0o755)
    shutil.copy2(CLI_PB, ref_dir / CLI_PB.name)
    shutil.copy2(ORCA_PB, ref_dir / ORCA_PB.name)
    shutil.copy2(YH_WF, scr_dir / YH_WF.name)
    (scr_dir / YH_WF.name).chmod(0o755)


def extract_fenced_after(text: str, heading_re: str, fence: str = "```") -> str:
    m = re.search(heading_re, text)
    check(m is not None, f"Heading not found: {heading_re}")
    assert m is not None
    s = text.find(fence, m.end())
    check(s != -1, f"Opening fence {fence} not found after {heading_re}")
    nl = text.find("\n", s)
    e = text.find("\n" + fence, nl)
    check(e != -1, f"Closing fence {fence} not found after {heading_re}")
    return text[nl + 1 : e] + "\n"


def extract_gate_script(text: str, gate_prefix: str, next_prefix: str) -> str:
    pat = re.compile(
        r"- name: " + re.escape(gate_prefix) + r".*?run: \|\n(.*?)\n\n      - name: " + re.escape(next_prefix),
        re.S,
    )
    m = pat.search(text)
    check(m is not None, f"Gate not found: {gate_prefix}")
    assert m is not None
    ded = [ln[10:] if ln.startswith("          ") else ln for ln in m.group(1).splitlines()]
    return "\n".join(ded) + "\n"


def verify_workflow_yaml_run_blocks(wf_text: str, label: str) -> None:
    bash_bin = shutil.which("bash") or "/bin/bash"
    expected_gates = [
        "Gate 0 —",
        "Gate 1 —",
        "Gate 2 —",
        "Gate 3 —",
        "Gate 4 —",
        "Gate 4b —",
        "Gate 5 —",
    ]
    last_pos = -1
    for gp in expected_gates:
        cnt = len(re.findall(r"^      - name: " + re.escape(gp), wf_text, re.M))
        check(cnt == 1, f"{label}: expected exactly 1 '{gp}' step, got {cnt}")
        pos = wf_text.find(f"      - name: {gp}")
        check(pos > last_pos, f"{label}: gate ordering broken at '{gp}'")
        last_pos = pos

    lines = wf_text.splitlines()
    run_idx = 0
    i = 0
    while i < len(lines):
        m_run = re.match(r"^(\s*)run:\s*\|\s*$", lines[i])
        if not m_run:
            i += 1
            continue
        run_idx += 1
        key_indent = len(m_run.group(1))
        i += 1
        block_lines = []
        while i < len(lines):
            ln = lines[i]
            if not ln.strip():
                block_lines.append("")
                i += 1
                continue
            cur_indent = len(ln) - len(ln.lstrip(" "))
            if cur_indent <= key_indent:
                break
            block_lines.append(ln)
            i += 1
        non_empty_indents = [len(x) - len(x.lstrip(" ")) for x in block_lines if x.strip()]
        check(len(non_empty_indents) > 0, f"{label}#run{run_idx}: empty run: | block")
        min_ind = min(non_empty_indents)
        ded = "\n".join(x[min_ind:] if len(x) >= min_ind else "" for x in block_lines) + "\n"
        clean_sh = re.sub(r"\$\{\{[^}]+\}\}", "gh_expr_val", ded)
        r = subprocess.run([bash_bin, "-n"], input=clean_sh, text=True, capture_output=True)
        check(r.returncode == 0, f"{label}#run{run_idx} failed bash -n: {r.stderr}")
    check(run_idx >= 8, f"{label}: expected >=8 run: | blocks, got {run_idx}")


def verify_python_ast_and_scopes(code: str, label: str) -> None:
    tree = ast.parse(code, filename=label)

    def collect_bindings(n, out_set: set) -> None:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out_set.add(n.name)
            return
        if isinstance(n, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp, ast.Lambda)):
            return
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            out_set.add(n.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for alias in n.names:
                out_set.add((alias.asname or alias.name).split(".")[0])
        elif isinstance(n, ast.ExceptHandler) and n.name:
            out_set.add(n.name)
        for ch in ast.iter_child_nodes(n):
            collect_bindings(ch, out_set)

    def walk_loads_expr(n, visible: set, lbl: str) -> None:
        if isinstance(n, ast.Lambda):
            l_args = {a.arg for a in (n.args.posonlyargs + n.args.args + n.args.kwonlyargs)}
            if n.args.vararg:
                l_args.add(n.args.vararg.arg)
            if n.args.kwarg:
                l_args.add(n.args.kwarg.arg)
            walk_loads_expr(n.body, visible | l_args, lbl)
            return
        if isinstance(n, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            comp_vars = set()
            for gen in n.generators:
                walk_loads_expr(gen.iter, visible | comp_vars, lbl)
                collect_bindings(gen.target, comp_vars)
                for ifc in gen.ifs:
                    walk_loads_expr(ifc, visible | comp_vars, lbl)
            for ch in ast.iter_child_nodes(n):
                if ch not in n.generators:
                    walk_loads_expr(ch, visible | comp_vars, lbl)
            return
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for d in n.decorator_list + n.args.defaults + [x for x in n.args.kw_defaults if x]:
                walk_loads_expr(d, visible, lbl)
            analyze_scope(n, visible, lbl)
            return
        if isinstance(n, ast.ClassDef):
            for b in n.bases + n.keywords + n.decorator_list:
                walk_loads_expr(b, visible, lbl)
            analyze_scope(n, visible, lbl)
            return
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            check(n.id in visible, f"{lbl}:{n.lineno}: undefined symbol '{n.id}'")
        for ch in ast.iter_child_nodes(n):
            walk_loads_expr(ch, visible, lbl)

    def analyze_scope(node, parent_bound: set, lbl: str) -> None:
        local_defs = set()
        for child in ast.iter_child_nodes(node):
            collect_bindings(child, local_defs)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for arg in (node.args.posonlyargs + node.args.args + node.args.kwonlyargs):
                local_defs.add(arg.arg)
            if node.args.vararg:
                local_defs.add(node.args.vararg.arg)
            if node.args.kwarg:
                local_defs.add(node.args.kwarg.arg)
        visible = parent_bound | local_defs | BUILTIN_NAMES | {"__file__", "__name__"}
        for ch in ast.iter_child_nodes(node):
            walk_loads_expr(ch, visible, lbl)

    analyze_scope(tree, set(), label)

    fn_nodes = {s.name: s for s in tree.body if isinstance(s, ast.FunctionDef)}
    seq_globals = set(BUILTIN_NAMES) | {"__file__", "__name__"}

    def walk_seq_stmts(stmts) -> None:
        for stmt in stmts:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                seq_globals.add(stmt.name)
                continue
            if isinstance(stmt, ast.With):
                for item in stmt.items:
                    if item.optional_vars:
                        collect_bindings(item.optional_vars, seq_globals)
                walk_seq_stmts(stmt.body)
                continue
            if isinstance(stmt, ast.For):
                collect_bindings(stmt.target, seq_globals)
                walk_seq_stmts(stmt.body)
                walk_seq_stmts(stmt.orelse)
                continue
            if isinstance(stmt, ast.If):
                walk_seq_stmts(stmt.body)
                walk_seq_stmts(stmt.orelse)
                continue
            if isinstance(stmt, ast.Try):
                walk_seq_stmts(stmt.body)
                for h in stmt.handlers:
                    if h.name:
                        seq_globals.add(h.name)
                    walk_seq_stmts(h.body)
                walk_seq_stmts(stmt.orelse)
                walk_seq_stmts(stmt.finalbody)
                continue
            for sub in ast.walk(stmt):
                if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name) and sub.func.id in fn_nodes:
                    fn_name = sub.func.id
                    check(fn_name in seq_globals, f"{label}:{sub.lineno}: call to '{fn_name}' before definition")
                    analyze_scope(fn_nodes[fn_name], seq_globals, f"{label}[call:{fn_name}@L{stmt.lineno}]")
            collect_bindings(stmt, seq_globals)

    walk_seq_stmts(tree.body)


def verify_single_playbook(path: pathlib.Path, expected_ver: str) -> list:
    raw = path.read_bytes()
    txt = raw.decode("utf-8")
    name = path.name
    check(expected_ver in txt.splitlines()[0], f"{name}: header missing version {expected_ver}")
    check("\ufffd" not in txt, f"{name}: contains U+FFFD replacement character")

    for bad_pat in (r"\+\s*TQ\s*\+", r"\{label\}", r"\{cfg_file\}", r"\\x27", r"chr\(39\)"):
        check(re.search(bad_pat, txt) is None, f"{name}: template residue matched {bad_pat}")

    py_blocks = [m.group(1) for m in re.finditer(r"python3 - [^\n]*<<'PY'\n(.*?)\n\s*PY", txt, re.S)]
    check(len(py_blocks) == 13, f"{name}: expected 13 embedded Python heredocs, got {len(py_blocks)}")
    for idx, pb in enumerate(py_blocks, 1):
        verify_python_ast_and_scopes(pb, f"{name}#py{idx}")

    bash_blocks = re.findall(r"```bash\n(.*?)\n```", txt, re.S)
    check(len(bash_blocks) >= 5, f"{name}: expected >=5 bash blocks, got {len(bash_blocks)}")
    for idx, bb in enumerate(bash_blocks, 1):
        clean_bb = re.sub(r"<[^>\n]+>", "placeholder_val", textwrap.dedent(bb))
        r = subprocess.run(["/bin/bash", "-n"], input=clean_bb, text=True, capture_output=True)
        check(r.returncode == 0, f"{name}#bash{idx} failed /bin/bash -n: {r.stderr}")

    for ga, gb in (
        ("Gate 0 —", "Gate 1 —"),
        ("Gate 1 —", "Gate 2 —"),
        ("Gate 2 —", "Gate 3 —"),
        ("Gate 3 —", "Gate 4 —"),
        ("Gate 4 —", "Gate 4b —"),
        ("Gate 4b —", "Gate 5 —"),
    ):
        g_script = extract_gate_script(txt, ga, gb)
        r = subprocess.run(["/bin/bash", "-n"], input=g_script, text=True, capture_output=True)
        check(r.returncode == 0, f"{name} {ga} failed /bin/bash -n: {r.stderr}")

    try:
        import tomllib  # type: ignore

        for idx, tb in enumerate(re.findall(r"\s*```toml\n(.*?)\n\s*```", txt, re.S), 1):
            tomllib.loads(textwrap.dedent(tb))
            check(True, f"{name}#toml{idx} parsed")
    except ImportError:
        pass

    agents_md = extract_fenced_after(txt, r"编译 `< 85 行` 根 `AGENTS\.md`", "~~~~").strip()
    check(len(agents_md.splitlines()) < 85, f"{name}: AGENTS.md exceeds 85 lines")
    check(
        all(k in agents_md for k in ("docs/solutions/", "problem_type", "module", "tags", "YAML frontmatter", "CONCEPTS.md")),
        f"{name}: AGENTS.md missing ce-compound 3-element discoverability or CONCEPTS.md guard",
    )

    ss = extract_fenced_after(txt, r"#### 3\.2 [^\n]+`/ship-stack`", "~~~~")
    step2, step5 = ss.split("3. **非交互提交正式 Open PR")[0], ss.split("5. **收尾")[1]
    check("/ce-compound mode:headless" in step2 and 'git -C "$_root" checkout -f HEAD' in step2, f"{name}: /ship-stack Step 2 missing headless compound + root-anchored guard")
    check("/ce-compound" not in step5, f"{name}: /ship-stack Step 5 must not invoke post-merge /ce-compound")

    print(
        f"[OK] {name} ({expected_ver}, {len(raw)} bytes, sha256={hashlib.sha256(raw).hexdigest()[:12]}...)"
    )
    return [b.replace('"orca.yaml"', '".config/wt.toml"') for b in py_blocks]


def verify_privacy_and_no_mcp() -> None:
    check(not (REPO_ROOT / ".mcp.json").exists(), ".mcp.json must not exist (MCP explicitly excluded)")
    check(not (REPO_ROOT / "mcp_config.json").exists(), "mcp_config.json must not exist (MCP explicitly excluded)")
    personal_pat = re.compile(
        r"(/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+/|C:\\Users\\[A-Za-z0-9._-]+|bogon\.host)",
        re.I,
    )
    for p in sorted(REPO_ROOT.rglob("*")):
        if ".git" in p.parts or "__pycache__" in p.parts or not p.is_file():
            continue
        if p.suffix in (".png", ".jpg", ".jpeg", ".webp", ".ico"):
            continue
        raw_bytes = p.read_bytes()
        rel_p = p.relative_to(REPO_ROOT)
        check(not raw_bytes.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM not allowed in {rel_p}")
        check(b"\r\n" not in raw_bytes, f"CRLF line endings not allowed in {rel_p}")
        check(len(raw_bytes) == 0 or raw_bytes.endswith(b"\n"), f"Missing POSIX trailing newline in {rel_p}")
        txt = raw_bytes.decode("utf-8", errors="replace")
        m = personal_pat.search(txt)
        check(m is None, f"Personal local path leaked in {rel_p}: {m.group(0) if m else ''}")

    if (REPO_ROOT / ".git").exists():
        for git_label, git_cmd in (
            ("Git staged index", ["git", "diff", "--cached"]),
            ("Git commit history", ["git", "log", "-p", "--all"]),
            (
                "Git tag metadata",
                ["git", "for-each-ref", "--format=%(refname) %(taggername) %(taggeremail) %(contents)", "refs/tags"],
            ),
        ):
            r_g = subprocess.run(git_cmd, cwd=str(REPO_ROOT), text=True, capture_output=True, check=False)
            if r_g.returncode == 0 and r_g.stdout:
                m_g = personal_pat.search(r_g.stdout)
                check(m_g is None, f"Personal path leaked in {git_label}: {m_g.group(0) if m_g else ''}")


def verify_png_icon() -> None:
    check(ICON_PNG.is_file(), "Missing assets/icon.png")
    raw = ICON_PNG.read_bytes()
    check(raw[:8] == b"\x89PNG\r\n\x1a\n", "assets/icon.png does not have a valid PNG header")
    check(len(raw) < 2 * 1024 * 1024, f"assets/icon.png exceeds 2 MB limit: {len(raw)} bytes")
    w = int.from_bytes(raw[16:20], "big")
    h = int.from_bytes(raw[20:24], "big")
    check(w == h and 512 <= w <= 2048, f"assets/icon.png must be square 512..2048px, got {w}x{h}")


def verify_plugin_and_skills() -> None:
    verify_png_icon()

    cp_dir = REPO_ROOT / ".claude-plugin"
    check(cp_dir.is_dir(), "Missing .claude-plugin directory")
    cp_files = sorted(p.name for p in cp_dir.iterdir())
    check(cp_files == ["marketplace.json", "plugin.json"], f".claude-plugin must only contain manifests, got {cp_files}")

    root_pj = json.loads((REPO_ROOT / "plugin.json").read_text(encoding="utf-8"))
    claude_pj = json.loads((cp_dir / "plugin.json").read_text(encoding="utf-8"))
    mp_j = json.loads((cp_dir / "marketplace.json").read_text(encoding="utf-8"))

    check(root_pj["name"] == "yh-project-workflow" == claude_pj["name"], "Plugin name mismatch across manifests")
    check(root_pj["version"] == claude_pj["version"] == mp_j["version"], "Plugin version mismatch across manifests")
    check("version" not in mp_j["plugins"][0], "marketplace.json plugins[0] must omit duplicate version when plugin.json defines version")
    check(root_pj.get("logo") == "assets/icon.png" and claude_pj.get("icon") == "assets/icon.png", "Icon path mismatch in manifests")

    bundled_wf = BUNDLE_DIR / "scripts" / "yh-wf.py"
    check(bundled_wf.is_file(), "Missing bundled skills/yh-workflow-bootstrap/scripts/yh-wf.py")
    check(os.access(YH_WF, os.X_OK) and os.access(bundled_wf, os.X_OK), "yh-wf.py must have executable permission (0755)")
    check(bundled_wf.read_bytes() == YH_WF.read_bytes(), "Bundled yh-wf.py out of sync with scripts/yh-wf.py (run --sync-bundle)")
    check((BUNDLE_DIR / "references" / CLI_PB.name).read_bytes() == CLI_PB.read_bytes(), "Bundled CLI playbook out of sync (run --sync-bundle)")
    check((BUNDLE_DIR / "references" / ORCA_PB.name).read_bytes() == ORCA_PB.read_bytes(), "Bundled Orca playbook out of sync (run --sync-bundle)")

    expected_skills = {"yh-workflow-bootstrap", "ship-stack", "ship-release"}
    skills_dir = REPO_ROOT / "skills"
    found_skills = {p.name for p in skills_dir.iterdir() if p.is_dir()}
    check(found_skills == expected_skills, f"Expected skills {expected_skills}, got {found_skills}")

    for sname in sorted(expected_skills):
        smd = skills_dir / sname / "SKILL.md"
        check(smd.is_file(), f"Missing {smd}")
        raw = smd.read_text(encoding="utf-8")
        check("\u2014" not in raw and "\u2013" not in raw, f"skills/{sname}/SKILL.md contains em-dash or en-dash")
        fm = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
        check(fm is not None, f"skills/{sname}/SKILL.md missing valid YAML frontmatter")
        assert fm is not None
        header, body = fm.group(1), fm.group(2)
        nm = re.search(r"^name:\s*(\S+)\s*$", header, re.M)
        dm = re.search(r"^description:\s*(.+)$", header, re.M)
        check(nm is not None and nm.group(1) == sname, f"skills/{sname}/SKILL.md frontmatter name mismatch")
        check(dm is not None and 20 <= len(dm.group(1).strip()) < 1024, f"skills/{sname}/SKILL.md description invalid length")
        body_lines = body.strip().splitlines()
        check(10 <= len(body_lines) < 500, f"skills/{sname}/SKILL.md body must be < 500 lines, got {len(body_lines)}")

        in_fence: Optional[Tuple[str, int]] = None
        prev_ln = ""
        for idx, ln in enumerate(body.splitlines(), 1):
            f_m = re.match(r"^\s*(`{3,}|~{3,})(.*)$", ln)
            if in_fence is None:
                if f_m:
                    in_fence = (f_m.group(1)[0], len(f_m.group(1)))
                    prev_ln = ln
                    continue
            else:
                if f_m and f_m.group(1)[0] == in_fence[0] and len(f_m.group(1)) >= in_fence[1] and not f_m.group(2).strip():
                    in_fence = None
                prev_ln = ln
                continue

            if re.match(r"^(?:- |\d+\. )", ln):
                is_prev_list = bool(re.match(r"^(?:\s*(?:- |\d+\. )|\s{2,}\S)", prev_ln))
                check(
                    prev_ln.strip() == "" or is_prev_list,
                    f"skills/{sname}/SKILL.md body L{idx}: missing blank line before list item '{ln[:40]}'",
                )
            prev_ln = ln

    home = pathlib.Path.home()
    extra = [str(home / ".local" / "bin"), "/opt/homebrew/bin", "/usr/local/bin"]
    nvm_root = home / ".nvm" / "versions" / "node"
    if nvm_root.is_dir():
        extra.extend(str(p) for p in sorted(nvm_root.glob("*/bin"), reverse=True))
    spath = os.pathsep.join(extra + [os.environ.get("PATH", "")])

    claude_bin = shutil.which("claude", path=spath)
    if claude_bin:
        for target_arg in (".", ".claude-plugin/plugin.json"):
            rc = subprocess.run([claude_bin, "plugin", "validate", target_arg], cwd=str(REPO_ROOT), text=True, capture_output=True)
            check(rc.returncode == 0, f"claude plugin validate {target_arg} failed:\n{rc.stdout}\n{rc.stderr}")
            check("warning" not in rc.stdout.lower(), f"claude plugin validate {target_arg} emitted warnings:\n{rc.stdout}")

    agy_bin = shutil.which("agy", path=spath)
    if agy_bin:
        ra = subprocess.run([agy_bin, "plugin", "validate", "--strict", "--json", "."], cwd=str(REPO_ROOT), text=True, capture_output=True)
        check(ra.returncode == 0, f"agy plugin validate --strict failed:\n{ra.stdout}\n{ra.stderr}")
        agy_data = json.loads(ra.stdout)
        check(agy_data.get("components", {}).get("skills") == 3, f"agy expected 3 skills, got {agy_data}")
        check(agy_data.get("findings") == [], f"agy plugin validate reported findings: {agy_data.get('findings')}")

    print("[OK] Multi-client plugin manifests, standalone skill bundle & SKILL.md quality checks passed")


def verify_compiler_e2e() -> None:
    verify_python_ast_and_scopes(YH_WF.read_text(encoding="utf-8"), "scripts/yh-wf.py")

    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td).resolve()

        # Scenario A: Fresh Pure-CLI repo bootstrap + org remote vs @org/team CODEOWNERS inheritance + Gate 5 preservation
        cli_repo = tmp / "sample-cli"
        cli_repo.mkdir()
        subprocess.run(["git", "init", "-b", "main"], cwd=str(cli_repo), check=True, capture_output=True)
        subprocess.run(
            ["git", "remote", "add", "origin", "git@github.com:acme-corp/payments.git"],
            cwd=str(cli_repo),
            check=True,
        )
        (cli_repo / "package.json").write_text(
            json.dumps({"name": "sample", "version": "0.1.0", "scripts": {"typecheck": "tsc --noEmit", "test": "vitest", "build": "vite build"}}),
            encoding="utf-8",
        )
        (cli_repo / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")

        r_ins = subprocess.run(
            [sys.executable, str(BUNDLE_DIR / "scripts" / "yh-wf.py"), "inspect", "--target", str(cli_repo)],
            text=True,
            capture_output=True,
            check=True,
        )
        ins_data = json.loads(r_ins.stdout)
        check(ins_data["mode"] == "fresh" and ins_data["flavor"] == "cli", f"Unexpected fresh inspect: {ins_data}")
        check("pnpm typecheck && pnpm vitest run" == ins_data["commands"]["suggested_verify_cmd"], "Failed vitest non-watch inference")

        # Malformed shell syntax (unmatched backtick) must be rejected upfront by yh-wf.py apply
        r_bad = subprocess.run(
            [
                sys.executable,
                str(BUNDLE_DIR / "scripts" / "yh-wf.py"),
                "apply",
                "--target",
                str(cli_repo),
                "--verify-cmd",
                'pnpm test -- --grep "unclosed`backtick"',
            ],
            text=True,
            capture_output=True,
        )
        check(r_bad.returncode != 0 and "Invalid Bash syntax" in r_bad.stderr, "Failed to reject malformed --verify-cmd")

        tricky_verify = 'FOO="$HOME" pnpm test:fast -- --grep "`printf ab`" && test -n "$(pwd)"'
        subprocess.run(
            [
                sys.executable,
                str(BUNDLE_DIR / "scripts" / "yh-wf.py"),
                "apply",
                "--target",
                str(cli_repo),
                "--owner",
                "acme-corp/platform-admins",
                "--verify-cmd",
                tricky_verify,
                "--release-build-cmd",
                "pnpm test && pnpm tauri build -- --bundles app,dmg",
            ],
            check=True,
            capture_output=True,
        )

        lpr = cli_repo / "scripts" / "local-peer-review.sh"
        rpf = cli_repo / "scripts" / "release-preflight.sh"
        wf = cli_repo / ".github" / "workflows" / "agent-pr-gate.yml"
        wt_toml = cli_repo / ".config" / "wt.toml"

        check(os.access(lpr, os.X_OK) and os.access(rpf, os.X_OK), "Generated scripts must be executable")
        check(subprocess.run(["/bin/bash", "-n", str(lpr)]).returncode == 0, "Compiled CLI local-peer-review.sh failed bash -n")
        check(subprocess.run(["/bin/bash", "-n", str(rpf)]).returncode == 0, "Compiled CLI release-preflight.sh failed bash -n")
        verify_workflow_yaml_run_blocks(wf.read_text("utf-8"), "cli-fresh-agent-pr-gate.yml")

        try:
            import tomllib  # type: ignore

            parsed_wt = tomllib.loads(wt_toml.read_text("utf-8"))
            check(parsed_wt["pre-merge"]["verify"] == tricky_verify, "TOML pre-merge.verify round-trip mismatch")
        except ImportError:
            pass

        r_ins2 = subprocess.run(
            [sys.executable, str(BUNDLE_DIR / "scripts" / "yh-wf.py"), "inspect", "--target", str(cli_repo)],
            text=True,
            capture_output=True,
            check=True,
        )
        check(
            json.loads(r_ins2.stdout)["commands"]["existing_verify_cmd"] == tricky_verify,
            "Double-escaped or corrupted existing_verify_cmd on inspect round-trip",
        )

        # Simulate: (1) single-quoted DEFAULT_VERIFY_CMD + trailing comment, (2) org team @acme-corp/platform-admins in CODEOWNERS
        # despite bare org `acme-corp` in git remote, (3) real docs/solutions/race.md without .gitkeep,
        # (4) nameless `- uses: actions/setup-node@v4` step + comment before Gate 5
        lpr.write_text(
            re.sub(
                r"^DEFAULT_VERIFY_CMD=.*$",
                "DEFAULT_VERIFY_CMD='pnpm custom:single-quote' # keep fast",
                lpr.read_text("utf-8"),
                count=1,
                flags=re.M,
            ),
            encoding="utf-8",
        )
        co_file = cli_repo / ".github" / "CODEOWNERS"
        co_file.write_text("/.github @acme-corp/sec-team\n/AGENTS.md @acme-corp/platform-admins\n", encoding="utf-8")

        (cli_repo / "docs" / "solutions" / ".gitkeep").unlink()
        (cli_repo / "docs" / "solutions" / "race.md").write_text("---\nmodule: core\n---\n", encoding="utf-8")

        wf_txt = wf.read_text("utf-8")
        custom_tail = (
            "      # Custom toolchain setup without step name\n"
            "      - uses: actions/setup-node@v4\n"
            "        with:\n"
            "          node-version: '20'\n\n"
            "      - name: Gate 5 — Project Build, Lint and Diff-Only Automated Tests\n"
            "        run: |\n"
            "          npm ci && npx vitest run --changed\n"
        )
        wf.write_text(
            re.sub(r"      - name: Gate 5 —.*\Z", lambda _: custom_tail, wf_txt, flags=re.S),
            encoding="utf-8",
        )

        subprocess.run(
            [sys.executable, str(BUNDLE_DIR / "scripts" / "yh-wf.py"), "apply", "--target", str(cli_repo)],
            check=True,
            capture_output=True,
        )
        check("DEFAULT_VERIFY_CMD='pnpm custom:single-quote'" in lpr.read_text("utf-8"), "Hot-upgrade lost single-quoted DEFAULT_VERIFY_CMD")
        check(not (cli_repo / "docs" / "solutions" / ".gitkeep").exists(), "Should not recreate .gitkeep when real solution docs exist")

        co_after = co_file.read_text("utf-8")
        check("/.github/" not in co_after and "@acme-corp/sec-team" in co_after, "CODEOWNERS failed trailing-slash normalization for /.github")
        check(co_after.count("/AGENTS.md") == 1 and "@acme-corp/platform-admins" in co_after, "CODEOWNERS clobbered /AGENTS.md owner")
        check(
            "/CONCEPTS.md                      @acme-corp/platform-admins" in co_after,
            f"CODEOWNERS failed to inherit @acme-corp/platform-admins over bare org remote: {co_after}",
        )

        upgraded_wf = wf.read_text("utf-8")
        verify_workflow_yaml_run_blocks(upgraded_wf, "cli-upgraded-agent-pr-gate.yml")
        check(
            "# Custom toolchain setup without step name" in upgraded_wf
            and "- uses: actions/setup-node@v4" in upgraded_wf
            and "Diff-Only Automated Tests" in upgraded_wf,
            "Hot-upgrade lost nameless setup-node step or step comment before Gate 5",
        )

        r_idem = subprocess.run(
            [sys.executable, str(BUNDLE_DIR / "scripts" / "yh-wf.py"), "apply", "--target", str(cli_repo)],
            text=True,
            capture_output=True,
            check=True,
        )
        idem_statuses = {a["status"] for a in json.loads(r_idem.stdout)["actions"]}
        check(idem_statuses <= {"unchanged", "preserved"}, f"Second apply was not idempotent: {idem_statuses}")

        # Scenario B: Orca Fleet + custom Makefile repo command fallback (--full-verify-cmd must propagate to release_build_cmd)
        orca_repo = tmp / "sample-orca"
        orca_repo.mkdir()
        (orca_repo / "orca.yaml").write_text("scripts:\n  setup: make setup\n", encoding="utf-8")
        r_orca = subprocess.run(
            [
                sys.executable,
                str(YH_WF),
                "apply",
                "--target",
                str(orca_repo),
                "--full-verify-cmd",
                "ctest --output-on-failure",
            ],
            text=True,
            capture_output=True,
            check=True,
        )
        orca_res = json.loads(r_orca.stdout)
        check(
            orca_res["verify_cmd"] == "ctest --output-on-failure"
            and orca_res["release_build_cmd"] == "ctest --output-on-failure",
            f"--full-verify-cmd failed to propagate on non-JS/Rust repo: {orca_res}",
        )
        check("YOUR_GITHUB_USERNAME" not in (orca_repo / ".github" / "CODEOWNERS").read_text("utf-8"), "Invalid @YOUR_GITHUB_USERNAME leaked into CODEOWNERS")
        subprocess.run(
            [sys.executable, str(YH_WF), "apply", "--target", str(orca_repo), "--owner", "orca-team"],
            check=True,
            capture_output=True,
        )
        check("@orca-team" in (orca_repo / ".github" / "CODEOWNERS").read_text("utf-8"), "Deferred CODEOWNERS comments failed to upgrade when --owner provided")
        check("scripts:\n  setup: make setup\n" == (orca_repo / "orca.yaml").read_text("utf-8"), "Existing orca.yaml was not preserved")
        verify_workflow_yaml_run_blocks((orca_repo / ".github" / "workflows" / "agent-pr-gate.yml").read_text("utf-8"), "orca-agent-pr-gate.yml")
        check(
            subprocess.run(["/bin/bash", "-n", str(orca_repo / "scripts" / "local-peer-review.sh")]).returncode == 0,
            "Compiled Orca local-peer-review.sh failed bash -n",
        )
        check(
            subprocess.run(["/bin/bash", "-n", str(orca_repo / "scripts" / "release-preflight.sh")]).returncode == 0,
            "Compiled Orca release-preflight.sh failed bash -n",
        )

        # Scenario C: Leaf & directory symlink escape guards, multi-owner CODEOWNERS, linked worktree & malformed package.json
        outside_file = tmp / "outside-secret.txt"
        outside_file.write_text("DO_NOT_OVERWRITE", encoding="utf-8")
        rev_link = orca_repo / "REVIEW.md"
        rev_link.unlink()
        rev_link.symlink_to(outside_file)
        subprocess.run(
            [sys.executable, str(YH_WF), "apply", "--target", str(orca_repo), "--owner", "@orca/sec, ops@example.com"],
            check=True,
            capture_output=True,
        )
        check(outside_file.read_text("utf-8") == "DO_NOT_OVERWRITE", "Leaf symlink escape overwrote external target!")
        check(not rev_link.is_symlink() and rev_link.is_file(), "Symlink REVIEW.md was not replaced by regular file")

        # Directory symlink escape (.claude/commands -> outside_dir) MUST be refused!
        outside_dir = tmp / "outside-commands"
        outside_dir.mkdir()
        shutil.rmtree(orca_repo / ".claude" / "commands")
        (orca_repo / ".claude" / "commands").symlink_to(outside_dir)
        r_dir_esc = subprocess.run(
            [sys.executable, str(YH_WF), "apply", "--target", str(orca_repo), "--owner", "orca-team"],
            text=True,
            capture_output=True,
        )
        check(
            r_dir_esc.returncode != 0 and "symlinked directory escaping target root" in r_dir_esc.stderr,
            f"Failed to block directory symlink escape: {r_dir_esc.stderr}",
        )
        check(list(outside_dir.iterdir()) == [], "Directory symlink escape wrote files outside target root!")
        (orca_repo / ".claude" / "commands").unlink()

        # Invalid CODEOWNERS actor (3-segment path a/b/c) must be rejected cleanly
        r_bad_ow = subprocess.run(
            [sys.executable, str(YH_WF), "apply", "--target", str(orca_repo), "--owner", "bad/team/extra"],
            text=True,
            capture_output=True,
        )
        check(r_bad_ow.returncode != 0 and "Invalid GitHub CODEOWNERS actor" in r_bad_ow.stderr, "Failed to reject invalid --owner")

        # Multi-owner + email formatting on fresh CODEOWNERS AND full multi-actor inheritance on subsequent hot-upgrade
        (orca_repo / ".github" / "CODEOWNERS").unlink()
        (orca_repo / ".gitignore").write_text("\n   \n", encoding="utf-8")
        subprocess.run(
            [sys.executable, str(YH_WF), "apply", "--target", str(orca_repo), "--owner", "@orca/sec, ops@example.com"],
            check=True,
            capture_output=True,
        )
        check(not (orca_repo / ".gitignore").read_text("utf-8").startswith("\n"), "Whitespace-only .gitignore gained leading blank lines")
        orca_co = (orca_repo / ".github" / "CODEOWNERS").read_text("utf-8")
        check("@orca/sec ops@example.com" in orca_co, f"Multi-owner CODEOWNERS formatting failed: {orca_co}")

        # Delete /CONCEPTS.md from CODEOWNERS and re-apply WITHOUT --owner: must inherit BOTH @orca/sec AND ops@example.com!
        (orca_repo / ".github" / "CODEOWNERS").write_text(
            "\n".join(ln for ln in orca_co.splitlines() if "/CONCEPTS.md" not in ln) + "\n",
            encoding="utf-8",
        )
        (orca_repo / "scripts" / "local-peer-review.sh").write_text(
            re.sub(
                r"^DEFAULT_VERIFY_CMD=.*$",
                "DEFAULT_VERIFY_CMD=pytest",
                (orca_repo / "scripts" / "local-peer-review.sh").read_text("utf-8"),
                count=1,
                flags=re.M,
            ),
            encoding="utf-8",
        )
        subprocess.run([sys.executable, str(YH_WF), "apply", "--target", str(orca_repo)], check=True, capture_output=True)
        orca_co_re = (orca_repo / ".github" / "CODEOWNERS").read_text("utf-8")
        check(
            "/CONCEPTS.md                      @orca/sec ops@example.com" in orca_co_re,
            f"Hot-upgrade dropped second/email owner during inheritance: {orca_co_re}",
        )
        check(
            "DEFAULT_VERIFY_CMD=pytest" in (orca_repo / "scripts" / "local-peer-review.sh").read_text("utf-8"),
            "Hot-upgrade lost unquoted DEFAULT_VERIFY_CMD=pytest",
        )

        # Dangling intra-repo directory symlink (.claude/commands -> ./missing-target) must raise clean ValueError
        shutil.rmtree(orca_repo / ".claude" / "commands")
        (orca_repo / ".claude" / "commands").symlink_to(orca_repo / ".claude" / "missing-target")
        r_dangling = subprocess.run(
            [sys.executable, str(YH_WF), "apply", "--target", str(orca_repo)],
            text=True,
            capture_output=True,
        )
        check(
            r_dangling.returncode != 0 and "broken symlink directory" in r_dangling.stderr,
            f"Failed clean rejection on broken intra-repo symlink dir: {r_dangling.stderr}",
        )
        (orca_repo / ".claude" / "commands").unlink()

        # SSH alias & ssh://...:22 GitHub remote parsing + non-GitHub github-prefixed org non-spoofing
        subprocess.run(
            ["git", "remote", "set-url", "origin", "ssh://git@github.com-work:22/work-org/core-app.git"],
            cwd=str(cli_repo),
            check=True,
        )
        r_ssh_ins = subprocess.run(
            [sys.executable, str(YH_WF), "inspect", "--target", str(cli_repo)],
            text=True,
            capture_output=True,
            check=True,
        )
        ssh_info = json.loads(r_ssh_ins.stdout)
        check(
            ssh_info["github_remote_owner"] == "work-org" and ssh_info["github_repo"] == "core-app",
            f"Failed SSH port/alias remote parsing: {ssh_info}",
        )

        subprocess.run(
            ["git", "remote", "set-url", "origin", "git@gitlab.internal:github-mirror/sub/core-app.git"],
            cwd=str(cli_repo),
            check=True,
        )
        r_gl_ins = subprocess.run(
            [sys.executable, str(YH_WF), "inspect", "--target", str(cli_repo)],
            text=True,
            capture_output=True,
            check=True,
        )
        check(
            json.loads(r_gl_ins.stdout)["github_repo"] == "",
            "Non-GitHub host with github-mirror path spoofed GitHub remote parser!",
        )

        # Bare git repository, .git metadata directory, and self-apply on yh-project-workflow must all be refused!
        bare_repo = tmp / "bare.git"
        subprocess.run(["git", "init", "--bare", str(bare_repo)], check=True, capture_output=True)
        for bad_target, expected_err in (
            (bare_repo, "bare Git repository or inside a .git"),
            (cli_repo / ".git", "bare Git repository or inside a .git"),
            (REPO_ROOT, "yh-project-workflow source repository itself"),
        ):
            r_refuse = subprocess.run(
                [sys.executable, str(YH_WF), "apply", "--target", str(bad_target)],
                text=True,
                capture_output=True,
            )
            check(
                r_refuse.returncode != 0 and expected_err in r_refuse.stderr,
                f"Failed to refuse {bad_target}: rc={r_refuse.returncode}, stderr={r_refuse.stderr!r}",
            )

        subprocess.run(["git", "add", "-A"], cwd=str(cli_repo), check=True, capture_output=True)
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@e.co", "commit", "-m", "init"],
            cwd=str(cli_repo),
            check=True,
            capture_output=True,
        )
        linked_wt = tmp / "linked-wt"
        subprocess.run(["git", "worktree", "add", "-b", "feat/wt-test", str(linked_wt)], cwd=str(cli_repo), check=True, capture_output=True)
        (linked_wt / "package.json").write_text("null", encoding="utf-8")
        r_wt_ins = subprocess.run(
            [sys.executable, str(YH_WF), "inspect", "--target", str(linked_wt)],
            text=True,
            capture_output=True,
            check=True,
        )
        wt_info = json.loads(r_wt_ins.stdout)
        check(wt_info["is_linked_worktree"] is True, f"Failed to detect linked worktree: {wt_info}")
        check(ins_data["is_linked_worktree"] is False, "Primary checkout falsely flagged as linked worktree")

        r_tpl = subprocess.run(
            [sys.executable, str(YH_WF), "render-agents-template", "--target", str(orca_repo), "--flavor", "auto"],
            text=True,
            capture_output=True,
            check=True,
        )
        check("orca.yaml" in r_tpl.stdout and "docs/solutions/" in r_tpl.stdout, "render-agents-template auto-flavor failed for Orca")

        r_s4 = subprocess.run(
            [sys.executable, str(YH_WF), "render-stage4-script", "--target", str(cli_repo), "--flavor", "auto"],
            text=True,
            capture_output=True,
            check=True,
        )
        check("contract-spine" in r_s4.stdout and "rulesets" in r_s4.stdout, "render-stage4-script auto-flavor failed for CLI")

        sk_dest = tmp / "installed-skills"
        subprocess.run(
            [sys.executable, str(BUNDLE_DIR / "scripts" / "yh-wf.py"), "install-skills", "--dest", str(sk_dest)],
            check=True,
            capture_output=True,
        )
        check((sk_dest / "yh-workflow-bootstrap" / "scripts" / "yh-wf.py").is_file(), "Bundled install-skills failed to copy skills")
        subprocess.run(
            [sys.executable, str(sk_dest / "yh-workflow-bootstrap" / "scripts" / "yh-wf.py"), "install-skills", "--dest", str(sk_dest)],
            check=True,
            capture_output=True,
        )
        check((sk_dest / "yh-workflow-bootstrap" / "SKILL.md").is_file(), "Self-overwrite guard failed and deleted skill folder!")

    print("[OK] yh-wf.py AST & E2E bootstrap + lossless hot-upgrade sandbox tests passed (CLI & Orca)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sync-bundle", action="store_true", help="Sync root playbooks and yh-wf.py into skills/yh-workflow-bootstrap/")
    args = ap.parse_args()

    if args.sync_bundle:
        sync_skill_bundle()

    py_cli = verify_single_playbook(CLI_PB, "v3.3")
    py_orca = verify_single_playbook(ORCA_PB, "v2.3")
    check(py_cli == py_orca, "Embedded Python heredoc logic diverged between Pure-CLI and Orca playbooks!")

    cli_txt = CLI_PB.read_text(encoding="utf-8")
    orca_txt = ORCA_PB.read_text(encoding="utf-8")
    for ga, gb in (("Gate 2 —", "Gate 3 —"), ("Gate 3 —", "Gate 4 —"), ("Gate 4 —", "Gate 4b —"), ("Gate 4b —", "Gate 5 —")):
        check(
            extract_gate_script(cli_txt, ga, gb) == extract_gate_script(orca_txt, ga, gb),
            f"CI {ga} diverged between Pure-CLI and Orca playbooks!",
        )

    verify_privacy_and_no_mcp()
    verify_plugin_and_skills()
    verify_compiler_e2e()

    print(f"ALL {CHECKS} PLAYBOOK, PRIVACY, SKILL, PLUGIN & COMPILER E2E CHECKS PASSED!")


if __name__ == "__main__":
    main()
