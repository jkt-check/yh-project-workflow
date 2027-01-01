# yh-project-workflow

面向多 Agent 并行研发、分层脊柱契约六维深审与四维实机封版治理的**跨客户端开源 Skill / Plugin 套件 + 零依赖确定性编译 CLI**（零 MCP 常驻开销、零第三方 Python 包依赖）。

本仓库以两份同构母版作为唯一事实源（Single Source of Truth），通过内置编译脚本 `scripts/yh-wf.py` 在 1 秒内完成**裸机依赖自动补齐**、**新老项目自举接入**、**存量项目无损热升级**以及**评审 Agent / 模型 / 三档推理强度（`FAST` / `STANDARD` / `DEEP`）四层精细化配置**（版本演进详见 [`CHANGELOG.md`](./CHANGELOG.md)）：

| 组件 / 母版 | 版本 | 适用工作流环境 | 核心能力 |
| :--- | :--- | :--- | :--- |
| `MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md` | `v3.4` | Pure-CLI（`Worktrunk` + `Antigravity (agy)` / `Claude Code` / `Codex` / `OpenCode` / `Cursor`） | 裸机自动补装依赖（零登录介入）、默认 `self` 无状态独立自审开箱闭环（可选 `cross` 双重异构评审）、三档 `effort` 路由、四维实机一图一测发版 |
| `ORCA_FLEET_GOVERNANCE_PLAYBOOK.md` | `v2.4` | Orca Fleet（`orca.yaml` 多 Agent 桌面看板与远程 SSH Workspace） | 与 Pure-CLI `v3.4` 评审/门禁/发版内核 100% 同构，原生联动 Orca 看板状态与 Annotate AI Diff |
| `skills/` + `scripts/yh-wf.py` | `v3.4.2` | 跨客户端插件与技能（`/yh-workflow-bootstrap`、`/ship-stack`、`/ship-release`） | 零 Token 转录漂移的只读探测、裸机安装脚本渲染、`configure-reviewer` 四层实时继承配置管理、分级 CI Expand-Contract、存量 CI 深度体检（Option A）、合后栈同步防重推守卫、分客户端 Skill 去重（`--skills-mode plugin`）与无损热升级 |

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

### 4. Vercel `skills` CLI（Antigravity / Claude Code / Codex / OpenCode / Cursor / Windsurf 通用）

```bash
npx skills add jkt-check/yh-project-workflow
```

### 5. 本地零 Node 环境直接安装

```bash
gh repo clone jkt-check/yh-project-workflow
python3 yh-project-workflow/scripts/yh-wf.py install-skills
```

### 6. 后续版本更新方法（客户端插件 + 存量业务仓无损热升级）

后续拉取本套件新版本分两步（均幂等、零破坏）：

1. **第一步：更新本机全局插件 / 技能（按所用客户端选一项）**

   - **Claude Code**：
     ```bash
     claude plugin marketplace update yh-project-workflow
     claude plugin update yh-project-workflow@yh-project-workflow
     ```
     （更新后重启 Claude Code 会话生效。）
   - **Google Antigravity（`agy`）**：
     ```bash
     # 方式 A（若插件目录保留了 .git，推荐单行快进更新）：
     git -C ~/.gemini/config/plugins/yh-project-workflow pull --ff-only origin main

     # 方式 B（从本地克隆重装，适合任意安装方式）：
     git -C ./yh-project-workflow pull --ff-only origin main && \
       agy plugin uninstall yh-project-workflow && \
       agy plugin install ./yh-project-workflow
     ```
   - **Vercel `skills` CLI**：
     ```bash
     npx skills add jkt-check/yh-project-workflow
     ```
   - **离线 `install-skills` 安装**：
     ```bash
     git -C ./yh-project-workflow pull --ff-only origin main && \
       python3 ./yh-project-workflow/scripts/yh-wf.py install-skills
     ```

