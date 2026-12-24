# yh-project-workflow

面向多 Agent 并行研发、分层脊柱契约六维深审与四维实机封版治理的**跨客户端开源 Skill / Plugin 套件 + 零依赖确定性编译 CLI**（零 MCP 常驻开销、零第三方 Python 包依赖）。

本仓库以两份同构母版作为唯一事实源（Single Source of Truth），通过内置编译脚本 `scripts/yh-wf.py` 在 1 秒内完成新老项目自举接入或存量项目无损热升级：

| 组件 / 母版 | 版本 | 适用工作流环境 | 核心能力 |
| :--- | :--- | :--- | :--- |
| `MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md` | `v3.3` | Pure-CLI（`Worktrunk` + `Claude Code` / `Codex` / `Antigravity` / `Cursor` / `OpenCode`） | 外部 Worktree 哈希端口隔离、左移六维契约深审、`R1-R2-R3` 零请示封账收敛、四维实机一图一测发版 |
| `ORCA_FLEET_GOVERNANCE_PLAYBOOK.md` | `v2.3` | Orca Fleet（`orca.yaml` 多 Agent 桌面看板与远程 SSH Workspace） | 与 Pure-CLI `v3.3` 评审/门禁/发版内核 100% 同构，原生联动 Orca 看板状态与 Annotate AI Diff |
| `skills/` + `scripts/yh-wf.py` | `v3.3.0` | 跨客户端插件与技能（`/yh-workflow-bootstrap`、`/ship-stack`、`/ship-release`） | 零 Token 转录漂移的只读探测、确定性基建落盘与保留自定义 `Gate 5`/测试命令的无损热升级 |

## 一、 一键安装（支持主流 Agent 客户端）

### 1. Claude Code

```text
/plugin marketplace add jkt-check/yh-project-workflow
/plugin install yh-project-workflow@yh-project-workflow
```

### 2. Google Antigravity（`agy`）

```bash
gh repo clone jkt-check/yh-project-workflow
agy plugin install ./yh-project-workflow
```

### 3. OpenAI Codex CLI

```bash
codex plugin marketplace add jkt-check/yh-project-workflow
```

### 4. Vercel `skills` CLI（Claude Code / Cursor / Windsurf / OpenCode / Gemini CLI 通用）

```bash
npx skills add jkt-check/yh-project-workflow
```

### 5. 本地零 Node 环境直接安装

```bash
gh repo clone jkt-check/yh-project-workflow
python3 yh-project-workflow/scripts/yh-wf.py install-skills
```

## 二、 三大核心技能（全生命周期闭环）

### 1. `/yh-workflow-bootstrap`：新老项目一次自举 & 存量项目无损热升级

在任意目标业务仓库根目录打开 Agent，直接发送：

```text
/yh-workflow-bootstrap 初始化当前项目
```

若目标项目已接入旧版（`v2.x` / `v3.0` / `v3.1` / `v3.2` 或 Orca `v1.x` - `v2.2`）且有并行 Worktree 任务在途，可在主目录直接发送：

```text
/yh-workflow-bootstrap 将当前项目治理基建无损热升级到最新 v3.3
```

Agent 会先调用 `yh-wf.py inspect` 输出 8 至 15 行只读体检确认单；回复 **`确认`** 后，`yh-wf.py apply` 会 100% 原样保留已配置的测试/打包命令、`orca.yaml` / `.config/wt.toml`、自定义 `Gate 5` 增量棘轮脚本、`docs/PROJECT_CONTEXT.md` 与 `CODEOWNERS`，零漂移落盘双核心引擎并通过 `allow-governance-edit` PR 验绿合入主干。

### 2. `/ship-stack`：日常并行研发、契约六维深审与零请示封账合入

切入外部隔离 Worktree（如 `wt switch -c feat/order-timeout --no-cd -x cursor -- .` 或 `wt switch -c feat/order-timeout -x claude`）或新建 Orca Workspace 后，直接输入一句话需求：

```text
/ship-stack 给订单模块增加 30 分钟未支付自动关单
```

全自动串联以下闭环：