2. **第二步：对已接入的存量业务仓库执行无损热升级**

   - 在目标业务仓根目录对话中直接执行：
     ```text
     /yh-workflow-bootstrap 将当前项目治理基建无损热升级到最新 v3.4
     ```
   - 或直接运行命令行（已装全局插件并希望清理 Antigravity `/` 菜单重复 `/ship-stack`、`/ship-release` 时加 `--skills-mode plugin`；团队成员未装全局插件则保留默认 `--skills-mode repo`）：
     ```bash
     python3 ~/.gemini/config/plugins/yh-project-workflow/skills/yh-workflow-bootstrap/scripts/yh-wf.py apply \
       --target /path/to/your-repo --flavor auto --skills-mode plugin
     ```
   - 若已完成双工作流升级并在 GitHub Branch Ruleset 中同时启用了 `governance-and-verify` 与 `tiered-verify`，可追加 `--contract-gate5` 剥离旧 `Gate 5` 使 `gh pr edit` 降到秒级：
     ```bash
     python3 ~/.gemini/config/plugins/yh-project-workflow/skills/yh-workflow-bootstrap/scripts/yh-wf.py apply \
       --target /path/to/your-repo --flavor auto --contract-gate5
     ```

## 二、 核心设计亮点（`v3.4.2`）

### 1. 裸机自动补齐依赖 + 严格「只管安装、绝不介入登录」边界

执行 `/yh-workflow-bootstrap` 时，Agent 先通过 `yh-wf.py inspect` 做 100% 只读体检；获得 **`确认`** 后，阶段 2.0 自动按需幂等补装：

- **基础工具链**：自动安装缺失的 `wt`（Worktrunk：`brew install worktrunk` 或 `cargo install worktrunk`）与 `gh`（GitHub CLI）。
- **核心全局插件**：自动为本机已安装的 `agy`、`claude`、`codex` 补装 `Superpowers`（`obra/superpowers`）与 `Compound Engineering`（`EveryInc/compound-engineering-plugin`），并提供免登录 HTTPS 公开克隆兜底同步至 `~/.agents/skills/`（兼容 `OpenCode` / `Cursor` 及尚未登录插件市场的裸机）。
- **零登录介入铁律**：对于需要账号认证的 `gh` 与 `gh-stack`，套件仅在检测到用户**已登录** `gh auth status` 时自动安装 `github/gh-stack` 并推送远端基建 PR；若检测到未登录，**绝不代跑 `gh auth login` 或轮询授权码**，而是先 100% 完成本地 22 个治理文件的确定性编译与本地分支提交，再打印一行清晰的登录后收尾命令交给用户自行执行。

### 2. 默认 `self` 开箱闭环 + 可选 `cross` 双重异构评审（明确禁用 `off`）与三档模型/`effort` 配置

全面统一在 **`agy`、`claude`、`codex`、`opencode`** 四大现代编码客户端 CLI：

- **两种评审模式（严禁 `off`）**：
  - **`self`（默认，单客户端零门槛闭环）**：自动拉起当前宿主 CLI（或本机首个可用 CLI）的**全新、无状态、只读沙箱子进程**完成独立盲审与发版多模态验图，只有单一客户端订阅也能完整跑通 `plan/contract-spec -> R1..R3 -> judge` 全链路。
  - **`cross`（按需开启跨端 + 跨模型厂商双重异构评审）**：严格同时校验 **CLI 客户端身份异构** 与 **底层模型厂商家族异构（`anthropic` / `openai` / `google`）**，支持按宿主精细指定配对（`PEER_FOR_AGY`、`PEER_FOR_CLAUDE`、`PEER_FOR_CODEX`、`PEER_FOR_OPENCODE`）、在多厂商宿主（`agy` / `opencode`）中通过 `GENERATOR_MODEL` 显式声明生成侧模型家族，以及 `PEER_STRICT=1` 严格零回退校验。
  - **禁用 `off`**：传入 `PEER_REVIEW_MODE=off` 或 `--mode off` 会立即返回退出码 `1` 报错拦截，防止跳过独立代码审查导致闭环失守。