1. **分层前置审查**：单域需求走 30 秒 `local-peer-review.sh plan` 微审；跨模块共享接口、DB Migration、IDL Schema 或 Tauri IPC 权限边界强制升档 `local-peer-review.sh contract-spec` 六维架构深审并签发 `SPEC_APPROVED`。
2. **左移 4 项单测硬自检与经验同车防污沉淀**：强约束双态覆盖、并发确定性计数断言与契约序列化黄金单测；攻克非平凡疑难根因时在封账前调用 `/ce-compound mode:headless` 同车写入 `docs/solutions/`，并通过锚定仓库根目录的机械守卫确保零污染 `AGENTS.md` / `CONCEPTS.md`、零赛后额外文档 PR。
3. **`R1 -> R2 -> R3` 异构封账单调收敛**：宿主机编码模型自动配对异构评审 CLI（严禁同源模型自审）；补测试与确定性修复全程静默自治零请示，仅在退出码 `42` 硬熔断或契约破坏冲突时呼叫人类 30 秒拍板。
4. **云端 `Gate 0..5` 硬门禁与双挡位自动合入**：常规业务栈通过 `gh stack` + `/ce-babysit-pr` 绿灯级联合入；命中 `Gate 4b` 的脊柱契约 PR 强制校验 `contract-spine` 标签并在绿灯稳态停驻交人类终审。

### 3. `/ship-release`：瞬态快照封版与四维实机「一图一测」发布

无需冻结 `main` 分支阻塞其他在途开发，基于最新 `origin/<主干>` 拉起瞬态封版工作树（`git fetch origin && wt switch -c release/v0.1.2 --base origin/main ...`）后发送：

```text
/ship-release v0.1.2
```

全自动完成：

1. **多清单自适应版本对齐（`sync-version`）**：原子同步 `package.json`、`package-lock.json`、`Cargo.toml`（自动识别并跳过独立虚拟 Workspace 版本）、`Cargo.lock`、`src-tauri/tauri*.conf.json` 与 `pyproject.toml`。
2. **SemVer 分层增量基线与零孤儿改动追溯（`init-matrix`）**：自动识别预发布版、跨多轮 RC 晋升正式版与常规正式版基线，确保 `DIFF_BASE_TAG..HEAD` 100% 生产改动文件纳入实机验收矩阵且 `LAST_STABLE_TAG..HEAD` 零 `TODO(stub)` 残桩。
3. **真实安装包四维完备性「一图一测」与异构多模态裁判（`verify-evidence` + `judge`）**：静默挂载真实 `.dmg`/生产包，核验主交互截图、硬刷新/重启持久化截图、PNG 像素熵防白屏防重图与运行时遥测零报错，异常时最多 3 轮带异构代码评审自愈重打真包。
4. **自适应双路径打标与不可变 Release 发布**：按主干演进状态与 Tag 保护策略自动选择合入主干打标或快照直打标加回流 PR，生成 `SHA256SUMS.txt` 并发布正式 GitHub Release。

## 三、 命令行直接调用 `scripts/yh-wf.py`

除通过 Agent 技能调用外，也可直接在终端运行零依赖编译器（兼容 Python 3.9+）：

```bash
# 1. 只读探测目标仓库环境、存量版本与测试/打包命令
python3 scripts/yh-wf.py inspect --target /path/to/your-repo

# 2. 确定性落盘或无损热升级治理基建（支持 --dry-run 预览）
python3 scripts/yh-wf.py apply --target /path/to/your-repo --git-config

# 3. 导出 <85 行根 AGENTS.md 标准骨架或 Stage 4.3 标签/Ruleset 自动化脚本
python3 scripts/yh-wf.py render-agents-template --flavor cli
python3 scripts/yh-wf.py render-stage4-script --flavor cli
```

## 四、 本仓库贡献与同构自检铁律

修改任一母版、`skills/` 或 `scripts/yh-wf.py` 后，提交前必须运行全量同构与沙箱 E2E 校验（`.git/hooks/pre-commit` 与 GitHub Actions `verify.yml` 会自动拦截不合规变更）：

```bash
# 同步技能内置独立离线包并执行全量 AST / Bash / 同构 / 隐私 / 沙箱 E2E 自检
python3 scripts/verify-playbooks.py --sync-bundle
```

## License

MIT License