- **三档推理强度（Thinking Effort）自动分流与自适应降级**：
  - `FAST`（默认 `medium`）：`plan` 30 秒前置微审、`r3` / `contract-spec-r3` 尾项收口。
  - `STANDARD`（默认 `high`）：常规代码 `r1`、`r2` 封账审查与发版 `release-preflight.sh judge` 多模态验图。
  - `DEEP`（默认 `xhigh`）：跨模块脊柱契约 `contract-spec`、`contract-spec-r2`、`contract-r1` 及触碰契约路径自动升档的 `r1`/`r2` 六维深审（`codex` 自动钳位 `max -> xhigh`；对不支持 `xhigh` 的模型自动降级重试 `xhigh -> high -> 模型默认`；`opencode` 仅在显式配置模型时附加 `#variant`）。
- **四层零污染配置优先级**（永不触碰 Git 跟踪文件、永不撞击 CI `Gate 1`，linked Worktree 实时继承主工作树配置）：
  `进程环境变量` > `当前工作树 .wt-meta/reviewer.env` > `主工作树 .wt-meta/reviewer.env` > `用户全局 ${XDG_CONFIG_HOME:-~/.config}/yh-workflow/reviewer.env`（同层内宿主/档位专属键优先于通用键，空值 `KEY=""` 视为未设置）。

```bash
# 查看当前生效的评审模式、四层配置来源、候选 CLI 与三档 effort
python3 scripts/yh-wf.py configure-reviewer --show

# 全局保持默认 self 模式，自定义各 CLI 模型与三档推理强度（一次配置，所有项目与 Worktree 共享）
python3 scripts/yh-wf.py configure-reviewer \
  --mode self \
  --agy-model gemini-4-neon \
  --claude-model claude-sonnet-4-6 \
  --claude-deep-model claude-opus-4-6 \
  --codex-model gpt-5.4 \
  --fast-effort medium \
  --standard-effort high \
  --deep-effort xhigh

# 在多订阅机器上开启严格异构交叉评审（如 Claude 写代码 -> Codex 审，Antigravity 写代码 -> Claude 审）
python3 scripts/yh-wf.py configure-reviewer \
  --mode cross \
  --for-claude codex \
  --for-agy claude \
  --for-codex claude
```

### 3. 双层只读评审沙箱与 `exit 42` 机械防篡改硬熔断

- **零注入配置与原生只读沙箱**：`reviewer.env` 全程通过键名与字符白名单解析（零 `eval` / `source` 执行，拒绝软链逃逸），并为四大 CLI 强制注入原生只读沙箱隔离（`agy --sandbox --disable-slash-commands`、`claude --permission-mode plan --tools "Read,Glob,Grep"`、`codex exec --sandbox read-only`、`opencode run --agent plan`）。
- **工作区与 Git Hook 指纹硬熔断**：每次评审与多模态验图前后执行 `snapshot_worktree_fingerprint` 一致性校验（覆盖工作区文件、被忽略的 `.env*`、`.wt-meta`、`.git/hooks` 与自定义 `core.hooksPath` 可执行位及共享 `.git/config` 安全键，同时无感兼容并行兄弟工作树的 `branch.*` / `gh` / `wt` 状态更新）；一旦检测到越权写盘立即触发退出码 `42` 停机交人类核查。

### 4. 小步流式合入、P0/P1 评审硬边界与堆叠 PR 三级 CI 分层

- **默认 1-PR 即做即合 + 需求指北针 Plan-to-Diff 强制对账（Streaming `/ship-stack`）**：常规独立增量默认按 **1 个 PR 做完即合入主干** 执行（先在 `plan.md` 固化用户需求指北针并自主跑 `local-peer-review.sh plan <plan.md>` 交对端模型交叉评审，获批后原子封存至 `plan-state.json` 并在 `r1` 自动挂载执行 Plan-to-Diff P1 对账，防止方案承诺被静默缩水为纯文档建议；`>= 30` 行变更禁止跳过前置计划或借 `reset` 绕过）；仅不可拆分的强耦合变更使用 **`2–3` 层微栈（硬上限 `<= 5` 层）** 并立刻经 `posture:stack-land` 实时合入主干再开下一波，特性开关隔离的新独立模块支持按架构子域合并里程碑 PR（`allow-large-pr`）。
- **P0/P1 唯一阻断 + 零 CI Minor 台账 + 2 轮同构止损**：
  - 本地 `local-peer-review.sh` 与云端 `ce-babysit-pr` / `ce-resolve-pr-feedback` 统一只允许 **P0 / P1** 阻断并触发代码 push；
  - 所有 **P2 / P3 / nitpick** 自动加锁去重归档至 Git 公共目录未跟踪持久台账 `<git-common-dir>/yh-workflow/minor-ledger.md`（跨 Worktree 回收保留且与 `.wt-meta` 只读指纹隔离，查看：`scripts/local-peer-review.sh minors`）或仓库 `[Ledger] Minor Review Backlog` Issue，严禁在 PR 落地期触发重跑 CI，攒批后单开 `chore/minor-cleanup` PR 统一清账；
  - 同一模块或正则/启发式安全规则连续 2 轮同构打回时，`r2` 直接触发 `ESCALATION_REASON: ISOMORPHIC_STOP_LOSS`（`exit 42`）终止打地鼠，强制改用闭式机制或声明 Defense-in-Depth 非安全边界降级 P2 台账；同时明确**非安全边界防泛化 P1 门槛**（非安全便利工具/脚手架/热升级器具备主流完备性与异常无损兜底时，极罕见人工合成语法边角料严禁判 P1 阻断）；
  - 熔断后人类拍板收窄范围或降级 P2 时支持 `scripts/local-peer-review.sh continue-sealed --human-approved --decision "<人类裁决>"`（或 `--decision-file <path>`），自动持久化至 `human-decisions.md` 并高优先级注入后续无状态 `r3` / `contract-spec-r3` 评审 Prompt（支持同 `HEAD` 直接复审，无需空提交）。
- **双工作流三级 CI 分层（零元数据编辑重测 + `skip` / `docs-skip` / `light` / `heavy` 分流 + 存量 CI 深度体检与合后防重推守卫）**：将秒级元数据门禁 `.github/workflows/agent-pr-gate.yml`（`governance-and-verify` + `Gate 4c` 防绕过校验）与分级验证工作流 `.github/workflows/agent-pr-verify.yml`（`tiered-verify`，零 `edited`/`labeled`/`unlabeled` 触发，`cancel-in-progress: true`）彻底解耦——修改 PR 描述（`gh pr edit`）不再重跑测试；非栈底 PR 与 Draft PR 走 `tier=skip` 保持 Open 兼容 `ce-babysit-pr`，纯文档 PR 走 `tier=docs-skip`，常规栈底 PR 默认走快速 `tier=light`，触碰契约/治理路径、携带 `full-ci` 标签、`merge_group` 或 `push: main` 走全量 `tier=heavy`；支持零降级 Expand-Contract 演进（远端双检查 Ruleset 实时回读确认后方可 `--contract-gate5` 剥离旧 `Gate 5`）；`yh-wf.py inspect` 深度审计存量 `ci.yml`（缺完整栈底非 Draft 门控、监听元数据事件、`main` 禁用并发取消、`self-hosted` 争抢及与 `agent-pr-verify.yml` 双跑重叠）并在阶段 1 确认单给出改造清单与可选同单代改（通过 `APPROVED_LEGACY_CI_FILES` 精确暂存及 `.contract-paths` 候选建议）；`scripts/local-peer-review.sh post-merge-sync-check`（及独立 `yh-wf.py post-merge-sync-check`）在 `gh stack merge` 前实时抓取远端 OID 基线、合后闭式核验 `needsRebase == false`、`local_oid == pre_merge_oid` 与不可变 OID tree 等价性，通过 Git 原子 CAS 引用事务安全对齐本地分支并跳过冗余 `gh stack sync` 重推。
- **源码仓自身可显式 Dogfooding**：`yh-wf.py inspect` 自动上报 `is_source_repository`，默认 `apply` 防误操作拒止；传入 `--allow-self-dogfood` 后可在 `yh-project-workflow` 自身部署全套治理脚本、CI 门禁与评审宪章（自动跳过与根目录 `skills/` 冲突的 `.agents/skills/` 和 `.claude/commands/`）。

## 三、 三大核心技能（全生命周期闭环）

### 1. `/yh-workflow-bootstrap`：裸机/新老项目一次自举 & 存量项目无损热升级

在任意目标业务仓库根目录打开 Agent，直接发送：

```text
/yh-workflow-bootstrap 初始化当前项目
```

若目标项目已接入旧版（`v2.x` / `v3.0` - `v3.3` 或 Orca `v1.x` - `v2.3`）且有并行 Worktree 任务在途，可在主目录直接发送：

```text
/yh-workflow-bootstrap 将当前项目治理基建无损热升级到最新 v3.4
```

### 2. `/ship-stack`：日常并行研发、契约六维深审与零请示封账合入

切入外部隔离 Worktree（如 `wt switch -c feat/order-timeout --no-cd -x cursor -- .` 或 `wt switch -c feat/order-timeout -x agy`）或新建 Orca Workspace 后，直接输入一句话需求：

```text
/ship-stack 给订单模块增加 30 分钟未支付自动关单
```

### 3. `/ship-release`：瞬态快照封版与四维实机「一图一测」发布

基于最新 `origin/<主干>` 拉起瞬态封版工作树（`git fetch origin && wt switch -c release/v0.1.2 --base origin/main -x agy`）后发送：

```text
/ship-release v0.1.2
```

## 四、 命令行直接调用 `scripts/yh-wf.py`

```bash
# 1. 只读探测目标仓库环境、裸机依赖就绪态、四层评审配置与测试/打包命令
python3 scripts/yh-wf.py inspect --target /path/to/your-repo --flavor auto

# 2. 导出裸机依赖幂等补装脚本（Stage 2.0，严格遵守零登录介入边界）
python3 scripts/yh-wf.py render-stage2-script --target /path/to/your-repo --flavor auto

# 3. 配置全局或单仓（--local）评审模式、Agent、模型与三档 effort
python3 scripts/yh-wf.py configure-reviewer --show --target /path/to/your-repo

# 4. 确定性落盘或无损热升级治理基建（支持 --dry-run 预览）
python3 scripts/yh-wf.py apply --target /path/to/your-repo --flavor auto --git-config

# 5. 导出 <85 行根 AGENTS.md 标准骨架或 Stage 4.3 标签/Ruleset 自动化脚本
python3 scripts/yh-wf.py render-agents-template --target /path/to/your-repo --flavor auto
python3 scripts/yh-wf.py render-stage4-script --target /path/to/your-repo --flavor auto

# 6. 将内置三大技能离线安装至本机 ~/.agents/skills（可选同步 ~/.claude/commands）
python3 scripts/yh-wf.py install-skills
```

## 五、 本仓库贡献与同构自检铁律

修改任一母版、`skills/`、`README.md`、`CHANGELOG.md` 或 `scripts/yh-wf.py` 后，提交前必须运行全量同构与沙箱 E2E 校验（`.git/hooks/pre-commit` 与 GitHub Actions `verify.yml` 会自动拦截不合规变更）：

```bash
# 同步技能内置独立离线包并执行全量 AST / Bash / 同构 / 隐私 / Mock-CLI 沙箱 E2E 自检
python3 scripts/verify-playbooks.py --sync-bundle
```

## License

MIT License
