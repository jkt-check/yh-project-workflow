# 多 Agent 舰队研发与 PR 全生命周期治理：Orca 项目自举母版（Orca Fleet 终极收敛版 v2.4）

> **致接收本文档的编程 Agent（Initializer Agent 执行指令）**
> 你现在担任当前代码仓库的 **Orca 舰队初始化建制智能体（Initializer Agent）**。
> **核心铁律**：本文档是用于“一次性配置 `stablyai/orca` 底座、无损改造存量 `AGENTS.md` 并编译仓库内置 `/ship-stack` 与 `/ship-release` 双技能”的**自举编译器母版**，**严禁将本文档原封不动直接复制为仓库根目录的 `AGENTS.md`**。
> 请严格按照「第二部分：四阶段自举执行协议」，先执行**阶段 1 只读探测**（含扫描存量 `AGENTS.md` / `CLAUDE.md` / `.cursorrules` 及识别是否属于旧版 `v1.x` / `v2.0` / `v2.1` / `v2.2` / `v2.3` 增量热升级或同版本补丁热刷新）并输出 15 行以内的《Orca 改造确认单》；收到人类回复“确认”后，**由你全自动一气呵成完成阶段 2–4 的全部文件落盘、存量规范无损拆解融合、仓库内置 `/ship-stack` 与 `/ship-release` 双技能生成、GitHub 标签创建、基建 PR 盯绿合入及分支/Tag 双 Ruleset 配置**，严禁把机械命令甩给人类手敲！

## 一、 v2.4 架构总览：一次自举固化，分层契约六维深审、经验同车沉淀、Orca 新建 Workspace 日常开发与封版实机发版全自动闭环

v2.4 在全套 **「分层前置审查（单域 Plan 30s 微审 vs 跨模块脊柱契约 `contract-spec` / `contract-r1` 六维深审 + CI `Gate 4b` 防夹带） + 本地无状态封账单调收敛（R1 → R2 → 收敛态 R3 零请示收口） + 单层/多层智能分流自动级联合入 + `orca worktree set` 看板联动（`/ship-stack`）」** 的基础上，全新补齐生产交付最后一公里——**「瞬态 `release/vX.Y.Z` Workspace 快照隔离 + 四维完备性实机『一图一测』+ 3 轮带独立封账评审的自动修 Bug 自愈 + 自适应双路径打标回流 + 按分发策略协同发布（`/ship-release`）」**：

| 架构层级 | 采用组件 | 核心职责与关键工程边界 | 安装与就绪校验 |
| :--- | :--- | :--- | :--- |
| **舰队控制面与工作树底座** | **Orca (`stablyai/orca`) + `orca` CLI + `gh-stack`** | 可视化管理 41+ 种 Agent、一键创建本地或 **SSH 远程服务器 Worktree**（含日常 `feat/*` 与瞬态封版 `release/vX.Y.Z`，合盖断网后台继续跑完）、**Stack Map**、**Annotate AI Diff** 行内批注裁决（注：Linux 远程机上 Orca CLI 二进制名为 `orca-ide`） | 安装 Orca 桌面端并启用 `orca` CLI（macOS 验证 `orca status --json`，Linux 验证 `orca-ide status --json`）及阶段 2.0 自动补装 `github/gh-stack` |
| **编码与双内置入口层** | **Superpowers + `/ship-stack` + `/ship-release`** | Superpowers 驱动红绿重构 TDD / `systematic-debugging`；仓库内置 `/ship-stack`（日常需求全自动滚入主干）与 `/ship-release`（封版实机一图一测、自动修 Bug 与发 Release） | 阶段 1 自动巡检，缺失则阶段 2.0 自动全局补装 `obra/superpowers`；双技能自动写入仓库 |
| **左移分层封账收敛评审层** | **`scripts/local-peer-review.sh` + `orca worktree set`** | 默认 `self` 无状态子进程独立盲审开箱闭环（可选 `cross` 跨家族异构评审，严禁 `off`），按 `FAST/STANDARD/DEEP` 三档路由模型与 `effort`，限流异常免扣轮次；**双轨严宽分流**：单域需求走 `plan` 30 秒微审 + `r1`（封顶 5 条），**跨模块架构蓝图走 `contract-spec` 有状态深审拿 `SPEC_APPROVED` 印章、共享契约/Schema/IPC 代码走 `contract-r1`（或由 `r1` 自动升档）六维契约深审（封顶 8 条 + 强制序列化/Schema 黄金单测）**；`r2` 收敛时静默续行 `r3` 不误亮未读圆点，发散或契约冲突返回 `42` 并点亮 `--unread` 交人类 **Annotate AI Diff** 拍板 | 默认 `PEER_REVIEW_MODE=self` 单客户端无状态子进程即刻闭环（严禁 `off`）；可选 `cross` 跨端异构评审（支持 `agy` / `claude` / `codex` / `opencode` 及三档模型与 `effort` 配置） |
| **发版预检与四维一图一测完备性层** | **`scripts/release-preflight.sh` + `/ce-dogfood` / 实机驱动** | 锚定 `FREEZE_SHA` 物理隔绝其他并行 Workspace 窜版；自适应同步多语言清单（或纯 Go/脚本零清单直发）；强制执行**双向 Diff 零孤儿文件追溯 + 常驻黄金主干 + 重载持久化验证 + 纯标准库 PNG 像素熵防白屏/防重图 + 遥测零报错 + 独立多模态裁判验图**，联动 Orca 卡片状态并在 3 轮未愈时点亮 `--unread` 熔断 | Python 3.9+ 标准库零依赖；macOS 支持 `hdiutil` 验 `.dmg` 与 Tauri `isolated-test` 进程内免 TCC 截图 |
| **全自动滚动排水与策略解耦发布层** | **Compound Engineering (`EveryInc` v3.x) + `gh release`** | `/ce-babysit-pr` 自动盯绿滚动合入；`/ce-dogfood` / `/ce-test-browser` 驱动 Web 实机走查；发版按 `main` 是否漂移自适应双路径打 Annotated Tag，通过 `publish-plan` 将「建单 (`CI_CREATES_RELEASE`)」与「资产发布方 (`ASSET_PUBLISHER`)」分开判断（未显式授权 `local-explicit` 时禁止从本机上传或转正），配合分支 + `v*` Tag 双 Ruleset 物理防篡改 | 阶段 2.0 自动全局补装 `EveryInc/compound-engineering-plugin`；阶段 4.3 自动装配双 Ruleset |

### 真实官方参数纠偏与 Orca 官方配置铁律

1. **Compound Engineering、`gh-stack` 与 `gh release` 真实参数（严禁写伪参数）**：
   - CE 插件源码**不存在** `auto-pipeline: true` 或 `continuous-rebase: enabled`。
   - GitHub 仅在包含 **`>= 2` 个 PR** 时才创建远端受管 `Stack` 对象：**`>= 2` 层堆叠任务**使用 `gh stack init "$(git rev-parse --abbrev-ref HEAD)"` + `gh stack add` + **`gh stack submit --auto --open`** + `gh stack bottom` + **`/ce-babysit-pr #<栈底PR号> posture:stack-land mode:pipeline`**；**`<= 250` 行的单层任务**直接 `gh pr create` 并在 `/ce-babysit-pr #<PR号> mode:pipeline` 盯绿后执行 `gh pr merge --squash`（高危公共契约或破坏性 DB 迁移改用 `posture:stack-ready`）。
   - GitHub Actions 内使用默认 `GITHUB_TOKEN` 推送的 Tag **不会**触发下游 `on: push: tags:` 打包流水线；必须由本地/远程开发机已认证 CLI 单枚推送 `git push origin refs/tags/vX.Y.Z`，随后运行 `scripts/release-preflight.sh publish-plan vX.Y.Z` 严格分离 Release 创建方与二进制资产发布方——独立部署仓/CI/未显式授权模式下禁止从本机上传、补传、覆盖资产、本机 `--draft=false` 转正或把内部 QA 报告写入公开正文；仅在项目显式配置 `local-explicit` 且资产通过严格验签时才由本机 `--draft` 挂包后 `--draft=false` 转正。
2. **`orca.yaml` 与 `.worktreeinclude` 官方严格 Schema**：
   - `orca.yaml` 的初始化脚本必须写在嵌套映射 **`scripts.setup: |`**（字符串块标量，严禁写成顶层 `setup:` 数组），并开启 **`setupAgentStartupPolicy: wait-for-setup`** 确保 `.wt-meta/env.sh` 与依赖就绪后再启动 Agent。
   - `orca.yaml` 中的 `worktree.sharedDirectories` 始终创建符号链接（严禁把 `node_modules` 放进去，仅可放 `.cache`）；需要独立副本的忽略文件统一以**纯字面量相对路径**写入 `.worktreeinclude`（严禁写 `*`、`?`、`!` 通配符或行尾注释）。
   - Orca CLI 绑定 GitHub PR 的真实参数为 `--pr <PR纯数字编号>`（而非 URL）；在 Linux 远程 SSH 主机上二进制名为 `orca-ide`（避免与系统 `/usr/bin/orca` 屏幕阅读器重名冲突）。

## 二、 四阶段自举执行协议（兼容「全新项目」、「存量老项目无损接入」与「旧版 v1.x / v2.0 / v2.1 / v2.2 / v2.3 无损热升级」）

当你被投喂本文档并被要求初始化或热升级当前项目时，**阶段 1 只读请示，收到人类“确认”后阶段 2–4 由你全自动执行到底**：

### 阶段 1：只读环境探测、存量 `AGENTS.md` 审计与新老分流（未获确认前零写入）

1. **宿主机工具、两大核心插件与评审 CLI 巡检**：检查 `git`、`gh auth status`、`gh stack --help`、`python3 --version`、`orca status --json`（Linux 查 `orca-ide status --json`）；只读巡检本机已安装编码客户端的 `Superpowers`（`obra/superpowers`）与 `Compound Engineering`（`EveryInc/compound-engineering-plugin`）全局插件就绪态（`agy plugin list` / `~/.gemini/config/plugins/`、`claude plugin list`、`codex plugin list`），缺失项列入确认单并在阶段 2.0 自动全局补装；同时探测已安装的评审 CLI（`agy` / `claude` / `codex` / `opencode`）与当前生效的四层评审配置（进程环境变量、当前工作树 `.wt-meta/reviewer.env`、主工作树 `.wt-meta/reviewer.env` 实时继承与 `${XDG_CONFIG_HOME:-~/.config}/yh-workflow/reviewer.env`，默认 `PEER_REVIEW_MODE=self` 单客户端无状态自审即刻闭环，可选 `cross` 异构交叉评审，严禁 `off`；保持 `DEFAULT_PEER_CMD=""` 按 `FAST/STANDARD/DEEP` 三档动态路由模型与 `effort`）。
2. **存量 `AGENTS.md` / `CLAUDE.md`、测试打包命令与版本载体实测**：
   - **扫描存量 AI 规则文件**：检查根目录及子目录是否已有 `AGENTS.md`、`CLAUDE.md`、`.cursorrules`、`.windsurfrules` 或 `.github/copilot-instructions.md`，盘点其中的业务领域规范与架构约束（准备在阶段 3.1 无损剥离保留至 `docs/PROJECT_CONTEXT.md`，**严禁覆盖丢失**）。
   - **亲自在终端实测三类核心命令**：① 快速校验命令（注入 `local-peer-review.sh`）；② 合入前全量测试命令；③ **发版全量生产构建/打包命令 `RELEASE_BUILD_CMD`**（如 `pnpm test && pnpm build`、`pnpm tauri build --bundles dmg`、`cargo test && cargo build --release`、`go test ./... && go build ./...`）；同时扫描实际存在的 `.env*` 字面量文件列表、版本清单文件（`package.json` 含 `package-lock.json`、`Cargo.toml`、`src-tauri/tauri.conf.json` 及多区域 `src-tauri/tauri.*.conf.json`、`pyproject.toml`，或纯 Go / 纯脚本无清单模式；**严禁将受 `Gate 1` 保护的根 `AGENTS.md` 列为随发版改动的版本号载体**）及存量发版工作流约束（① 是否存在 `scripts/verify-release-ci.*` 等**受控主干分支打标校验**要求 `TAG_POLICY=trunk-first`；② 是否有 `on: push: tags:` 工作流自行创建 GitHub Release；③ **正式二进制资产发布方策略 `DEFAULT_RELEASE_ASSET_PUBLISHER`**——区分独立部署仓 `external-deploy`、本仓 Tag CI `ci-workflow`、纯源码 `source-only` 或显式授权本机分发 `local-explicit`，未明确授权时保持默认留空禁传；④ 是否有 `scripts/release-doc-coverage.*` 等发版文档覆盖门禁且 `ci.yml` 分支条件仅匹配 `v*` 而漏掉 `release/v*`；⑤ 若为 Tauri 2 项目，同步探测 `isolated-test` + `tauri-plugin-wdio-webdriver` 免 TCC 验图底座及远端独立商业签名流）。
3. **判定新老项目模式（含已建制旧版 v1.x / v2.0 / v2.1 / v2.2 / v2.3 → v2.4 及同版本最新补丁零中断热升级分流）**：
   - **已建制项目增量热升级模式（在途 Orca Workspace 开发无需中断）**：若仓库已存在 `scripts/local-peer-review.sh` 与 `.github/workflows/agent-pr-gate.yml`（含 `v1.x` / `v2.0` / `v2.1` / `v2.2` / `v2.3` 升级至 `v2.4` 及同版补丁热刷新），直接提取并 100% 保留现存 `DEFAULT_VERIFY_CMD`（及已存在的 `DEFAULT_RELEASE_BUILD_CMD` 与 `DEFAULT_RELEASE_ASSET_PUBLISHER` 分发策略，绝不回退；清空误写死的内置评审客户端（`agy` / `claude` / `codex` / `opencode`）或旧版已退役 `DEFAULT_PEER_CMD`）、`orca.yaml` 依赖安装命令、`AGENTS.md` 第 2 节命令与 `Landmines`（仅增补 `RELEASE_BUILD_CMD` 与发版路由）、`agent-pr-gate.yml` 的 `Gate 5` 脚本以及 `docs/PROJECT_CONTEXT.md` / `.worktreeinclude` / `.contract-paths`（若有） / `CODEOWNERS`；输出 8 行《v2.4 热升级确认单》（同步汇报 `legacy_ci_audit` 体检结果与 `.contract-paths` 建议，按 **方案 A** 单独征询是否一并代改存量 `ci.yml`），获批后先 `git fetch origin` 基于最新 `origin/<主干>` 切出 `chore/upgrade-orca-harness-v24`（主工作区有改动则挂外部临时 Worktree）写入/更新 `local-peer-review.sh`、`scripts/release-preflight.sh`、`/ship-stack`（含 `/ce-compound mode:headless` 封账前同车交付与受保护文件机械防污守卫）与 `/ship-release` 双技能、`docs/agent-playbooks/01..05` 全部 5 份战术手册、`AGENTS.md`（**补齐 `docs/solutions/` 三要素可发现性声明以免疫 `ce-compound` 改写根 `AGENTS.md`；若旧 `AGENTS.md` 或项目发版技能/说明曾将根 `AGENTS.md` 绑入多文件版本号同步清单，必须一并剥离根 `AGENTS.md` 中的动态版本号并核对单测，根除发版 PR 撞 `Gate 1` 冲突**；若存量 `ci.yml` 命中 `legacy_ci_audit` 问题或其发版文档覆盖步骤仅匹配 `HEAD_REF == "v<VERSION>"`，**仅在人类按方案 A 明确批准时**一并改造并通过 `APPROVED_LEGACY_CI_FILES` 纳入阶段 4.3 精确暂存清单，未获批准则严禁改写原 `ci.yml`）、`REVIEW.md`、`.github/release.yml` 及升级版 `agent-pr-gate.yml`（含 `Gate 1` 根 `CONCEPTS.md` 防污染保护、`Gate 2` 常规 UTF-8 `100644` `docs/solutions/**/*.md` 伴生放行与 `Gate 3` 文档排除），补齐 11 个治理、契约与发版标签（含 `contract-spine`、`breaking-change` 与 `full-ci`），挂 `--label "allow-governance-edit"` 提 PR 定向验绿自动合入主干并下发分支 + `v*` Tag 双 Ruleset。
   - **首次接入模式**：老项目保持主仓库原路径不动；提取存量雷区（Landmines）；若有历史 Lint 旧债，日常 PR 的本地预检与 CI Gate 5 启用 **增量棘轮模式（Diff-Only Ratchet）**（发版 `record-build` 强制跑全量生产构建兜底）；默认启用 **Solo 自动滚动合入 Branch Ruleset** + **正式版本 `v*` Tag 防篡改 Ruleset**。
   - **扫描存量 CI 与共享契约目录（`legacy_ci_audit` 与 `.contract-paths` 体检）**：读取 `yh-wf.py inspect` 输出的 `legacy_ci_audit.workflows` 与 `suggested_contract_paths`，排查既有 `.github/workflows/*.yml`（如 `ci.yml`）是否存在缺栈底/非 Draft 门控（`missing_bottom_stack_guard`）、监听 `edited`/`labeled` 元数据事件（`triggers_metadata_events`）、`main` 分支禁用并发取消（`main_cancel_disabled`）、单机 `self-hosted` 争抢（`self_hosted_contention_risk`）或与 `agent-pr-verify.yml` 双跑重叠（`overlaps_tiered_verify`）；**绝不擅自改写用户原有 `ci.yml`**，必须在《确认单》列出具体问题与 3 原则改造清单，并按 **方案 A** 明确询问用户是否在本轮治理 PR 中一并代改存量 `ci.yml` 与补建 `.contract-paths`（获同意则在阶段 2–4 同单落地并验绿，否则保持原 `ci.yml` 不动）。
4. **输出 15 行以内的《Orca 舰队自举体检与改造确认单》并等待回复“确认”**：
   列出：① 主干名、实测快/慢命令与发版生产打包命令（及版本载体类型）；② 编码插件就绪态与评审 CLI 配置（默认 `self` / 可选 `cross`）；③ **存量 `AGENTS.md`/`CLAUDE.md` 无损融合方案**与 `.worktreeinclude` 字面量清单；④ **存量 CI 审计结果（`legacy_ci_audit`）与 `.contract-paths` 建议**，明确询问是否按方案 A 同单代改原有 `ci.yml`；⑤ 即将全自动完成的文件（含 `/ship-stack` 与 `/ship-release`）、11 个标签、基建 PR 与双 Ruleset。**收到“确认”后自动连续执行阶段 2–4！**

### 阶段 2：装配 Orca 工作树配置、本地封账单调收敛引擎与发版四维完备性预检引擎

获批后，先跑 2.0 幂等补齐宿主机缺失的全局扩展与核心插件；若为尚无任何提交的全新空仓库（`! git rev-parse --verify --quiet HEAD >/dev/null`），先在主干创建空基线提交并推送远端（`git commit --allow-empty -m "chore: initial trunk" && git push -u origin HEAD`）；随后从最新主干切出基建分支 `git checkout -B chore/bootstrap-agent-harness`，依次执行以下配置：

#### 2.0 按需自动补齐宿主机 `gh-stack` 与 `Superpowers` / `Compound Engineering` 全局插件（装一次全项目永久共享）

仅对阶段 1 检测到本机已安装但尚缺对应插件的客户端执行幂等补装（已装好则 0 秒跳过）：

```bash
# 0. 裸机按需自动安装 GitHub CLI (gh)
if ! command -v gh >/dev/null 2>&1; then
  if command -v brew >/dev/null 2>&1; then
    brew install gh
  else
    echo "提示: 本机未检测到 gh CLI，请通过系统包管理器安装 (https://cli.github.com)。"
  fi
fi

# 1. 按零登录介入原则补装 gh-stack（仅当 gh 已由用户登录时自动安装扩展，绝不代跑 gh auth login）
if command -v gh >/dev/null 2>&1; then
  if gh auth status >/dev/null 2>&1; then
    if ! gh stack --help >/dev/null 2>&1; then
      gh extension install github/gh-stack || echo "提示: gh-stack 安装失败，稍后可执行 gh extension install github/gh-stack 重试。"
    fi
  else
    echo "提示: gh CLI 已安装但尚未登录（遵循零登录介入原则，不自动触发登录）；请您自行完成 gh auth login 后执行一次: gh extension install github/gh-stack"
  fi
fi

# 2. Antigravity (agy CLI 装一次自动同步至 Antigravity 2.0 Desktop App / CLI / IDE)
if command -v agy >/dev/null 2>&1; then
  AGY_PLUGINS="$(agy plugin list 2>/dev/null || true)"
  if [[ ! -d "$HOME/.gemini/config/plugins/superpowers" ]] && ! grep -qi "superpowers" <<< "$AGY_PLUGINS"; then
    agy plugin install https://github.com/obra/superpowers || echo "提示: agy 安装 superpowers 需先登录 agy 或在 Antigravity 桌面端 Plugins 面板点 + 安装。"
  fi
  if [[ ! -d "$HOME/.gemini/config/plugins/compound-engineering" ]] && ! grep -qi "compound-engineering" <<< "$AGY_PLUGINS"; then
    agy plugin install https://github.com/EveryInc/compound-engineering-plugin || echo "提示: agy 安装 compound-engineering 失败，可在桌面端 Plugins 面板安装。"
  fi
elif [[ -d "/Applications/Antigravity.app" ]] || [[ -n "${ANTIGRAVITY_AGENT:-}" ]]; then
  if [[ ! -d "$HOME/.gemini/config/plugins/superpowers" ]] || [[ ! -d "$HOME/.gemini/config/plugins/compound-engineering" ]]; then
    echo "提示: 检测到 Antigravity 桌面端但本机 PATH 未见 agy CLI；若尚未安装 Superpowers / Compound Engineering，请在桌面端左侧 Plugins -> Marketplace 搜索添加。"
  fi
fi

# 3. Claude Code (user 作用域全局安装，Terminal / Desktop / IDE 共享)
if command -v claude >/dev/null 2>&1; then
  CLAUDE_PLUGINS="$(env -u CLAUDECODE claude plugin list 2>/dev/null || true)"
  if ! grep -qi "superpowers" <<< "$CLAUDE_PLUGINS"; then
    env -u CLAUDECODE claude plugin marketplace add anthropics/claude-plugins-official >/dev/null 2>&1 || true
    env -u CLAUDECODE claude plugin install superpowers@claude-plugins-official --yes || echo "提示: 请在 Claude Code 会话内运行 /plugin install superpowers@claude-plugins-official"
  fi
  if ! grep -qi "compound-engineering" <<< "$CLAUDE_PLUGINS"; then
    env -u CLAUDECODE claude plugin marketplace add EveryInc/compound-engineering-plugin >/dev/null 2>&1 || true
    env -u CLAUDECODE claude plugin install compound-engineering@compound-engineering-plugin --yes       || env -u CLAUDECODE claude plugin install compound-engineering --yes       || echo "提示: 请在 Claude Code 会话内运行 /plugin marketplace add EveryInc/compound-engineering-plugin && /plugin install compound-engineering"
  fi
fi

# 4. Codex CLI / App
if command -v codex >/dev/null 2>&1; then
  CODEX_PLUGINS="$(codex plugin list --json 2>/dev/null || codex plugin list 2>/dev/null || true)"
  if [[ ! -e "$HOME/.agents/skills/superpowers" ]] && ! grep -qi "superpowers" <<< "$CODEX_PLUGINS"; then
    codex plugin add superpowers@openai-curated 2>/dev/null       || echo "提示: Codex 请在会话内输入 /plugins 搜索 superpowers 点击安装（或侧边栏 Plugins 点 +）。"
  fi
  if ! grep -qi "compound-engineering" <<< "$CODEX_PLUGINS"; then
    codex plugin marketplace add EveryInc/compound-engineering-plugin >/dev/null 2>&1 || true
    codex plugin add compound-engineering@compound-engineering-plugin       || echo "提示: Codex 安装 compound-engineering 请在会话内运行 /plugins 选择 Compound Engineering 安装。"
  fi
fi

# 5. 裸机免登录兜底：仅当客户端插件市场均未装入该套件（或本机装有依赖 ~/.agents/skills 的 OpenCode / Cursor）时，通过公开 HTTPS 同步技能
ensure_public_vendor_skills() {
  local repo_url="$1"
  local vendor_slug="$2"
  local marker_skill="$3"
  local has_native=0
  [[ -d "$HOME/.agents/skills/${marker_skill}" ]] || [[ -e "$HOME/.agents/skills/${vendor_slug}" ]] || [[ -e "$HOME/.codex/${vendor_slug}" ]] && return 0
  if [[ -d "$HOME/.gemini/config/plugins/${vendor_slug}" ]] \
    || grep -qi "$vendor_slug" <<< "${AGY_PLUGINS:-}" \
    || grep -qi "$vendor_slug" <<< "${CLAUDE_PLUGINS:-}" \
    || grep -qi "$vendor_slug" <<< "${CODEX_PLUGINS:-}"; then
    has_native=1
  elif [[ -d "$HOME/.claude/plugins" ]] && find "$HOME/.claude/plugins" -maxdepth 4 -iname "*${vendor_slug}*" 2>/dev/null | grep -q .; then
    has_native=1
  fi
  if (( has_native == 1 )) && ! command -v opencode >/dev/null 2>&1 && ! command -v cursor >/dev/null 2>&1; then
    return 0
  fi
  command -v git >/dev/null 2>&1 || return 0
  local vendor_dir="$HOME/.agents/vendor/${vendor_slug}"
  mkdir -p "$HOME/.agents/vendor" "$HOME/.agents/skills"
  if [[ ! -d "${vendor_dir}/.git" ]]; then
    git clone --depth 1 "$repo_url" "$vendor_dir" >/dev/null 2>&1 || return 0
  fi
  local smd sdir sname
  find "$vendor_dir" -maxdepth 6 -path '*/skills/*/SKILL.md' -type f -print0 2>/dev/null | while IFS= read -r -d '' smd; do
    sdir="$(dirname "$smd")"
    sname="$(basename "$sdir")"
    if [[ ! -e "$HOME/.agents/skills/${sname}" ]]; then
      cp -R "$sdir" "$HOME/.agents/skills/${sname}"
    fi
  done || true
}
command -v agy >/dev/null 2>&1 && AGY_PLUGINS="$(agy plugin list 2>/dev/null || true)"
command -v claude >/dev/null 2>&1 && CLAUDE_PLUGINS="$(env -u CLAUDECODE claude plugin list 2>/dev/null || true)"
command -v codex >/dev/null 2>&1 && CODEX_PLUGINS="$(codex plugin list --json 2>/dev/null || codex plugin list 2>/dev/null || true)"
ensure_public_vendor_skills "https://github.com/obra/superpowers.git" "superpowers" "test-driven-development"
ensure_public_vendor_skills "https://github.com/EveryInc/compound-engineering-plugin.git" "compound-engineering" "ce-compound"
```

#### 2.1 开启本地 Git 冲突记忆与 UTF-8 路径原样输出

```bash
git config --local rerere.enabled true
git config --local rerere.autoUpdate false
git config --local core.quotepath false
```

#### 2.2 生成字面量 `.worktreeinclude` 与加固 `.gitignore`

以**纯字面量相对路径**写入 `.worktreeinclude`（严禁任何 `*`、`?`、`!` 通配符或行尾注释；使日常与 `release/vX.Y.Z` Workspace 均自动获得 `.env` 供实机一图一测）：

```text
.env
.env.local
.env.development.local
.env.test.local
```

向 `.gitignore` 幂等追加本地环境与防污染规则（`.wt-meta/` 同时存放本地评审状态与发版一图一测截图证据包）：

```text
.env
.env*.local
.worktrees/
.claude/worktrees/
.gemini/worktrees/
.superpowers/
.wt-meta/
.wt-target/
```

#### 2.3 生成符合官方严格 Schema 的 `orca.yaml`（`scripts.setup` + `wait-for-setup`）

```yaml
# orca.yaml — Orca 官方标准 Schema (严禁重复键或未知顶层数组)
setupAgentStartupPolicy: wait-for-setup
scripts:
  setup: |
    mkdir -p .wt-meta
    BRANCH_NAME="$(git symbolic-ref --quiet --short HEAD 2>/dev/null || git rev-parse --abbrev-ref HEAD 2>/dev/null || echo workspace)"
    PRIMARY_DIR="${ORCA_ROOT_PATH:-$(git worktree list --porcelain | awk '/^worktree / && !seen {print substr($0,10); seen=1}')}"
    REPO_NAME="$(basename "$PRIMARY_DIR")"
    FMT_STR='%s'
    PORT_SUM="$(printf "$FMT_STR" "$BRANCH_NAME" | cksum | awk '{print $1}')"
    PORT_VAL=$(( 13000 + (PORT_SUM % 6000) ))
    COMPOSE_PROJ="$(printf "$FMT_STR" "${REPO_NAME}_${BRANCH_NAME}" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9_]/-/g; s/^[^a-z0-9]*//')"
    printf 'export PORT=%s\nexport APP_PORT=%s\nexport COMPOSE_PROJECT_NAME=%s\n' \
      "$PORT_VAL" "$PORT_VAL" "${COMPOSE_PROJ:-orca_app}" > .wt-meta/env.sh
    <Initializer Agent 填入快速依赖就绪命令，如 pnpm install --frozen-lockfile --prefer-offline>
defaultTabs:
  - title: Agent
  - title: Git Status
    command: git status --short
```

#### 2.4 生成联动 Orca 看板的左移封账单调收敛评审引擎 `scripts/local-peer-review.sh`（赋予 `chmod +x`）

内置 **macOS `orca` / Linux `orca-ide` 双平台安全识别**、**远端主干优先基线解析**、**默认 `self` 无状态盲审与可选 `cross` 异构路由（含三档模型/`effort` 配置）**、**全管道标准输入传递**、**CLI 限流/异常免扣轮次保护（退出码 `3`）**、**`R1 → R2 → 收敛态 R3` 自动静默收口（不误亮 Orca `--unread` 未读提醒、不走 `reset` 破封账）**、**`cksum` 申诉指纹防跨轮次重放**、**`continue-sealed --human-approved` 受控保封账续审** 以及 **绑定当前 `HEAD` SHA 的通行证过期校验**：

```bash
#!/usr/bin/env bash
set -euo pipefail

# scripts/local-peer-review.sh — Orca 舰队版左移分层契约深审与本地无状态封账单调收敛评审引擎 (v2.4)
# 退出码契约:
#   0  评审通过 (VERDICT: APPROVED)
#   1  存在可自动收敛的 P0/P1 待修项 (R1->R2 或收敛态 R2->R3，严禁停机请示人类) 或前置参数/预检校验未通过
#   2  未找到可用评审 CLI（或 cross 模式下无合规异构 CLI）
#   3  评审 CLI 调用异常/限流/未输出有效 VERDICT 标记（不扣减封账轮次，可直接重试）
#   42 触发硬熔断（R2 发散/纯申诉驳回/架构契约冲突/R3 收口未过，或评审子进程违反只读红线擅自修改工作区/.wt-meta），点亮 Orca 未读提醒交人类拍板

CALLER_PWD="${LPR_ORIG_CALLER_PWD:-$PWD}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT_SELF="${SCRIPT_DIR}/$(basename "${BASH_SOURCE[0]}")"
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  REPO_ROOT="$(git rev-parse --show-toplevel)"
else
  REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)"
fi
cd "$REPO_ROOT"

# 补齐 macOS / Linux 桌面端从 GUI 启动时常缺失的用户级 CLI 路径（置于现有 PATH 末尾，不覆盖显式优先级）
if [[ "${LPR_STRICT_PATH:-0}" != "1" ]]; then
  for extra_bin in \
    "$HOME/.local/bin" \
    "/opt/homebrew/bin" \
    "/usr/local/bin" \
    "$HOME/.bun/bin" \
    "$HOME/.npm-global/bin" \
    "$HOME/Library/pnpm" \
    "$HOME/.local/share/pnpm" \
    "$HOME/.cargo/bin"; do
    if [[ -d "$extra_bin" ]] && [[ ":${PATH}:" != *":${extra_bin}:"* ]]; then
      PATH="${PATH}:${extra_bin}"
    fi
  done
  if [[ -d "$HOME/.nvm/versions/node" ]]; then
    NVM_LATEST_BIN="$(ls -1d "$HOME/.nvm/versions/node/"*/bin 2>/dev/null | tail -n 1 || true)"
    if [[ -n "$NVM_LATEST_BIN" ]] && [[ ":${PATH}:" != *":${NVM_LATEST_BIN}:"* ]]; then
      PATH="${PATH}:${NVM_LATEST_BIN}"
    fi
  fi
  export PATH
fi

if [[ -L ".wt-meta" ]] || [[ -L ".wt-meta/env.sh" ]]; then
  echo "WARNING: 跳过符号链接环境文件 .wt-meta/env.sh（安全防逃逸策略禁止软链接）。" >&2
elif [[ -f ".wt-meta/env.sh" ]]; then
  # shellcheck disable=SC1091
  source ".wt-meta/env.sh"
fi

ensure_safe_state_path() {
  local sp="$1"
  local base_stop="${2:-$REPO_ROOT}"
  local cur="$sp"
  [[ "$cur" != /* ]] && cur="${base_stop}/${cur#./}"
  while [[ -n "$cur" && "$cur" != "/" && "$cur" != "." ]]; do
    if [[ -L "$cur" ]]; then
      echo "ERROR: 拒绝访问包含符号链接的状态路径: ${sp} (发现软链接组件: ${cur})" >&2
      exit 1
    fi
    [[ "$cur" == "$base_stop" ]] && break
    cur="$(dirname "$cur")"
  done
}

safe_source_state_file() {
  local sf="$1"
  ensure_safe_state_path "$sf"
  # shellcheck disable=SC1090
  source "$sf"
}

ensure_safe_state_dir() {
  local sd="$1"
  local allow_leaf="${2:-}"
  ensure_safe_state_path "$sd"
  if [[ -d "$sd" ]]; then
    local sym_hit
    if [[ -n "$allow_leaf" ]]; then
      sym_hit="$(find "$sd" -type l ! -name "$allow_leaf" -print -quit 2>/dev/null || true)"
    else
      sym_hit="$(find "$sd" -type l -print -quit 2>/dev/null || true)"
    fi
    if [[ -n "$sym_hit" ]]; then
      echo "ERROR: 拒绝访问包含符号链接的状态目录: ${sd} (发现软链接条目: ${sym_hit})" >&2
      exit 1
    fi
  fi
}

CURRENT_BRANCH="$(git symbolic-ref --quiet --short HEAD 2>/dev/null || git rev-parse --abbrev-ref HEAD 2>/dev/null || echo detached)"
FMT_STR='%s'
BRANCH_SLUG="$(printf "$FMT_STR" "$CURRENT_BRANCH" | tr '/:@ ' '----')"
STATE_DIR="${REPO_ROOT}/.wt-meta/peer-review/${BRANCH_SLUG}"
SPEC_STATE_ROOT="${REPO_ROOT}/.wt-meta/peer-review/_specs"
if [[ "${1:-help}" == "status" ]]; then
  ensure_safe_state_dir "$STATE_DIR" "plan-state.json"
else
  ensure_safe_state_dir "$STATE_DIR"
fi
ensure_safe_state_dir "$SPEC_STATE_ROOT"
mkdir -p "$STATE_DIR"

# Initializer Agent 在阶段 1 将下方替换为实测命令（DEFAULT_PEER_CMD 留空则走运行时 self/cross 与三档 effort 动态路由）
DEFAULT_VERIFY_CMD="<Initializer Agent 填入阶段 1 实测通过的快速检查命令，如 pnpm test:run>"
DEFAULT_PEER_CMD=""
VERIFY_CMD="${LOCAL_VERIFY_CMD:-$DEFAULT_VERIFY_CMD}"

resolve_orca_bin() {
  if command -v orca-ide >/dev/null 2>&1; then
    echo "orca-ide"
  elif [[ "$(uname -s)" == "Darwin" ]] && command -v orca >/dev/null 2>&1; then
    echo "orca"
  else
    echo ""
  fi
}

orca_checkpoint() {
  [[ "${RELEASE_OFFLINE:-0}" == "1" || "${ORCA_OFFLINE:-0}" == "1" ]] && return 0
  local status="$1"
  local comment="$2"
  local unread_flag="${3:-}"
  local orca_bin
  orca_bin="$(resolve_orca_bin)"
  if [[ -n "$orca_bin" ]]; then
    if [[ "$unread_flag" == "--unread" ]]; then
      "$orca_bin" worktree set --worktree active --workspace-status "$status" --comment "$comment" --unread --json >/dev/null 2>&1 || true
    else
      "$orca_bin" worktree set --worktree active --workspace-status "$status" --comment "$comment" --json >/dev/null 2>&1 || true
    fi
  fi
}

detect_trunk_ref() {
  local sym trunk
  sym="$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null || true)"
  if [[ -n "$sym" ]] && git show-ref --verify --quiet "refs/remotes/${sym}"; then
    echo "$sym"
    return 0
  fi
  for trunk in main master; do
    if git show-ref --verify --quiet "refs/remotes/origin/${trunk}"; then
      echo "origin/${trunk}"
      return 0
    elif git show-ref --verify --quiet "refs/heads/${trunk}"; then
      echo "$trunk"
      return 0
    fi
  done
  echo "HEAD~1"
}

detect_host_generator() {
  if [[ -n "${GENERATOR_FAMILY:-}" ]]; then
    local gf_norm
    gf_norm="$(printf '%s' "$GENERATOR_FAMILY" | tr '[:upper:]' '[:lower:]')"
    case "$gf_norm" in
      agy|antigravity)                echo "agy"; return 0 ;;
      claude|claude-code|claude_code) echo "claude"; return 0 ;;
      codex)                          echo "codex"; return 0 ;;
      opencode)                       echo "opencode"; return 0 ;;
      gemin[i])                       echo "agy"; return 0 ;;
      *)
        echo "WARNING: 未识别的 GENERATOR_FAMILY='${GENERATOR_FAMILY}'，继续检测宿主环境变量..." >&2
        ;;
    esac
  fi
  if [[ -n "${CODEX_SANDBOX:-}${CODEX_THREAD_ID:-}${CODEX_CI:-}" ]]; then
    echo "codex"
  elif [[ -n "${CLAUDECODE:-}${CLAUDE_CODE_ENTRYPOINT:-}" ]]; then
    echo "claude"
  elif [[ -n "${ANTIGRAVITY_CLI:-}${ANTIGRAVITY_AGENT:-}" ]]; then
    echo "agy"
  elif [[ -n "${OPENCODE_PID:-}${OPENCODE:-}" ]]; then
    echo "opencode"
  else
    echo "unknown"
  fi
}

is_supported_peer_cli() {
  case "$1" in
    agy|claude|codex|opencode) return 0 ;;
    *) return 1 ;;
  esac
}

is_supported_peer_effort() {
  case "$1" in
    minimal|low|medium|high|xhigh|max) return 0 ;;
    *) return 1 ;;
  esac
}

# 安全加载 4 层评审配置（零 eval 注入风险；优先级: 进程环境变量 > 当前工作树 .wt-meta/reviewer.env > 主工作树 .wt-meta/reviewer.env > ${XDG_CONFIG_HOME:-$HOME/.config}/yh-workflow/reviewer.env）
PEER_ALL_KEYS=(
  PEER_REVIEW_MODE PEER_AGENT PEER_FOR_AGY PEER_FOR_CLAUDE PEER_FOR_CODEX PEER_FOR_OPENCODE
  PEER_FALLBACK_ORDER PEER_STRICT PEER_EFFORT PEER_EFFORT_FAST PEER_EFFORT_STANDARD PEER_EFFORT_DEEP
  PEER_MODEL PEER_AGY_MODEL PEER_AGY_FAST_MODEL PEER_AGY_DEEP_MODEL
  PEER_CLAUDE_MODEL PEER_CLAUDE_FAST_MODEL PEER_CLAUDE_DEEP_MODEL
  PEER_CODEX_MODEL PEER_CODEX_FAST_MODEL PEER_CODEX_DEEP_MODEL
  PEER_OPENCODE_MODEL PEER_OPENCODE_FAST_MODEL PEER_OPENCODE_DEEP_MODEL PEER_OPENCODE_EFFORT_VARIANT
)

record_initial_env_peer_sources() {
  local k is_nonempty
  for k in "${PEER_ALL_KEYS[@]}"; do
    is_nonempty=""
    eval "is_nonempty=\${${k}:+x}"
    if [[ -n "$is_nonempty" ]]; then
      printf -v "PEER_SRC_${k}" '%s' "1"
    fi
  done
}

load_reviewer_config_from() {
  local conf_path="$1"
  local layer_id="$2"
  local conf_dir
  conf_dir="$(dirname "$conf_path")"
  if [[ -L "$conf_path" ]] || [[ -L "$conf_dir" ]]; then
    echo "WARNING: 跳过符号链接评审配置路径 ${conf_path}（安全防逃逸策略要求常规目录与常规文件，请勿使用软链接）。" >&2
    return 0
  fi
  [[ -f "$conf_path" ]] || return 0
  local parsed_lines line cfg_key cfg_val cur_src
  parsed_lines="$(awk '
    function trim(s) {
      sub(/^[ \t\r]+/, "", s)
      sub(/[ \t\r]+$/, "", s)
      return s
    }
    {
      raw = $0
      sub(/\r$/, "", raw)
      s = trim(raw)
      if (s == "" || substr(s, 1, 1) == "#") next
      if (substr(s, 1, 7) == "export " || substr(s, 1, 7) == "export\t") {
        s = trim(substr(s, 8))
      }
      eq = index(s, "=")
      if (eq <= 1) next
      k = trim(substr(s, 1, eq - 1))
      if (k !~ /^PEER_(REVIEW_MODE|AGENT|STRICT|FALLBACK_ORDER|FOR_(AGY|CLAUDE|CODEX|OPENCODE)|MODEL|EFFORT|EFFORT_(FAST|STANDARD|DEEP)|(AGY|CLAUDE|CODEX|OPENCODE)_(MODEL|FAST_MODEL|DEEP_MODEL)|OPENCODE_EFFORT_VARIANT)$/) {
        next
      }
      v = trim(substr(s, eq + 1))
      q1 = substr(v, 1, 1)
      if (q1 == "\"" || q1 == "\047") {
        endq = 0
        for (i = 2; i <= length(v); i++) {
          ch = substr(v, i, 1)
          if (ch == "\\" && q1 == "\"" && i < length(v)) {
            i++
            continue
          }
          if (ch == q1) {
            endq = i
            break
          }
        }
        if (endq == 0) next
        rest = trim(substr(v, endq + 1))
        if (rest != "" && substr(rest, 1, 1) != "#") next
        v = substr(v, 2, endq - 2)
      } else {
        if (substr(v, 1, 1) == "#") {
          v = ""
        } else {
          sub(/[ \t]+#.*$/, "", v)
          v = trim(v)
        }
      }
      if (k == "PEER_FALLBACK_ORDER") gsub(/[ \t]+/, "", v)
      if (v ~ /[\$\140;|&<>()\\]/ || v ~ /[[:cntrl:]]/) next
      if (v !~ /^[A-Za-z0-9_.\/:@#+,=-]*$/) next
      print k "=" v
    }
  ' "$conf_path")"
  while IFS= read -r line; do
    [[ -n "$line" ]] || continue
    cfg_key="${line%%=*}"
    cfg_val="${line#*=}"
    cur_src=""
    eval "cur_src=\${PEER_SRC_${cfg_key}:-}"
    if [[ -z "$cur_src" ]] || [[ "$cur_src" == "$layer_id" ]]; then
      if [[ -n "$cfg_val" ]]; then
        printf -v "$cfg_key" '%s' "$cfg_val"
        printf -v "PEER_SRC_${cfg_key}" '%s' "$layer_id"
      elif [[ "$cur_src" == "$layer_id" ]]; then
        printf -v "$cfg_key" '%s' ""
        printf -v "PEER_SRC_${cfg_key}" '%s' ""
      fi
    fi
  done <<< "$parsed_lines"
}

resolve_primary_worktree_root() {
  { GIT_CONFIG_NOSYSTEM=1 git -c core.fsmonitor=false -c core.quotepath=false worktree list --porcelain 2>/dev/null || true; } | awk '
    /^worktree / && !seen { wt = substr($0, 10); seen = 1; next }
    seen && /^bare$/ { wt = ""; exit }
    seen && /^$/ { exit }
    END { if (wt != "") print wt }
  '
}

load_reviewer_config() {
  local global_cfg_root="${XDG_CONFIG_HOME:-$HOME/.config}"
  local primary_wt_root=""
  load_reviewer_config_from "${REPO_ROOT}/.wt-meta/reviewer.env" "2"
  primary_wt_root="$(resolve_primary_worktree_root || true)"
  if [[ -n "$primary_wt_root" ]] && [[ ! -L "$primary_wt_root" ]] && [[ -d "$primary_wt_root" ]] && ! [[ "$primary_wt_root" -ef "$REPO_ROOT" ]]; then
    load_reviewer_config_from "${primary_wt_root}/.wt-meta/reviewer.env" "3"
  fi
  load_reviewer_config_from "${global_cfg_root}/yh-workflow/reviewer.env" "4"
}

if [[ -z "${PEER_REVIEW_MODE:-}" ]] && [[ "${ALLOW_SELF_REVIEW:-0}" == "1" ]]; then
  PEER_REVIEW_MODE="self"
fi
record_initial_env_peer_sources
load_reviewer_config

resolve_layered_nonempty_key() {
  local layer k src val
  for layer in 1 2 3 4; do
    for k in "$@"; do
      [[ -n "$k" ]] || continue
      src=""
      val=""
      eval "src=\${PEER_SRC_${k}:-}"
      if [[ "$src" == "$layer" ]]; then
        eval "val=\${${k}:-}"
        if [[ -n "$val" ]]; then
          echo "$val"
          return 0
        fi
      fi
    done
  done
  echo ""
  return 0
}

resolve_peer_review_mode() {
  local raw_mode="${PEER_REVIEW_MODE:-}"
  if [[ -z "$raw_mode" ]]; then
    echo "self"
    return 0
  fi
  case "$raw_mode" in
    self|cross)
      echo "$raw_mode"
      return 0
      ;;
    off|none|disable|disabled|false|0)
      echo "ERROR: PEER_REVIEW_MODE='${raw_mode}' 已明确禁用！为确保工程闭环质量，不支持关闭评审（off），仅支持 'self'（默认，同端无状态独立自审）与 'cross'（跨家族异构交叉评审）。" >&2
      return 1
      ;;
    *)
      echo "ERROR: 无效的 PEER_REVIEW_MODE='${raw_mode}'！仅支持 'self'（默认）或 'cross'。" >&2
      return 1
      ;;
  esac
}

validate_reviewer_settings() {
  resolve_peer_review_mode >/dev/null || return 1
  local var_name var_val tok valid_fb_cnt=0
  for var_name in PEER_AGENT PEER_FOR_AGY PEER_FOR_CLAUDE PEER_FOR_CODEX PEER_FOR_OPENCODE; do
    var_val=""
    eval "var_val=\${${var_name}:-}"
    if [[ -n "$var_val" ]] && ! is_supported_peer_cli "$var_val"; then
      echo "ERROR: ${var_name}='${var_val}' 不受支持！可用评审 CLI 仅限: agy / claude / codex / opencode。" >&2
      return 1
    fi
  done
  for var_name in PEER_EFFORT PEER_EFFORT_FAST PEER_EFFORT_STANDARD PEER_EFFORT_DEEP; do
    var_val=""
    eval "var_val=\${${var_name}:-}"
    if [[ -n "$var_val" ]] && ! is_supported_peer_effort "$var_val"; then
      echo "ERROR: ${var_name}='${var_val}' 不受支持！可用推理强度 (effort) 仅限: minimal / low / medium / high / xhigh / max。" >&2
      return 1
    fi
  done
  if [[ -n "${PEER_FALLBACK_ORDER:-}" ]]; then
    local -a fb_check=()
    IFS=',' read -r -a fb_check <<< "$PEER_FALLBACK_ORDER"
    for tok in "${fb_check[@]+"${fb_check[@]}"}"; do
      tok="${tok// /}"
      [[ -z "$tok" ]] && continue
      if ! is_supported_peer_cli "$tok"; then
        echo "ERROR: PEER_FALLBACK_ORDER 包含不支持的 CLI '${tok}'（仅限 agy,claude,codex,opencode）。" >&2
        return 1
      fi
      valid_fb_cnt=$(( valid_fb_cnt + 1 ))
    done
    if (( valid_fb_cnt == 0 )); then
      echo "ERROR: PEER_FALLBACK_ORDER 不能为空列表（示例: claude,codex,agy,opencode）。" >&2
      return 1
    fi
  fi
  return 0
}

resolve_profile_raw_effort() {
  local profile="${1:-STANDARD}"
  local prof_key="PEER_EFFORT_STANDARD" def_eff="high" picked=""
  case "$profile" in
    FAST) prof_key="PEER_EFFORT_FAST"; def_eff="medium" ;;
    DEEP) prof_key="PEER_EFFORT_DEEP"; def_eff="xhigh" ;;
  esac
  picked="$(resolve_layered_nonempty_key "$prof_key" "PEER_EFFORT")"
  echo "${picked:-$def_eff}"
}

map_effort_for_cli() {
  local cli="$1"
  local raw_eff="$2"
  case "$cli" in
    agy|claude)
      [[ "$raw_eff" == "minimal" ]] && echo "low" || echo "$raw_eff"
      ;;
    codex)
      [[ "$raw_eff" == "max" ]] && echo "xhigh" || echo "$raw_eff"
      ;;
    opencode)
      case "$raw_eff" in
        minimal) echo "low" ;;
        xhigh)   echo "high" ;;
        *)       echo "$raw_eff" ;;
      esac
      ;;
    *)
      echo "$raw_eff"
      ;;
  esac
}

resolve_model_for_cli() {
  local cli="$1"
  local profile="${2:-STANDARD}"
  local cli_upper="" prof_key=""
  case "$cli" in
    agy)      cli_upper="AGY" ;;
    claude)   cli_upper="CLAUDE" ;;
    codex)    cli_upper="CODEX" ;;
    opencode) cli_upper="OPENCODE" ;;
    *)        echo ""; return 0 ;;
  esac
  if [[ "$profile" == "FAST" ]]; then
    prof_key="PEER_${cli_upper}_FAST_MODEL"
  elif [[ "$profile" == "DEEP" ]]; then
    prof_key="PEER_${cli_upper}_DEEP_MODEL"
  fi
  if [[ -n "$prof_key" ]]; then
    resolve_layered_nonempty_key "$prof_key" "PEER_${cli_upper}_MODEL" "PEER_MODEL"
  else
    resolve_layered_nonempty_key "PEER_${cli_upper}_MODEL" "PEER_MODEL"
  fi
}

format_effective_effort_for_banner() {
  local cli="$1"
  local mdl="$2"
  local eff="$3"
  case "$cli" in
    agy)
      if [[ -n "$mdl" ]] && ! agy_supports_effort_flag "$mdl"; then
        echo "model-baked"
      else
        echo "$eff"
      fi
      ;;
    opencode)
      if [[ -z "$mdl" || "$mdl" == *"#"* || "${PEER_OPENCODE_EFFORT_VARIANT:-1}" == "0" ]]; then
        echo "cli-default"
      else
        echo "$eff"
      fi
      ;;
    *)
      echo "$eff"
      ;;
  esac
}

infer_model_vendor_family() {
  local m
  m="$(printf '%s' "${1:-}" | tr '[:upper:]' '[:lower:]')"
  case "$m" in
    "") echo "unknown" ;;
    *anthropic*|*claude*|*opus*|*sonnet*|*haiku*|*fable*) echo "anthropic" ;;
    *openai*|*gpt*|*codex*|*chatgpt*|o[1-9]*|*[/.:]o[1-9]*) echo "openai" ;;
    *gemin[i]*|*gemma*|google/*|*/google/*) echo "google" ;;
    *deepseek*) echo "deepseek" ;;
    *qwen*|*qwq*) echo "qwen" ;;
    *zhipu*|*chatglm*|glm*|*[/.:-]glm*) echo "glm" ;;
    *moonshot*|*kimi*) echo "moonshot" ;;
    *xai*|*grok*) echo "xai" ;;
    *llama*|meta/*|*/meta/*|*meta.llama*) echo "meta" ;;
    *mistral*|*codestral*|*pixtral*|*ministral*) echo "mistral" ;;
    *) echo "unknown" ;;
  esac
}

detect_host_vendor_family() {
  local host_cli="$1"
  if [[ -n "${GENERATOR_MODEL:-}" ]]; then
    infer_model_vendor_family "$GENERATOR_MODEL"
    return 0
  fi
  local gf_lc
  gf_lc="$(printf '%s' "${GENERATOR_FAMILY:-}" | tr '[:upper:]' '[:lower:]')"
  case "$gf_lc" in
    gemin[i]|google) echo "google"; return 0 ;;
  esac
  case "$host_cli" in
    claude) echo "anthropic" ;;
    codex)  echo "openai" ;;
    *)      echo "unknown" ;;
  esac
}

resolve_cli_vendor_family() {
  local cli="$1"
  local profile="${2:-STANDARD}"
  local mdl
  mdl="$(resolve_model_for_cli "$cli" "$profile")"
  if [[ -n "$mdl" ]]; then
    infer_model_vendor_family "$mdl"
    return 0
  fi
  case "$cli" in
    claude) echo "anthropic" ;;
    codex)  echo "openai" ;;
    *)      echo "unknown" ;;
  esac
}

extract_inline_cmd_model() {
  local raw_cmd="$1"
  local prev_flag="" tok
  for tok in $raw_cmd; do
    tok="${tok#\"}"
    tok="${tok%\"}"
    tok="${tok#\'}"
    tok="${tok%\'}"
    if [[ -n "$prev_flag" ]]; then
      echo "$tok"
      return 0
    fi
    case "$tok" in
      --model|-m) prev_flag="1" ;;
      --model=*)  tok="${tok#--model=}"; tok="${tok#\"}"; tok="${tok%\"}"; tok="${tok#\'}"; tok="${tok%\'}"; echo "$tok"; return 0 ;;
      -m=*)       tok="${tok#-m=}"; tok="${tok#\"}"; tok="${tok%\"}"; tok="${tok#\'}"; tok="${tok%\'}"; echo "$tok"; return 0 ;;
    esac
  done
  echo ""
}

snapshot_worktree_fingerprint() {
  local allowed_out="${1:-}"
  local -a safe_git=(git -c core.fsmonitor=false -c core.hooksPath=/dev/null -c core.quotepath=false)
  local -a raw_git=(git -c core.fsmonitor=false -c core.quotepath=false)
  local grel gp gcommon gcommon_hooks ghooks ghooks_cfg hslot htag hdir hmode cfg_entry cfg_key cfg_esc wti_line wti_p rcfg_primary rcfg_global_root rcfg_dir rcfg_path
  {
    GIT_CONFIG_NOSYSTEM=1 "${safe_git[@]}" rev-parse HEAD 2>/dev/null || echo "NO_HEAD"
    { GIT_CONFIG_NOSYSTEM=1 "${safe_git[@]}" status --porcelain --untracked-files=normal 2>/dev/null || true; } | awk 'substr($0, 4) !~ /^\.wt-meta(\/|$)/ {print}'
    { GIT_CONFIG_NOSYSTEM=1 "${safe_git[@]}" diff --binary --no-ext-diff --no-textconv 2>/dev/null || true; } | cksum
    { GIT_CONFIG_NOSYSTEM=1 "${safe_git[@]}" diff --cached --binary --no-ext-diff --no-textconv 2>/dev/null || true; } | cksum
    gp="$(GIT_CONFIG_NOSYSTEM=1 "${raw_git[@]}" rev-parse --git-path config 2>/dev/null || true)"
    if [[ -n "$gp" ]]; then
      if [[ -L "$gp" ]]; then
        printf 'GL:config->%s\n' "$(readlink "$gp" 2>/dev/null || true)"
      elif [[ -f "$gp" ]]; then
        if GIT_CONFIG_NOSYSTEM=1 "${raw_git[@]}" config --file "$gp" --null --list >/dev/null 2>&1; then
          printf 'GCFG:'
          {
            { GIT_CONFIG_NOSYSTEM=1 "${raw_git[@]}" config --file "$gp" --null --list 2>/dev/null || true; } | while IFS= read -r -d '' cfg_entry; do
              cfg_key="${cfg_entry%%$'\n'*}"
              case "$cfg_key" in
                branch.*|remote.*.gh-resolved|worktrunk.*) continue ;;
              esac
              cfg_esc="${cfg_entry//\\/\\\\}"
              cfg_esc="${cfg_esc//$'\n'/\\n}"
              cfg_esc="${cfg_esc//$'\r'/\\r}"
              printf 'GC:%s\n' "$cfg_esc"
            done || true
          } | cksum
        else
          printf 'GCFG_ERR:'
          cksum "$gp" 2>/dev/null || printf 'GUNREADABLE:config\n'
        fi
      fi
    fi
    for grel in config.worktree HEAD info/attributes info/exclude; do
      gp="$(GIT_CONFIG_NOSYSTEM=1 "${raw_git[@]}" rev-parse --git-path "$grel" 2>/dev/null || true)"
      [[ -n "$gp" ]] || continue
      if [[ -L "$gp" ]]; then
        printf 'GL:%s->%s\n' "$grel" "$(readlink "$gp" 2>/dev/null || true)"
      elif [[ -f "$gp" ]]; then
        cksum "$gp" 2>/dev/null || printf 'GUNREADABLE:%s\n' "$grel"
      fi
    done
    gcommon="$(GIT_CONFIG_NOSYSTEM=1 "${raw_git[@]}" rev-parse --git-common-dir 2>/dev/null || true)"
    if [[ -n "$gcommon" && "$gcommon" != /* ]]; then
      gcommon="${REPO_ROOT}/${gcommon}"
    fi
    gcommon_hooks="${gcommon:+${gcommon%/}/hooks}"
    ghooks_cfg="$(GIT_CONFIG_NOSYSTEM=1 "${raw_git[@]}" config --get core.hooksPath 2>/dev/null || true)"
    ghooks=""
    if [[ -n "$ghooks_cfg" ]]; then
      ghooks="$(GIT_CONFIG_NOSYSTEM=1 "${raw_git[@]}" config --path --get core.hooksPath 2>/dev/null || printf '%s' "$ghooks_cfg")"
      if [[ -n "$ghooks" && "$ghooks" != /* ]]; then
        ghooks="${REPO_ROOT}/${ghooks}"
      fi
    fi
    printf 'GHCFG:%s\n' "$ghooks_cfg"
    for hslot in "DEFAULT:${gcommon_hooks}" "ACTIVE:${ghooks}"; do
      htag="${hslot%%:*}"
      hdir="${hslot#*:}"
      [[ -n "$hdir" ]] || continue
      if [[ "$htag" == "ACTIVE" && -n "$gcommon_hooks" ]]; then
        if [[ "$hdir" == "$gcommon_hooks" ]] || { [[ ! -L "$hdir" && ! -L "$gcommon_hooks" && -e "$hdir" && -e "$gcommon_hooks" && "$hdir" -ef "$gcommon_hooks" ]]; }; then
          continue
        fi
      fi
      if [[ -L "$hdir" ]]; then
        printf 'GHL:%s->%s\n' "$htag" "$(readlink "$hdir" 2>/dev/null || true)"
      elif [[ -d "$hdir" ]]; then
        {
          { find "$hdir" -maxdepth 3 \( -type f -o -type l -o -type d \) -print0 2>/dev/null || true; } | while IFS= read -r -d '' hf; do
            if [[ -L "$hf" ]]; then
              printf 'HL:%s:%s->%s\n' "$htag" "${hf#"$hdir"}" "$(readlink "$hf" 2>/dev/null || true)"
            elif [[ -d "$hf" ]]; then
              printf 'HD:%s:%s\n' "$htag" "${hf#"$hdir"}"
            else
              [[ -x "$hf" ]] && hmode="x" || hmode="-"
              printf 'HF:%s:%s:%s:' "$htag" "$hmode" "${hf#"$hdir"}"
              cksum "$hf" 2>/dev/null || printf 'HUNREADABLE\n'
            fi
          done || true
        } | LC_ALL=C sort
      elif [[ -e "$hdir" ]]; then
        printf 'GHE:%s\n' "$htag"
      fi
    done
    {
      { GIT_CONFIG_NOSYSTEM=1 "${safe_git[@]}" ls-files -o --exclude-standard -z 2>/dev/null || true; } | while IFS= read -r -d '' uf; do
        if [[ -L "$uf" ]]; then
          printf 'L:%s->%s\n' "$uf" "$(readlink "$uf" 2>/dev/null || true)"
          continue
        fi
        [[ -n "$allowed_out" && "$uf" -ef "$allowed_out" ]] && continue
        if [[ -f "$uf" ]]; then
          cksum "$uf" 2>/dev/null || printf 'UNREADABLE:%s\n' "$uf"
        fi
      done || true
    } | LC_ALL=C sort
    {
      { GIT_CONFIG_NOSYSTEM=1 "${safe_git[@]}" ls-files -o -i --exclude-standard --directory -z 2>/dev/null || true; } | while IFS= read -r -d '' igf; do
        case "$igf" in
          .wt-meta|.wt-meta/*) continue ;;
        esac
        if [[ -L "${igf%/}" ]]; then
          printf 'IL:%s->%s\n' "$igf" "$(readlink "${igf%/}" 2>/dev/null || true)"
        elif [[ -f "$igf" ]]; then
          [[ -n "$allowed_out" && "$igf" -ef "$allowed_out" ]] && continue
          cksum "$igf" 2>/dev/null || printf 'IUNREADABLE:%s\n' "$igf"
        else
          printf 'ID:%s\n' "$igf"
        fi
      done || true
    } | LC_ALL=C sort
    if [[ -f "${REPO_ROOT}/.worktreeinclude" && ! -L "${REPO_ROOT}/.worktreeinclude" ]]; then
      while IFS= read -r wti_line || [[ -n "$wti_line" ]]; do
        wti_line="${wti_line%$'\r'}"
        [[ -z "$wti_line" || "$wti_line" == "#"* || "$wti_line" == *".."* ]] && continue
        wti_p="${REPO_ROOT}/${wti_line}"
        if [[ -L "$wti_p" ]]; then
          printf 'WL:%s->%s\n' "$wti_line" "$(readlink "$wti_p" 2>/dev/null || true)"
        elif [[ -f "$wti_p" ]]; then
          [[ -n "$allowed_out" && "$wti_p" -ef "$allowed_out" ]] && continue
          cksum "$wti_p" 2>/dev/null || printf 'WUNREADABLE:%s\n' "$wti_line"
        fi
      done < "${REPO_ROOT}/.worktreeinclude"
    fi
    if [[ -L "${REPO_ROOT}/.wt-meta" ]]; then
      printf 'L:.wt-meta->%s\n' "$(readlink "${REPO_ROOT}/.wt-meta" 2>/dev/null || true)"
    elif [[ -d "${REPO_ROOT}/.wt-meta" ]]; then
      {
        { find "${REPO_ROOT}/.wt-meta" \( -path '*/.wt-meta/release-qa/*/isolated-home' -o -path '*/.wt-meta/release-qa/*/staged-app' \) -prune -o \( -type f -o -type l -o -type d \) -print0 2>/dev/null || true; } | while IFS= read -r -d '' mf; do
          if [[ -L "$mf" ]]; then
            printf 'L:%s->%s\n' "$mf" "$(readlink "$mf" 2>/dev/null || true)"
            continue
          fi
          if [[ -d "$mf" ]]; then
            printf 'D:%s\n' "$mf"
            continue
          fi
          [[ -n "$allowed_out" && "$mf" -ef "$allowed_out" ]] && continue
          cksum "$mf" 2>/dev/null || printf 'UNREADABLE:%s\n' "$mf"
        done || true
      } | LC_ALL=C sort
    fi
    rcfg_primary="$(resolve_primary_worktree_root || true)"
    if [[ -n "$rcfg_primary" ]]; then
      if [[ -L "$rcfg_primary" ]]; then
        printf 'RCFG_PROOTL:%s\n' "$(readlink "$rcfg_primary" 2>/dev/null || true)"
      elif [[ -d "$rcfg_primary" ]] && ! [[ "$rcfg_primary" -ef "$REPO_ROOT" ]]; then
        rcfg_dir="${rcfg_primary}/.wt-meta"
        rcfg_path="${rcfg_dir}/reviewer.env"
        if [[ -L "$rcfg_dir" ]]; then
          printf 'RCFG_DIRL:L3->%s\n' "$(readlink "$rcfg_dir" 2>/dev/null || true)"
        elif [[ -L "$rcfg_path" ]]; then
          printf 'RCFG_FILEL:L3->%s\n' "$(readlink "$rcfg_path" 2>/dev/null || true)"
        elif [[ -f "$rcfg_path" ]]; then
          printf 'RCFG_F:L3:'
          cksum "$rcfg_path" 2>/dev/null || printf 'RCFG_UNREADABLE\n'
        elif [[ -e "$rcfg_path" ]]; then
          printf 'RCFG_OTHER:L3\n'
        else
          printf 'RCFG_ABSENT:L3\n'
        fi
      fi
    fi
    rcfg_global_root="${XDG_CONFIG_HOME:-$HOME/.config}"
    rcfg_dir="${rcfg_global_root}/yh-workflow"
    rcfg_path="${rcfg_dir}/reviewer.env"
    if [[ -L "$rcfg_global_root" ]]; then
      printf 'RCFG_GROOTL:%s\n' "$(readlink "$rcfg_global_root" 2>/dev/null || true)"
    fi
    if [[ -L "$rcfg_dir" ]]; then
      printf 'RCFG_DIRL:L4->%s\n' "$(readlink "$rcfg_dir" 2>/dev/null || true)"
    elif [[ -L "$rcfg_path" ]]; then
      printf 'RCFG_FILEL:L4->%s\n' "$(readlink "$rcfg_path" 2>/dev/null || true)"
    elif [[ -f "$rcfg_path" ]]; then
      printf 'RCFG_F:L4:'
      cksum "$rcfg_path" 2>/dev/null || printf 'RCFG_UNREADABLE\n'
    elif [[ -e "$rcfg_path" ]]; then
      printf 'RCFG_OTHER:L4\n'
    else
      printf 'RCFG_ABSENT:L4\n'
    fi
  } | cksum | awk '{print $1 ":" $2}'
}

select_peer_cli_candidate() {
  local mode="$1"
  local host_gen="$2"
  local non_fatal="${3:-0}"
  local profile="${4:-STANDARD}"
  local strict="${PEER_STRICT:-0}"
  local order_csv="${PEER_FALLBACK_ORDER:-claude,codex,agy,opencode}"
  local pref="" host_upper="" cand host_vendor cand_vendor cand_mdl
  local -a fb_arr=()
  IFS=',' read -r -a fb_arr <<< "$order_csv"

  if [[ "$mode" == "self" ]]; then
    if [[ -n "${PEER_AGENT:-}" ]]; then
      if command -v "$PEER_AGENT" >/dev/null 2>&1; then
        echo "$PEER_AGENT"
        return 0
      elif [[ "$strict" == "1" ]]; then
        [[ "$non_fatal" == "1" ]] && { echo "none-in-PATH"; return 0; }
        echo "ERROR: PEER_STRICT=1 且显式指定的 PEER_AGENT='${PEER_AGENT}' 未在 PATH 中安装！" >&2
        return 2
      else
        [[ "$non_fatal" != "1" ]] && echo "WARNING: 指定的 PEER_AGENT='${PEER_AGENT}' 未安装，按 PEER_FALLBACK_ORDER 自动回退..." >&2
      fi
    elif is_supported_peer_cli "$host_gen" && command -v "$host_gen" >/dev/null 2>&1; then
      echo "$host_gen"
      return 0
    fi

    for cand in "${fb_arr[@]+"${fb_arr[@]}"}"; do
      cand="${cand// /}"
      [[ -z "$cand" ]] && continue
      if command -v "$cand" >/dev/null 2>&1; then
        echo "$cand"
        return 0
      fi
    done

    [[ "$non_fatal" == "1" ]] && { echo "none-in-PATH"; return 0; }
    echo "ERROR: 未在 PATH 中找到任何可用评审 CLI（支持: agy / claude / codex / opencode）！请至少安装其中一个客户端或显式设置 PEER_REVIEW_CMD。" >&2
    return 2
  fi

  # mode == "cross"（严格跨模型家族异构交叉评审: Generator != Reviewer）
  host_vendor="$(detect_host_vendor_family "$host_gen")"
  local layered_agent=""
  layered_agent="$(resolve_layered_nonempty_key "PEER_AGENT")"
  if [[ "$host_gen" == "unknown" ]] && [[ -z "$layered_agent" ]]; then
    [[ "$non_fatal" == "1" ]] && { echo "unknown-host-require-PEER_AGENT"; return 0; }
    echo "ERROR: PEER_REVIEW_MODE=cross 要求异构交叉评审 (Generator != Reviewer)，但当前终端未暴露宿主环境变量 (host=unknown)，无法自动证明异构性！请显式设置异构的 PEER_AGENT / PEER_REVIEW_CMD（或 GENERATOR_FAMILY），或切换为 PEER_REVIEW_MODE=self。" >&2
    return 2
  fi

  case "$host_gen" in
    agy)      host_upper="AGY" ;;
    claude)   host_upper="CLAUDE" ;;
    codex)    host_upper="CODEX" ;;
    opencode) host_upper="OPENCODE" ;;
  esac
  if [[ -n "$host_upper" ]]; then
    pref="$(resolve_layered_nonempty_key "PEER_FOR_${host_upper}" "PEER_AGENT")"
  else
    pref="$layered_agent"
  fi
  if [[ -n "$pref" ]] && [[ "$host_gen" != "unknown" ]] && [[ "$pref" == "$host_gen" ]]; then
    [[ "$non_fatal" == "1" ]] && { echo "conflict-same-as-host(${pref})"; return 0; }
    echo "ERROR: PEER_REVIEW_MODE=cross 要求异构交叉评审 (Generator != Reviewer)，但首选 CLI '${pref}' 与当前编码宿主 (${host_gen}) 同源！请改配异构 CLI 或切换为 PEER_REVIEW_MODE=self。" >&2
    return 2
  fi

  if [[ -n "$pref" ]]; then
    cand_vendor="$(resolve_cli_vendor_family "$pref" "$profile")"
    cand_mdl="$(resolve_model_for_cli "$pref" "$profile")"
    if [[ "$host_vendor" != "unknown" ]] && [[ "$cand_vendor" != "unknown" ]] && [[ "$host_vendor" == "$cand_vendor" ]]; then
      [[ "$non_fatal" == "1" ]] && { echo "conflict-same-vendor-family(${pref}:${cand_vendor})"; return 0; }
      echo "ERROR: PEER_REVIEW_MODE=cross 要求跨模型家族异构评审，但 ${pref} 当前模型 (${cand_mdl:-cli-default}, family=${cand_vendor}) 与宿主 (${host_gen}, family=${host_vendor}) 同属一个模型家族！" >&2
      return 2
    fi
    if command -v "$pref" >/dev/null 2>&1; then
      echo "$pref"
      return 0
    elif [[ "$strict" == "1" ]] || [[ "$host_gen" == "unknown" ]] || [[ "$host_vendor" == "unknown" ]]; then
      [[ "$non_fatal" == "1" ]] && { echo "none-in-PATH"; return 0; }
      echo "ERROR: 指定的异构评审 CLI '${pref}' 未在 PATH 中安装（PEER_STRICT=${strict}, host=${host_gen}），禁止回退至未经异构证明的 CLI！" >&2
      return 2
    else
      [[ "$non_fatal" != "1" ]] && echo "WARNING: 首选异构评审 CLI '${pref}' 未安装，按 PEER_FALLBACK_ORDER 继续寻找异构引擎..." >&2
    fi
  fi

  if [[ "$host_gen" == "unknown" ]] || [[ "$host_vendor" == "unknown" ]]; then
    [[ "$non_fatal" == "1" ]] && { echo "unknown-host-vendor-require-PEER_FOR"; return 0; }
    echo "ERROR: PEER_REVIEW_MODE=cross 下当前宿主 (${host_gen}, vendor=${host_vendor}) 为多模型客户端或未知宿主，无法在自动回退列表中证明跨模型家族异构性！请显式设置 PEER_FOR_AGY / PEER_FOR_OPENCODE / PEER_AGENT（或 GENERATOR_MODEL），或切换为 PEER_REVIEW_MODE=self。" >&2
    return 2
  fi

  for cand in "${fb_arr[@]+"${fb_arr[@]}"}"; do
    cand="${cand// /}"
    [[ -z "$cand" ]] && continue
    [[ "$cand" == "$host_gen" ]] && continue
    cand_vendor="$(resolve_cli_vendor_family "$cand" "$profile")"
    [[ "$cand_vendor" == "unknown" ]] && continue
    [[ "$cand_vendor" == "$host_vendor" ]] && continue
    if command -v "$cand" >/dev/null 2>&1; then
      echo "$cand"
      return 0
    fi
  done

  [[ "$non_fatal" == "1" ]] && { echo "none-heterogeneous-in-PATH"; return 0; }
  echo "ERROR: PEER_REVIEW_MODE=cross 下未找到与当前宿主 (${host_gen}, family=${host_vendor}) 跨模型家族异构的已安装评审 CLI！请安装/配置另一家族模型或切换为 PEER_REVIEW_MODE=self。" >&2
  return 2
}

agy_supports_effort_flag() {
  local mdl="${1:-}"
  case "$mdl" in
    *-none|*-minimal|*-low|*-medium|*-high|*-xhigh|*-max|*orchestrator*)
      return 1
      ;;
    *)
      return 0
      ;;
  esac
}

run_agy_with_effort_guard() {
  local mdl="$1"
  local eff="$2"
  local print_body="$3"
  shift 3
  local -a base_args=("$@")
  if ! agy_supports_effort_flag "$mdl" || [[ -z "$eff" ]]; then
    agy "${base_args[@]}" --print="$print_body" </dev/null
    return $?
  fi
  local err_tmp rc=0
  err_tmp="$(mktemp "${TMPDIR:-/tmp}/yh-agy-err.XXXXXX")"
  agy "${base_args[@]}" --effort "$eff" --print="$print_body" </dev/null 2>"$err_tmp" || rc=$?
  if (( rc != 0 )) && grep -Eiq -e 'invalid model selection|--effort.*(not supported|invalid|unknown|allowed choices)|(unknown|invalid|unsupported).*--effort' "$err_tmp" 2>/dev/null; then
    if [[ "$eff" == "xhigh" || "$eff" == "max" ]]; then
      rc=0
      : > "$err_tmp"
      agy "${base_args[@]}" --effort "high" --print="$print_body" </dev/null 2>"$err_tmp" || rc=$?
    fi
    if (( rc != 0 )) && grep -Eiq -e 'invalid model selection|--effort.*(not supported|invalid|unknown|allowed choices)|(unknown|invalid|unsupported).*--effort' "$err_tmp" 2>/dev/null; then
      rm -f "$err_tmp"
      agy "${base_args[@]}" --print="$print_body" </dev/null
      return $?
    fi
  fi
  [[ -s "$err_tmp" ]] && cat "$err_tmp" >&2
  rm -f "$err_tmp"
  return "$rc"
}

run_claude_with_effort_guard() {
  local eff="$1"
  local prompt_file="$2"
  local instruction="$3"
  shift 3
  local -a base_args=("$@")
  if [[ -z "$eff" ]]; then
    env -u CLAUDECODE -u CLAUDE_CODE_EFFORT_LEVEL claude "${base_args[@]}" -- "$instruction" < "$prompt_file"
    return $?
  fi
  local err_tmp rc=0
  err_tmp="$(mktemp "${TMPDIR:-/tmp}/yh-claude-err.XXXXXX")"
  env -u CLAUDECODE -u CLAUDE_CODE_EFFORT_LEVEL claude "${base_args[@]}" --effort "$eff" -- "$instruction" < "$prompt_file" 2>"$err_tmp" || rc=$?
  if (( rc != 0 )) && grep -Eiq -e '--effort.*(not supported|invalid|unknown|allowed choices)|(unknown|invalid|unsupported).*--effort' "$err_tmp" 2>/dev/null; then
    if [[ "$eff" == "xhigh" || "$eff" == "max" ]]; then
      rc=0
      : > "$err_tmp"
      env -u CLAUDECODE -u CLAUDE_CODE_EFFORT_LEVEL claude "${base_args[@]}" --effort "high" -- "$instruction" < "$prompt_file" 2>"$err_tmp" || rc=$?
    fi
    if (( rc != 0 )) && grep -Eiq -e '--effort.*(not supported|invalid|unknown|allowed choices)|(unknown|invalid|unsupported).*--effort' "$err_tmp" 2>/dev/null; then
      rm -f "$err_tmp"
      env -u CLAUDECODE -u CLAUDE_CODE_EFFORT_LEVEL claude "${base_args[@]}" -- "$instruction" < "$prompt_file"
      return $?
    fi
  fi
  [[ -s "$err_tmp" ]] && cat "$err_tmp" >&2
  rm -f "$err_tmp"
  return "$rc"
}

run_codex_with_effort_guard() {
  local eff="$1"
  local prompt_file="$2"
  shift 2
  local -a base_args=("$@")
  if [[ -z "$eff" ]]; then
    codex exec "${base_args[@]}" -- - < "$prompt_file"
    return $?
  fi
  local err_tmp rc=0
  err_tmp="$(mktemp "${TMPDIR:-/tmp}/yh-codex-err.XXXXXX")"
  codex exec "${base_args[@]}" -c "model_reasoning_effort=\"${eff}\"" -- - < "$prompt_file" 2>"$err_tmp" || rc=$?
  if (( rc != 0 )) && grep -Eiq -e 'model_reasoning_effort|reasoning[._-]effort|(unsupported|invalid|unknown)[[:space:]]+(value|variant|effort)|unknown variant' "$err_tmp" 2>/dev/null; then
    if [[ "$eff" == "xhigh" || "$eff" == "max" ]]; then
      rc=0
      : > "$err_tmp"
      codex exec "${base_args[@]}" -c 'model_reasoning_effort="high"' -- - < "$prompt_file" 2>"$err_tmp" || rc=$?
    fi
    if (( rc != 0 )) && grep -Eiq -e 'model_reasoning_effort|reasoning[._-]effort|(unsupported|invalid|unknown)[[:space:]]+(value|variant|effort)|unknown variant' "$err_tmp" 2>/dev/null; then
      rm -f "$err_tmp"
      codex exec "${base_args[@]}" -- - < "$prompt_file"
      return $?
    fi
  fi
  [[ -s "$err_tmp" ]] && cat "$err_tmp" >&2
  rm -f "$err_tmp"
  return "$rc"
}

invoke_cli_family() {
  local family="$1"
  local prompt_file="$2"
  local resolved_model="${3:-}"
  local mapped_effort="${4:-high}"
  local help_out
  case "$family" in
    agy)
      local prompt_dir prompt_bytes agy_print_arg
      prompt_dir="$(cd "$(dirname "$prompt_file")" && pwd)"
      local -a agy_args=(--sandbox --disable-slash-commands --add-dir "$REPO_ROOT")
      if [[ "$prompt_dir" != "$REPO_ROOT" && "$prompt_dir" != "$REPO_ROOT/"* ]]; then
        agy_args+=(--add-dir "$prompt_dir")
      fi
      [[ -n "$resolved_model" ]] && agy_args+=(--model "$resolved_model")
      prompt_bytes="$(wc -c < "$prompt_file" | tr -d '[:space:]')"
      if [[ "${prompt_bytes:-0}" =~ ^[0-9]+$ ]] && (( prompt_bytes <= 100000 )); then
        agy_print_arg="$(cat "$prompt_file")"
      else
        agy_print_arg="你是独立无状态只读评审员（严禁修改任何文件）。请使用只读文件工具完整读取本地评审输入文件 ${prompt_file} 的全部内容（含文件末尾格式要求，严禁遗漏），严格按其中的评审红线完成审查，并在最后一行单独输出 VERDICT: APPROVED 或 VERDICT: CHANGES_REQUESTED。"
      fi
      run_agy_with_effort_guard "$resolved_model" "$mapped_effort" "$agy_print_arg" "${agy_args[@]}"
      ;;
    claude)
      local -a claude_args=(-p)
      [[ -n "$resolved_model" ]] && claude_args+=(--model "$resolved_model")
      help_out="$(env -u CLAUDECODE -u CLAUDE_CODE_EFFORT_LEVEL claude --help 2>&1 || true)"
      [[ "$help_out" == *"--no-session-persistence"* ]] && claude_args+=(--no-session-persistence)
      [[ "$help_out" == *"--disable-slash-commands"* ]] && claude_args+=(--disable-slash-commands)
      [[ "$help_out" == *"--permission-mode"* ]] && claude_args+=(--permission-mode plan)
      [[ "$help_out" == *"--tools"* ]] && claude_args+=(--tools "Read,Glob,Grep")
      [[ "$help_out" == *"--allowedTools"* ]] && claude_args+=(--allowedTools "Read,Glob,Grep")
      [[ "$help_out" == *"--disallowedTools"* ]] && claude_args+=(--disallowedTools "Bash,Edit,Write,NotebookEdit,WebFetch")
      local claude_eff=""
      [[ -n "$mapped_effort" && "$help_out" == *"--effort"* ]] && claude_eff="$mapped_effort"
      run_claude_with_effort_guard "$claude_eff" "$prompt_file" "请严格按标准输入中的评审规范与 Diff 执行独立无状态只读代码审查，最后一行单独输出 VERDICT。" "${claude_args[@]}"
      ;;
    codex)
      local -a codex_args=(--ephemeral --sandbox read-only)
      [[ -n "$resolved_model" ]] && codex_args+=(-m "$resolved_model")
      run_codex_with_effort_guard "$mapped_effort" "$prompt_file" "${codex_args[@]}"
      ;;
    opencode)
      local -a oc_args=(--archived)
      help_out="$(opencode run --help 2>&1 || true)"
      [[ "$help_out" == *"--agent"* ]] && oc_args+=(--agent plan)
      if [[ -n "$resolved_model" ]]; then
        local oc_model_arg="$resolved_model"
        if [[ "$oc_model_arg" != *"#"* ]] && [[ "${PEER_OPENCODE_EFFORT_VARIANT:-1}" != "0" ]] && [[ -n "$mapped_effort" ]]; then
          oc_model_arg="${oc_model_arg}#${mapped_effort}"
        fi
        oc_args+=(--model "$oc_model_arg")
      fi
      opencode run "${oc_args[@]}" "请严格读取附件中的评审指令与 Diff 执行独立无状态只读审查，最后一行单独输出 VERDICT: APPROVED 或 VERDICT: CHANGES_REQUESTED" --file "$prompt_file" </dev/null
      ;;
    *)
      return 1
      ;;
  esac
}

is_unreplaced_initializer_placeholder() {
  local v="$1"
  [[ "$v" == "<Initializer Agent "* ]] && [[ "$v" == *">" ]] && [[ "${v:1:${#v}-2}" != *"<"* ]] && [[ "${v:1:${#v}-2}" != *">"* ]] && [[ "$v" != *$'\n'* ]]
}

cmd_has_executable_tokens() {
  python3 -c "
import re, sys
dlr, bt = chr(36), chr(96)
redir_re = re.compile(r'^(?:&>>|&>|(?:[0-9]+|\{[A-Za-z_][A-Za-z0-9_]*\})?(?:<<-|<<<|<<|<>|<&|>>|>&|>\||<|>))')
assign_re = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*(?:\[[^\n\r\]]+\])?\+?=')

def fold_cmd(cmd):
    out, q, i, n = [], '', 0, len(cmd)
    while i < n:
        ch = cmd[i]
        if q == \"'\":
            out.append(ch)
            if ch == \"'\":
                q = ''
            i += 1
            continue
        if q == '\"':
            if ch == '\\\\':
                if i + 1 < n and cmd[i + 1] == '\\n':
                    i += 2
                    continue
                if i + 2 < n and cmd[i + 1] == '\\r' and cmd[i + 2] == '\\n':
                    i += 3
                    continue
                if i + 1 < n:
                    out.extend((ch, cmd[i + 1]))
                    i += 2
                    continue
            out.append(ch)
            if ch == '\"':
                q = ''
            i += 1
            continue
        if ch == '\\\\':
            if i + 1 < n and cmd[i + 1] == '\\n':
                i += 2
                continue
            if i + 2 < n and cmd[i + 1] == '\\r' and cmd[i + 2] == '\\n':
                i += 3
                continue
            if i + 1 < n:
                out.extend((ch, cmd[i + 1]))
                i += 2
                continue
        if ch in (\"'\", '\"'):
            q = ch
            out.append(ch)
            i += 1
            continue
        if ch == '#' and (not out or out[-1] in ' \\t\\n\\r;&|()'):
            while i < n and cmd[i] != '\\n':
                i += 1
            continue
        out.append(ch)
        i += 1
    return ''.join(out)

def skip_cmd_subst(s, start_i):
    i, n, depth, q = start_i + 2, len(s), 1, ''
    cs_op, ar_op = dlr + '(', dlr + '(('
    while i < n and depth > 0:
        ch = s[i]
        if q == \"'\":
            if ch == \"'\":
                q = ''
            i += 1
            continue
        if q == '\"':
            if ch == '\\\\' and i + 1 < n:
                i += 2
                continue
            if s.startswith(cs_op, i) and not s.startswith(ar_op, i):
                i = skip_cmd_subst(s, i)
                continue
            if ch == '\"':
                q = ''
            i += 1
            continue
        if ch == '\\\\' and i + 1 < n:
            i += 2
            continue
        if ch in (\"'\", '\"'):
            q = ch
            i += 1
            continue
        if ch == '#' and (i == 0 or s[i - 1] in ' \\t\\n;&|('):
            while i < n and s[i] != '\\n':
                i += 1
            continue
        if s.startswith(cs_op, i) and not s.startswith(ar_op, i):
            i = skip_cmd_subst(s, i)
            continue
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
        i += 1
    return i

def find_hds(ln):
    hds, q, ad, i, n = [], '', 0, 0, len(ln)
    while i < n:
        ch = ln[i]
        if q == \"'\":
            if ch == \"'\":
                q = ''
            i += 1
            continue
        if q == '\"':
            if ch == '\\\\' and i + 1 < n:
                i += 2
                continue
            if ch == '\"':
                q = ''
            i += 1
            continue
        if ch == '\\\\' and i + 1 < n:
            i += 2
            continue
        if ch in (\"'\", '\"'):
            q = ch
            i += 1
            continue
        if ch == '#' and (i == 0 or ln[i - 1] in ' \\t;&|()'):
            break
        if ln[i : i + 2] == '((':
            ad += 1
            i += 2
            continue
        if ad > 0 and ln[i : i + 2] == '))':
            ad -= 1
            i += 2
            continue
        if ad == 0 and ln[i : i + 2] == '<<':
            if (i > 0 and ln[i - 1] == '<') or (i + 2 < n and ln[i + 2] == '<'):
                while i < n and ln[i] == '<':
                    i += 1
                continue
            j = i + 2
            st = False
            if j < n and ln[j] == '-':
                st = True
                j += 1
            while j < n and ln[j] in ' \\t':
                j += 1
            dc, dq = [], ''
            while j < n:
                c = ln[j]
                if dq == \"'\":
                    if c == \"'\":
                        dq = ''
                    else:
                        dc.append(c)
                    j += 1
                    continue
                if dq == '\"':
                    if c == '\"':
                        dq = ''
                        j += 1
                        continue
                    if c == '\\\\' and j + 1 < n and ln[j + 1] in ('\"', '\\\\', dlr, bt):
                        dc.append(ln[j + 1])
                        j += 2
                        continue
                    dc.append(c)
                    j += 1
                    continue
                if c in ' \\t\\r;&|()<>':
                    break
                if c in (\"'\", '\"'):
                    dq = c
                    j += 1
                    continue
                if c == '\\\\' and j + 1 < n:
                    dc.append(ln[j + 1])
                    j += 2
                    continue
                dc.append(c)
                j += 1
            if dc and dq == '':
                hds.append((st, ''.join(dc)))
            i = j
            continue
        i += 1
    return hds

def strip_hds(sc):
    kept, q, hq = [], '', []
    for ln in sc.split('\\n'):
        if hq:
            st, hd = hq[0]
            chk = ln.lstrip('\\t') if st else ln
            if chk.rstrip('\\r') == hd:
                hq.pop(0)
            continue
        wq, i, n = bool(q), 0, len(ln)
        while i < n:
            c = ln[i]
            if q == \"'\":
                if c == \"'\":
                    q = ''
                i += 1
                continue
            if q == '\"':
                if c == '\\\\' and i + 1 < n:
                    i += 2
                    continue
                if c == '\"':
                    q = ''
                i += 1
                continue
            if c == '\\\\' and i + 1 < n:
                i += 2
                continue
            if c in (\"'\", '\"'):
                q = c
                i += 1
                continue
            if c == '#' and (i == 0 or ln[i - 1] in ' \\t;&|()'):
                break
            i += 1
        kept.append(ln)
        if not wq and q == '':
            hq.extend(find_hds(ln))
    return '\\n'.join(kept)

def consume_word(s, start_i):
    n, i, chars, had_q = len(s), start_i, [], False
    cs_open, arith_open, param_open, ansi_q = dlr + '(', dlr + '((', dlr + '{', dlr + \"'\"
    while i < n:
        ch = s[i]
        if ch in ' \\t\\r\\n;&|()<>':
            break
        if ch == \"'\":
            had_q = True
            i += 1
            while i < n and s[i] != \"'\":
                chars.append(s[i])
                i += 1
            if i < n:
                i += 1
            continue
        if ch == '\"':
            had_q = True
            i += 1
            while i < n and s[i] != '\"':
                if s[i] == '\\\\' and i + 1 < n:
                    if s[i + 1] in ('\"', '\\\\', dlr, bt):
                        chars.append(s[i + 1])
                    else:
                        chars.extend((s[i], s[i + 1]))
                    i += 2
                    continue
                if s.startswith(cs_open, i) and not s.startswith(arith_open, i):
                    i = skip_cmd_subst(s, i)
                    chars.append('__SUBST__')
                    continue
                chars.append(s[i])
                i += 1
            if i < n:
                i += 1
            continue
        if s.startswith(ansi_q, i):
            had_q = True
            i += 2
            while i < n and s[i] != \"'\":
                if s[i] == '\\\\' and i + 1 < n:
                    chars.append(s[i + 1])
                    i += 2
                    continue
                chars.append(s[i])
                i += 1
            if i < n:
                i += 1
            continue
        if s.startswith(cs_open, i) and not s.startswith(arith_open, i):
            i = skip_cmd_subst(s, i)
            chars.append('__SUBST__')
            continue
        if s.startswith(param_open, i):
            db, j, bq = 1, i + 2, ''
            while j < n and db > 0:
                bc = s[j]
                if bq == \"'\":
                    if bc == \"'\":
                        bq = ''
                    j += 1
                    continue
                if bq == '\"':
                    if bc == '\\\\' and j + 1 < n:
                        j += 2
                        continue
                    if bc == '\"':
                        bq = ''
                    j += 1
                    continue
                if bc == '\\\\' and j + 1 < n:
                    j += 2
                    continue
                if bc in (\"'\", '\"'):
                    bq = bc
                elif bc == '{':
                    db += 1
                elif bc == '}':
                    db -= 1
                j += 1
            chars.append(s[i:j])
            i = j
            continue
        if ch == bt:
            j = i + 1
            while j < n and s[j] != bt:
                if s[j] == '\\\\' and j + 1 < n:
                    j += 2
                    continue
                j += 1
            chars.append('__SUBST__')
            i = j + 1 if j < n else n
            continue
        if ch == '\\\\' and i + 1 < n:
            had_q = True
            chars.append(s[i + 1])
            i += 2
            continue
        chars.append(ch)
        i += 1
    return i, ''.join(chars), had_q

def skip_parens(s, oi):
    i, n, dp, q = oi + 1, len(s), 1, ''
    cs_op, ar_op, aq = dlr + '(', dlr + '((', dlr + \"'\"
    while i < n and dp > 0:
        c = s[i]
        if q == \"'\":
            if c == \"'\":
                q = ''
            i += 1
            continue
        if q == '\"':
            if c == '\\\\' and i + 1 < n:
                i += 2
                continue
            if s.startswith(cs_op, i) and not s.startswith(ar_op, i):
                i = skip_cmd_subst(s, i)
                continue
            if c == '\"':
                q = ''
            i += 1
            continue
        if s.startswith(aq, i):
            i += 2
            while i < n and s[i] != \"'\":
                i += 2 if (s[i] == '\\\\' and i + 1 < n) else 1
            if i < n:
                i += 1
            continue
        if c == '\\\\' and i + 1 < n:
            i += 2
            continue
        if c in (\"'\", '\"'):
            q = c
            i += 1
            continue
        if c == '#' and (i == 0 or s[i - 1] in ' \\t\\r\\n;&|()'):
            while i < n and s[i] != '\\n':
                i += 1
            continue
        if c == '(':
            dp += 1
        elif c == ')':
            dp -= 1
        i += 1
    return i

def skip_func_body(s, pos):
    n, i = len(s), pos
    while i < n:
        while i < n and s[i] in ' \\t\\r\\n':
            i += 1
        if i < n and s[i] == '#':
            while i < n and s[i] != '\\n':
                i += 1
            continue
        break
    if i >= n:
        return None
    if s[i] == '(':
        ei = skip_parens(s, i)
    elif s[i] == '{' and (i + 1 >= n or s[i + 1] in ' \\t\\r\\n;'):
        dp, j = 1, i + 1
        while j < n and dp > 0:
            c = s[j]
            if c in ' \\t\\r\\n;&|':
                j += 1
                continue
            if c == '(':
                j = skip_parens(s, j)
                continue
            if c == ')':
                j += 1
                continue
            if c == '#':
                while j < n and s[j] != '\\n':
                    j += 1
                continue
            mr = redir_re.match(s[j:])
            if mr:
                j += mr.end()
                while j < n and s[j] in ' \\t':
                    j += 1
                if j < n and s[j] not in '\\r\\n;&|()':
                    j, _, _ = consume_word(s, j)
                continue
            nj, wt, hq = consume_word(s, j)
            if nj <= j:
                j += 1
                continue
            if not hq and wt == '{':
                dp += 1
            elif not hq and wt == '}':
                dp -= 1
            j = nj
        ei = j
    elif s.startswith('[[', i) and (i + 2 >= n or s[i + 2] in ' \\t\\r\\n'):
        j = i + 2
        while j < n:
            if s[j] in ' \\t\\r\\n':
                j += 1
                continue
            nj, wt, hq = consume_word(s, j)
            if nj <= j:
                j += 1
                continue
            j = nj
            if not hq and wt == ']]':
                break
        ei = j
    else:
        return None
    while ei < n:
        while ei < n and s[ei] in ' \\t':
            ei += 1
        mtr = redir_re.match(s[ei:])
        if not mtr:
            break
        ei += mtr.end()
        while ei < n and s[ei] in ' \\t':
            ei += 1
        if ei < n and s[ei] not in '\\r\\n;&|()':
            ei, _, _ = consume_word(s, ei)
    return ei

def try_skip_assign(s, pos):
    n = len(s)
    mid = re.match(r'^[A-Za-z_][A-Za-z0-9_]*', s[pos:])
    if not mid:
        return None
    j = pos + mid.end()
    if j < n and s[j] == '[':
        db, q = 1, ''
        j += 1
        while j < n and db > 0:
            c = s[j]
            if q == \"'\":
                if c == \"'\":
                    q = ''
                j += 1
                continue
            if q == '\"':
                if c == '\\\\' and j + 1 < n:
                    j += 2
                    continue
                if c == '\"':
                    q = ''
                j += 1
                continue
            if c == '\\\\' and j + 1 < n:
                j += 2
                continue
            if c in (\"'\", '\"'):
                q = c
                j += 1
                continue
            if c in '\\r\\n':
                return None
            if c == '[':
                db += 1
            elif c == ']':
                db -= 1
            j += 1
        if db != 0:
            return None
    if j < n and s[j] == '+':
        j += 1
    if j >= n or s[j] != '=':
        return None
    j += 1
    if j < n and s[j] == '(':
        return skip_parens(s, j)
    if j < n and s[j] not in ' \\t\\r\\n;&|()<>':
        ew, _, _ = consume_word(s, j)
        return ew
    return j

folded = fold_cmd(sys.argv[1])
if not folded.strip():
    sys.exit(1)
s = strip_hds(folded)
i, n, found, at_cs, in_tp = 0, len(s), False, True, False
while i < n:
    ch = s[i]
    if ch in ' \\t\\r':
        i += 1
        continue
    if ch in '\\n;()':
        at_cs, in_tp = True, False
        i += 1
        continue
    if ch == '|':
        at_cs, in_tp = True, False
        i += 2 if (i + 1 < n and s[i + 1] in '|&') else 1
        continue
    if ch == '&' and not (i + 1 < n and s[i + 1] == '>'):
        at_cs, in_tp = True, False
        i += 2 if (i + 1 < n and s[i + 1] == '&') else 1
        continue
    if ch == '#':
        while i < n and s[i] != '\\n':
            i += 1
        continue
    if s.startswith('((', i):
        found = True
        break
    mr = redir_re.match(s[i:])
    if mr:
        i += mr.end()
        while i < n and s[i] in ' \\t':
            i += 1
        if i < n and s[i] not in '\\r\\n;&|()':
            i, _, _ = consume_word(s, i)
        continue
    if at_cs:
        ae = try_skip_assign(s, i)
        if ae is not None:
            i = ae
            continue
    ni, wt, hq = consume_word(s, i)
    if ni <= i:
        i += 1
        continue
    raw_sp = s[i:ni]
    i = ni
    if not hq and wt in ('{', '}', '!'):
        at_cs, in_tp = True, False
        continue
    if not hq and at_cs and wt == 'time':
        in_tp = True
        continue
    if in_tp and not hq and wt in ('-p', '--'):
        if wt == '--':
            in_tp = False
        continue
    in_tp = False
    if not hq and at_cs and wt == 'function':
        k = i
        while k < n and s[k] in ' \\t':
            k += 1
        fe, fn, fq = consume_word(s, k)
        if fe > k and not fq and fn not in ('{', '}', '(', ')', ';'):
            k = fe
            while k < n and s[k] in ' \\t':
                k += 1
            if s.startswith('()', k):
                k += 2
            elif k < n and s[k] == '(':
                pk = k + 1
                while pk < n and s[pk] in ' \\t':
                    pk += 1
                if pk < n and s[pk] == ')':
                    k = pk + 1
            fbe = skip_func_body(s, k)
            if fbe is not None:
                i, at_cs = fbe, True
                continue
        break
    if not hq and at_cs and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]*', wt):
        k = i
        while k < n and s[k] in ' \\t':
            k += 1
        if k < n and s[k] == '(':
            pk = k + 1
            while pk < n and s[pk] in ' \\t':
                pk += 1
            if pk < n and s[pk] == ')':
                fbe = skip_func_body(s, pk + 1)
                if fbe is not None:
                    i, at_cs = fbe, True
                    continue
    if at_cs and assign_re.match(raw_sp):
        continue
    found = True
    break
sys.exit(0 if found else 1)
" "$1"
}

run_peer_llm() {
  local prompt_file="$1"
  local output_file="$2"
  local profile="${3:-STANDARD}"
  validate_reviewer_settings || exit 1
  local mode host_gen raw_effort res_model res_effort eff_banner chosen_cli pre_fp post_fp
  local active_cmd="${PEER_REVIEW_CMD:-$DEFAULT_PEER_CMD}"
  local cli_rc=0 sel_rc=0
  local run_out=""
  mode="$(resolve_peer_review_mode)"
  host_gen="$(detect_host_generator)"
  raw_effort="$(resolve_profile_raw_effort "$profile")"
  rm -f "$output_file"
  run_out="$(mktemp "${TMPDIR:-/tmp}/lpr-run-out.XXXXXX")"

  if [[ -n "$active_cmd" ]] && ! is_unreplaced_initializer_placeholder "$active_cmd"; then
    if ! cmd_has_executable_tokens "$active_cmd"; then
      echo "ERROR: PEER_REVIEW_CMD / DEFAULT_PEER_CMD 不能仅包含空白字符或纯注释！" >&2
      exit 1
    fi
    local cmd_head="${active_cmd%% *}"
    cmd_head="${cmd_head##*/}"
    case "$cmd_head" in
      gemin[i])
        echo "ERROR: 旧版 ${cmd_head} CLI 已退役！请改用 agy（Antigravity CLI），或清空 PEER_REVIEW_CMD / DEFAULT_PEER_CMD 交由 v2.4 自动路由。" >&2
        exit 1
        ;;
    esac
    local host_vendor cmd_vendor="" inline_mdl=""
    host_vendor="$(detect_host_vendor_family "$host_gen")"
    if is_supported_peer_cli "$active_cmd"; then
      cmd_vendor="$(resolve_cli_vendor_family "$active_cmd" "$profile")"
    elif is_supported_peer_cli "$cmd_head"; then
      inline_mdl="$(extract_inline_cmd_model "$active_cmd")"
      if [[ -n "$inline_mdl" ]]; then
        cmd_vendor="$(infer_model_vendor_family "$inline_mdl")"
      else
        cmd_vendor="$(resolve_cli_vendor_family "$cmd_head" "$profile")"
      fi
    fi
    if [[ "$mode" == "cross" ]] && { { [[ "$host_gen" != "unknown" ]] && [[ "$cmd_head" == "$host_gen" ]]; } || { [[ "$host_vendor" != "unknown" ]] && [[ -n "$cmd_vendor" ]] && [[ "$cmd_vendor" != "unknown" ]] && [[ "$cmd_vendor" == "$host_vendor" ]]; }; }; then
      if [[ -n "${PEER_REVIEW_CMD:-}" ]]; then
        echo "ERROR: PEER_REVIEW_MODE=cross 要求跨模型家族异构交叉评审，但 PEER_REVIEW_CMD (${active_cmd}) 与当前编码宿主 (${host_gen}, family=${host_vendor}) 同源！" >&2
        exit 2
      fi
      echo "[Peer Review] DEFAULT_PEER_CMD (${cmd_head}) 与当前编码宿主 (${host_gen}) 同源，自动切换至 cross 异构路由..." >&2
    elif [[ "$mode" == "cross" ]] && [[ -z "${PEER_REVIEW_CMD:-}" ]] && { [[ "$host_gen" == "unknown" ]] || [[ "$host_vendor" == "unknown" ]] || [[ -z "$cmd_vendor" ]] || [[ "$cmd_vendor" == "unknown" ]]; }; then
      echo "[Peer Review] 跳过未经跨家族异构证明的 DEFAULT_PEER_CMD (${cmd_head})，转交 cross 严格校验..." >&2
    else
      pre_fp="$(snapshot_worktree_fingerprint "$output_file")" || { rm -f "$output_file"; echo "ERROR [硬熔断 exit=42]: 工作区只读指纹采样失败！" >&2; orca_checkpoint "in-review" "工作区只读指纹采样异常硬熔断，等待人类核查" "--unread"; exit 42; }
      if is_supported_peer_cli "$active_cmd"; then
        if ! command -v "$active_cmd" >/dev/null 2>&1; then
          echo "ERROR: 指定的评审 CLI (${active_cmd}) 未在 PATH 中安装！" >&2
          exit 2
        fi
        res_model="$(resolve_model_for_cli "$active_cmd" "$profile")"
        res_effort="$(map_effort_for_cli "$active_cmd" "$raw_effort")"
        eff_banner="$(format_effective_effort_for_banner "$active_cmd" "$res_model" "$res_effort")"
        echo "[Peer Review] mode=${mode} | host=${host_gen} | reviewer=${active_cmd} | profile=${profile} | model=${res_model:-cli-default} | effort=${eff_banner}" >&2
        (
          exec 9>&-
          invoke_cli_family "$active_cmd" "$prompt_file" "$res_model" "$res_effort"
        ) | (
          exec 9>&-
          tee "$run_out"
        ) || cli_rc=$?
      else
        echo "[Peer Review] mode=${mode} | host=${host_gen} | reviewer=custom-cmd | profile=${profile} | model=${PEER_MODEL:-custom} | effort=${raw_effort}" >&2
        (
          exec 9>&-
          eval "$active_cmd"
        ) < "$prompt_file" | (
          exec 9>&-
          tee "$run_out"
        ) || cli_rc=$?
      fi
      post_fp="$(snapshot_worktree_fingerprint "$output_file")" || { rm -f "$run_out" "$output_file"; echo "ERROR [硬熔断 exit=42]: 工作区只读指纹采样失败！" >&2; orca_checkpoint "in-review" "工作区只读指纹采样异常硬熔断，等待人类核查" "--unread"; exit 42; }
      if [[ "$pre_fp" != "$post_fp" ]]; then
        rm -f "$run_out" "$output_file"
        echo "ERROR [硬熔断 exit=42]: 只读评审红线违规！评审子进程擅自修改了工作区文件、未跟踪文件或评审印章，严禁自动重跑覆盖现场，请人工核查以下变更：" >&2
        GIT_CONFIG_NOSYSTEM=1 git -c core.fsmonitor=false -c core.hooksPath=/dev/null -c core.quotepath=false status --short >&2 || true
        orca_checkpoint "in-review" "只读评审红线违规硬熔断，等待人类核查" "--unread"
        exit 42
      fi
      mv -f "$run_out" "$output_file"
      if (( cli_rc != 0 )); then
        echo "ERROR: 评审 CLI 进程异常退出 (exit=${cli_rc}，可能遭遇 API 限流、网络中断或登录态过期，输出见 ${output_file})。本轮不计入封账轮次，修复后可直接重跑！" >&2
        exit 3
      fi
      return 0
    fi
  fi

  chosen_cli="$(select_peer_cli_candidate "$mode" "$host_gen" "0" "$profile")" || sel_rc=$?
  if (( sel_rc != 0 )); then
    exit "$sel_rc"
  fi
  res_model="$(resolve_model_for_cli "$chosen_cli" "$profile")"
  res_effort="$(map_effort_for_cli "$chosen_cli" "$raw_effort")"
  eff_banner="$(format_effective_effort_for_banner "$chosen_cli" "$res_model" "$res_effort")"
  echo "[Peer Review] mode=${mode} | host=${host_gen} | reviewer=${chosen_cli} | profile=${profile} | model=${res_model:-cli-default} | effort=${eff_banner}" >&2
  pre_fp="$(snapshot_worktree_fingerprint "$output_file")" || { rm -f "$output_file"; echo "ERROR [硬熔断 exit=42]: 工作区只读指纹采样失败！" >&2; orca_checkpoint "in-review" "工作区只读指纹采样异常硬熔断，等待人类核查" "--unread"; exit 42; }
  (
    exec 9>&-
    invoke_cli_family "$chosen_cli" "$prompt_file" "$res_model" "$res_effort"
  ) | (
    exec 9>&-
    tee "$run_out"
  ) || cli_rc=$?
  post_fp="$(snapshot_worktree_fingerprint "$output_file")" || { rm -f "$run_out" "$output_file"; echo "ERROR [硬熔断 exit=42]: 工作区只读指纹采样失败！" >&2; orca_checkpoint "in-review" "工作区只读指纹采样异常硬熔断，等待人类核查" "--unread"; exit 42; }
  if [[ "$pre_fp" != "$post_fp" ]]; then
    rm -f "$run_out" "$output_file"
    echo "ERROR [硬熔断 exit=42]: 只读评审红线违规！评审子进程 (${chosen_cli}) 擅自修改了工作区文件、未跟踪文件或评审印章，严禁自动重跑覆盖现场，请人工核查以下变更：" >&2
    GIT_CONFIG_NOSYSTEM=1 git -c core.fsmonitor=false -c core.hooksPath=/dev/null -c core.quotepath=false status --short >&2 || true
    orca_checkpoint "in-review" "只读评审红线违规硬熔断，等待人类核查" "--unread"
    exit 42
  fi
  mv -f "$run_out" "$output_file"
  if (( cli_rc != 0 )); then
    echo "ERROR: 评审 CLI (${chosen_cli}) 进程异常退出 (exit=${cli_rc}，可能遭遇 API 限流、网络中断或登录态过期，输出见 ${output_file})。本轮不计入封账轮次，修复后可直接重跑！" >&2
    exit 3
  fi
  return 0
}

resolve_input_file() {
  local raw="$1"
  if [[ -f "$raw" ]]; then
    echo "$raw"
  elif [[ -f "${CALLER_PWD}/${raw}" ]]; then
    echo "${CALLER_PWD}/${raw}"
  else
    return 1
  fi
}

REPO_ROOT_REAL="$(cd "$REPO_ROOT" && pwd -P)"

file_sha256() {
  local f="$1"
  if command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$f" | awk '{print $1}'
  elif command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$f" | awk '{print $1}'
  else
    perl -MDigest::SHA=sha256_hex -e 'open(my $fh,"<:raw",$ARGV[0]) or die; local $/; print sha256_hex(<$fh>), "\n";' "$f"
  fi
}

to_repo_rel_path() {
  local target="$1"
  [[ -e "$target" ]] || return 1
  [[ ! -L "$target" ]] || return 1
  local dir base abs_dir full
  dir="$(dirname "$target")"
  base="$(basename "$target")"
  abs_dir="$(cd "$dir" 2>/dev/null && pwd -P)" || return 1
  full="${abs_dir}/${base}"
  if [[ "$full" == "${REPO_ROOT_REAL}/"* ]]; then
    printf '%s\n' "${full#${REPO_ROOT_REAL}/}"
    return 0
  fi
  return 1
}

spec_state_dir_for() {
  local rel="$1"
  local slug
  slug="$(printf "$FMT_STR" "$rel" | tr '/:@ ' '----')"
  printf '%s\n' "${SPEC_STATE_ROOT}/spec-${slug}"
}

spec_rebuttal_cksum() {
  local sdir="$1"
  if [[ -f "${sdir}/rebuttal.md" ]] && [[ -s "${sdir}/rebuttal.md" ]]; then
    cksum < "${sdir}/rebuttal.md" | awk '{print $1 ":" $2}'
  else
    echo ""
  fi
}

spec_decision_cksum() {
  local sdir="$1"
  local dfile="${sdir}/human-decisions.md"
  if [[ -e "$dfile" || -L "$dfile" ]]; then
    ensure_safe_state_path "$dfile"
  fi
  if [[ -f "$dfile" ]] && [[ -s "$dfile" ]]; then
    file_sha256 "$dfile"
  else
    echo ""
  fi
}

is_secret_or_noisy_path() {
  local rel="$1"
  case "$rel" in
    ""|*..*|.git/*|.wt-meta/*|node_modules/*|target/*|dist/*|build/*|.next/*)
      return 0 ;;
    .env|.env.*|*/.env|*/.env.*|.npmrc|*/.npmrc|.pypirc|*/.pypirc|.netrc|*/.netrc)
      return 0 ;;
    *.pem|*.key|*.p12|*.pfx|*.jks|*.keystore|*.kdbx|*.mobileprovision|id_rsa*|*/id_rsa*|id_ed25519*|*/id_ed25519*|*.lock|*.lockb)
      return 0 ;;
    *secret*|*Secret*|*SECRET*|*credential*|*Credential*|*CREDENTIAL*)
      return 0 ;;
  esac
  return 1
}

append_safe_repo_context_files() {
  local out_file="$1"
  local primary_file="${2:-}"
  shift 2 || true
  local -a candidates=()
  local arg tok rel full
  if [[ -f "${REPO_ROOT}/docs/PROJECT_CONTEXT.md" ]] && [[ ! -L "${REPO_ROOT}/docs/PROJECT_CONTEXT.md" ]]; then
    candidates+=("docs/PROJECT_CONTEXT.md")
  fi
  for arg in "$@"; do
    [[ -z "$arg" ]] && continue
    if full="$(resolve_input_file "$arg" 2>/dev/null)" && rel="$(to_repo_rel_path "$full" 2>/dev/null)"; then
      candidates+=("$rel")
    fi
  done
  if [[ -n "$primary_file" ]] && [[ -f "$primary_file" ]]; then
    while IFS= read -r tok; do
      [[ -z "$tok" ]] && continue
      if [[ -f "${REPO_ROOT}/${tok}" ]] && rel="$(to_repo_rel_path "${REPO_ROOT}/${tok}" 2>/dev/null)"; then
        candidates+=("$rel")
      fi
    done < <(awk '
      {
        line = $0
        while (match(line, /\140[^\140]+\140/)) {
          tok = substr(line, RSTART + 1, RLENGTH - 2)
          line = substr(line, RSTART + RLENGTH)
          sub(/:[0-9]+(-[0-9]+)?$/, "", tok)
          sub(/#L[0-9]+.*$/, "", tok)
          gsub(/^[ \t]+|[ \t]+$/, "", tok)
          sub(/^\.\//, "", tok)
          sub(/^\//, "", tok)
          if (tok ~ /^[A-Za-z0-9_.-]+(\/[A-Za-z0-9_.-]+)+$/ && tok !~ /\.\./) {
            print tok
          }
        }
      }
    ' "$primary_file")
  fi

  local primary_rel=""
  if [[ -n "$primary_file" ]]; then
    primary_rel="$(to_repo_rel_path "$primary_file" 2>/dev/null || true)"
  fi
  local seen_list=""
  local attached_cnt=0
  for rel in "${candidates[@]+"${candidates[@]}"}"; do
    [[ -z "$rel" ]] && continue
    [[ "$rel" == "$primary_rel" ]] && continue
    case $'\n'"$seen_list"$'\n' in
      *$'\n'"$rel"$'\n'*) continue ;;
    esac
    seen_list="${seen_list}"$'\n'"${rel}"
    is_secret_or_noisy_path "$rel" && continue
    full="${REPO_ROOT}/${rel}"
    [[ -f "$full" ]] && [[ ! -L "$full" ]] || continue
    if [[ "$rel" != "docs/PROJECT_CONTEXT.md" ]]; then
      git ls-files --error-unmatch "$rel" >/dev/null 2>&1 || continue
    fi
    perl -ne 'exit 1 if /\x00/' "$full" 2>/dev/null || continue
    local max_lines=300
    [[ "$rel" == "docs/PROJECT_CONTEXT.md" ]] && max_lines=400
    local total_lines
    total_lines="$(wc -l < "$full" | awk '{print $1}')"
    printf '\n--- 存量仓库上下文: %s (共 %s 行，截取前 %s 行) ---\n' "$rel" "$total_lines" "$max_lines" >> "$out_file"
    head -n "$max_lines" "$full" >> "$out_file"
    if (( total_lines > max_lines )); then
      printf '\n... [%s 其余 %d 行已省略] ...\n' "$rel" "$(( total_lines - max_lines ))" >> "$out_file"
    fi
    attached_cnt=$(( attached_cnt + 1 ))
    if (( attached_cnt >= 9 )); then
      break
    fi
  done
  if (( attached_cnt == 0 )); then
    printf '\n（未检出额外的存量架构或接口上下文文件）\n' >> "$out_file"
  fi
}

list_hit_contract_paths() {
  local base_sha="$1"
  local head_sha="$2"
  local custom_bounds=""
  if [[ -f "${REPO_ROOT}/.contract-paths" ]] && [[ ! -L "${REPO_ROOT}/.contract-paths" ]]; then
    custom_bounds="$(awk '
      {
        gsub(/\r$/, "")
        sub(/[ \t]*#.*$/, "")
        gsub(/^[ \t]+|[ \t]+$/, "")
        sub(/^[-*][ \t]+/, "")
        gsub(/^\140|\140$/, "")
        gsub(/^[ \t]+|[ \t]+$/, "")
        gsub(/\\/, "/")
        sub(/^\.\//, "")
        sub(/^\//, "")
        sub(/\/\*\*?$/, "/")
      }
      $0 != "" && $0 != "." && $0 !~ /^\*+\/?$/ { print }
    ' "${REPO_ROOT}/.contract-paths")"
  fi

  while IFS= read -r file; do
    [[ -z "$file" ]] && continue
    if awk -v p="$file" 'BEGIN {
      if (p ~ /(^|\/)docs\// || p ~ /\.md$/) exit 1
      if (p ~ /(^|\/)(tests?|__tests__|e2e|testdata)\// ||
          p ~ /(^|\/)test_[^\/]+\.py$/ ||
          p ~ /_test\.(go|py|rs)$/ ||
          p ~ /\.(test|spec)\.[A-Za-z0-9]+$/ ||
          p ~ /Tests?\.(java|kt|cs)$/) exit 1
      if (p ~ /(^|\/)migrations\// ||
          p ~ /(^|\/)alembic\/versions\// ||
          p ~ /(^|\/)schema\.prisma$/ ||
          p ~ /(^|\/)schema\.sql$/ ||
          p ~ /(^|\/)drizzle\/.*schema\.(ts|js)$/ ||
          p ~ /(^|\/)(db|database|sql)\/schema\.(sql|rb|ts|go|rs)$/ ||
          p ~ /\.proto$/ || p ~ /(^|\/)proto\// ||
          p ~ /\.(graphql|gql)$/ ||
          p ~ /(^|\/)(openapi|swagger)\.(ya?ml|json)$/ || p ~ /(^|\/)openapi\// ||
          p ~ /(^|\/)(contracts|api-contracts|shared-types|ipc-contracts)\// ||
          p ~ /(^|\/)src-tauri\/(capabilities|permissions)\//) exit 0
      exit 1
    }'; then
      printf '%s\n' "$file"
      continue
    fi
    if [[ -n "$custom_bounds" ]]; then
      if awk -v p="$file" 'BEGIN {
        if (p ~ /(^|\/)docs\// || p ~ /\.md$/) exit 1
        if (p ~ /(^|\/)(tests?|__tests__|e2e|testdata)\// ||
            p ~ /(^|\/)test_[^\/]+\.py$/ ||
            p ~ /_test\.(go|py|rs)$/ ||
            p ~ /\.(test|spec)\.[A-Za-z0-9]+$/ ||
            p ~ /Tests?\.(java|kt|cs)$/) exit 1
        exit 0
      }'; then
        while IFS= read -r cbound; do
          [[ -z "$cbound" ]] && continue
          local norm_cdir="${cbound%/}/"
          if [[ "$file" == "$cbound" ]] || [[ "$file" == "$norm_cdir"* ]]; then
            printf '%s\n' "$file"
            break
          fi
        done <<< "$custom_bounds"
      fi
    fi
  done < <(git -c core.quotepath=false diff --no-renames --name-only "$base_sha" "$head_sha")
}

require_approved_specs_before_code_r1() {
  local base_sha="$1"
  local head_sha="$2"
  local senv sdir cur_hash stamp_hash
  ensure_safe_state_dir "$SPEC_STATE_ROOT"
  for senv in "${SPEC_STATE_ROOT}"/spec-*/spec-state.env; do
    [[ -e "$senv" || -L "$senv" ]] || continue
    ensure_safe_state_path "$senv"
    [[ -f "$senv" ]] || continue
    sdir="$(dirname "$senv")"
    (
      safe_source_state_file "$senv"
      if [[ -z "${SPEC_REL_PATH:-}" ]] || [[ ! -f "${REPO_ROOT}/${SPEC_REL_PATH}" ]]; then
        exit 0
      fi
      cur_hash="$(file_sha256 "${REPO_ROOT}/${SPEC_REL_PATH}")"
      spec_relevant=0
      if [[ "$cur_hash" == "${SPEC_LAST_SHA256:-}" ]] || [[ "$cur_hash" == "${SPEC_R1_SHA256:-}" ]]; then
        spec_relevant=1
      elif ! git -c core.quotepath=false diff --quiet "$base_sha" "$head_sha" -- "$SPEC_REL_PATH" 2>/dev/null; then
        spec_relevant=1
      fi
      if (( spec_relevant == 1 )); then
        if [[ "${SPEC_HALTED_42:-0}" == "1" ]]; then
          echo "ERROR [前置契约蓝图处于硬熔断锁定态]: '${SPEC_REL_PATH}' 在契约蓝图深审中触发硬熔断（详见 ${SPEC_LAST_VERDICT_FILE:-${sdir}/spec-r2-verdict.md}）！请立即停机交人类架构师裁决。" >&2
          exit 42
        fi
        if [[ ! -f "${sdir}/SPEC_APPROVED" ]]; then
          echo "ERROR [前置契约蓝图尚未封账获批]: 检测到契约蓝图 '${SPEC_REL_PATH}' 仍在契约深审核销中，尚未拿到 SPEC_APPROVED 印章！" >&2
          echo "地基未稳严禁进入代码 r1 评审！请先完成蓝图封账核销: scripts/local-peer-review.sh ${SPEC_NEXT_CMD:-contract-spec-r2} ${SPEC_REL_PATH}" >&2
          exit 1
        fi
      fi
    ) || exit $?
  done

  while IFS= read -r dfile; do
    [[ -z "$dfile" ]] && continue
    case "$dfile" in
      docs/specs/*/*.md|docs/specs/*.md)
        [[ -f "${REPO_ROOT}/${dfile}" ]] || continue
        sdir="$(spec_state_dir_for "$dfile")"
        ensure_safe_state_dir "$sdir"
        ensure_safe_state_path "${sdir}/SPEC_APPROVED"
        cur_hash="$(file_sha256 "${REPO_ROOT}/${dfile}")"
        stamp_hash=""
        [[ -f "${sdir}/SPEC_APPROVED" ]] && stamp_hash="$(cat "${sdir}/SPEC_APPROVED")"
        if [[ "$stamp_hash" != "$cur_hash" ]]; then
          echo "ERROR [新增/修改的模块架构蓝图尚未通过最新契约深审]: 检测到当前分支修改了 '${dfile}'，但尚未持有匹配最新内容的 SPEC_APPROVED 印章！" >&2
          echo "严禁用 30 秒 plan 微审替代或获批后私改蓝图！请先执行: scripts/local-peer-review.sh contract-spec ${dfile}" >&2
          exit 1
        fi
        ;;
    esac
  done < <(git -c core.quotepath=false diff --diff-filter=ACMRT --no-renames --name-only "$base_sha" "$head_sha")
}

is_head_approved() {
  local head_sha
  head_sha="$(git rev-parse HEAD)"
  ensure_safe_state_path "${STATE_DIR}/APPROVED"
  plan_state_run "check-approval-allowed" "$STATE_DIR" || return 1
  [[ -f "${STATE_DIR}/APPROVED" ]] && [[ "$(cat "${STATE_DIR}/APPROVED")" == "$head_sha" ]]
}

require_clean_tracked_tree() {
  local dirty
  dirty="$(git -c core.quotepath=false status --porcelain --untracked-files=normal | awk 'substr($0, 4) !~ /^\.wt-meta(\/|$)/ {print}')"
  if [[ -n "$dirty" ]]; then
    echo "ERROR: 当前 Worktree 存在未提交的改动，请先 git add && git commit 后再发起本地封账评审（确保评审快照 SHA 可精确锚定）：" >&2
    echo "$dirty" >&2
    exit 1
  fi
}

run_deterministic_preflight() {
  if [[ -z "$VERIFY_CMD" ]] || is_unreplaced_initializer_placeholder "$VERIFY_CMD"; then
    echo "[Preflight] 未配置 LOCAL_VERIFY_CMD，跳过本地预检。"
    return 0
  fi
  if ! cmd_has_executable_tokens "$VERIFY_CMD"; then
    echo "ERROR: LOCAL_VERIFY_CMD / DEFAULT_VERIFY_CMD 不能仅包含空白字符或纯注释！" >&2
    exit 1
  fi
  echo "[Preflight] 先跑本地确定性门禁（零 Token 消耗拦截编译/类型/单测错误）: $VERIFY_CMD"
  local pre_rc=0
  if (
    exec 9>&-
    CI="${CI:-true}" bash -e -o pipefail -c "$VERIFY_CMD"
  ) < /dev/null; then
    pre_rc=0
  else
    pre_rc=$?
  fi
  if (( pre_rc != 0 )); then
    echo "ERROR: 本地确定性预检未通过 (exit=${pre_rc})！请先修复编译/类型/单测错误并提交后再发起本地封账评审（本轮未消耗评审轮次）。" >&2
    exit 1
  fi
}

check_diff_hygiene_and_secrets() {
  local base_sha="$1"
  local head_sha="$2"
  local eff_allow_gov="${ALLOW_GOVERNANCE_EDIT:-${SAVED_ALLOW_GOV:-0}}"
  if [[ "$eff_allow_gov" != "1" ]] && [[ ! "$CURRENT_BRANCH" =~ ^(chore|docs|build|ci)/.*(governance|harness|bootstrap|upgrade|agents|workflow|gate|playbook|rules) ]]; then
    local hit_gov
    hit_gov="$(git -c core.quotepath=false diff --no-renames --name-only "$base_sha" "$head_sha" | awk '
      index($0, ".github/") == 1 ||
      index($0, ".agents/skills/ship-stack/") == 1 ||
      index($0, ".agents/skills/ship-release/") == 1 ||
      $0 == ".claude/commands/ship-stack.md" ||
      $0 == ".claude/commands/ship-release.md" ||
      $0 == "scripts/local-peer-review.sh" ||
      $0 == "scripts/release-preflight.sh" ||
      $0 == "orca.yaml" ||
      $0 == ".worktreeinclude" ||
      $0 == ".contract-paths" ||
      $0 == "CONCEPTS.md" || $0 == "AGENTS.md" || $0 == "CLAUDE.md" || $0 == "REVIEW.md" { print }
    ')"
    if [[ -n "$hit_gov" ]]; then
      echo "ERROR: 检测到常规分支改动了受 Gate 1 保护的治理路径或新建了根 CONCEPTS.md（本轮未消耗评审轮次）：" >&2
      echo "$hit_gov" >&2
      echo "若由 /ce-compound 副作用引起，请还原上述文件并仅保留 docs/solutions/**/*.md；若确属人类授权的治理维护（提 PR 将挂 allow-governance-edit 标签），请以 ALLOW_GOVERNANCE_EDIT=1 重跑。" >&2
      exit 1
    fi
  fi
  local leaked_secrets
  leaked_secrets="$(git -c core.quotepath=false diff --no-ext-diff --src-prefix=a/ --dst-prefix=b/ --unified=0 "$base_sha" "$head_sha" -- 'docs/solutions/' | perl -ne '
    if (/^\+\+\+ b\/(.+)/) { $cur = $1; chomp($cur); next; }
    next unless /^\+[^+]/;
    my $ln = substr($_, 1);
    if ($ln =~ /-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY-----/) {
      print "$cur: private-key-header\n";
      next;
    }
    while ($ln =~ /(gh[pousr]_[A-Za-z0-9_]{36,}|github_pat_[A-Za-z0-9_]{40,}|glpat-[A-Za-z0-9_-]{20,}|hf_[A-Za-z0-9]{34,}|npm_[A-Za-z0-9]{36,}|sk-(?:proj|ant-api03|live)-[A-Za-z0-9_-]{24,}|sk-[A-Za-z0-9]{32,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|xox[baprs]-[0-9]{10,}-[0-9A-Za-z-]{16,})/g) {
      my $tok = $1;
      next if $tok =~ /(?:EXAMPLE|REDACTED|PLACEHOLDER|DUMMY|FAKE|MOCK|YOUR_API_KEY)/i;
      next if $tok =~ /(.)\1{6,}/;
      print "$cur: high-confidence-live-token\n";
      last;
    }
  ')"
  if [[ -n "$leaked_secrets" ]]; then
    echo "ERROR: 检测到 docs/solutions/ 经验沉淀文档疑似包含未脱敏的真实私钥或高危凭据（已在外发评审 CLI 前拦截，本轮未消耗评审轮次）：" >&2
    echo "$leaked_secrets" >&2
    echo "请将凭据脱敏为 <REDACTED> 后重新提交再发起评审。" >&2
    exit 1
  fi
}

write_filtered_diff() {
  local base_sha="$1"
  local head_sha="$2"
  local out_file="$3"
  git -c core.quotepath=false diff "${base_sha}..${head_sha}" -- . \
    ':(exclude)*.lock' ':(exclude)*.lockb' \
    ':(exclude)package-lock.json' ':(exclude)*/package-lock.json' \
    ':(exclude)npm-shrinkwrap.json' ':(exclude)*/npm-shrinkwrap.json' \
    ':(exclude)pnpm-lock.yaml' ':(exclude)*/pnpm-lock.yaml' \
    ':(exclude)shrinkwrap.yaml' ':(exclude)*/shrinkwrap.yaml' \
    ':(exclude)Package.resolved' ':(exclude)*/Package.resolved' \
    ':(exclude)go.sum' ':(exclude)*/go.sum' > "$out_file"
}

rebuttal_cksum() {
  if [[ -f "${STATE_DIR}/rebuttal.md" ]] && [[ -s "${STATE_DIR}/rebuttal.md" ]]; then
    cksum < "${STATE_DIR}/rebuttal.md" | awk '{print $1 ":" $2}'
  else
    echo ""
  fi
}

decision_cksum() {
  local dfile="${STATE_DIR}/human-decisions.md"
  if [[ -e "$dfile" || -L "$dfile" ]]; then
    ensure_safe_state_path "$dfile"
  fi
  if [[ -f "$dfile" ]] && [[ -s "$dfile" ]]; then
    file_sha256 "$dfile"
  else
    echo ""
  fi
}

require_valid_verdict() {
  local file="$1"
  local v
  v="$(awk '
    {
      line = $0
      gsub(/\r$/, "", line)
      gsub(/^[ \t*\140]+|[ \t*\140]+$/, "", line)
      if (line == "VERDICT: APPROVED") res = "APPROVED"
      else if (line == "VERDICT: CHANGES_REQUESTED") res = "CHANGES_REQUESTED"
    }
    END { print res }
  ' "$file")"
  if [[ "$v" != "APPROVED" ]] && [[ "$v" != "CHANGES_REQUESTED" ]]; then
    echo "ERROR: 评审 CLI 未返回独立成行的有效判定标记（可能遭遇流式截断、API 限流或格式异常，详见 ${file}）。本轮不计入封账轮次，修复后可直接重跑！" >&2
    exit 3
  fi
  echo "$v"
}

parse_r1_blocker_count() {
  local file="$1"
  awk '
    {
      raw = $0
      gsub(/\r$/, "", raw)
      clean = raw
      gsub(/^[ \t*\140>-]+|[ \t*\140]+$/, "", clean)
      u_clean = toupper(clean)
      if (match(u_clean, /^BLOCKER_COUNT:[ \t]*[0-9]+$/)) {
        val = u_clean
        sub(/^BLOCKER_COUNT:[ \t]*/, "", val)
        explicit_cnt = val + 0
      }
      if (match(clean, /^(###?[ \t]+|[0-9]+\.[ \t]+)?\[[BC][1-9]\]/)) {
        rem = clean
        sub(/^(###?[ \t]+|[0-9]+\.[ \t]+)?/, "", rem)
        head_seen[substr(rem, 1, 4)] = 1
      }
      scan = raw
      while (match(scan, /\[[BC][1-9]\]/)) {
        any_seen[substr(scan, RSTART, RLENGTH)] = 1
        scan = substr(scan, RSTART + RLENGTH)
      }
    }
    END {
      h_cnt = 0
      for (k in head_seen) h_cnt++
      a_cnt = 0
      for (k in any_seen) a_cnt++
      if (explicit_cnt > 0) print explicit_cnt
      else if (h_cnt > 0) print h_cnt
      else if (a_cnt > 0) print a_cnt
      else print 1
    }
  ' "$file"
}

parse_r2_convergence() {
  local file="$1"
  local r1_cnt="$2"
  awk -v r1_cnt="$r1_cnt" '
    BEGIN {
      unres_explicit = -1
      new_reg = 0
      esc = "NONE"
    }
    {
      raw = $0
      gsub(/\r$/, "", raw)
      clean = raw
      gsub(/^[ \t*\140>-]+|[ \t*\140]+$/, "", clean)
      u_clean = toupper(clean)

      if (match(u_clean, /^UNRESOLVED_COUNT:[ \t]*[0-9]+$/)) {
        val = u_clean
        sub(/^UNRESOLVED_COUNT:[ \t]*/, "", val)
        unres_explicit = val + 0
      } else if (match(u_clean, /^NEW_REGRESSIONS:[ \t]*[0-9]+$/)) {
        val = u_clean
        sub(/^NEW_REGRESSIONS:[ \t]*/, "", val)
        new_reg = val + 0
      } else if (match(u_clean, /^ESCALATION_REASON:[ \t]*[A-Z0-9_]+$/)) {
        val = u_clean
        sub(/^ESCALATION_REASON:[ \t]*/, "", val)
        if (val == "ARCH_CONTRACT_CONFLICT" || val == "ISOMORPHIC_STOP_LOSS") esc = val
      }

      if (u_clean ~ /^(===|VERDICT:|UNRESOLVED_COUNT:|NEW_REGRESSIONS:|ESCALATION_REASON:)/) {
        cur_bid = ""
      }
      u_line = toupper(raw)
      has_unres = (u_line ~ /(^|[^A-Z])UNRESOLVED([^A-Z]|$)/ || raw ~ /(未解决|未核销|待修|唯一待修|仍存在|尚未修复)/)
      has_res = (u_line ~ /(^|[^A-Z])RESOLVED([^A-Z]|$)/ || raw ~ /(已核销|已解决|已修复)/)
      pol = ""
      if (has_unres && !has_res) pol = "UNRESOLVED"
      else if (has_res && !has_unres) pol = "RESOLVED"
      else if (has_unres && has_res) pol = "MIXED"

      n_bids = 0
      scan_b = raw
      while (match(scan_b, /\[[BC][1-9]\]/)) {
        n_bids++
        line_bids[n_bids] = substr(scan_b, RSTART, RLENGTH)
        scan_b = substr(scan_b, RSTART + RLENGTH)
      }
      if (n_bids > 0) {
        cur_bid = (n_bids == 1) ? line_bids[1] : ""
        if (pol == "UNRESOLVED" || pol == "RESOLVED") {
          for (bi = 1; bi <= n_bids; bi++) {
            bkey = line_bids[bi]
            if (pol == "UNRESOLVED") item_state[bkey] = "UNRESOLVED"
            else if (item_state[bkey] != "UNRESOLVED") item_state[bkey] = "RESOLVED"
          }
        }
      } else if (cur_bid != "" && (pol == "UNRESOLVED" || pol == "RESOLVED")) {
        if (pol == "UNRESOLVED") item_state[cur_bid] = "UNRESOLVED"
        else if (item_state[cur_bid] != "UNRESOLVED") item_state[cur_bid] = "RESOLVED"
      }
    }
    END {
      unres_tags = 0
      res_tags = 0
      for (k in item_state) {
        if (item_state[k] == "UNRESOLVED") unres_tags++
        else if (item_state[k] == "RESOLVED") res_tags++
      }
      if (unres_explicit >= 0) {
        m = unres_explicit
      } else if (unres_tags > 0) {
        m = unres_tags
      } else if (res_tags > 0 && res_tags < r1_cnt) {
        m = r1_cnt - res_tags
      } else {
        m = r1_cnt
      }
      if (m == 0 && new_reg == 0) {
        m = 1
      }
      printf "%d|%d|%s\n", m, new_reg, esc
    }
  ' "$file"
}

resolve_minor_ledger_base() {
  local gcommon=""
  gcommon="$(GIT_CONFIG_NOSYSTEM=1 git -C "$REPO_ROOT" rev-parse --git-common-dir 2>/dev/null || true)"
  if [[ -n "$gcommon" && "$gcommon" != /* ]]; then
    gcommon="${REPO_ROOT}/${gcommon}"
  fi
  if [[ -n "$gcommon" ]]; then
    local trimmed="${gcommon%/}"
    if [[ -L "$trimmed" ]]; then
      echo "ERROR: 拒绝访问符号链接 Git 公共目录: ${gcommon}" >&2
      return 1
    fi
    if [[ -d "$trimmed" ]]; then
      local canon_common=""
      canon_common="$(cd "$trimmed" 2>/dev/null && pwd -P || true)"
      if [[ -n "$canon_common" ]]; then
        printf '%s\n' "$canon_common"
        return 0
      fi
    fi
  fi
  printf '%s\n' "$REPO_ROOT"
}

minor_ledger_run() {
  local mode="$1"
  local verdict_file="${2:-}"
  local branch_name="${3:-}"
  local head_sha="${4:-}"
  local round_tag="${5:-}"
  local ledger_base=""
  ledger_base="$(resolve_minor_ledger_base)" || return 1
  local ledger_dir=""
  if [[ "$ledger_base" -ef "$REPO_ROOT" ]]; then
    ledger_dir="${ledger_base}/.wt-meta"
  else
    ledger_dir="${ledger_base}/yh-workflow"
  fi
  local ledger_file="${ledger_dir}/minor-ledger.md"
  local lock_file="${ledger_dir}/minor-ledger.lock"
  # Validate only the ledger/lock paths and their ancestors (never recursively scan .wt-meta/release-qa/staged-app symlinks)
  ensure_safe_state_path "$ledger_file" "$ledger_base"
  ensure_safe_state_path "$lock_file" "$ledger_base"
  local primary_wt=""
  primary_wt="$(resolve_primary_worktree_root || true)"
  local short_sha="${head_sha:0:7}"
  python3 - "$mode" "$ledger_base" "$ledger_dir" "$verdict_file" "$branch_name" "$short_sha" "$round_tag" "$REPO_ROOT" "$primary_wt" <<'PY'
import errno
import fcntl
import os
import re
import stat
import sys

mode, ledger_base, ledger_dir, verdict_file, branch_name, short_sha, round_tag, repo_root, primary_root = sys.argv[1:10]
ledger_file = os.path.join(ledger_dir, "minor-ledger.md")
lock_file = os.path.join(ledger_dir, "minor-ledger.lock")
HEADER = (
    "# Minor Review Ledger (Non-Blocking P2 / P3 — Batch Cleanup Backlog)\n"
    "\n"
    "<!-- Persistent Git-common-dir untracked backlog (survives linked worktree removal & isolated from .wt-meta fingerprints). Do NOT fix during PR landing. -->\n"
    "\n"
)
MINOR_LINE_RE = re.compile(r"^- \[P[23]\] \([^)]*\) (.+)$")
RAW_MINOR_RE = re.compile(r"^[ \t]*[-*][ \t]*\[([Pp][23])\][ \t]*(.+)$")
TRAILER_RE = re.compile(r"^(?:BLOCKER_COUNT|UNRESOLVED_COUNT|NEW_REGRESSIONS|ESCALATION_REASON|VERDICT):")


def fail_symlink(path: str, bad: str) -> None:
    sys.stderr.write("ERROR: 拒绝访问包含符号链接的状态路径: %s (发现软链接组件: %s)\n" % (path, bad))
    sys.exit(1)


def check_no_symlink_chain(target: str, stop_dir: str) -> None:
    cur = os.path.normpath(target)
    stop_norm = os.path.normpath(stop_dir)
    while cur and cur != "/" and cur != ".":
        if os.path.islink(cur):
            fail_symlink(target, cur)
        if cur == stop_norm:
            break
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent


def norm_body(text: str) -> str:
    return re.sub(r"[ \t]+", " ", text).strip()


def open_nofollow(path: str, flags: int, perm: int = 0o644) -> int:
    of = flags | getattr(os, "O_NOFOLLOW", 0)
    try:
        return os.open(path, of, perm)
    except OSError as exc:
        if exc.errno in (errno.ELOOP, errno.EMLINK):
            fail_symlink(path, path)
        raise


check_no_symlink_chain(ledger_file, ledger_base)
check_no_symlink_chain(lock_file, ledger_base)

legacy_files = []
seen_legacy = set()
for root in (repo_root, primary_root):
    if not root:
        continue
    cand = os.path.normpath(os.path.join(root, ".wt-meta", "minor-ledger.md"))
    if cand in seen_legacy or cand == os.path.normpath(ledger_file):
        continue
    seen_legacy.add(cand)
    if os.path.lexists(cand):
        check_no_symlink_chain(cand, root)
        if os.path.isfile(cand):
            legacy_files.append(cand)

new_entries = []
if mode == "record" and verdict_file and os.path.isfile(verdict_file):
    in_minor = False
    with open(verdict_file, "r", encoding="utf-8", errors="replace") as vf:
        for raw_ln in vf:
            raw = raw_ln.rstrip("\r\n")
            u = raw.upper()
            if re.match(r"^===[ \t]*NON_BLOCKING_MINORS", u):
                in_minor = True
                continue
            if in_minor and (u.startswith("===") or TRAILER_RE.match(u)):
                in_minor = False
                continue
            if not in_minor:
                continue
            m = RAW_MINOR_RE.match(raw)
            if not m:
                continue
            sev = "[" + m.group(1).upper() + "]"
            body = norm_body(m.group(2))
            if body and not re.match(r"^(?:NONE|无)$", body, flags=re.I):
                new_entries.append((sev, body))

if mode == "print" and not legacy_files and not os.path.lexists(ledger_file):
    print("[Minor Ledger] 当前仓库持久台账 (%s) 无未清理的 P2/P3 非阻断项。" % ledger_file)
    sys.exit(0)

if mode == "record" and not new_entries and not legacy_files:
    sys.exit(0)

try:
    os.makedirs(ledger_dir, exist_ok=True)
    check_no_symlink_chain(ledger_file, ledger_base)
    check_no_symlink_chain(lock_file, ledger_base)

    lock_fd = open_nofollow(lock_file, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        check_no_symlink_chain(ledger_file, ledger_base)
        lfd = open_nofollow(ledger_file, os.O_CREAT | os.O_RDWR, 0o644)
        try:
            st = os.fstat(lfd)
            if not stat.S_ISREG(st.st_mode):
                sys.stderr.write("ERROR: Minor 台账路径不是常规文件: %s\n" % ledger_file)
                sys.exit(1)
            with os.fdopen(lfd, "r+", encoding="utf-8", errors="replace") as lf:
                lfd = -1
                existing_txt = lf.read()
                seen_bodies = set()
                for eln in existing_txt.splitlines():
                    em = MINOR_LINE_RE.match(eln)
                    if em:
                        seen_bodies.add(norm_body(em.group(1)))

                chunks = []
                if not existing_txt:
                    chunks.append(HEADER)

                for leg_path in legacy_files:
                    rfd = open_nofollow(leg_path, os.O_RDONLY, 0o644)
                    with os.fdopen(rfd, "r", encoding="utf-8", errors="replace") as rf:
                        for lln in rf:
                            lln_s = lln.rstrip("\r\n")
                            lm = MINOR_LINE_RE.match(lln_s)
                            if not lm:
                                continue
                            lb = norm_body(lm.group(1))
                            if lb and lb not in seen_bodies:
                                seen_bodies.add(lb)
                                chunks.append(lln_s + "\n")

                new_cnt = 0
                for sev, body in new_entries:
                    if body not in seen_bodies:
                        seen_bodies.add(body)
                        chunks.append("- %s (%s@%s %s) %s\n" % (sev, branch_name, short_sha, round_tag, body))
                        new_cnt += 1

                if chunks:
                    lf.seek(0, os.SEEK_END)
                    if existing_txt and not existing_txt.endswith("\n"):
                        lf.write("\n")
                    lf.write("".join(chunks))
                    lf.flush()
                    os.fsync(lf.fileno())
                    final_txt = existing_txt + ("\n" if existing_txt and not existing_txt.endswith("\n") else "") + "".join(chunks)
                else:
                    final_txt = existing_txt

                if mode == "record" and new_cnt > 0:
                    print(
                        "[Minor Ledger] 已自动登记 %d 条非阻断 P2/P3 项至持久台账 %s（存放在 Git 公共目录，跨 Worktree 回收不丢失且与 .wt-meta 只读指纹完全隔离；本 PR 严禁为此修改或重跑 CI，查看命令: scripts/local-peer-review.sh minors）。"
                        % (new_cnt, ledger_file)
                    )
                elif mode == "print":
                    if not any(MINOR_LINE_RE.match(ln) for ln in final_txt.splitlines()):
                        print("[Minor Ledger] 当前仓库持久台账 (%s) 无未清理的 P2/P3 非阻断项。" % ledger_file)
                    else:
                        sys.stdout.write(final_txt)
                        if final_txt and not final_txt.endswith("\n"):
                            sys.stdout.write("\n")
                        print("")
                        print("[提示] 持久台账路径: %s（存放在 Git 公共目录，跨 Worktree 回收自动保留且与 .wt-meta 只读指纹隔离）；攒满 15–20 条或阶段收口时可同步至 GitHub Issue ([Ledger] Minor Review Backlog) 或单开 1 个 chore/minor-cleanup PR 集中清理。" % ledger_file)
        finally:
            if lfd >= 0:
                os.close(lfd)
    finally:
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
        except OSError:
            pass
        os.close(lock_fd)
except OSError as exc:
    sys.stderr.write("ERROR: Minor 台账读写失败 (%s): %s\n" % (ledger_file, exc))
    sys.exit(1)
PY
}

record_minor_ledger() {
  local verdict_file="$1"
  local branch_name="$2"
  local head_sha="$3"
  local round_tag="$4"
  [[ -f "$verdict_file" ]] || return 0
  minor_ledger_run "record" "$verdict_file" "$branch_name" "$head_sha" "$round_tag"
}

acquire_branch_lock_exec() {
  local lock_file="$1"
  local script_self="$2"
  local orig_pwd="$3"
  shift 3
  exec python3 - "$lock_file" "$script_self" "$orig_pwd" "$@" <<'PY'
import fcntl
import os
import stat
import sys

lock_file, script_self, orig_pwd = sys.argv[1], sys.argv[2], sys.argv[3]
argv = sys.argv[4:]
lock_dir = os.path.dirname(lock_file)
if os.path.islink(lock_file):
    sys.stderr.write("ERROR: 拒绝使用符号链接分支锁文件: %s\n" % lock_file)
    sys.exit(1)
flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
try:
    fd = os.open(lock_file, flags, 0o600)
except OSError as exc:
    sys.stderr.write("ERROR: 无法打开分支互斥锁 (%s): %s\n" % (lock_file, exc))
    sys.exit(1)
try:
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode):
        sys.stderr.write("ERROR: 分支互斥锁必须为常规文件: %s\n" % lock_file)
        sys.exit(1)
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    os.close(fd)
    sys.stderr.write("ERROR: 另一个评审或重置进程正在操作当前分支状态，请等待其完成后重试。\n")
    sys.exit(1)
except OSError as exc:
    os.close(fd)
    sys.stderr.write("ERROR: 分支互斥锁加锁失败 (%s): %s\n" % (lock_file, exc))
    sys.exit(1)
if fd != 9:
    os.dup2(fd, 9)
    os.close(fd)
os.set_inheritable(9, True)
env = dict(os.environ)
env["LPR_BRANCH_LOCK_PID"] = str(os.getpid())
env["LPR_BRANCH_LOCK_DIR"] = lock_dir
env["LPR_ORIG_CALLER_PWD"] = orig_pwd
os.execvpe("/bin/bash", ["/bin/bash", script_self, *argv], env)
PY
}

plan_state_run() {
  python3 - "$@" <<'PY'
import base64
import datetime
import hashlib
import json
import os
import re
import secrets
import stat
import subprocess
import sys

MAX_PLAN_BYTES = 262144
VALID_STATUSES = ("PLAN_NONE", "PLAN_APPROVED", "PLAN_REJECTED")
NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)


def fsync_dir(dpath):
    try:
        dfd = os.open(dpath, os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
    except OSError:
        pass


def safe_unlink(path):
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return
    if stat.S_ISDIR(st.st_mode):
        return
    try:
        os.unlink(path)
        fsync_dir(os.path.dirname(path))
    except FileNotFoundError:
        pass


def atomic_write_bytes(target_path, raw_bytes):
    try:
        st = os.lstat(target_path)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
            raise OSError("refusing to overwrite non-regular/symlink target: %s" % target_path)
    except FileNotFoundError:
        pass
    parent = os.path.dirname(target_path)
    tmp_path = os.path.join(parent, ".plan-tmp-%d-%s" % (os.getpid(), secrets.token_hex(6)))
    fd = os.open(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | NOFOLLOW, 0o600)
    try:
        mv = memoryview(raw_bytes)
        written = 0
        while written < len(mv):
            written += os.write(fd, mv[written:])
        os.fsync(fd)
    except BaseException:
        os.close(fd)
        safe_unlink(tmp_path)
        raise
    else:
        os.close(fd)
    os.replace(tmp_path, target_path)
    fsync_dir(parent)


def atomic_write_json(target_path, payload):
    raw = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    atomic_write_bytes(target_path, raw)


def read_regular_nofollow(path, max_bytes=None):
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
        raise ValueError("symlink_or_non_regular")
    if max_bytes is not None and st.st_size > max_bytes:
        raise ValueError("too_large")
    fd = os.open(path, os.O_RDONLY | NOFOLLOW)
    chunks = []
    total = 0
    try:
        while True:
            buf = os.read(fd, 65536)
            if not buf:
                break
            total += len(buf)
            if max_bytes is not None and total > max_bytes:
                raise ValueError("too_large")
            chunks.append(buf)
    finally:
        os.close(fd)
    return b"".join(chunks)


def load_plan_state(plan_path):
    try:
        raw = read_regular_nofollow(plan_path, max_bytes=MAX_PLAN_BYTES * 2 + 8192)
    except FileNotFoundError:
        return False, None, None
    except (OSError, ValueError) as exc:
        return True, None, str(exc)
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return True, None, "invalid_json"
    if not isinstance(data, dict):
        return True, None, "invalid_schema"
    rev = data.get("revision")
    st_val = data.get("status")
    src = data.get("source")
    sha = data.get("sha256")
    app_at = data.get("approved_at")
    content = data.get("content")
    if isinstance(rev, bool) or not isinstance(rev, int) or rev < 0:
        return True, None, "invalid_revision"
    if st_val not in VALID_STATUSES:
        return True, None, "invalid_status"
    if not all(isinstance(v, str) for v in (src, sha, app_at, content)):
        return True, None, "invalid_fields"
    if st_val == "PLAN_APPROVED":
        if not content:
            return True, None, "empty_approved_content"
        calc = hashlib.sha256(content.encode("utf-8")).hexdigest()
        if calc != sha:
            return True, None, "sha256_mismatch"
    else:
        if content != "" or sha != "" or app_at != "":
            return True, None, "unexpected_nonempty_fields_for_" + st_val
        if st_val == "PLAN_NONE" and src != "":
            return True, None, "unexpected_source_for_PLAN_NONE"
    return True, data, None


action = sys.argv[1]
state_dir = sys.argv[2]
plan_path = os.path.join(state_dir, "plan-state.json")
approved_path = os.path.join(state_dir, "APPROVED")

if action == "stage":
    in_file, cand_file = sys.argv[3], sys.argv[4]
    try:
        raw = read_regular_nofollow(in_file, max_bytes=MAX_PLAN_BYTES)
    except FileNotFoundError:
        sys.stderr.write("ERROR: 找不到计划文档: %s\n" % in_file)
        sys.exit(1)
    except ValueError as exc:
        if str(exc) == "too_large":
            sys.stderr.write("ERROR: 计划文档体积超过 %d 字节上限，请精简后再审: %s\n" % (MAX_PLAN_BYTES, in_file))
        else:
            sys.stderr.write("ERROR: 计划文档必须为常规非符号链接文件: %s\n" % in_file)
        sys.exit(1)
    except OSError as exc:
        sys.stderr.write("ERROR: 无法读取计划文档 (%s): %s\n" % (in_file, exc))
        sys.exit(1)
    if not raw.strip():
        sys.stderr.write("ERROR: 计划文档内容为空: %s\n" % in_file)
        sys.exit(1)
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError:
        sys.stderr.write("ERROR: 计划文档必须为有效 UTF-8 文本: %s\n" % in_file)
        sys.exit(1)
    atomic_write_bytes(cand_file, raw)
    print(hashlib.sha256(raw).hexdigest())

elif action == "publish":
    verdict, source_label, cand_file = sys.argv[3], sys.argv[4], sys.argv[5]
    exists, data, err = load_plan_state(plan_path)
    if exists and err:
        safe_unlink(cand_file)
        sys.stderr.write("ERROR: %s 已损坏或为符号链接 (%s)，拒绝覆盖！请先排查或执行 reset。\n" % (plan_path, err))
        sys.exit(1)
    old_rev = data["revision"] if exists else 0
    old_status = data["status"] if exists else "PLAN_NONE"
    old_sha = data["sha256"] if exists else ""
    try:
        raw = read_regular_nofollow(cand_file, max_bytes=MAX_PLAN_BYTES)
        cand_text = raw.decode("utf-8")
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        safe_unlink(cand_file)
        sys.stderr.write("ERROR: 计划候选快照读取失败 (%s): %s\n" % (cand_file, exc))
        sys.exit(1)
    cand_sha = hashlib.sha256(cand_text.encode("utf-8")).hexdigest()
    utc_now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if verdict == "APPROVED":
        if old_status == "PLAN_APPROVED" and old_sha == cand_sha:
            safe_unlink(cand_file)
            sys.exit(0)
        safe_unlink(approved_path)
        atomic_write_json(
            plan_path,
            {
                "revision": old_rev + 1,
                "status": "PLAN_APPROVED",
                "source": source_label,
                "sha256": cand_sha,
                "approved_at": utc_now,
                "content": cand_text,
            },
        )
    else:
        atomic_write_json(
            plan_path,
            {
                "revision": old_rev + 1,
                "status": "PLAN_REJECTED",
                "source": source_label,
                "sha256": "",
                "approved_at": "",
                "content": "",
            },
        )
        safe_unlink(approved_path)
    safe_unlink(cand_file)

elif action == "has-approved-plan":
    exists, data, err = load_plan_state(plan_path)
    if exists and err:
        sys.exit(2)
    if exists and data["status"] == "PLAN_REJECTED":
        sys.exit(2)
    if exists and data["status"] == "PLAN_APPROVED":
        sys.exit(0)
    sys.exit(1)

elif action == "verify-and-render":
    prompt_out, review_mode, diff_loc_s, spec_pairs_raw, repo_root, head_sha = (
        sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6], sys.argv[7], sys.argv[8]
    )
    diff_loc = int(diff_loc_s)
    spec_pairs = []
    injected_spec_chunks = []
    for ln in spec_pairs_raw.splitlines():
        if "\t" in ln:
            sp_rel, sp_sha = ln.split("\t", 1)
            if sp_rel and sp_sha:
                full_sp = os.path.join(repo_root, sp_rel)
                try:
                    disk_bytes = read_regular_nofollow(full_sp, max_bytes=MAX_PLAN_BYTES)
                    disk_text = disk_bytes.decode("utf-8")
                except (FileNotFoundError, OSError, ValueError, UnicodeDecodeError):
                    continue
                if hashlib.sha256(disk_bytes).hexdigest() != sp_sha:
                    continue
                rb = subprocess.run(
                    ["git", "-C", repo_root, "cat-file", "blob", "%s:%s" % (head_sha, sp_rel)],
                    capture_output=True,
                    check=False,
                )
                if rb.returncode == 0 and hashlib.sha256(rb.stdout).hexdigest() == sp_sha:
                    spec_pairs.append([sp_rel, sp_sha])
                    injected_spec_chunks.append(
                        "\n--- 已绑定核验契约蓝图原文: %s (SHA256: %s) ---\n%s\n"
                        % (sp_rel, sp_sha, disk_text)
                    )
    exists, data, err = load_plan_state(plan_path)
    if exists and err:
        sys.stderr.write("ERROR: %s 已损坏、被篡改或为符号链接 (%s)，拒绝进入评审！\n" % (plan_path, err))
        sys.exit(1)
    if exists and data["status"] == "PLAN_REJECTED":
        sys.stderr.write("ERROR: 当前分支的计划评审处于 PLAN_REJECTED 状态（来源: %s），严禁跳过计划修正直接进入代码评审！请修订计划并重新运行 scripts/local-peer-review.sh plan <plan.md> 获批后再执行 r1。\n" % data["source"])
        sys.exit(1)
    spec_section = ""
    if review_mode == "contract" and injected_spec_chunks:
        spec_section = (
            "\n=== 已绑定并核验的契约蓝图完整原文（Contract-Spec 完整验收依据，未经截断） ==="
            + "".join(injected_spec_chunks)
        )
    if exists and data["status"] == "PLAN_APPROVED":
        header = (
            "\n=== 已批复计划与需求指北针快照（North Star Plan-to-Diff 强制对账） ===\n"
            "[来源: %s | Revision: %d | SHA256: %s]\n"
            "【P1 需求指北针强制对账红线】：你必须逐条核对下方已批复计划中的每一条核心需求（指北针）与验收交付项。"
            "凡计划承诺落为可执行代码、脚本、测试或 CI 工作流的条款，若在实际 Diff 中被静默删减、缩水、跳过或降级为纯文档建议"
            "（且无已登记人类裁决显式缩窄范围），必须作为 P1 阻断项（CHANGES_REQUESTED）打回！\n\n"
            % (data["source"], data["revision"], data["sha256"])
        )
        atomic_write_bytes(prompt_out, (spec_section + header + data["content"] + "\n").encode("utf-8"))
        print("APPROVED|%d|%s|0|" % (data["revision"], data["sha256"]))
    else:
        rev = data["revision"] if exists else 0
        if review_mode == "contract" and len(spec_pairs) >= 1:
            atomic_write_bytes(prompt_out, spec_section.encode("utf-8"))
            spec_b64 = base64.b64encode(json.dumps(spec_pairs, ensure_ascii=False).encode("utf-8")).decode("ascii")
            print("SPEC_EXEMPT|%d||1|%s" % (rev, spec_b64))
        elif diff_loc < 30:
            atomic_write_bytes(prompt_out, spec_section.encode("utf-8"))
            print("LOC_EXEMPT|%d||0|" % rev)
        else:
            atomic_write_bytes(prompt_out, b"")
            sys.stderr.write(
                "ERROR: 当前分支非锁文件变更达 %d 行 (>= 30 行小修豁免阈值)，且缺少已批准的前置计划 (PLAN_APPROVED) "
                "或可完整注入的已绑定契约蓝图 (SPEC_APPROVED)！严禁跳过前置评审或用 reset 绕过需求指北针对账，"
                "请先运行 scripts/local-peer-review.sh plan <plan.md>（跨模块契约请用 contract-spec <design.md>）。\n"
                % diff_loc
            )
            sys.exit(1)

elif action == "is-plan-rebased":
    bound_rev_s, bound_sha = sys.argv[3], sys.argv[4]
    exists, data, err = load_plan_state(plan_path)
    if exists and not err and data["status"] == "PLAN_APPROVED":
        if str(data["revision"]) != str(bound_rev_s) or data["sha256"] != bound_sha:
            sys.exit(0)
    sys.exit(1)

elif action == "verify-bound":
    bound_rev_s, bound_sha, spec_exempt, diff_loc_s, spec_b64, repo_root, spec_root, changed_files_raw, head_sha = (
        sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6], sys.argv[7], sys.argv[8], sys.argv[9], sys.argv[10], sys.argv[11]
    )
    exists, data, err = load_plan_state(plan_path)
    if exists and err:
        sys.stderr.write("ERROR: %s 已损坏、被篡改或为符号链接 (%s)，拒绝继续评审！\n" % (plan_path, err))
        sys.exit(1)
    if exists and data["status"] == "PLAN_REJECTED":
        sys.stderr.write("ERROR: 当前分支的计划评审处于 PLAN_REJECTED 状态，禁止沿用旧会话继续收口，请先修正计划并重新获批后重跑 r1！\n")
        sys.exit(1)
    live_rev = data["revision"] if exists else 0
    live_sha = data["sha256"] if (exists and data["status"] == "PLAN_APPROVED") else ""
    if str(live_rev) != str(bound_rev_s) or live_sha != bound_sha:
        sys.stderr.write(
            "ERROR: 当前分支的计划状态或内容摘要自 R1 封账以来已发生变更 (bound=rev:%s/%s vs live=rev:%d/%s)，"
            "禁止沿用旧评审会话继续收口，请重新运行 scripts/local-peer-review.sh r1 对齐最新计划！\n"
            % (bound_rev_s, bound_sha[:12], live_rev, live_sha[:12])
        )
        sys.exit(1)
    if spec_exempt == "1":
        try:
            pairs = json.loads(base64.b64decode(spec_b64.encode("ascii")).decode("utf-8"))
        except Exception:
            pairs = []
        if not isinstance(pairs, list) or not pairs:
            sys.stderr.write("ERROR: 契约蓝图豁免绑定元数据缺失或损坏，请重新运行 contract-r1！\n")
            sys.exit(1)
        changed_set = set(ln for ln in changed_files_raw.splitlines() if ln) if changed_files_raw != "SKIP" else None
        for entry in pairs:
            if not isinstance(entry, list) or len(entry) != 2 or not all(isinstance(x, str) and x for x in entry):
                sys.stderr.write("ERROR: 契约蓝图豁免绑定条目非法，请重新运行 contract-r1！\n")
                sys.exit(1)
            sp_rel, sp_sha = entry
            if changed_set is not None and sp_rel not in changed_set:
                sys.stderr.write("ERROR: 绑定的契约蓝图 '%s' 已从当前分支变更中移除/删除，豁免失效！请恢复并重审契约蓝图或补审 plan 后重跑 r1。\n" % sp_rel)
                sys.exit(1)
            full_sp = os.path.join(repo_root, sp_rel)
            try:
                live_sp_bytes = read_regular_nofollow(full_sp)
            except (FileNotFoundError, OSError, ValueError):
                sys.stderr.write("ERROR: 绑定的契约蓝图 '%s' 已缺失或非法，豁免失效！请重新执行 contract-spec 与 contract-r1。\n" % sp_rel)
                sys.exit(1)
            if hashlib.sha256(live_sp_bytes).hexdigest() != sp_sha:
                sys.stderr.write("ERROR: 绑定的契约蓝图 '%s' 内容已变更，豁免失效！请重新执行 contract-spec 与 contract-r1。\n" % sp_rel)
                sys.exit(1)
            rb = subprocess.run(
                ["git", "-C", repo_root, "cat-file", "blob", "%s:%s" % (head_sha, sp_rel)],
                capture_output=True,
                check=False,
            )
            if rb.returncode != 0 or hashlib.sha256(rb.stdout).hexdigest() != sp_sha:
                sys.stderr.write("ERROR: 绑定的契约蓝图 '%s' 在当前提交 (%s) 中的 Git blob 与已获批内容不一致，豁免失效！请先提交已获批蓝图并重跑 contract-r1。\n" % (sp_rel, head_sha[:7]))
                sys.exit(1)
            slug = re.sub(r"[/:@ ]", "-", sp_rel)
            stamp_p = os.path.join(spec_root, "spec-" + slug, "SPEC_APPROVED")
            try:
                stamp_val = read_regular_nofollow(stamp_p, max_bytes=256).decode("utf-8").strip()
            except (FileNotFoundError, OSError, ValueError, UnicodeDecodeError):
                stamp_val = ""
            if stamp_val != sp_sha:
                sys.stderr.write("ERROR: 绑定的契约蓝图 '%s' 的 SPEC_APPROVED 印章已失效，请重新执行 contract-spec 与 contract-r1。\n" % sp_rel)
                sys.exit(1)
    elif diff_loc_s != "SKIP" and bound_sha == "":
        diff_loc = int(diff_loc_s)
        if diff_loc >= 30:
            sys.stderr.write(
                "ERROR: 当前分支累计非锁文件变更已增长至 %d 行 (>= 30 行)，超出无计划小修豁免阈值！"
                "请先运行 scripts/local-peer-review.sh plan <plan.md> 获批后再重跑 r1。\n" % diff_loc
            )
            sys.exit(1)

elif action == "check-approval-allowed":
    exists, data, err = load_plan_state(plan_path)
    if exists and (err or data["status"] == "PLAN_REJECTED"):
        sys.exit(1)
    sys.exit(0)

elif action == "plan-mode":
    ledger_p = os.path.join(state_dir, "plan-r1-ledger.md")
    exists, data, err = load_plan_state(plan_path)
    if exists and not err and data["status"] == "PLAN_REJECTED" and os.path.isfile(ledger_p) and not os.path.islink(ledger_p):
        print("SEALED_R2")
    else:
        print("FRESH_R1")

elif action == "status":
    exists, data, err = load_plan_state(plan_path)
    if not exists:
        sys.exit(0)
    if err:
        print("PLAN_STATUS=CORRUPTED_OR_TAMPERED")
        sys.exit(0)
    if data["status"] == "PLAN_APPROVED":
        print("PLAN_STATUS=PLAN_APPROVED (%s | rev=%d)" % (data["source"], data["revision"]))
    elif data["status"] == "PLAN_REJECTED":
        print("PLAN_STATUS=PLAN_REJECTED (%s | rev=%d)" % (data["source"], data["revision"]))

elif action == "reset-plan":
    safe_unlink(approved_path)
    exists_pre, data_pre, err_pre = load_plan_state(plan_path)
    keep = {".branch.lock", "plan-state.json"}
    if exists_pre and not err_pre and data_pre["status"] == "PLAN_REJECTED":
        keep.add("plan-r1-ledger.md")
    try:
        entries = os.listdir(state_dir)
    except FileNotFoundError:
        entries = []
    for name in entries:
        if name in keep:
            continue
        p = os.path.join(state_dir, name)
        safe_unlink(p)
    exists, data, err = load_plan_state(plan_path)
    if exists:
        if err:
            try:
                if stat.S_ISLNK(os.lstat(plan_path).st_mode):
                    sys.stderr.write("ERROR: 拒绝重置符号链接 %s\n" % plan_path)
                    sys.exit(1)
            except FileNotFoundError:
                pass
            safe_unlink(plan_path)
        elif data["status"] == "PLAN_REJECTED":
            atomic_write_json(
                plan_path,
                {
                    "revision": data["revision"] + 1,
                    "status": "PLAN_REJECTED",
                    "source": data["source"],
                    "sha256": "",
                    "approved_at": "",
                    "content": "",
                },
            )
        else:
            atomic_write_json(
                plan_path,
                {
                    "revision": data["revision"] + 1,
                    "status": "PLAN_NONE",
                    "source": "",
                    "sha256": "",
                    "approved_at": "",
                    "content": "",
                },
            )
else:
    sys.stderr.write("ERROR: unknown plan_state_run action: %s\n" % action)
    sys.exit(1)
PY
}

count_diff_changed_loc() {
  local base_sha="$1"
  local head_sha="$2"
  git -c core.quotepath=false diff -M --numstat "$base_sha" "$head_sha" | awk -F '\t' '
    $1 == "-" || $2 == "-" { next }
    {
      p = $3
      if (p ~ / => /) {
        if (match(p, /\{[^}]* => [^}]*\}/)) {
          pre = substr(p, 1, RSTART - 1)
          mid = substr(p, RSTART + 1, RLENGTH - 2)
          suf = substr(p, RSTART + RLENGTH)
          sub(/^.* => /, "", mid)
          p = pre mid suf
        } else {
          sub(/^.* => /, "", p)
        }
      }
    }
    p ~ /(\.lockb?$|(^|\/)(package-lock\.json|npm-shrinkwrap\.json|pnpm-lock\.yaml|shrinkwrap\.yaml|go\.sum|Package\.resolved)$|\.snap$|\.generated\.|_pb2(_grpc)?\.pyi?$|\.pb\.go$)/ { next }
    { sum += $1 + $2 }
    END { print sum + 0 }
  '
}

MODE="${1:-help}"
if [[ "$MODE" != "help" && "$MODE" != "-h" && "$MODE" != "--help" && "$MODE" != "minors" ]]; then
  validate_reviewer_settings || exit 1
fi

case "$MODE" in
  plan|contract-spec|contract-spec-r2|contract-spec-r3|r1|contract-r1|r2|r3|continue-sealed|reset)
    if [[ "${LPR_BRANCH_LOCK_PID:-}" != "$$" ]] || [[ "${LPR_BRANCH_LOCK_DIR:-}" != "$STATE_DIR" ]] || ! ( : >&9 ) 2>/dev/null; then
      ensure_safe_state_dir "$STATE_DIR"
      mkdir -p "$STATE_DIR"
      ensure_safe_state_path "${STATE_DIR}/.branch.lock"
      acquire_branch_lock_exec "${STATE_DIR}/.branch.lock" "$SCRIPT_SELF" "$CALLER_PWD" "$@"
    fi
    ;;
esac

case "$MODE" in
  plan)
    RAW_PLAN="${2:?用法: scripts/local-peer-review.sh plan <plan.md>（跨模块架构/Wave 0 蓝图请用 contract-spec）}"
    if ! PLAN_FILE="$(resolve_input_file "$RAW_PLAN")"; then
      echo "ERROR: 找不到计划文档: $RAW_PLAN" >&2
      exit 1
    fi
    PLAN_REL="$(to_repo_rel_path "$PLAN_FILE" 2>/dev/null || true)"
    case "${PLAN_REL:-$RAW_PLAN}" in
      docs/specs/*|*contract-spec*|*contract_spec*)
        echo "ERROR: '${PLAN_REL:-$RAW_PLAN}' 属于跨模块架构或脊柱契约蓝图，严禁使用 30 秒轻量 plan 微审放水！" >&2
        echo "请改用挂载存量上下文的有状态契约深审: scripts/local-peer-review.sh contract-spec ${RAW_PLAN}" >&2
        exit 1
        ;;
    esac
    orca_checkpoint "in-review" "正在执行 Gate 0 单域 Plan 30 秒前置微审 (${RAW_PLAN})"
    PLAN_CANDIDATE="${STATE_DIR}/.plan-candidate.md"
    rm -f "$PLAN_CANDIDATE"
    trap 'rm -f "${STATE_DIR}/.plan-candidate.md"' EXIT
    PLAN_CAND_SHA="$(plan_state_run "stage" "$STATE_DIR" "$PLAN_FILE" "$PLAN_CANDIDATE")"
    PLAN_PASS_MODE="$(plan_state_run "plan-mode" "$STATE_DIR")"
    PLAN_PROMPT="${STATE_DIR}/plan-prompt.txt"
    PLAN_OUT="${STATE_DIR}/plan-review.md"
    PLAN_LEDGER="${STATE_DIR}/plan-r1-ledger.md"
    if [[ "$PLAN_PASS_MODE" == "SEALED_R2" ]]; then
      {
        cat <<EOF
你是独立无状态只读架构评审员（Gate 0 · Plan 第 2 轮封账核销 / Sealed Plan Delta Verification）。
【封账免追诉与防泛化铁律 — 严禁移动球门！】
1. 你只能核查下方《第 1 轮计划封账账单》中已列出的 [P1]..[P3] 致命硬伤是否已在修订版计划中得到明确解决，以及修订版计划是否仍完整覆盖用户需求指北针（未静默删减或降级为纯文档建议）。
2. 严禁发明第 1 轮未提及的新假设、新边角料、非安全边界形式化证明或吹毛求疵的拆分品味！只要第 1 轮账单中的致命问题已合理解答或收口，必须直接输出 VERDICT: APPROVED。

输出格式要求：
- 仅当第 1 轮账单仍有未解决的致命硬伤时，按 [P1]..[P3] 列出残余项并在最后一行单独输出:
VERDICT: CHANGES_REQUESTED
- 若第 1 轮账单均已妥善解决，简述确认结论并在最后一行单独输出:
VERDICT: APPROVED

=== 第 1 轮计划封账账单 (plan-r1-ledger.md) ===
EOF
        cat "$PLAN_LEDGER"
        cat <<EOF

=== 修订后待核销计划文档 (${RAW_PLAN} | SHA256: ${PLAN_CAND_SHA}) ===
EOF
        cat "$PLAN_CANDIDATE"
      } > "$PLAN_PROMPT"
      echo "=== [Gate 0 · 单域 Plan 第 2 轮封账核销] 正在对照第 1 轮账单复核 ${RAW_PLAN} ==="
    else
      {
        cat <<EOF
你是独立无状态只读架构评审员（Fresh Stateless Read-Only Reviewer，零编码上下文偏见）。请用不超过 30 秒审阅下方单域常规实施计划（Plan 第 1 轮一次性封账微审），严禁讨论代码风格、命名品味、过度设计或对本地开发工具编造极端假设性并发故障。
仅围绕以下 4 个维度排查确凿的 P0/P1 致命架构硬伤（最多列出 3 条，若无致命硬伤直接放行）：
1. 接口契约、数据结构与调用边界是否存在明显自相矛盾或越界破坏跨模块共享契约（若触及跨模块契约/DB 表结构，才要求拆 contract-spine；单模块内部状态封装无需拆 contract-spine）？
2. 真实高频主路径的异常分支、并发幂等、事务回滚或鉴权边界是否有确凿致命遗漏（非安全边界工具遵循防泛化门槛，勿编造极端人工边角料）？
3. PR 切片是否合理可控（常规单层目标 <= 250 行、新子域/治理模块硬上限 <= 400 行且每层可独立编译测试逐层合入；单测与同步副本不计入核心逻辑上限）？
4. 需求指北针对齐：若计划包含用户核心需求/验收条款，每条核心目标是否都对应明确的可执行代码、脚本、测试或 CI 落地项（严禁将承诺的代码/CI 改造静默缩水或偷换为纯文档建议）？

输出格式要求：
- 若存在确凿 P0/P1 致命硬伤，按 [P1]..[P3] 编号给出具体修正建议（后续第 2 轮将严格以此封账核销，严禁移动球门），并在最后一行单独输出:
VERDICT: CHANGES_REQUESTED
- 若无致命硬伤，简述确认结论，并在最后一行单独输出:
VERDICT: APPROVED

=== 待审单域计划文档 (${RAW_PLAN} | SHA256: ${PLAN_CAND_SHA}) ===
EOF
        cat "$PLAN_CANDIDATE"
      } > "$PLAN_PROMPT"
      echo "=== [Gate 0 · 单域 Plan 30s 前置微审] 正在审阅 ${RAW_PLAN} ==="
    fi
    run_peer_llm "$PLAN_PROMPT" "$PLAN_OUT" "FAST"
    VERDICT="$(require_valid_verdict "$PLAN_OUT")"
    plan_state_run "publish" "$STATE_DIR" "$VERDICT" "${PLAN_REL:-$RAW_PLAN}" "$PLAN_CANDIDATE"
    trap - EXIT
    if [[ "$VERDICT" == "APPROVED" ]]; then
      rm -f "$PLAN_LEDGER"
    else
      cp -f "$PLAN_OUT" "$PLAN_LEDGER"
    fi
    if [[ "$VERDICT" == "APPROVED" ]]; then
      orca_checkpoint "in-progress" "Plan 前置微审通过，进入 TDD 编码阶段"
      echo "[Plan 微审通过] 架构、切片与需求指北针已封存至 ${STATE_DIR}/plan-state.json (${PLAN_CAND_SHA:0:12})，后续 r1 将自动挂载强制对账。"
      exit 0
    else
      orca_checkpoint "in-progress" "Plan 前置微审发现架构边界问题，正在微调计划"
      echo "[Plan 微审需修正] 已记录 PLAN_REJECTED 并撤销旧审批通行证，请在写业务代码前按 ${PLAN_OUT} 修正计划并重新获批。" >&2
      exit 1
    fi
    ;;

  contract-spec)
    RAW_SPEC="${2:?用法: scripts/local-peer-review.sh contract-spec <design-or-contract.md> [关联存量接口/Schema文件...]}"
    shift 2 || true
    if ! SPEC_FILE="$(resolve_input_file "$RAW_SPEC")"; then
      echo "ERROR: 找不到契约蓝图文档: $RAW_SPEC" >&2
      exit 1
    fi
    if ! SPEC_REL="$(to_repo_rel_path "$SPEC_FILE")"; then
      echo "ERROR: 契约蓝图必须位于当前仓库目录内且不得为符号链接: $RAW_SPEC" >&2
      exit 1
    fi
    SPEC_DIR="$(spec_state_dir_for "$SPEC_REL")"
    ensure_safe_state_dir "$SPEC_DIR"
    ensure_safe_state_path "${SPEC_DIR}/SPEC_APPROVED"
    mkdir -p "$SPEC_DIR"
    CUR_SPEC_HASH="$(file_sha256 "$SPEC_FILE")"

    if [[ -f "${SPEC_DIR}/SPEC_APPROVED" ]] && [[ "$(cat "${SPEC_DIR}/SPEC_APPROVED")" == "$CUR_SPEC_HASH" ]]; then
      echo "[Info] 契约蓝图 '${SPEC_REL}' (${CUR_SPEC_HASH:0:12}) 已持有有效的 SPEC_APPROVED 印章，无需重复初审。"
      exit 0
    fi
    if [[ -f "${SPEC_DIR}/SPEC_APPROVED" ]]; then
      echo "[Info] 检测到 '${SPEC_REL}' 在获批后发生了内容变更，旧 SPEC_APPROVED 印章自动失效，重新启动第 1 轮契约深审..."
      rm -f "${SPEC_DIR}/SPEC_APPROVED" "${SPEC_DIR}/spec-state.env" "${SPEC_DIR}/rebuttal.md" "${SPEC_DIR}/human-decisions.md" "${SPEC_DIR}"/spec-r*
    elif [[ -f "${SPEC_DIR}/spec-state.env" || -L "${SPEC_DIR}/spec-state.env" ]]; then
      safe_source_state_file "${SPEC_DIR}/spec-state.env"
      if [[ "${SPEC_HALTED_42:-0}" == "1" ]]; then
        orca_checkpoint "in-review" "契约蓝图深审处于硬熔断锁定态，等待人类架构师拍板" "--unread"
        echo "ERROR [契约蓝图深审硬熔断已激活]: '${SPEC_REL}' 已在第 ${SPEC_ROUND:-2} 轮触发硬熔断（详见 ${SPEC_LAST_VERDICT_FILE:-${SPEC_DIR}/spec-r2-verdict.md}）！" >&2
        echo "严禁重跑 contract-spec 绕过封账熔断！请交人类拍板（人类授权继续修订执行: scripts/local-peer-review.sh continue-sealed --human-approved ${SPEC_REL}）。" >&2
        exit 42
      elif [[ "${SPEC_ROUND:-0}" -ge 1 ]]; then
        echo "ERROR: '${SPEC_REL}' 已完成第 1 轮契约封账初审（账单已冻结于 ${SPEC_DIR}/spec-r1-ledger.md）！" >&2
        echo "修订蓝图后请直接运行增量核销: scripts/local-peer-review.sh ${SPEC_NEXT_CMD:-contract-spec-r2} ${SPEC_REL}" >&2
        exit 1
      fi
    fi

    if [[ -e "${SPEC_DIR}/human-decisions.md" || -L "${SPEC_DIR}/human-decisions.md" ]]; then
      ensure_safe_state_path "${SPEC_DIR}/human-decisions.md"
      rm -f "${SPEC_DIR}/human-decisions.md"
    fi
    orca_checkpoint "in-review" "正在执行 Gate 0 跨模块脊柱契约六维深审 (${SPEC_REL})"
    SPEC_PROMPT="${SPEC_DIR}/spec-r1-prompt.txt"
    SPEC_LEDGER="${SPEC_DIR}/spec-r1-ledger.md"
    cp -f "$SPEC_FILE" "${SPEC_DIR}/spec-r1.snapshot.md"
    cp -f "$SPEC_FILE" "${SPEC_DIR}/spec-last.snapshot.md"
    {
      cat <<EOF
你是独立无状态只读首席架构契约审计官（Fresh Stateless Contract Auditor，深度封账重审模式 — 严禁按 30 秒微审敷衍放水！）。
项目契约与跨 Worktree 架构蓝图是所有后续并行开发的地基；一旦契约存在歧义、共享状态碰撞或漏定错误/兼容语义，下游多个 Worktree 将大规模返工。

请结合下方【存量仓库上下文】对【待审架构与脊柱契约蓝图 (${SPEC_REL})】逐项执行严苛的【六维脊柱契约必审红线】排查：
1. 【跨 Worktree 物理文件正交与防合并热点】：各并行子域的目录边界与扩展注册接缝是否物理隔离？是否存在多个子域必须同时高频修改同一个中心巨型 enum / match 分发器 / 路由表而未设计模块化分片或插件注册接缝的冲突隐患？
2. 【业务不变量与双态开关强类型唯一收口（Parse, Don't Validate）】：前缀剥离/ID 规范化、单位/时区/金额精度、三态空值（未传 vs null vs 空串）、合法状态机跃迁是否在契约层定义为唯一受控强类型（Newtype）或单一解析函数？严禁把“裸字符串/裸数值 + 布尔兼容开关”丢给下游各模块各自手写 if 判断！
3. 【前后向线级兼容与 Expand-Contract 演进】：跨进程/前后端 DTO、Tauri IPC 命令签名、HTTP/RPC/Proto 报文字段命名策略（camelCase/snake_case）、缺省值容错、未知枚举兜底是否与存量代码一致且向后兼容？DB Migration 是否满足零锁表可回滚（严禁无默认值直接新增 NOT NULL 列或破坏性删改在用列）？
4. 【失败分类、幂等、超时取消与并发所有权】：是否显式定义了结构化错误码枚举（严格区分可重试瞬态错误与不可重试终态错误）、写操作跨边界幂等键或乐观锁版本号（revision/CAS）、超时取消传播及锁持有边界（严禁跨异步 I/O 持锁）？
5. 【Wave 1 / contract-spine 契约黄金单测计划完备性】：蓝图是否明确规划了契约层必带的自动化契约测试（DTO/IPC 序列化往返黄金快照单测、旧版缺省报文反序列化兼容单测、契约强类型正反双态单测、DB Migration 实跑校验）？缺少契约测试方案必须打回！
6. 【未完成能力零泄漏围栏与切片可合入性】：未完成特性是否全部收束在默认 false 的 Feature Flag 或显式返回受控错误的 TODO(stub) 围栏内？后续 Wave 切片是否满足每层核心逻辑 <= 250 行（新子域上限 400 行）且由底向上每层可独立绿灯合入主干？

【评审纪律与输出格式】：
- 严禁挑刺排版措辞或纯主观命名偏好；仅针对上述六维地基隐患一次性封账列出最多 8 条 P0/P1 架构阻断项，按 [C1]..[C8] 独立成行编号，写明「冲突点/漏点 + 对下游并行开发的破坏机制 + 精确契约修订要求」。未在本轮列出的未改动章节，后续复审一律封账免追诉！
- 仓库 REVIEW.md 宪章参考如下：
EOF
      [[ -f "${REPO_ROOT}/REVIEW.md" ]] && cat "${REPO_ROOT}/REVIEW.md"
      printf '\n=== 存量仓库架构与关联源码上下文 ===\n'
    } > "$SPEC_PROMPT"
    append_safe_repo_context_files "$SPEC_PROMPT" "$SPEC_FILE" "$@"
    {
      cat <<EOF

=== 待审架构与脊柱契约蓝图 (${SPEC_REL}) ===
EOF
      cat "$SPEC_FILE"
      cat <<'EOF'

请输出六维契约审查账单，并在末尾最后两行严格输出阻断项总数与判定标记：
BLOCKER_COUNT: <0到8的整数>
VERDICT: APPROVED
（或当存在 P0/P1 契约阻断项时最后一行输出 VERDICT: CHANGES_REQUESTED）
EOF
    } >> "$SPEC_PROMPT"

    echo "=== [Gate 0 · 脊柱契约蓝图六维深审 R1] 正在深度审阅 ${SPEC_REL}（已挂载仓库上下文） ==="
    run_peer_llm "$SPEC_PROMPT" "$SPEC_LEDGER" "DEEP"
    VERDICT="$(require_valid_verdict "$SPEC_LEDGER")"
    if [[ "$VERDICT" == "APPROVED" ]]; then
      SPEC_CNT=0
      SPEC_NEXT="DONE"
    else
      SPEC_CNT="$(parse_r1_blocker_count "$SPEC_LEDGER")"
      SPEC_NEXT="contract-spec-r2"
    fi
    {
      printf 'SPEC_REL_PATH=%q\n' "$SPEC_REL"
      printf 'SPEC_R1_SHA256=%q\n' "$CUR_SPEC_HASH"
      printf 'SPEC_LAST_SHA256=%q\n' "$CUR_SPEC_HASH"
      printf 'SPEC_LAST_VERDICT_FILE=%q\n' "$SPEC_LEDGER"
      printf 'SPEC_CONSUMED_REBUTTAL_CKSUM=%q\n' ""
      printf 'SPEC_APPROVED_DECISION_CKSUM=%q\n' ""
      printf 'SPEC_CONSUMED_DECISION_CKSUM=%q\n' ""
      printf 'SPEC_BLOCKER_COUNT=%d\n' "$SPEC_CNT"
      printf 'SPEC_ROUND=1\n'
      printf 'SPEC_MAX_ROUNDS=2\n'
      printf 'SPEC_HALTED_42=0\n'
      printf 'SPEC_NEXT_CMD=%q\n' "$SPEC_NEXT"
      printf 'SPEC_R1_VERDICT=%q\n' "$VERDICT"
    } > "${SPEC_DIR}/spec-state.env"

    if [[ "$VERDICT" == "APPROVED" ]]; then
      echo "$CUR_SPEC_HASH" > "${SPEC_DIR}/SPEC_APPROVED"
      orca_checkpoint "in-progress" "脊柱契约蓝图六维深审一次通过 (${SPEC_REL})"
      echo "[契约蓝图深审一次通过] 已签发绑定蓝图内容哈希的 SPEC_APPROVED 印章 (${CUR_SPEC_HASH:0:12})！"
      exit 0
    else
      rm -f "${SPEC_DIR}/SPEC_APPROVED"
      orca_checkpoint "in-progress" "脊柱契约蓝图深审锁定 ${SPEC_CNT} 项待修 (${SPEC_REL})，正在修订蓝图"
      echo "[契约蓝图深审待修] 共锁定 ${SPEC_CNT} 项契约地基阻断项至 ${SPEC_LEDGER}。" >&2
      echo "请按账单直接修订 ${SPEC_REL} 补齐契约边界与测试设计，然后执行封账复审: scripts/local-peer-review.sh contract-spec-r2 ${SPEC_REL}" >&2
      exit 1
    fi
    ;;

  contract-spec-r2)
    RAW_SPEC="${2:?用法: scripts/local-peer-review.sh contract-spec-r2 <design-or-contract.md> [关联存量文件...]}"
    shift 2 || true
    if ! SPEC_FILE="$(resolve_input_file "$RAW_SPEC")" || ! SPEC_REL="$(to_repo_rel_path "$SPEC_FILE")"; then
      echo "ERROR: 找不到有效的仓库内契约蓝图文档: $RAW_SPEC" >&2
      exit 1
    fi
    SPEC_DIR="$(spec_state_dir_for "$SPEC_REL")"
    ensure_safe_state_dir "$SPEC_DIR"
    ensure_safe_state_path "${SPEC_DIR}/SPEC_APPROVED"
    CUR_SPEC_HASH="$(file_sha256 "$SPEC_FILE")"
    if [[ -f "${SPEC_DIR}/SPEC_APPROVED" ]] && [[ "$(cat "${SPEC_DIR}/SPEC_APPROVED")" == "$CUR_SPEC_HASH" ]]; then
      echo "[Info] 契约蓝图 '${SPEC_REL}' 已持有有效的 SPEC_APPROVED 印章。"
      exit 0
    fi
    if [[ -f "${SPEC_DIR}/SPEC_APPROVED" ]]; then
      echo "ERROR: 契约蓝图 '${SPEC_REL}' 曾获批 SPEC_APPROVED，但此后内容又发生了修改！请重新执行第 1 轮契约深审: scripts/local-peer-review.sh contract-spec ${SPEC_REL}" >&2
      exit 1
    fi
    if [[ ! -f "${SPEC_DIR}/spec-state.env" ]] || [[ ! -f "${SPEC_DIR}/spec-r1-ledger.md" ]]; then
      echo "ERROR: 未找到 '${SPEC_REL}' 的第 1 轮契约深审账单，请先执行: scripts/local-peer-review.sh contract-spec ${SPEC_REL}" >&2
      exit 1
    fi
    safe_source_state_file "${SPEC_DIR}/spec-state.env"
    if [[ "${SPEC_HALTED_42:-0}" == "1" ]]; then
      orca_checkpoint "in-review" "契约蓝图深审已熔断，等待人类架构师拍板" "--unread"
      echo "ERROR [契约蓝图深审硬熔断已激活]: '${SPEC_REL}' 已在第 ${SPEC_ROUND:-2} 轮触发硬熔断（详见 ${SPEC_LAST_VERDICT_FILE}）！请交人类拍板。" >&2
      exit 42
    fi
    if (( ${SPEC_ROUND:-0} >= 2 )); then
      echo "ERROR: 第 2 轮契约蓝图核销已完成，请直接运行: scripts/local-peer-review.sh ${SPEC_NEXT_CMD:-contract-spec-r3} ${SPEC_REL}" >&2
      exit 1
    fi

    CUR_SPEC_REB="$(spec_rebuttal_cksum "$SPEC_DIR")"
    PURE_SPEC_REBUTTAL=0
    if [[ "$CUR_SPEC_HASH" == "${SPEC_R1_SHA256:-}" ]]; then
      if [[ -z "$CUR_SPEC_REB" ]] || [[ "$CUR_SPEC_REB" == "${SPEC_CONSUMED_REBUTTAL_CKSUM:-}" ]]; then
        echo "ERROR: 契约蓝图 '${SPEC_REL}' 内容未发生任何修改（若确属误报申诉，请将依据写入 ${SPEC_DIR}/rebuttal.md 后再跑 contract-spec-r2）。" >&2
        exit 1
      fi
      PURE_SPEC_REBUTTAL=1
    fi

    orca_checkpoint "in-review" "正在执行脊柱契约蓝图 R2 封账核销 (${SPEC_REL})"
    SPEC_DIFF="${SPEC_DIR}/spec-r2.diff"
    diff -u "${SPEC_DIR}/spec-r1.snapshot.md" "$SPEC_FILE" > "$SPEC_DIFF" || true
    SPEC_R2_PROMPT="${SPEC_DIR}/spec-r2-prompt.txt"
    SPEC_R2_OUT="${SPEC_DIR}/spec-r2-verdict.md"
    {
      cat <<EOF
你是独立无状态只读首席架构契约审计官（第 2 轮：契约蓝图封账账单增量核销 / Sealed Spec Delta Verification）。
待审蓝图: ${SPEC_REL} | R1 初始契约阻断数: ${SPEC_BLOCKER_COUNT:-1}

【封账核销纪律 — 严禁移动球门】：
1. 逐条核销下方《第 1 轮契约深审账单》中的 [C1]..[Ck] 是否已在修订版蓝图中彻底闭环明确（或被合理申诉证据证伪），必须按 "- [C1]: RESOLVED" 或 "- [C1]: UNRESOLVED (仍缺失的具体契约定义)" 逐项标明；
2. 检查本次蓝图修订增量本身是否引入了新的自相矛盾或破坏性契约漏洞；严禁对 R1 未报错的未改动章节追加新挑刺！
3. 若未核销项涉及业务产品目标根本冲突或必须破坏外部已发布协议需人类拍板，将 ESCALATION_REASON 标为 ARCH_CONTRACT_CONFLICT；若同一契约校验/启发式规则已连续 2 轮出现同构边角料，将 ESCALATION_REASON 标为 ISOMORPHIC_STOP_LOSS 立即触发架构止损熔断；否则标为 NONE。

=== 第 1 轮契约深审封账账单 (spec-r1-ledger.md) ===
EOF
      cat "${SPEC_DIR}/spec-r1-ledger.md"
      cat <<'EOF'

=== 架构申诉说明 (如有) ===
EOF
      if [[ -f "${SPEC_DIR}/rebuttal.md" ]]; then cat "${SPEC_DIR}/rebuttal.md"; else echo "（无申诉说明）"; fi
      cat <<'EOF'

=== 本轮契约蓝图修订 Diff ===
EOF
      cat "$SPEC_DIFF"
      printf '\n=== 存量仓库上下文核对 ===\n'
    } > "$SPEC_R2_PROMPT"
    append_safe_repo_context_files "$SPEC_R2_PROMPT" "$SPEC_FILE" "$@"
    {
      cat <<EOF

=== 修订后完整契约蓝图全文 (${SPEC_REL}) ===
EOF
      cat "$SPEC_FILE"
      cat <<'EOF'

请逐条输出 [C1]..[Ck] 的 RESOLVED / UNRESOLVED 核销结论，并在末尾最后四行严格输出：
UNRESOLVED_COUNT: <剩余未解决的R1契约阻断项整数>
NEW_REGRESSIONS: <本次修订新引入的确凿P0/P1契约缺陷整数>
ESCALATION_REASON: <NONE 或 ARCH_CONTRACT_CONFLICT 或 ISOMORPHIC_STOP_LOSS>
VERDICT: APPROVED
（或当 UNRESOLVED_COUNT + NEW_REGRESSIONS > 0 时最后一行输出 VERDICT: CHANGES_REQUESTED）
EOF
    } >> "$SPEC_R2_PROMPT"

    echo "=== [Gate 0 · 脊柱契约蓝图深审 R2 封账核销] 正在核验 ${SPEC_REL} ==="
    run_peer_llm "$SPEC_R2_PROMPT" "$SPEC_R2_OUT" "DEEP"
    VERDICT="$(require_valid_verdict "$SPEC_R2_OUT")"
    cp -f "$SPEC_FILE" "${SPEC_DIR}/spec-last.snapshot.md"
    IFS='|' read -r UNRES_C NEW_REG_C ESC_C <<< "$(parse_r2_convergence "$SPEC_R2_OUT" "${SPEC_BLOCKER_COUNT:-1}")"

    if [[ "$VERDICT" == "APPROVED" && "$ESC_C" == "NONE" ]]; then
      {
        printf 'SPEC_REL_PATH=%q\n' "$SPEC_REL"
        printf 'SPEC_R1_SHA256=%q\n' "$SPEC_R1_SHA256"
        printf 'SPEC_LAST_SHA256=%q\n' "$CUR_SPEC_HASH"
        printf 'SPEC_LAST_VERDICT_FILE=%q\n' "$SPEC_R2_OUT"
        printf 'SPEC_CONSUMED_REBUTTAL_CKSUM=%q\n' "$CUR_SPEC_REB"
        printf 'SPEC_APPROVED_DECISION_CKSUM=%q\n' "${SPEC_APPROVED_DECISION_CKSUM:-}"
        printf 'SPEC_CONSUMED_DECISION_CKSUM=%q\n' "${SPEC_CONSUMED_DECISION_CKSUM:-}"
        printf 'SPEC_BLOCKER_COUNT=%d\n' "${SPEC_BLOCKER_COUNT:-1}"
        printf 'SPEC_ROUND=2\n'
        printf 'SPEC_MAX_ROUNDS=2\n'
        printf 'SPEC_HALTED_42=0\n'
        printf 'SPEC_NEXT_CMD=%q\n' "DONE"
        printf 'SPEC_R1_VERDICT=%q\n' "${SPEC_R1_VERDICT:-CHANGES_REQUESTED}"
        printf 'SPEC_R2_VERDICT=%q\n' "$VERDICT"
      } > "${SPEC_DIR}/spec-state.env"
      echo "$CUR_SPEC_HASH" > "${SPEC_DIR}/SPEC_APPROVED"
      orca_checkpoint "in-progress" "脊柱契约蓝图 R2 核销通过 (${SPEC_REL})，已签发 SPEC_APPROVED"
      echo "[契约蓝图 R2 核销通过] 已签发绑定最新蓝图哈希的 SPEC_APPROVED 印章 (${CUR_SPEC_HASH:0:12})！"
      exit 0
    else
      rm -f "${SPEC_DIR}/SPEC_APPROVED"
      TOT_REM_C=$(( UNRES_C + NEW_REG_C ))
      CAN_SPEC_R3=0
      SPEC_HALT_WHY=""
      if [[ "$ESC_C" == "ARCH_CONTRACT_CONFLICT" ]]; then
        SPEC_HALT_WHY="涉及跨系统/外部协议根本冲突 (ARCH_CONTRACT_CONFLICT)"
      elif [[ "$ESC_C" == "ISOMORPHIC_STOP_LOSS" ]]; then
        SPEC_HALT_WHY="同一契约校验/启发式规则连续 2 轮出现同构边角料，触发架构止损熔断 (ISOMORPHIC_STOP_LOSS)"
      elif [[ "$PURE_SPEC_REBUTTAL" == "1" ]]; then
        SPEC_HALT_WHY="未修订蓝图仅提交申诉且被独立架构审计驳回"
      elif (( TOT_REM_C < ${SPEC_BLOCKER_COUNT:-1} )); then
        CAN_SPEC_R3=1
      elif (( ${SPEC_BLOCKER_COUNT:-1} == 1 && UNRES_C == 1 && NEW_REG_C == 0 )); then
        CAN_SPEC_R3=1
      else
        SPEC_HALT_WHY="契约账单未呈单调收敛 (R1=${SPEC_BLOCKER_COUNT:-1} -> R2未核销=${UNRES_C} + 新增缺陷=${NEW_REG_C})"
      fi

      if (( CAN_SPEC_R3 == 1 )); then
        {
          printf 'SPEC_REL_PATH=%q\n' "$SPEC_REL"
          printf 'SPEC_R1_SHA256=%q\n' "$SPEC_R1_SHA256"
          printf 'SPEC_LAST_SHA256=%q\n' "$CUR_SPEC_HASH"
          printf 'SPEC_LAST_VERDICT_FILE=%q\n' "$SPEC_R2_OUT"
          printf 'SPEC_CONSUMED_REBUTTAL_CKSUM=%q\n' "$CUR_SPEC_REB"
          printf 'SPEC_APPROVED_DECISION_CKSUM=%q\n' "${SPEC_APPROVED_DECISION_CKSUM:-}"
          printf 'SPEC_CONSUMED_DECISION_CKSUM=%q\n' "${SPEC_CONSUMED_DECISION_CKSUM:-}"
          printf 'SPEC_BLOCKER_COUNT=%d\n' "${SPEC_BLOCKER_COUNT:-1}"
          printf 'SPEC_ROUND=2\n'
          printf 'SPEC_MAX_ROUNDS=3\n'
          printf 'SPEC_HALTED_42=0\n'
          printf 'SPEC_NEXT_CMD=%q\n' "contract-spec-r3"
          printf 'SPEC_R1_VERDICT=%q\n' "${SPEC_R1_VERDICT:-CHANGES_REQUESTED}"
          printf 'SPEC_R2_VERDICT=%q\n' "$VERDICT"
        } > "${SPEC_DIR}/spec-state.env"
        orca_checkpoint "in-progress" "契约蓝图 R2 单调收敛，正在静默收口残余尾项进入 contract-spec-r3"
        echo "[契约蓝图 R2 单调收敛 · 自动解锁 R3 收口] 残余 ${UNRES_C} 项待收口（详见 ${SPEC_R2_OUT}）。请直接补齐残余契约细节后运行: scripts/local-peer-review.sh contract-spec-r3 ${SPEC_REL}" >&2
        exit 1
      else
        {
          printf 'SPEC_REL_PATH=%q\n' "$SPEC_REL"
          printf 'SPEC_R1_SHA256=%q\n' "$SPEC_R1_SHA256"
          printf 'SPEC_LAST_SHA256=%q\n' "$CUR_SPEC_HASH"
          printf 'SPEC_LAST_VERDICT_FILE=%q\n' "$SPEC_R2_OUT"
          printf 'SPEC_CONSUMED_REBUTTAL_CKSUM=%q\n' "$CUR_SPEC_REB"
          printf 'SPEC_APPROVED_DECISION_CKSUM=%q\n' "${SPEC_APPROVED_DECISION_CKSUM:-}"
          printf 'SPEC_CONSUMED_DECISION_CKSUM=%q\n' "${SPEC_CONSUMED_DECISION_CKSUM:-}"
          printf 'SPEC_BLOCKER_COUNT=%d\n' "${SPEC_BLOCKER_COUNT:-1}"
          printf 'SPEC_ROUND=2\n'
          printf 'SPEC_MAX_ROUNDS=2\n'
          printf 'SPEC_HALTED_42=1\n'
          printf 'SPEC_NEXT_CMD=%q\n' "HALTED"
          printf 'SPEC_R1_VERDICT=%q\n' "${SPEC_R1_VERDICT:-CHANGES_REQUESTED}"
          printf 'SPEC_R2_VERDICT=%q\n' "$VERDICT"
        } > "${SPEC_DIR}/spec-state.env"
        orca_checkpoint "in-review" "契约蓝图 R2 未收敛触发硬熔断 (${SPEC_HALT_WHY})，请人类架构师拍板" "--unread"
        echo "ERROR [契约蓝图 R2 硬熔断触发]: ${SPEC_HALT_WHY}（详见 ${SPEC_R2_OUT}）！请立即停机交人类架构师拍板（人类授权续审执行: scripts/local-peer-review.sh continue-sealed --human-approved ${SPEC_REL}）。" >&2
        exit 42
      fi
    fi
    ;;

  contract-spec-r3)
    RAW_SPEC="${2:?用法: scripts/local-peer-review.sh contract-spec-r3 <design-or-contract.md> [关联存量文件...]}"
    shift 2 || true
    if ! SPEC_FILE="$(resolve_input_file "$RAW_SPEC")" || ! SPEC_REL="$(to_repo_rel_path "$SPEC_FILE")"; then
      echo "ERROR: 找不到有效的仓库内契约蓝图文档: $RAW_SPEC" >&2
      exit 1
    fi
    SPEC_DIR="$(spec_state_dir_for "$SPEC_REL")"
    ensure_safe_state_dir "$SPEC_DIR"
    ensure_safe_state_path "${SPEC_DIR}/SPEC_APPROVED"
    CUR_SPEC_HASH="$(file_sha256 "$SPEC_FILE")"
    if [[ -f "${SPEC_DIR}/SPEC_APPROVED" ]] && [[ "$(cat "${SPEC_DIR}/SPEC_APPROVED")" == "$CUR_SPEC_HASH" ]]; then
      echo "[Info] 契约蓝图 '${SPEC_REL}' 已持有有效的 SPEC_APPROVED 印章。"
      exit 0
    fi
    if [[ -f "${SPEC_DIR}/SPEC_APPROVED" ]]; then
      echo "ERROR: 契约蓝图 '${SPEC_REL}' 曾获批 SPEC_APPROVED，但此后内容又发生了修改！请重新执行第 1 轮契约深审: scripts/local-peer-review.sh contract-spec ${SPEC_REL}" >&2
      exit 1
    fi
    if [[ ! -f "${SPEC_DIR}/spec-state.env" ]] || [[ ! -f "${SPEC_DIR}/spec-r1-ledger.md" ]]; then
      echo "ERROR: 未找到 '${SPEC_REL}' 的第 1 轮契约账单，请先执行 contract-spec。" >&2
      exit 1
    fi
    safe_source_state_file "${SPEC_DIR}/spec-state.env"
    if (( ${SPEC_ROUND:-0} < 2 )); then
      echo "ERROR: 尚未完成 contract-spec-r2，请先执行: scripts/local-peer-review.sh contract-spec-r2 ${SPEC_REL}" >&2
      exit 1
    fi
    if [[ "${SPEC_HALTED_42:-0}" == "1" ]] || (( ${SPEC_ROUND:-2} >= ${SPEC_MAX_ROUNDS:-2} )); then
      orca_checkpoint "in-review" "契约蓝图深审已达自动收口上限触发硬熔断，等待人类拍板" "--unread"
      echo "ERROR [契约蓝图深审硬熔断已触发]: '${SPEC_REL}' 已达当前封账核销上限 (第 ${SPEC_ROUND} 轮) 仍未闭环！请交人类检视 ${SPEC_LAST_VERDICT_FILE} 拍板。" >&2
      exit 42
    fi
    CUR_SPEC_REB="$(spec_rebuttal_cksum "$SPEC_DIR")"
    CUR_SPEC_DEC="$(spec_decision_cksum "$SPEC_DIR")"
    REG_SPEC_DEC="${SPEC_APPROVED_DECISION_CKSUM:-}"
    if [[ -n "$CUR_SPEC_DEC" && -z "$REG_SPEC_DEC" ]]; then
      echo "ERROR: 检测到未经 continue-sealed --human-approved --decision 登记的 ${SPEC_DIR}/human-decisions.md（本次未扣减轮次）！严禁绕过人类拍板流程私写裁决文件。" >&2
      exit 1
    fi
    if [[ -n "$REG_SPEC_DEC" && "$CUR_SPEC_DEC" != "$REG_SPEC_DEC" ]]; then
      echo "ERROR: ${SPEC_DIR}/human-decisions.md 内容与 continue-sealed --human-approved 登记校验值不一致（疑似被私改或缺失，本次未扣减轮次）！严禁篡改人类拍板裁决文件。" >&2
      exit 1
    fi
    HAS_NEW_SPEC_REB=0
    [[ -n "$CUR_SPEC_REB" && "$CUR_SPEC_REB" != "${SPEC_CONSUMED_REBUTTAL_CKSUM:-}" ]] && HAS_NEW_SPEC_REB=1
    HAS_NEW_SPEC_DEC=0
    [[ -n "$REG_SPEC_DEC" && "$CUR_SPEC_DEC" == "$REG_SPEC_DEC" && "$CUR_SPEC_DEC" != "${SPEC_CONSUMED_DECISION_CKSUM:-}" ]] && HAS_NEW_SPEC_DEC=1
    if [[ "$CUR_SPEC_HASH" == "${SPEC_LAST_SHA256:-}" ]] && (( HAS_NEW_SPEC_REB == 0 && HAS_NEW_SPEC_DEC == 0 )); then
      echo "ERROR: 契约蓝图 '${SPEC_REL}' 相较上一轮未发生任何修改（且 rebuttal.md 与人类 --decision 裁决均未更新，本次未扣减轮次）。" >&2
      exit 1
    fi

    NEXT_SPEC_ROUND=$(( SPEC_ROUND + 1 ))
    orca_checkpoint "in-review" "正在执行脊柱契约蓝图 R${NEXT_SPEC_ROUND} 封账终审收口 (${SPEC_REL})"
    SPEC_STEP_DIFF="${SPEC_DIR}/spec-r${NEXT_SPEC_ROUND}-step.diff"
    SPEC_CUM_DIFF="${SPEC_DIR}/spec-r${NEXT_SPEC_ROUND}-cumulative.diff"
    diff -u "${SPEC_DIR}/spec-last.snapshot.md" "$SPEC_FILE" > "$SPEC_STEP_DIFF" || true
    diff -u "${SPEC_DIR}/spec-r1.snapshot.md" "$SPEC_FILE" > "$SPEC_CUM_DIFF" || true
    SPEC_R3_PROMPT="${SPEC_DIR}/spec-r${NEXT_SPEC_ROUND}-prompt.txt"
    SPEC_R3_OUT="${SPEC_DIR}/spec-r${NEXT_SPEC_ROUND}-verdict.md"
    {
      cat <<EOF
你是独立无状态只读首席架构契约审计官（第 ${NEXT_SPEC_ROUND} 轮：契约蓝图残余尾项终审收口 / Final Sealed Spec Verification）。
【终审封账免追诉铁律】：所有在前序核销记录中已标为 RESOLVED 的 [Ci] 契约项永久销号免追诉，严禁翻案！本轮仅核查上一轮残留的 UNRESOLVED 尾项是否在本次修订中彻底闭环，以及本次修订是否引入与存量仓库冲突的新契约矛盾。若下方存在《人类开发者权威拍板裁决》，其优先级高于第 1 轮原始账单中与之冲突的旧要求，凡已被人类降级或收窄范围的条款必须直接标为 RESOLVED。
EOF
      if [[ -n "$REG_SPEC_DEC" && "$CUR_SPEC_DEC" == "$REG_SPEC_DEC" && -s "${SPEC_DIR}/human-decisions.md" ]]; then
        cat <<'EOF'

=== 人类开发者权威拍板裁决 (human-decisions.md — 最高优先级约束，无状态评审员必须严格服从！) ===
EOF
        cat "${SPEC_DIR}/human-decisions.md"
      fi
      cat <<'EOF'

=== 第 1 轮契约深审账单 ===
EOF
      cat "${SPEC_DIR}/spec-r1-ledger.md"
      for (( sp_i=2; sp_i<=SPEC_ROUND; sp_i++ )); do
        if [[ -f "${SPEC_DIR}/spec-r${sp_i}-verdict.md" ]]; then
          printf '\n=== 第 %d 轮契约核销记录 (已标 RESOLVED 项永久免追诉) ===\n' "$sp_i"
          cat "${SPEC_DIR}/spec-r${sp_i}-verdict.md"
        fi
      done
      printf '\n=== 架构申诉说明 (如有) ===\n'
      if [[ -f "${SPEC_DIR}/rebuttal.md" ]]; then cat "${SPEC_DIR}/rebuttal.md"; else echo "（无申诉说明）"; fi
      printf '\n=== 本轮新增修订 Diff ===\n'
      if [[ -s "$SPEC_STEP_DIFF" ]]; then cat "$SPEC_STEP_DIFF"; else echo "（本轮未修改蓝图正文，请结合上方人类拍板裁决与架构申诉说明核对）"; fi
      printf '\n=== 自 R1 以来的累计蓝图修订 Diff ===\n'
      cat "$SPEC_CUM_DIFF"
      printf '\n=== 存量仓库上下文核对 ===\n'
    } > "$SPEC_R3_PROMPT"
    append_safe_repo_context_files "$SPEC_R3_PROMPT" "$SPEC_FILE" "$@"
    {
      printf '\n=== 最新完整契约蓝图全文 (%s) ===\n' "$SPEC_REL"
      cat "$SPEC_FILE"
      cat <<'EOF'

请仅针对上一轮残余契约尾项给出核销结论，并在最后一行单独输出精确判定标记（二选一）：
VERDICT: APPROVED
或
VERDICT: CHANGES_REQUESTED
EOF
    } >> "$SPEC_R3_PROMPT"

    echo "=== [Gate 0 · 脊柱契约蓝图深审 R${NEXT_SPEC_ROUND} 终审收口] 正在审阅 ${SPEC_REL} ==="
    run_peer_llm "$SPEC_R3_PROMPT" "$SPEC_R3_OUT" "FAST"
    VERDICT="$(require_valid_verdict "$SPEC_R3_OUT")"
    cp -f "$SPEC_FILE" "${SPEC_DIR}/spec-last.snapshot.md"
    if [[ "$VERDICT" == "APPROVED" ]]; then
      {
        printf 'SPEC_REL_PATH=%q\n' "$SPEC_REL"
        printf 'SPEC_R1_SHA256=%q\n' "$SPEC_R1_SHA256"
        printf 'SPEC_LAST_SHA256=%q\n' "$CUR_SPEC_HASH"
        printf 'SPEC_LAST_VERDICT_FILE=%q\n' "$SPEC_R3_OUT"
        printf 'SPEC_CONSUMED_REBUTTAL_CKSUM=%q\n' "$CUR_SPEC_REB"
        printf 'SPEC_APPROVED_DECISION_CKSUM=%q\n' "$REG_SPEC_DEC"
        printf 'SPEC_CONSUMED_DECISION_CKSUM=%q\n' "$CUR_SPEC_DEC"
        printf 'SPEC_BLOCKER_COUNT=%d\n' "${SPEC_BLOCKER_COUNT:-1}"
        printf 'SPEC_ROUND=%d\n' "$NEXT_SPEC_ROUND"
        printf 'SPEC_MAX_ROUNDS=%d\n' "${SPEC_MAX_ROUNDS:-3}"
        printf 'SPEC_HALTED_42=0\n'
        printf 'SPEC_NEXT_CMD=%q\n' "DONE"
        printf 'SPEC_R1_VERDICT=%q\n' "${SPEC_R1_VERDICT:-CHANGES_REQUESTED}"
        printf 'SPEC_R2_VERDICT=%q\n' "${SPEC_R2_VERDICT:-CHANGES_REQUESTED}"
        printf 'SPEC_R3_VERDICT=%q\n' "$VERDICT"
      } > "${SPEC_DIR}/spec-state.env"
      echo "$CUR_SPEC_HASH" > "${SPEC_DIR}/SPEC_APPROVED"
      orca_checkpoint "in-progress" "脊柱契约蓝图 R${NEXT_SPEC_ROUND} 收口通过 (${SPEC_REL})，已签发 SPEC_APPROVED"
      echo "[契约蓝图 R${NEXT_SPEC_ROUND} 收口通过] 已签发绑定最新蓝图哈希的 SPEC_APPROVED 印章 (${CUR_SPEC_HASH:0:12})！"
      exit 0
    else
      rm -f "${SPEC_DIR}/SPEC_APPROVED"
      {
        printf 'SPEC_REL_PATH=%q\n' "$SPEC_REL"
        printf 'SPEC_R1_SHA256=%q\n' "$SPEC_R1_SHA256"
        printf 'SPEC_LAST_SHA256=%q\n' "$CUR_SPEC_HASH"
        printf 'SPEC_LAST_VERDICT_FILE=%q\n' "$SPEC_R3_OUT"
        printf 'SPEC_CONSUMED_REBUTTAL_CKSUM=%q\n' "$CUR_SPEC_REB"
        printf 'SPEC_APPROVED_DECISION_CKSUM=%q\n' "$REG_SPEC_DEC"
        printf 'SPEC_CONSUMED_DECISION_CKSUM=%q\n' "$CUR_SPEC_DEC"
        printf 'SPEC_BLOCKER_COUNT=%d\n' "${SPEC_BLOCKER_COUNT:-1}"
        printf 'SPEC_ROUND=%d\n' "$NEXT_SPEC_ROUND"
        printf 'SPEC_MAX_ROUNDS=%d\n' "${SPEC_MAX_ROUNDS:-3}"
        printf 'SPEC_HALTED_42=1\n'
        printf 'SPEC_NEXT_CMD=%q\n' "HALTED"
        printf 'SPEC_R1_VERDICT=%q\n' "${SPEC_R1_VERDICT:-CHANGES_REQUESTED}"
        printf 'SPEC_R2_VERDICT=%q\n' "${SPEC_R2_VERDICT:-CHANGES_REQUESTED}"
        printf 'SPEC_R3_VERDICT=%q\n' "$VERDICT"
      } > "${SPEC_DIR}/spec-state.env"
      orca_checkpoint "in-review" "脊柱契约蓝图 R${NEXT_SPEC_ROUND} 仍未收敛触发硬熔断，等待人类架构师拍板" "--unread"
      echo "ERROR [契约蓝图终审硬熔断触发]: 第 ${NEXT_SPEC_ROUND} 轮收口仍未通过（详见 ${SPEC_R3_OUT}）！请立即停机交人类架构师拍板。" >&2
      exit 42
    fi
    ;;

  contract-r1|r1)
    FORCE_CONTRACT_MODE=0
    [[ "$MODE" == "contract-r1" ]] && FORCE_CONTRACT_MODE=1
    EXPLICIT_PARENT="${2:-}"
    SAVED_PARENT=""
    SAVED_REVIEW_MODE=""
    for env_src in "${STATE_DIR}/sticky.env" "${STATE_DIR}/state.env"; do
      [[ -e "$env_src" || -L "$env_src" ]] || continue
      ensure_safe_state_path "$env_src"
      [[ -f "$env_src" ]] || continue
      if [[ -z "$SAVED_PARENT" ]]; then
        SAVED_PARENT="$(
          safe_source_state_file "$env_src" 2>/dev/null || true
          printf '%s' "${PARENT_REF:-${STICKY_PARENT_REF:-}}"
        )"
      fi
      if [[ "$SAVED_REVIEW_MODE" != "contract" ]]; then
        CAND_MODE="$(
          safe_source_state_file "$env_src" 2>/dev/null || true
          printf '%s' "${REVIEW_MODE:-${STICKY_REVIEW_MODE:-}}"
        )"
        [[ -n "$CAND_MODE" ]] && SAVED_REVIEW_MODE="$CAND_MODE"
      fi
    done
    if [[ -n "$EXPLICIT_PARENT" ]]; then
      SAVED_PARENT=""
    fi
    if [[ -n "$EXPLICIT_PARENT" ]]; then
      PARENT_REF="$EXPLICIT_PARENT"
    elif [[ -n "$SAVED_PARENT" ]] && git rev-parse --verify --quiet "${SAVED_PARENT}^{commit}" >/dev/null; then
      PARENT_REF="$SAVED_PARENT"
    else
      PARENT_REF="$(detect_trunk_ref)"
    fi
    require_clean_tracked_tree

    if is_head_approved; then
      echo "[Info] 当前 HEAD ($(git rev-parse --short HEAD)) 已持有有效的本地 APPROVED 通行证，无需重复初审。"
      exit 0
    fi

    if [[ ! -f "${STATE_DIR}/APPROVED" ]] && [[ -f "${STATE_DIR}/state.env" || -L "${STATE_DIR}/state.env" ]]; then
      ensure_safe_state_path "${STATE_DIR}/state.env"
      OLD_STATE_SNAPSHOT=""
      OLD_STATE_RC=0
      OLD_STATE_SNAPSHOT="$(
        safe_source_state_file "${STATE_DIR}/state.env" || exit 1
        printf '%s|%s|%s|%s|%s|%s' "${HALTED_42:-0}" "${ROUND_COUNT:-0}" "${NEXT_CMD:-r2}" "${LAST_VERDICT_FILE:-${STATE_DIR}/r2-verdict.md}" "${PLAN_BOUND_REV:-0}" "${PLAN_BOUND_SHA:-}"
      )" || OLD_STATE_RC=$?
      if (( OLD_STATE_RC != 0 )) || [[ -z "$OLD_STATE_SNAPSHOT" ]]; then
        echo "ERROR: 读取旧封账会话状态失败（${STATE_DIR}/state.env 损坏或包含非法内容），拒绝重启 R1 以防覆盖原封账账单或绕过熔断！" >&2
        exit 1
      fi
      IFS='|' read -r OLD_HALTED_42 OLD_ROUND_COUNT OLD_NEXT_CMD OLD_LAST_VERDICT OLD_PLAN_BOUND_REV OLD_PLAN_BOUND_SHA <<< "$OLD_STATE_SNAPSHOT"
      if [[ "${OLD_HALTED_42:-0}" == "1" ]]; then
        orca_checkpoint "in-review" "本地封账评审处于硬熔断锁定态，等待人类 Annotate AI Diff 拍板" "--unread"
        echo "ERROR [封账评审硬熔断已激活]: 当前分支已在第 ${OLD_ROUND_COUNT:-2} 轮触发硬熔断（详见 ${OLD_LAST_VERDICT:-${STATE_DIR}/r2-verdict.md}）！" >&2
        echo "严禁重跑 r1 绕过封账熔断！请立即停机交人类开发者拍板（人类授权继续修补执行 continue-sealed --human-approved，推翻重做才执行 reset）。" >&2
        exit 42
      elif [[ "${OLD_ROUND_COUNT:-0}" -ge 1 ]]; then
        if plan_state_run "is-plan-rebased" "$STATE_DIR" "${OLD_PLAN_BOUND_REV:-0}" "${OLD_PLAN_BOUND_SHA:-}"; then
          echo "[Info] 检测到新获批的计划版本（需求指北针已更新），正在清理旧封账会话并基于父基线 ${PARENT_REF} 重新执行对齐最新计划的 R1 初审..."
          rm -f "${STATE_DIR}/state.env" "${STATE_DIR}/rebuttal.md" "${STATE_DIR}/human-decisions.md" "${STATE_DIR}"/r*-*
        else
          echo "ERROR: 当前分支已完成第 1 轮封账初审（账单已冻结于 ${STATE_DIR}/r1-ledger.md）！" >&2
          echo "为防止评审员移动球门，修复后请直接运行增量核销: scripts/local-peer-review.sh ${OLD_NEXT_CMD:-r2}" >&2
          echo "（严禁擅自执行 reset 摧毁封账保护；仅在架构推翻重做且获人类确认时才执行 reset）" >&2
          exit 1
        fi
      fi
    fi

    if ! git rev-parse --verify --quiet "${PARENT_REF}^{commit}" >/dev/null; then
      echo "ERROR: 找不到有效的父基线引用 '${PARENT_REF}'，请检查父分支名称或先执行 git fetch origin。" >&2
      exit 1
    fi

    if (( FORCE_CONTRACT_MODE == 1 )) || [[ "$SAVED_REVIEW_MODE" == "contract" ]]; then
      STICKY_MODE_TO_SAVE="contract"
    else
      STICKY_MODE_TO_SAVE="${SAVED_REVIEW_MODE:-}"
    fi
    {
      printf 'STICKY_PARENT_REF=%q\n' "$PARENT_REF"
      printf 'STICKY_REVIEW_MODE=%q\n' "$STICKY_MODE_TO_SAVE"
    } > "${STATE_DIR}/sticky.env"

    OLD_APPROVED_SHA=""
    OLD_APP_STATE_OK=0
    OLD_APP_REVIEW_MODE=""
    OLD_APP_PLAN_REV="0"
    OLD_APP_PLAN_SHA=""
    OLD_APP_DEC_CKSUM=""
    OLD_APP_LAST_SHA=""
    OLD_APP_MERGE_BASE=""
    if [[ -f "${STATE_DIR}/APPROVED" || -L "${STATE_DIR}/APPROVED" ]]; then
      ensure_safe_state_path "${STATE_DIR}/APPROVED"
      if [[ -f "${STATE_DIR}/APPROVED" ]]; then
        OLD_APPROVED_SHA="$(tr -d '[:space:]' < "${STATE_DIR}/APPROVED" 2>/dev/null || true)"
      fi
      if [[ -f "${STATE_DIR}/state.env" || -L "${STATE_DIR}/state.env" ]]; then
        ensure_safe_state_path "${STATE_DIR}/state.env"
        if [[ -f "${STATE_DIR}/state.env" ]]; then
          OLD_APP_STATE="$(
            safe_source_state_file "${STATE_DIR}/state.env" 2>/dev/null || true
            printf '%s|%s|%s|%s|%s|%s' "${REVIEW_MODE:-}" "${PLAN_BOUND_REV:-0}" "${PLAN_BOUND_SHA:-}" "${APPROVED_DECISION_CKSUM:-}" "${LAST_REVIEWED_SHA:-}" "${MERGE_BASE:-}"
          )"
          IFS='|' read -r OLD_APP_REVIEW_MODE OLD_APP_PLAN_REV OLD_APP_PLAN_SHA OLD_APP_DEC_CKSUM OLD_APP_LAST_SHA OLD_APP_MERGE_BASE <<< "$OLD_APP_STATE"
          if [[ -n "$OLD_APP_REVIEW_MODE" && -n "$OLD_APP_LAST_SHA" && -n "$OLD_APP_MERGE_BASE" ]]; then
            OLD_APP_STATE_OK=1
          fi
        fi
      fi
    fi

    run_deterministic_preflight

    MERGE_BASE="$(git merge-base "$PARENT_REF" HEAD)"
    PRE_FIX_SHA="$(git rev-parse HEAD)"

    if [[ "$MERGE_BASE" == "$PRE_FIX_SHA" ]]; then
      echo "ERROR: 当前 HEAD (${PRE_FIX_SHA:0:7}) 相对于父基线 '${PARENT_REF}' 没有任何新提交（请确认未误传当前分支名作为父分支，且已完成本层 git commit）！" >&2
      exit 1
    fi

    require_approved_specs_before_code_r1 "$MERGE_BASE" "HEAD"
    check_diff_hygiene_and_secrets "$MERGE_BASE" "HEAD"

    CONTRACT_HIT_LIST="$(list_hit_contract_paths "$MERGE_BASE" "HEAD")"
    REVIEW_MODE="standard"
    if (( FORCE_CONTRACT_MODE == 1 )) || [[ "${SAVED_REVIEW_MODE:-}" == "contract" ]] || [[ "${REVIEW_PROFILE:-}" == "contract" ]] || [[ -n "$CONTRACT_HIT_LIST" ]]; then
      REVIEW_MODE="contract"
    else
      case "$CURRENT_BRANCH" in
        contract/*|contract-*|spine/*|*/contract-spine*) REVIEW_MODE="contract" ;;
      esac
    fi
    CONTRACT_HIT_SUMMARY="$(printf '%s' "$CONTRACT_HIT_LIST" | tr '\n' ' ' | sed 's/[[:space:]]*$//')"
    MAX_R1_BLOCKERS=5
    if [[ "$REVIEW_MODE" == "contract" ]]; then
      MAX_R1_BLOCKERS=8
      echo "[Contract Deep-Audit] 已启用【六维脊柱契约深审模式】（触发源: ${MODE}${CONTRACT_HIT_SUMMARY:+ | 命中路径: ${CONTRACT_HIT_SUMMARY}}）！"
    fi

    DIFF_BASE_SHA="$MERGE_BASE"
    INCREMENTAL_FROM_APPROVED=0
    CARRY_DEC_CKSUM=""
    if [[ -n "$OLD_APPROVED_SHA" ]]; then
      if (( OLD_APP_STATE_OK == 1 )) \
        && [[ "$OLD_APPROVED_SHA" =~ ^[0-9a-f]{40}$ ]] \
        && [[ "$OLD_APP_LAST_SHA" == "$OLD_APPROVED_SHA" ]] \
        && [[ "$OLD_APP_MERGE_BASE" =~ ^[0-9a-f]{40}$ ]] \
        && git rev-parse --verify --quiet "${OLD_APPROVED_SHA}^{commit}" >/dev/null \
        && git rev-parse --verify --quiet "${OLD_APP_MERGE_BASE}^{commit}" >/dev/null \
        && git merge-base --is-ancestor "$OLD_APP_MERGE_BASE" "$MERGE_BASE" \
        && git merge-base --is-ancestor "$OLD_APPROVED_SHA" HEAD \
        && git merge-base --is-ancestor "$MERGE_BASE" "$OLD_APPROVED_SHA" \
        && ! plan_state_run "is-plan-rebased" "$STATE_DIR" "${OLD_APP_PLAN_REV:-0}" "${OLD_APP_PLAN_SHA:-}" \
        && ! { [[ "${OLD_APP_REVIEW_MODE:-standard}" == "standard" ]] && [[ "$REVIEW_MODE" == "contract" ]]; }; then
        CUR_OLD_DEC_CKSUM="$(decision_cksum)"
        if [[ "$CUR_OLD_DEC_CKSUM" != "$OLD_APP_DEC_CKSUM" ]]; then
          echo "ERROR: ${STATE_DIR}/human-decisions.md 与已批准会话登记校验不一致（疑遭未经 continue-sealed 的私改或已缺失），拒绝增量继承！" >&2
          exit 1
        fi
        DIFF_BASE_SHA="$OLD_APPROVED_SHA"
        INCREMENTAL_FROM_APPROVED=1
        CARRY_DEC_CKSUM="$OLD_APP_DEC_CKSUM"
        echo "[Info] 检测到在旧 APPROVED 快照 (${OLD_APPROVED_SHA:0:7}) 之后新增提交，自动启用增量封账复审 (${OLD_APPROVED_SHA:0:7}..${PRE_FIX_SHA:0:7}，历史已放行代码免重复翻旧账)..."
      else
        echo "[Info] 检测到在旧 APPROVED 快照之后历史已改写/父基线回退/计划换版/升级契约深审，旧通行证失效，正在基于父基线 ${PARENT_REF} 重新执行全量 R1 封账初审..."
      fi
      rm -f "${STATE_DIR}/APPROVED" "${STATE_DIR}/state.env" "${STATE_DIR}/rebuttal.md" "${STATE_DIR}"/r*-*
      if [[ -z "$CARRY_DEC_CKSUM" ]] && [[ -e "${STATE_DIR}/human-decisions.md" || -L "${STATE_DIR}/human-decisions.md" ]]; then
        ensure_safe_state_path "${STATE_DIR}/human-decisions.md"
        rm -f "${STATE_DIR}/human-decisions.md"
      fi
    fi

    DIFF_FILE="${STATE_DIR}/r1.diff"
    write_filtered_diff "$DIFF_BASE_SHA" "HEAD" "$DIFF_FILE"

    if [[ ! -s "$DIFF_FILE" ]]; then
      plan_state_run "check-approval-allowed" "$STATE_DIR" || {
        echo "ERROR: 当前分支计划状态异常或处于 PLAN_REJECTED，禁止签发锁文件豁免通行证！" >&2
        exit 1
      }
      if plan_state_run "has-approved-plan" "$STATE_DIR"; then
        {
          echo "（本提交相对于 ${PARENT_REF} 仅包含锁文件或过滤产物变更；因当前分支存在已批复计划与需求指北针，严禁跳过计划对账，请逐条核对计划中承诺的代码/脚本/CI 交付是否漏交！）"
          git -c core.quotepath=false diff --stat "${DIFF_BASE_SHA}..HEAD"
        } > "$DIFF_FILE"
      else
        {
          printf 'PARENT_REF=%q\n' "$PARENT_REF"
          printf 'MERGE_BASE=%q\n' "$MERGE_BASE"
          printf 'REVIEW_MODE=%q\n' "$REVIEW_MODE"
          printf 'PRE_FIX_SHA=%q\n' "$PRE_FIX_SHA"
          printf 'LAST_REVIEWED_SHA=%q\n' "$PRE_FIX_SHA"
          printf 'LAST_VERDICT_FILE=%q\n' ""
          printf 'CONSUMED_REBUTTAL_CKSUM=%q\n' ""
          printf 'APPROVED_DECISION_CKSUM=%q\n' "$CARRY_DEC_CKSUM"
          printf 'CONSUMED_DECISION_CKSUM=%q\n' "$CARRY_DEC_CKSUM"
          printf 'R1_BLOCKER_COUNT=0\n'
          printf 'ROUND_COUNT=1\n'
          printf 'MAX_ROUNDS=2\n'
          printf 'HALTED_42=0\n'
          printf 'NEXT_CMD=%q\n' "done"
          printf 'SAVED_ALLOW_GOV=%q\n' "${ALLOW_GOVERNANCE_EDIT:-0}"
          printf 'PLAN_BOUND_REV=%q\n' "0"
          printf 'PLAN_BOUND_SHA=%q\n' ""
          printf 'PLAN_SPEC_EXEMPT=%q\n' "0"
          printf 'PLAN_BOUND_SPEC_B64=%q\n' ""
          printf 'R1_VERDICT=%q\n' "APPROVED"
        } > "${STATE_DIR}/state.env"
        echo "$PRE_FIX_SHA" > "${STATE_DIR}/APPROVED"
        echo "[Info] 当前提交相对于 ${PARENT_REF} 仅包含锁文件变更且无待对账计划，已自动签发绑定当前 HEAD 的通行证 (${PRE_FIX_SHA:0:7})。"
        exit 0
      fi
    fi

    if [[ -z "$CARRY_DEC_CKSUM" ]] && [[ -e "${STATE_DIR}/human-decisions.md" || -L "${STATE_DIR}/human-decisions.md" ]]; then
      ensure_safe_state_path "${STATE_DIR}/human-decisions.md"
      rm -f "${STATE_DIR}/human-decisions.md"
    fi
    orca_checkpoint "in-review" "正在执行 R1 本地无状态封账初审 (基线 ${PARENT_REF})"
    R1_PROMPT="${STATE_DIR}/r1-prompt.txt"
    R1_LEDGER="${STATE_DIR}/r1-ledger.md"
    {
      cat <<EOF
你是独立无状态只读代码评审员（第 1 轮：封账初审 / Sealed First-Pass Review | 评审强度: ${REVIEW_MODE}）。
当前分支: ${CURRENT_BRANCH} | 父基线: ${PARENT_REF} (${DIFF_BASE_SHA:0:7}..${PRE_FIX_SHA:0:7})

【铁血评审纪律 — 违反即视为无效评审】
1. 仅限 P0/P1 阻断（严禁吹毛求疵）：
   - P0（必拦）：可复现崩溃/空指针/数据丢失损坏、可利用鉴权绕过/注入/密钥泄露、越界篡改保护文件、破坏主干编译或既有功能；
   - P1（必拦）：正常路径核心状态机/业务逻辑错误、并发竞态/死锁/事务漏回滚、重构破坏外部行为等价、违反下方脊柱契约红线、核心变更缺失有效单测。
2. P2/P3 一律免拦并自动入台账：变量命名偏好、函数拆分品味、注释措辞、假想未来扩展性、代码风格、已被类型系统/调用方/错误出口兜底的防御性冗余，以及显式声明为 Defense-in-Depth 非授权边界的边角料，一律不得作为阻断项（严禁输出 CHANGES_REQUESTED）。请将此类非阻断观察统一写在末尾 === NON_BLOCKING_MINORS (P2/P3) === 小节（每条格式 "- [P2] 文件:行号 — 简述" 或 "- [P3] ..."，无则写 NONE），供脚本自动登记台账并在后续集中清理；随业务提交同车新增/更新的常规 docs/solutions/**/*.md 疑难经验沉淀属合法伴生文档（只要未泄露真实凭据且技术描述与代码一致，严禁判为越界混装）。
3. 禁止用正则启发式充当可执行语言授权边界，同时严禁非安全边界边角料泛化：
   - 若代码试图用 ad-hoc 正则/行扫描解析 Bash/SQL/HTML/JS 来充当安全授权边界，指出其应改用闭式机制（白名单/AST 解析器/模板哈希/OS 沙箱/显式确认），严禁陷入逐个枚举正则绕过边角料的打地鼠评审；
   - 【非安全边界防泛化 P1 门槛】：对于非安全授权边界的便利工具、脚手架、热升级器或配置辅助脚本，只要主流正常输入工作完备且对异常/未支持输入具备无损保留或 fail-closed 安全兜底，极罕见人工合成语法边角料（如显式 YAML 复杂键 '? key'、跨步锚点复用、非常规嵌套格式等真实工程极少出现的构造）严禁判为 P0/P1 阻断或要求泛化重写，必须降级写入 === NON_BLOCKING_MINORS (P2/P3) === 台账！
4. 一次性封账上限：阻断项最多列出 ${MAX_R1_BLOCKERS} 条，必须按 [B1]..[B${MAX_R1_BLOCKERS}] 独立成行编号写明「文件路径 + 行号/函数 + 触发缺陷的具体机制 + 最小修复与单测验收标准」。未在本轮账单列出的未改动代码，后续轮次一律封账免追诉！
EOF
      if (( INCREMENTAL_FROM_APPROVED == 1 )); then
        cat <<EOF

【已获批后增量复审范围锁定 (${OLD_APPROVED_SHA:0:7}..${PRE_FIX_SHA:0:7}) — 严禁翻旧账】
历史提交 ${MERGE_BASE:0:7}..${OLD_APPROVED_SHA:0:7} 已通过独立代码复审 APPROVED；本轮严禁对已放行的历史未改代码追加新挑刺，仅审查本次新增增量 Diff (${DIFF_BASE_SHA:0:7}..${PRE_FIX_SHA:0:7}) 本身是否存在 P0/P1 缺陷或破坏计划契约！
EOF
      fi
      if [[ -n "$CARRY_DEC_CKSUM" ]] && [[ -f "${STATE_DIR}/human-decisions.md" ]]; then
        cat <<'EOF'

=== 人类权威拍板裁决（历史已登记，最高优先级强制遵守） ===
EOF
        cat "${STATE_DIR}/human-decisions.md"
      fi
      if [[ "$REVIEW_MODE" == "contract" ]]; then
        cat <<EOF

【脊柱契约深审专项强制红线 — 严禁对纯接口 / Stub / Schema PR 放水！】
当前分支涉及跨模块脊柱契约或共享 Schema/IPC 边界（${CONTRACT_HIT_SUMMARY:-显式 contract-r1 模式}）。即便代码中尚无复杂业务实现或仅含 trait/struct/DTO/Migration/TODO(stub)，你也必须逐条严格审计以下 6 项地基红线（任一违反均属 P0/P1 阻断）：
1. [多 Worktree 物理正交性] 扩展点与目录骨架是否消除了多子域并行修改同一巨型 enum / match / 中心注册表的合并冲突热点？
2. [不变量与开关强类型收口] 前缀兼容剥离、ID 规范化、单位/时区、三态空值及状态跃迁是否在契约类型层唯一固化（Newtype / 单一受控构造器），杜绝将“裸原始类型 + 布尔开关”暴露给下游各模块重复手写判断？
3. [前后向线级兼容与安全迁移] 序列化标签（camelCase/snake_case）、缺省字段容错（如 serde(default)）、未知枚举兜底是否齐备且不破坏在途分支？DB Migration 是否遵守 Expand-Contract（禁无默认值 NOT NULL、禁锁表破坏性删改）？
4. [失败模型、幂等与并发边界] 是否显式区分了可重试瞬态错误与终态错误码、定义了写操作幂等键或 CAS 版本号（revision）及异步取消/锁边界？
5. [契约黄金单测硬门槛（拒绝零测试裸接口）] 凡定义或修改跨模块/跨进程 DTO、IPC 命令参数、Proto/OpenAPI Schema、契约强类型或 DB Migration（纯注释/文档除外），本 PR 必须自带可执行的序列化往返黄金快照单测、旧版缺省字段兼容反序列化单测或 Migration 校验测试！若无配套契约测试，必须列为 P1 阻断项打回！
6. [未完成能力围栏] 所有 TODO(stub) 与未完入口是否严密收束在默认 false 的 Feature Flag 围栏内（确保主干随时可安全发版）？
EOF
      fi
      cat <<'EOF'

=== 仓库 REVIEW.md 基准 ===
EOF
      [[ -f "${REPO_ROOT}/REVIEW.md" ]] && cat "${REPO_ROOT}/REVIEW.md"
    } > "$R1_PROMPT"
    BOUND_SPEC_PAIRS=""
    BRANCH_CHANGED_FILES="$(git -c core.quotepath=false diff --diff-filter=ACMRT --no-renames --name-only "$MERGE_BASE" "HEAD")"
    if [[ "$REVIEW_MODE" == "contract" ]]; then
      printf '\n=== 契约深审关联仓库上下文、已批复蓝图与完整契约文件快照 ===\n' >> "$R1_PROMPT"
      local_ctx_args=()
      ensure_safe_state_path "$SPEC_STATE_ROOT"
      for senv in "${SPEC_STATE_ROOT}"/spec-*/spec-state.env; do
        [[ -e "$senv" || -L "$senv" ]] || continue
        ensure_safe_state_path "$senv"
        [[ -f "$senv" ]] || continue
        sdir="$(dirname "$senv")"
        if [[ -f "${sdir}/SPEC_APPROVED" && ! -L "${sdir}/SPEC_APPROVED" ]]; then
          approved_spec_rel="$(
            safe_source_state_file "$senv" 2>/dev/null || true
            printf '%s' "${SPEC_REL_PATH:-}"
          )"
          if [[ -n "$approved_spec_rel" ]] && [[ -f "${REPO_ROOT}/${approved_spec_rel}" ]]; then
            spec_live_sha="$(file_sha256 "${REPO_ROOT}/${approved_spec_rel}")"
            if [[ "$(cat "${sdir}/SPEC_APPROVED")" == "$spec_live_sha" ]]; then
              if printf '%s\n' "$BRANCH_CHANGED_FILES" | grep -Fxq "$approved_spec_rel"; then
                BOUND_SPEC_PAIRS="${BOUND_SPEC_PAIRS}${approved_spec_rel}"$'\t'"${spec_live_sha}"$'\n'
              else
                local_ctx_args+=("$approved_spec_rel")
              fi
            fi
          fi
        fi
      done
      while IFS= read -r hfile; do
        [[ -n "$hfile" ]] && [[ -f "${REPO_ROOT}/${hfile}" ]] && local_ctx_args+=("$hfile")
      done <<< "$CONTRACT_HIT_LIST"
      while IFS= read -r cfile; do
        [[ -z "$cfile" ]] && continue
        [[ -f "${REPO_ROOT}/${cfile}" ]] || continue
        if awk -v p="$cfile" 'BEGIN {
          if (p ~ /(^|\/)(tests?|__tests__|e2e|testdata)\// ||
              p ~ /(^|\/)test_[^\/]+\.py$/ ||
              p ~ /_test\.(go|py|rs)$/ ||
              p ~ /\.(test|spec)\.[A-Za-z0-9]+$/ ||
              p ~ /Tests?\.(java|kt|cs)$/) exit 1
          exit 0
        }'; then
          local_ctx_args+=("$cfile")
        fi
      done <<< "$BRANCH_CHANGED_FILES"
      append_safe_repo_context_files "$R1_PROMPT" "" "${local_ctx_args[@]+"${local_ctx_args[@]}"}"
    fi
    DIFF_CHANGED_LOC="$(count_diff_changed_loc "$MERGE_BASE" "$PRE_FIX_SHA")"
    PLAN_INJECT_FILE="${STATE_DIR}/.plan-inject.tmp"
    rm -f "$PLAN_INJECT_FILE"
    PLAN_GATE_INFO="$(plan_state_run "verify-and-render" "$STATE_DIR" "$PLAN_INJECT_FILE" "$REVIEW_MODE" "$DIFF_CHANGED_LOC" "$BOUND_SPEC_PAIRS" "$REPO_ROOT" "$PRE_FIX_SHA")"
    IFS='|' read -r PLAN_GATE_MODE PLAN_BOUND_REV PLAN_BOUND_SHA PLAN_SPEC_EXEMPT PLAN_BOUND_SPEC_B64 <<< "$PLAN_GATE_INFO"
    if [[ -s "$PLAN_INJECT_FILE" ]]; then
      cat "$PLAN_INJECT_FILE" >> "$R1_PROMPT"
    fi
    rm -f "$PLAN_INJECT_FILE"
    {
      cat <<EOF

=== 本层净增量 Diff (${DIFF_BASE_SHA:0:7}..${PRE_FIX_SHA:0:7}) ===
EOF
      cat "$DIFF_FILE"
      cat <<EOF

请输出结构化审查账单；如有非阻断 P2/P3 建议请放在以下小节（无则写 NONE），并在末尾最后两行严格按以下格式输出阻断项总数与判定标记：
=== NON_BLOCKING_MINORS (P2/P3) ===
- [P2] <file>:<line> — <non-blocking suggestion> (或 NONE)
BLOCKER_COUNT: <0到${MAX_R1_BLOCKERS}的整数>
VERDICT: APPROVED
（或当存在 P0/P1 阻断项时最后一行输出 VERDICT: CHANGES_REQUESTED）
EOF
    } >> "$R1_PROMPT"

    R1_PROFILE="STANDARD"
    [[ "$REVIEW_MODE" == "contract" ]] && R1_PROFILE="DEEP"
    echo "=== [Round 1 · 本地封账初审 (${R1_PROFILE})] 基线 ${PARENT_REF} (${DIFF_BASE_SHA:0:7}..${PRE_FIX_SHA:0:7}) ==="
    run_peer_llm "$R1_PROMPT" "$R1_LEDGER" "$R1_PROFILE"
    VERDICT="$(require_valid_verdict "$R1_LEDGER")"
    record_minor_ledger "$R1_LEDGER" "$CURRENT_BRANCH" "$PRE_FIX_SHA" "R1"

    if [[ "$VERDICT" == "APPROVED" ]]; then
      R1_BLOCKER_COUNT=0
      NEXT_CMD_VAL="DONE"
    else
      R1_BLOCKER_COUNT="$(parse_r1_blocker_count "$R1_LEDGER")"
      NEXT_CMD_VAL="r2"
    fi

    {
      printf 'PARENT_REF=%q\n' "$PARENT_REF"
      printf 'REVIEW_MODE=%q\n' "$REVIEW_MODE"
      printf 'CONTRACT_HIT_SUMMARY=%q\n' "$CONTRACT_HIT_SUMMARY"
      printf 'MERGE_BASE=%q\n' "$MERGE_BASE"
      printf 'PRE_FIX_SHA=%q\n' "$PRE_FIX_SHA"
      printf 'LAST_REVIEWED_SHA=%q\n' "$PRE_FIX_SHA"
      printf 'LAST_VERDICT_FILE=%q\n' "$R1_LEDGER"
      printf 'CONSUMED_REBUTTAL_CKSUM=%q\n' ""
      printf 'APPROVED_DECISION_CKSUM=%q\n' "$CARRY_DEC_CKSUM"
      printf 'CONSUMED_DECISION_CKSUM=%q\n' "$CARRY_DEC_CKSUM"
      printf 'R1_BLOCKER_COUNT=%d\n' "$R1_BLOCKER_COUNT"
      printf 'ROUND_COUNT=1\n'
      printf 'MAX_ROUNDS=2\n'
      printf 'HALTED_42=0\n'
      printf 'NEXT_CMD=%q\n' "$NEXT_CMD_VAL"
      printf 'SAVED_ALLOW_GOV=%q\n' "${ALLOW_GOVERNANCE_EDIT:-0}"
      printf 'PLAN_BOUND_REV=%q\n' "${PLAN_BOUND_REV:-0}"
      printf 'PLAN_BOUND_SHA=%q\n' "${PLAN_BOUND_SHA:-}"
      printf 'PLAN_SPEC_EXEMPT=%q\n' "${PLAN_SPEC_EXEMPT:-0}"
      printf 'PLAN_BOUND_SPEC_B64=%q\n' "${PLAN_BOUND_SPEC_B64:-}"
      printf 'R1_VERDICT=%q\n' "$VERDICT"
    } > "${STATE_DIR}/state.env"

    if [[ "$VERDICT" == "APPROVED" ]]; then
      echo "$PRE_FIX_SHA" > "${STATE_DIR}/APPROVED"
      orca_checkpoint "in-review" "本地 R1 无状态封账评审一次通过 (${PRE_FIX_SHA:0:7})，就绪待提交滚动栈"
      echo "[R1 一次通过] 已签发绑定当前 HEAD 的本地封账通行证 (${PRE_FIX_SHA:0:7} | 模式: ${REVIEW_MODE})！"
      if [[ "$REVIEW_MODE" == "contract" ]]; then
        echo "[Contract Spine 必办提醒] 本分支属脊柱契约变更：提 PR 时必须挂载 --label contract-spine，且云端合入必须使用 posture:stack-ready 停驻绿灯交人类终审拍板！"
      fi
      exit 0
    else
      rm -f "${STATE_DIR}/APPROVED"
      orca_checkpoint "in-progress" "本地 R1 封账待修 (${PRE_FIX_SHA:0:7}，共 ${R1_BLOCKER_COUNT} 项)，正在静默执行增量修复"
      echo "[R1 封账待修] 共锁定 ${R1_BLOCKER_COUNT} 项 P0/P1 阻断账单至 ${R1_LEDGER}。" >&2
      echo "【零请示自治指令】补齐测试与确定性缺陷修复无需询问人类！请直接按账单完成修复与配套回归单测、提交独立增量 commit（严禁 git commit --amend 抹除 ${PRE_FIX_SHA:0:7} 基线），然后执行: scripts/local-peer-review.sh r2" >&2
      exit 1
    fi
    ;;

  r2)
    require_clean_tracked_tree

    if is_head_approved; then
      echo "[Info] 当前 HEAD ($(git rev-parse --short HEAD)) 已持有有效的 APPROVED 通行证。"
      exit 0
    fi

    if [[ -f "${STATE_DIR}/APPROVED" ]]; then
      echo "ERROR: 当前分支曾在旧提交 ($(cut -c1-7 "${STATE_DIR}/APPROVED")) 获批，但之后又追加了新提交！请重新运行: scripts/local-peer-review.sh r1 [parent-branch]" >&2
      exit 1
    fi

    if [[ ! -f "${STATE_DIR}/state.env" ]] || [[ ! -f "${STATE_DIR}/r1-ledger.md" ]]; then
      echo "ERROR: 未找到第 1 轮封账账单，请先执行: scripts/local-peer-review.sh r1 [parent-branch]" >&2
      exit 1
    fi
    safe_source_state_file "${STATE_DIR}/state.env"

    if [[ "${HALTED_42:-0}" == "1" ]]; then
      orca_checkpoint "in-review" "本地封账评审已熔断，请人类使用 Orca Annotate AI Diff 30 秒拍板裁决" "--unread"
      echo "ERROR [封账评审硬熔断已激活]: 分支 ${CURRENT_BRANCH} 已在第 ${ROUND_COUNT:-2} 轮触发硬熔断（详见 ${LAST_VERDICT_FILE:-${STATE_DIR}/r2-verdict.md}）！" >&2
      echo "严禁 Agent 擅自重置或绕过！请立即停机交人类开发者拍板（人类授权继续修补后执行 scripts/local-peer-review.sh continue-sealed --human-approved）。" >&2
      exit 42
    fi

    if (( ${ROUND_COUNT:-0} >= 2 )); then
      echo "ERROR: 第 2 轮增量核销已完成且已解锁封账收口轮，请直接运行: scripts/local-peer-review.sh ${NEXT_CMD:-r3}" >&2
      exit 1
    fi

    CURRENT_SHA="$(git rev-parse HEAD)"
    CUR_REB_CKSUM="$(rebuttal_cksum)"
    PURE_REBUTTAL_MODE=0

    if [[ "$CURRENT_SHA" == "$PRE_FIX_SHA" ]]; then
      if [[ -z "$CUR_REB_CKSUM" ]] || [[ "$CUR_REB_CKSUM" == "${CONSUMED_REBUTTAL_CKSUM:-}" ]]; then
        echo "ERROR: HEAD 仍停留在第 1 轮快照 (${PRE_FIX_SHA:0:7})，未检测到增量修复 commit（若确属误报申诉，请将新证据写入 ${STATE_DIR}/rebuttal.md 后再跑 r2）。" >&2
        exit 1
      fi
      PURE_REBUTTAL_MODE=1
    elif ! git merge-base --is-ancestor "$PRE_FIX_SHA" "$CURRENT_SHA"; then
      echo "ERROR: 检测到 git commit --amend 或 rebase 改写了第 1 轮封账快照 (${PRE_FIX_SHA:0:7})！" >&2
      echo "评审修复期严禁改写历史抹除增量对比基线；若确需重置基线请经人类确认后执行 scripts/local-peer-review.sh reset。" >&2
      exit 1
    fi

    CUM_CHANGED_LOC="$(count_diff_changed_loc "$MERGE_BASE" "$CURRENT_SHA")"
    CUR_CHANGED_FILES="$(git -c core.quotepath=false diff --diff-filter=ACMRT --no-renames --name-only "$MERGE_BASE" "$CURRENT_SHA")"
    plan_state_run "verify-bound" "$STATE_DIR" "${PLAN_BOUND_REV:-0}" "${PLAN_BOUND_SHA:-}" "${PLAN_SPEC_EXEMPT:-0}" "$CUM_CHANGED_LOC" "${PLAN_BOUND_SPEC_B64:-}" "$REPO_ROOT" "$SPEC_STATE_ROOT" "$CUR_CHANGED_FILES" "$CURRENT_SHA"
    run_deterministic_preflight
    check_diff_hygiene_and_secrets "$MERGE_BASE" "$CURRENT_SHA"
    orca_checkpoint "in-review" "正在执行 R2 封账账单增量核销 (${PRE_FIX_SHA:0:7}..${CURRENT_SHA:0:7})"

    DELTA_DIFF="${STATE_DIR}/r2-delta.diff"
    write_filtered_diff "$PRE_FIX_SHA" "$CURRENT_SHA" "$DELTA_DIFF"
    if [[ ! -s "$DELTA_DIFF" ]]; then
      git -c core.quotepath=false diff --stat "${PRE_FIX_SHA}..${CURRENT_SHA}" > "$DELTA_DIFF"
    fi

    R2_PROMPT="${STATE_DIR}/r2-prompt.txt"
    R2_OUT="${STATE_DIR}/r2-verdict.md"
    {
      cat <<EOF
你是独立无状态只读代码评审员（第 2 轮：封账账单增量核销与收敛判别 / Delta-Only Verification）。
当前分支: ${CURRENT_BRANCH} | 评审模式: ${REVIEW_MODE:-standard} | 仅审修复增量: ${PRE_FIX_SHA:0:7}..${CURRENT_SHA:0:7} | R1 初始阻断数: ${R1_BLOCKER_COUNT:-1}

【封账免追诉铁律 — 严禁移动球门】
1. 你的审查范围被严格锁定在以下两件事：
   (a) 逐条核销下方《第 1 轮封账账单》中的 [B1]..[Bk] 阻断项是否已被本次增量补丁修复（或被开发者申诉证据合理证伪），必须按 "- [B1]: RESOLVED" 或 "- [B1]: UNRESOLVED (剩余缺失点)" 逐项标明；
   (b) 检查本次增量补丁 Diff (${PRE_FIX_SHA:0:7}..${CURRENT_SHA:0:7}) 本身是否新引入了确凿的 P0/P1 级崩溃、逻辑错误或安全漏洞。
2. 严禁对第 1 轮未报错的未改动代码追加任何新意见！严禁因命名、风格、重构品味等 P2/P3 事项阻断放行！（随修复补丁同车新增/更新的常规 docs/solutions/**/*.md 经验沉淀属合法伴生文档，只要未泄露真实凭据且与代码修复一致，严禁将其计入 NEW_REGRESSIONS 或判为越界混装。）
3. 若当前为 contract 脊柱契约深审模式，必须严查要求补齐的序列化往返/缺省兼容黄金单测或强类型不变量是否包含真实有效断言（严禁以 #[ignore]、.skip 或空测试体糊弄过关）。
4. 若未核销项属于「必须破坏已发布的公共接口契约/生产 DB 表结构或产品需求本身存在根本矛盾，AI 无权擅自决定」，将 ESCALATION_REASON 标为 ARCH_CONTRACT_CONFLICT；若仅属常规契约边界补齐或补充/强化单测断言，必须标为 NONE。
5. 【同类缺陷 2 轮架构止损与非安全边界防泛化红线（Anti-Whack-a-Mole）】：若同一函数/模块（尤其是试图用正则或启发式规则解析 Bash/SQL/HTML/JS 等可执行语言的安全校验）已连续 2 轮出现同构绕过或边角料缺陷，严禁要求第 3 轮继续叠正则补丁！必须将 ESCALATION_REASON 标为 ISOMORPHIC_STOP_LOSS 立即触发架构重置熔断（切换白名单/真实解析器/模板哈希校验/OS 权限隔离，或显式声明 Defense-in-Depth 非安全边界并降级为 P2 台账）。对于非安全授权边界的便利工具/热升级器，只要主流场景完备且异常输入已无损保留或安全兜底，极罕见人工合成语法边角料（如显式 '? key'、跨步锚点复用等）严禁判 P0/P1 阻断或计入 NEW_REGRESSIONS，必须降级写入 === NON_BLOCKING_MINORS (P2/P3) ===。

=== 第 1 轮封账账单 (r1-ledger.md) ===
EOF
      cat "${STATE_DIR}/r1-ledger.md"
      cat <<'EOF'

=== 开发者误报申诉说明 (如有) ===
EOF
      if [[ -f "${STATE_DIR}/rebuttal.md" ]]; then cat "${STATE_DIR}/rebuttal.md"; else echo "（无申诉说明）"; fi
      cat <<EOF

=== 本轮修复增量补丁 Diff (${PRE_FIX_SHA:0:7}..${CURRENT_SHA:0:7}) ===
EOF
      cat "$DELTA_DIFF"
      cat <<'EOF'

请逐条输出 [B1]..[Bk] 的 RESOLVED / UNRESOLVED 核销结论（如有非阻断 P2/P3 建议请写入 === NON_BLOCKING_MINORS (P2/P3) ===），并在末尾最后四行严格输出以下结构化收敛统计与判定标记：
UNRESOLVED_COUNT: <剩余未解决的R1阻断项整数>
NEW_REGRESSIONS: <本次补丁新引入的确凿P0/P1缺陷整数>
ESCALATION_REASON: <NONE 或 ARCH_CONTRACT_CONFLICT 或 ISOMORPHIC_STOP_LOSS>
VERDICT: APPROVED
（或当 UNRESOLVED_COUNT + NEW_REGRESSIONS > 0 时最后一行输出 VERDICT: CHANGES_REQUESTED）
EOF
    } > "$R2_PROMPT"

    R2_PROFILE="STANDARD"
    [[ "${REVIEW_MODE:-standard}" == "contract" ]] && R2_PROFILE="DEEP"
    echo "=== [Round 2 · 封账账单增量核销 (${R2_PROFILE})] 仅审补丁 ${PRE_FIX_SHA:0:7}..${CURRENT_SHA:0:7} ==="
    run_peer_llm "$R2_PROMPT" "$R2_OUT" "$R2_PROFILE"
    VERDICT="$(require_valid_verdict "$R2_OUT")"
    record_minor_ledger "$R2_OUT" "$CURRENT_BRANCH" "$CURRENT_SHA" "R2"
    IFS='|' read -r UNRESOLVED_CNT NEW_REG_CNT ESC_REASON <<< "$(parse_r2_convergence "$R2_OUT" "${R1_BLOCKER_COUNT:-1}")"

    if [[ "$VERDICT" == "APPROVED" && "$ESC_REASON" == "NONE" ]]; then
      {
        printf 'PARENT_REF=%q\n' "$PARENT_REF"
        printf 'REVIEW_MODE=%q\n' "${REVIEW_MODE:-standard}"
        printf 'CONTRACT_HIT_SUMMARY=%q\n' "${CONTRACT_HIT_SUMMARY:-}"
        printf 'MERGE_BASE=%q\n' "$MERGE_BASE"
        printf 'PRE_FIX_SHA=%q\n' "$PRE_FIX_SHA"
        printf 'POST_FIX_SHA=%q\n' "$CURRENT_SHA"
        printf 'LAST_REVIEWED_SHA=%q\n' "$CURRENT_SHA"
        printf 'LAST_VERDICT_FILE=%q\n' "$R2_OUT"
        printf 'CONSUMED_REBUTTAL_CKSUM=%q\n' "$CUR_REB_CKSUM"
        printf 'APPROVED_DECISION_CKSUM=%q\n' "${APPROVED_DECISION_CKSUM:-}"
        printf 'CONSUMED_DECISION_CKSUM=%q\n' "${CONSUMED_DECISION_CKSUM:-}"
        printf 'R1_BLOCKER_COUNT=%d\n' "${R1_BLOCKER_COUNT:-1}"
        printf 'ROUND_COUNT=2\n'
        printf 'MAX_ROUNDS=2\n'
        printf 'HALTED_42=0\n'
        printf 'NEXT_CMD=%q\n' "DONE"
        printf 'R1_VERDICT=%q\n' "$R1_VERDICT"
        printf 'SAVED_ALLOW_GOV=%q\n' "${ALLOW_GOVERNANCE_EDIT:-${SAVED_ALLOW_GOV:-0}}"
        printf 'PLAN_BOUND_REV=%q\n' "${PLAN_BOUND_REV:-0}"
        printf 'PLAN_BOUND_SHA=%q\n' "${PLAN_BOUND_SHA:-}"
        printf 'PLAN_SPEC_EXEMPT=%q\n' "${PLAN_SPEC_EXEMPT:-0}"
      printf 'PLAN_BOUND_SPEC_B64=%q\n' "${PLAN_BOUND_SPEC_B64:-}"
        printf 'R2_VERDICT=%q\n' "$VERDICT"
      } > "${STATE_DIR}/state.env"
      echo "$CURRENT_SHA" > "${STATE_DIR}/APPROVED"
      orca_checkpoint "in-review" "本地 R2 增量核销通过 (${CURRENT_SHA:0:7})，就绪待提交滚动栈"
      echo "[R2 增量核销通过] 已签发绑定当前 HEAD 的本地封账通行证 (${CURRENT_SHA:0:7} | 模式: ${REVIEW_MODE:-standard})！"
      if [[ "${REVIEW_MODE:-standard}" == "contract" ]]; then
        echo "[Contract Spine 必办提醒] 本分支属脊柱契约变更：提 PR 时必须挂载 --label contract-spine，且云端合入必须使用 posture:stack-ready 停驻绿灯交人类终审拍板！"
      fi
      exit 0
    else
      rm -f "${STATE_DIR}/APPROVED"
      TOTAL_REMAINING=$(( UNRESOLVED_CNT + NEW_REG_CNT ))
      CAN_AUTO_R3=0
      HALT_REASON=""

      if [[ "$ESC_REASON" == "ARCH_CONTRACT_CONFLICT" ]]; then
        HALT_REASON="涉及公共契约或架构语义分歧 (ARCH_CONTRACT_CONFLICT)"
      elif [[ "$ESC_REASON" == "ISOMORPHIC_STOP_LOSS" ]]; then
        HALT_REASON="同一模块/正则启发式规则连续 2 轮出现同构边角料，触发架构止损熔断 (ISOMORPHIC_STOP_LOSS) — 严禁第 3 轮叠正则补丁，请改用闭式机制或声明 Defense-in-Depth 非安全边界并降级为 P2 台账"
      elif [[ "$PURE_REBUTTAL_MODE" == "1" ]]; then
        HALT_REASON="未修改代码仅提交 rebuttal.md 申诉且被独立封账评审驳回，需人类裁决分歧"
      elif (( TOTAL_REMAINING < ${R1_BLOCKER_COUNT:-1} )); then
        CAN_AUTO_R3=1
      elif (( ${R1_BLOCKER_COUNT:-1} == 1 && UNRESOLVED_CNT == 1 && NEW_REG_CNT == 0 )); then
        CAN_AUTO_R3=1
      else
        HALT_REASON="账单未呈单调收敛 (R1=${R1_BLOCKER_COUNT:-1} -> R2未核销=${UNRESOLVED_CNT} + 新增回归=${NEW_REG_CNT})"
      fi

      if (( CAN_AUTO_R3 == 1 )); then
        {
          printf 'PARENT_REF=%q\n' "$PARENT_REF"
          printf 'REVIEW_MODE=%q\n' "${REVIEW_MODE:-standard}"
          printf 'CONTRACT_HIT_SUMMARY=%q\n' "${CONTRACT_HIT_SUMMARY:-}"
          printf 'MERGE_BASE=%q\n' "$MERGE_BASE"
          printf 'PRE_FIX_SHA=%q\n' "$PRE_FIX_SHA"
          printf 'POST_FIX_SHA=%q\n' "$CURRENT_SHA"
          printf 'LAST_REVIEWED_SHA=%q\n' "$CURRENT_SHA"
          printf 'LAST_VERDICT_FILE=%q\n' "$R2_OUT"
          printf 'CONSUMED_REBUTTAL_CKSUM=%q\n' "$CUR_REB_CKSUM"
          printf 'APPROVED_DECISION_CKSUM=%q\n' "${APPROVED_DECISION_CKSUM:-}"
          printf 'CONSUMED_DECISION_CKSUM=%q\n' "${CONSUMED_DECISION_CKSUM:-}"
          printf 'R1_BLOCKER_COUNT=%d\n' "${R1_BLOCKER_COUNT:-1}"
          printf 'ROUND_COUNT=2\n'
          printf 'MAX_ROUNDS=3\n'
          printf 'HALTED_42=0\n'
          printf 'NEXT_CMD=%q\n' "r3"
          printf 'R1_VERDICT=%q\n' "$R1_VERDICT"
          printf 'SAVED_ALLOW_GOV=%q\n' "${ALLOW_GOVERNANCE_EDIT:-${SAVED_ALLOW_GOV:-0}}"
          printf 'PLAN_BOUND_REV=%q\n' "${PLAN_BOUND_REV:-0}"
          printf 'PLAN_BOUND_SHA=%q\n' "${PLAN_BOUND_SHA:-}"
          printf 'PLAN_SPEC_EXEMPT=%q\n' "${PLAN_SPEC_EXEMPT:-0}"
      printf 'PLAN_BOUND_SPEC_B64=%q\n' "${PLAN_BOUND_SPEC_B64:-}"
          printf 'R2_VERDICT=%q\n' "$VERDICT"
        } > "${STATE_DIR}/state.env"
        orca_checkpoint "in-progress" "R2 账单已收敛 (${R1_BLOCKER_COUNT} -> ${TOTAL_REMAINING})，正在静默补齐尾项与单测进入 R3 收口"
        echo "[R2 单调收敛 · 自动解锁 R3 封账收口] 阻断项已收敛至剩余 ${UNRESOLVED_CNT} 项（新增回归 ${NEW_REG_CNT} 项，详见 ${R2_OUT}）。" >&2
        echo "【零请示自治指令】严禁暂停流水线呼叫人类拍板、严禁输出 A/B 选项、严禁执行 reset 重开 r1！请直接针对残余尾项补齐最小修复与回归单测，独立 git commit 后执行: scripts/local-peer-review.sh r3" >&2
        exit 1
      else
        {
          printf 'PARENT_REF=%q\n' "$PARENT_REF"
          printf 'REVIEW_MODE=%q\n' "${REVIEW_MODE:-standard}"
          printf 'CONTRACT_HIT_SUMMARY=%q\n' "${CONTRACT_HIT_SUMMARY:-}"
          printf 'MERGE_BASE=%q\n' "$MERGE_BASE"
          printf 'PRE_FIX_SHA=%q\n' "$PRE_FIX_SHA"
          printf 'POST_FIX_SHA=%q\n' "$CURRENT_SHA"
          printf 'LAST_REVIEWED_SHA=%q\n' "$CURRENT_SHA"
          printf 'LAST_VERDICT_FILE=%q\n' "$R2_OUT"
          printf 'CONSUMED_REBUTTAL_CKSUM=%q\n' "$CUR_REB_CKSUM"
          printf 'APPROVED_DECISION_CKSUM=%q\n' "${APPROVED_DECISION_CKSUM:-}"
          printf 'CONSUMED_DECISION_CKSUM=%q\n' "${CONSUMED_DECISION_CKSUM:-}"
          printf 'R1_BLOCKER_COUNT=%d\n' "${R1_BLOCKER_COUNT:-1}"
          printf 'ROUND_COUNT=2\n'
          printf 'MAX_ROUNDS=2\n'
          printf 'HALTED_42=1\n'
          printf 'NEXT_CMD=%q\n' "HALTED"
          printf 'R1_VERDICT=%q\n' "$R1_VERDICT"
          printf 'SAVED_ALLOW_GOV=%q\n' "${ALLOW_GOVERNANCE_EDIT:-${SAVED_ALLOW_GOV:-0}}"
          printf 'PLAN_BOUND_REV=%q\n' "${PLAN_BOUND_REV:-0}"
          printf 'PLAN_BOUND_SHA=%q\n' "${PLAN_BOUND_SHA:-}"
          printf 'PLAN_SPEC_EXEMPT=%q\n' "${PLAN_SPEC_EXEMPT:-0}"
      printf 'PLAN_BOUND_SPEC_B64=%q\n' "${PLAN_BOUND_SPEC_B64:-}"
          printf 'R2_VERDICT=%q\n' "$VERDICT"
        } > "${STATE_DIR}/state.env"
        orca_checkpoint "in-review" "R2 未收敛触发硬熔断 (${HALT_REASON})，等待人类 Annotate AI Diff 拍板" "--unread"
        echo "ERROR [R2 非收敛硬熔断触发]: ${HALT_REASON}（详见 ${R2_OUT}）！" >&2
        echo "严禁 Agent 擅自调用 reset 或 continue-sealed！请立即停机并交人类开发者 30 秒拍板裁决（人类授权继续修补可执行 scripts/local-peer-review.sh continue-sealed --human-approved）。" >&2
        exit 42
      fi
    fi
    ;;

  r3)
    require_clean_tracked_tree

    if is_head_approved; then
      echo "[Info] 当前 HEAD ($(git rev-parse --short HEAD)) 已持有有效的 APPROVED 通行证。"
      exit 0
    fi

    if [[ -f "${STATE_DIR}/APPROVED" ]]; then
      echo "ERROR: 当前分支曾在旧提交 ($(cut -c1-7 "${STATE_DIR}/APPROVED")) 获批，但之后又追加了新提交！请重新运行: scripts/local-peer-review.sh r1 [parent-branch]" >&2
      exit 1
    fi

    if [[ ! -f "${STATE_DIR}/state.env" ]] || [[ ! -f "${STATE_DIR}/r1-ledger.md" ]]; then
      echo "ERROR: 未找到第 1 轮封账账单，请先执行: scripts/local-peer-review.sh r1 [parent-branch]" >&2
      exit 1
    fi
    safe_source_state_file "${STATE_DIR}/state.env"

    if (( ${ROUND_COUNT:-0} < 2 )); then
      echo "ERROR: 当前尚未完成第 2 轮核销，请先执行: scripts/local-peer-review.sh r2" >&2
      exit 1
    fi

    if [[ "${HALTED_42:-0}" == "1" ]] || (( ${ROUND_COUNT:-2} >= ${MAX_ROUNDS:-2} )); then
      orca_checkpoint "in-review" "本地封账评审已达上限熔断，请人类使用 Orca Annotate AI Diff 30 秒拍板" "--unread"
      echo "ERROR [封账评审硬熔断已触发]: 分支 ${CURRENT_BRANCH} 已达当前封账自动核销上限 (第 ${ROUND_COUNT} 轮) 仍未收敛！" >&2
      echo "严禁 Agent 擅自调用 reset 或 continue-sealed 绕过熔断！请立即停机交人类检视 ${LAST_VERDICT_FILE:-${STATE_DIR}/r2-verdict.md} 拍板（人类授权续审可执行 scripts/local-peer-review.sh continue-sealed --human-approved）。" >&2
      exit 42
    fi

    CURRENT_SHA="$(git rev-parse HEAD)"
    BASE_R_SHA="${LAST_REVIEWED_SHA:-${POST_FIX_SHA:-$PRE_FIX_SHA}}"
    CUR_REB_CKSUM="$(rebuttal_cksum)"
    CUR_DEC_CKSUM="$(decision_cksum)"
    REG_DEC_CKSUM="${APPROVED_DECISION_CKSUM:-}"
    if [[ -n "$CUR_DEC_CKSUM" && -z "$REG_DEC_CKSUM" ]]; then
      echo "ERROR: 检测到未经 continue-sealed --human-approved --decision 登记的 ${STATE_DIR}/human-decisions.md（本次未扣减轮次）！严禁绕过人类拍板流程私写裁决文件。" >&2
      exit 1
    fi
    if [[ -n "$REG_DEC_CKSUM" && "$CUR_DEC_CKSUM" != "$REG_DEC_CKSUM" ]]; then
      echo "ERROR: ${STATE_DIR}/human-decisions.md 内容与 continue-sealed --human-approved 登记校验值不一致（疑似被私改或缺失，本次未扣减轮次）！严禁篡改人类拍板裁决文件。" >&2
      exit 1
    fi
    HAS_NEW_REB=0
    [[ -n "$CUR_REB_CKSUM" && "$CUR_REB_CKSUM" != "${CONSUMED_REBUTTAL_CKSUM:-}" ]] && HAS_NEW_REB=1
    HAS_NEW_DEC=0
    [[ -n "$REG_DEC_CKSUM" && "$CUR_DEC_CKSUM" == "$REG_DEC_CKSUM" && "$CUR_DEC_CKSUM" != "${CONSUMED_DECISION_CKSUM:-}" ]] && HAS_NEW_DEC=1

    if [[ "$CURRENT_SHA" == "$BASE_R_SHA" ]] && (( HAS_NEW_REB == 0 && HAS_NEW_DEC == 0 )); then
      echo "ERROR: HEAD 仍停留在上一轮快照 (${BASE_R_SHA:0:7})，未检测到新的收口修复与单测 commit（且 rebuttal.md 与人类 --decision 裁决均未更新，本次未扣减轮次）。" >&2
      exit 1
    elif [[ "$CURRENT_SHA" != "$BASE_R_SHA" ]] && ( ! git merge-base --is-ancestor "$BASE_R_SHA" "$CURRENT_SHA" || ! git merge-base --is-ancestor "$PRE_FIX_SHA" "$CURRENT_SHA" ); then
      echo "ERROR: 检测到 git commit --amend 或 rebase 改写了封账评审基线 (${BASE_R_SHA:0:7})！严禁改写历史抹除对比基线；确需重开请经人类确认后执行 reset。" >&2
      exit 1
    fi

    CUM_CHANGED_LOC="$(count_diff_changed_loc "$MERGE_BASE" "$CURRENT_SHA")"
    CUR_CHANGED_FILES="$(git -c core.quotepath=false diff --diff-filter=ACMRT --no-renames --name-only "$MERGE_BASE" "$CURRENT_SHA")"
    plan_state_run "verify-bound" "$STATE_DIR" "${PLAN_BOUND_REV:-0}" "${PLAN_BOUND_SHA:-}" "${PLAN_SPEC_EXEMPT:-0}" "$CUM_CHANGED_LOC" "${PLAN_BOUND_SPEC_B64:-}" "$REPO_ROOT" "$SPEC_STATE_ROOT" "$CUR_CHANGED_FILES" "$CURRENT_SHA"
    run_deterministic_preflight
    check_diff_hygiene_and_secrets "$MERGE_BASE" "$CURRENT_SHA"
    NEXT_ROUND=$(( ROUND_COUNT + 1 ))
    orca_checkpoint "in-review" "正在执行 R${NEXT_ROUND} 封账尾项收口核销 (${BASE_R_SHA:0:7}..${CURRENT_SHA:0:7})"

    STEP_DIFF="${STATE_DIR}/r${NEXT_ROUND}-step.diff"
    CUM_DIFF="${STATE_DIR}/r${NEXT_ROUND}-cumulative.diff"
    write_filtered_diff "$BASE_R_SHA" "$CURRENT_SHA" "$STEP_DIFF"
    if [[ ! -s "$STEP_DIFF" ]]; then
      git -c core.quotepath=false diff --stat "${BASE_R_SHA}..${CURRENT_SHA}" > "$STEP_DIFF"
    fi
    write_filtered_diff "$PRE_FIX_SHA" "$CURRENT_SHA" "$CUM_DIFF"

    R3_PROMPT="${STATE_DIR}/r${NEXT_ROUND}-prompt.txt"
    R3_OUT="${STATE_DIR}/r${NEXT_ROUND}-verdict.md"
    {
      cat <<EOF
你是独立无状态只读代码评审员（第 ${NEXT_ROUND} 轮：封账残余尾项终审收口 / Final Sealed Tail Verification）。
当前分支: ${CURRENT_BRANCH} | 评审模式: ${REVIEW_MODE:-standard} | 本轮新增收口补丁: ${BASE_R_SHA:0:7}..${CURRENT_SHA:0:7} | 累计修复范围: ${PRE_FIX_SHA:0:7}..${CURRENT_SHA:0:7}

【终审封账免追诉与防泛化铁律 — 违反即视为无效评审】
1. 所有在前序核销记录中已标记为 RESOLVED 的条目已永久封账销号，绝对禁止翻案重审！
2. 若下方存在《人类开发者权威拍板裁决 (human-decisions.md)》，其优先级高于第 1 轮原始账单中与之冲突的旧要求！凡已被人类明确降级为 P2/台账、收窄支持范围或认可当前安全兜底行为的条款，本轮必须直接标为 RESOLVED（可写入 === NON_BLOCKING_MINORS (P2/P3) ===），绝对禁止继续以此为由输出 UNRESOLVED 或 CHANGES_REQUESTED！
3. 本轮仅允许核查以下两件事：
   (a) 上一轮残留的 UNRESOLVED / 新增回归尾项，是否已在本次收口补丁（结合累计修复上下文、申诉证据及人类权威裁决）中妥善解决；
   (b) 本次新增收口补丁 (${BASE_R_SHA:0:7}..${CURRENT_SHA:0:7}) 本身是否引入了新的真实生产 P0/P1 级崩溃、逻辑错误或安全漏洞。
4. 若当前为 contract 脊柱契约深审模式，必须确认补齐的契约序列化往返/缺省兼容单测或强类型断言真实可执行（严禁以 #[ignore]、.skip 或空测试体蒙混过关）。
5. 严禁对 R1 未报错的未改动代码追加新意见！严禁因 P2/P3 命名、拆分品味或注释措辞阻断放行；对非安全授权边界的便利工具/热升级器，严禁在终审收口阶段为了追求泛化而新发明超出真实工程常见输入范围的极罕见合成边角料（如显式 '? key'、跨步锚点复用等）来阻断放行——此类观察一律只写入 === NON_BLOCKING_MINORS (P2/P3) ===！（随收口补丁同车新增/更新的常规 docs/solutions/**/*.md 经验沉淀属合法伴生文档，不得阻断放行。）
EOF
      if [[ -n "$REG_DEC_CKSUM" && "$CUR_DEC_CKSUM" == "$REG_DEC_CKSUM" && -s "${STATE_DIR}/human-decisions.md" ]]; then
        cat <<'EOF'

=== 人类开发者权威拍板裁决 (human-decisions.md — 最高优先级约束，无状态评审员必须严格服从！) ===
EOF
        cat "${STATE_DIR}/human-decisions.md"
      fi
      cat <<'EOF'

=== 第 1 轮原始封账账单 (r1-ledger.md) ===
EOF
      cat "${STATE_DIR}/r1-ledger.md"
      for (( prev_idx=2; prev_idx<=ROUND_COUNT; prev_idx++ )); do
        if [[ -f "${STATE_DIR}/r${prev_idx}-verdict.md" ]]; then
          cat <<EOF

=== 第 ${prev_idx} 轮核销记录 (r${prev_idx}-verdict.md — 其中已标 RESOLVED 项永久免追诉) ===
EOF
          cat "${STATE_DIR}/r${prev_idx}-verdict.md"
        fi
      done
      cat <<'EOF'

=== 开发者误报申诉说明 (如有) ===
EOF
      if [[ -f "${STATE_DIR}/rebuttal.md" ]]; then cat "${STATE_DIR}/rebuttal.md"; else echo "（无申诉说明）"; fi
      cat <<EOF

=== 本轮新增收口补丁 Diff (${BASE_R_SHA:0:7}..${CURRENT_SHA:0:7}) ===
EOF
      if [[ -s "$STEP_DIFF" ]]; then cat "$STEP_DIFF"; else echo "（本轮未新增代码提交，请严格依据上方人类拍板裁决、申诉说明与累计修复上下文完成收口核销）"; fi
      cat <<EOF

=== 自 R1 以来的累计修复上下文 Diff (${PRE_FIX_SHA:0:7}..${CURRENT_SHA:0:7}，仅供关联核对) ===
EOF
      cat "$CUM_DIFF"
      cat <<'EOF'

请仅针对上一轮残余尾项给出核销结论（RESOLVED / UNRESOLVED），并在最后一行单独输出精确判定标记（二选一）：
VERDICT: APPROVED
或
VERDICT: CHANGES_REQUESTED
EOF
    } > "$R3_PROMPT"

    echo "=== [Round ${NEXT_ROUND} · 封账残余尾项终审收口] 审阅收口补丁 ${BASE_R_SHA:0:7}..${CURRENT_SHA:0:7} ==="
    run_peer_llm "$R3_PROMPT" "$R3_OUT" "FAST"
    VERDICT="$(require_valid_verdict "$R3_OUT")"
    record_minor_ledger "$R3_OUT" "$CURRENT_BRANCH" "$CURRENT_SHA" "R${NEXT_ROUND}"

    if [[ "$VERDICT" == "APPROVED" ]]; then
      {
        printf 'PARENT_REF=%q\n' "$PARENT_REF"
        printf 'REVIEW_MODE=%q\n' "${REVIEW_MODE:-standard}"
        printf 'CONTRACT_HIT_SUMMARY=%q\n' "${CONTRACT_HIT_SUMMARY:-}"
        printf 'MERGE_BASE=%q\n' "$MERGE_BASE"
        printf 'PRE_FIX_SHA=%q\n' "$PRE_FIX_SHA"
        printf 'POST_FIX_SHA=%q\n' "${POST_FIX_SHA:-$CURRENT_SHA}"
        printf 'LAST_REVIEWED_SHA=%q\n' "$CURRENT_SHA"
        printf 'LAST_VERDICT_FILE=%q\n' "$R3_OUT"
        printf 'CONSUMED_REBUTTAL_CKSUM=%q\n' "$CUR_REB_CKSUM"
        printf 'APPROVED_DECISION_CKSUM=%q\n' "$REG_DEC_CKSUM"
        printf 'CONSUMED_DECISION_CKSUM=%q\n' "$CUR_DEC_CKSUM"
        printf 'R1_BLOCKER_COUNT=%d\n' "${R1_BLOCKER_COUNT:-1}"
        printf 'ROUND_COUNT=%d\n' "$NEXT_ROUND"
        printf 'MAX_ROUNDS=%d\n' "${MAX_ROUNDS:-3}"
        printf 'HALTED_42=0\n'
        printf 'NEXT_CMD=%q\n' "DONE"
        printf 'R1_VERDICT=%q\n' "$R1_VERDICT"
        printf 'R2_VERDICT=%q\n' "${R2_VERDICT:-CHANGES_REQUESTED}"
        printf 'SAVED_ALLOW_GOV=%q\n' "${ALLOW_GOVERNANCE_EDIT:-${SAVED_ALLOW_GOV:-0}}"
        printf 'PLAN_BOUND_REV=%q\n' "${PLAN_BOUND_REV:-0}"
        printf 'PLAN_BOUND_SHA=%q\n' "${PLAN_BOUND_SHA:-}"
        printf 'PLAN_SPEC_EXEMPT=%q\n' "${PLAN_SPEC_EXEMPT:-0}"
      printf 'PLAN_BOUND_SPEC_B64=%q\n' "${PLAN_BOUND_SPEC_B64:-}"
        printf 'R3_VERDICT=%q\n' "$VERDICT"
      } > "${STATE_DIR}/state.env"
      echo "$CURRENT_SHA" > "${STATE_DIR}/APPROVED"
      orca_checkpoint "in-review" "本地 R${NEXT_ROUND} 封账收口通过 (${CURRENT_SHA:0:7})，就绪待提交滚动栈"
      echo "[R${NEXT_ROUND} 封账收口通过] 已签发绑定当前 HEAD 的本地封账通行证 (${CURRENT_SHA:0:7} | 模式: ${REVIEW_MODE:-standard})！"
      if [[ "${REVIEW_MODE:-standard}" == "contract" ]]; then
        echo "[Contract Spine 必办提醒] 本分支属脊柱契约变更：提 PR 时必须挂载 --label contract-spine，且云端合入必须使用 posture:stack-ready 停驻绿灯交人类终审拍板！"
      fi
      exit 0
    else
      rm -f "${STATE_DIR}/APPROVED"
      {
        printf 'PARENT_REF=%q\n' "$PARENT_REF"
        printf 'REVIEW_MODE=%q\n' "${REVIEW_MODE:-standard}"
        printf 'CONTRACT_HIT_SUMMARY=%q\n' "${CONTRACT_HIT_SUMMARY:-}"
        printf 'MERGE_BASE=%q\n' "$MERGE_BASE"
        printf 'PRE_FIX_SHA=%q\n' "$PRE_FIX_SHA"
        printf 'POST_FIX_SHA=%q\n' "${POST_FIX_SHA:-$CURRENT_SHA}"
        printf 'LAST_REVIEWED_SHA=%q\n' "$CURRENT_SHA"
        printf 'LAST_VERDICT_FILE=%q\n' "$R3_OUT"
        printf 'CONSUMED_REBUTTAL_CKSUM=%q\n' "$CUR_REB_CKSUM"
        printf 'APPROVED_DECISION_CKSUM=%q\n' "$REG_DEC_CKSUM"
        printf 'CONSUMED_DECISION_CKSUM=%q\n' "$CUR_DEC_CKSUM"
        printf 'R1_BLOCKER_COUNT=%d\n' "${R1_BLOCKER_COUNT:-1}"
        printf 'ROUND_COUNT=%d\n' "$NEXT_ROUND"
        printf 'MAX_ROUNDS=%d\n' "${MAX_ROUNDS:-3}"
        printf 'HALTED_42=1\n'
        printf 'NEXT_CMD=%q\n' "HALTED"
        printf 'R1_VERDICT=%q\n' "$R1_VERDICT"
        printf 'R2_VERDICT=%q\n' "${R2_VERDICT:-CHANGES_REQUESTED}"
        printf 'SAVED_ALLOW_GOV=%q\n' "${ALLOW_GOVERNANCE_EDIT:-${SAVED_ALLOW_GOV:-0}}"
        printf 'PLAN_BOUND_REV=%q\n' "${PLAN_BOUND_REV:-0}"
        printf 'PLAN_BOUND_SHA=%q\n' "${PLAN_BOUND_SHA:-}"
        printf 'PLAN_SPEC_EXEMPT=%q\n' "${PLAN_SPEC_EXEMPT:-0}"
      printf 'PLAN_BOUND_SPEC_B64=%q\n' "${PLAN_BOUND_SPEC_B64:-}"
        printf 'R3_VERDICT=%q\n' "$VERDICT"
      } > "${STATE_DIR}/state.env"
      orca_checkpoint "in-review" "R${NEXT_ROUND} 封账收口仍未通过触发硬熔断，等待人类 Annotate AI Diff 拍板" "--unread"
      echo "ERROR [封账收口硬熔断触发]: 第 ${NEXT_ROUND} 轮封账收口仍未通过（详见 ${R3_OUT}）！" >&2
      echo "已达自动封账收口上限，严禁 Agent 擅自调用 reset 或 continue-sealed！请立即停机并交人类开发者 30 秒拍板裁决（人类指示继续修补后执行 scripts/local-peer-review.sh continue-sealed --human-approved）。" >&2
      exit 42
    fi
    ;;

  continue-sealed)
    if [[ "${2:-}" != "--human-approved" ]]; then
      echo "ERROR: continue-sealed 仅限人类开发者明确拍板授权后调用（精确语法: scripts/local-peer-review.sh continue-sealed --human-approved [--decision \"<人类裁决>\" | --decision-file <path>] [可选:spec.md]）！严禁 Agent 未经人类当轮指令擅自解锁熔断。" >&2
      exit 1
    fi
    shift 2 || true
    CS_SPEC_ARG=""
    CS_DECISION=""
    CS_HAS_DECISION=0
    while (( $# > 0 )); do
      case "$1" in
        --decision)
          if (( CS_HAS_DECISION == 1 )); then
            echo "ERROR: --decision / --decision-file 仅允许指定一次。" >&2
            exit 1
          fi
          if (( $# < 2 )); then
            echo "ERROR: --decision 缺少裁决内容参数。" >&2
            exit 1
          fi
          CS_DECISION="$2"
          CS_HAS_DECISION=1
          shift 2
          ;;
        --decision=*)
          if (( CS_HAS_DECISION == 1 )); then
            echo "ERROR: --decision / --decision-file 仅允许指定一次。" >&2
            exit 1
          fi
          CS_DECISION="${1#--decision=}"
          CS_HAS_DECISION=1
          shift
          ;;
        --decision-file|--decision-file=*)
          if (( CS_HAS_DECISION == 1 )); then
            echo "ERROR: --decision / --decision-file 仅允许指定一次。" >&2
            exit 1
          fi
          CS_DF=""
          if [[ "$1" == "--decision-file" ]]; then
            if (( $# < 2 )); then
              echo "ERROR: --decision-file 缺少文件路径参数。" >&2
              exit 1
            fi
            CS_DF="$2"
            shift 2
          else
            CS_DF="${1#--decision-file=}"
            shift
          fi
          if [[ -z "$CS_DF" || -L "$CS_DF" || ! -f "$CS_DF" || ! -r "$CS_DF" ]]; then
            echo "ERROR: --decision-file 必须是存在且可读的常规非软链接文件: ${CS_DF}" >&2
            exit 1
          fi
          CS_DF_BYTES="$(wc -c < "$CS_DF" | tr -d '[:space:]')"
          if (( CS_DF_BYTES > 65536 )); then
            echo "ERROR: --decision-file 超过 64 KiB 上限，请精简人类拍板裁决内容: ${CS_DF}" >&2
            exit 1
          fi
          CS_DECISION="$(cat "$CS_DF")"
          CS_HAS_DECISION=1
          ;;
        --*)
          echo "ERROR: continue-sealed 未知参数: $1（支持: --decision \"<文本>\" | --decision-file <文件> [spec.md]）" >&2
          exit 1
          ;;
        *)
          if [[ -n "$CS_SPEC_ARG" ]]; then
            echo "ERROR: continue-sealed 最多接受一个契约蓝图路径参数（多余参数: $1）。" >&2
            exit 1
          fi
          CS_SPEC_ARG="$1"
          shift
          ;;
      esac
    done
    if (( CS_HAS_DECISION == 1 )); then
      CS_DEC_TRIM="$(printf '%s' "$CS_DECISION" | tr -d '[:space:]')"
      if [[ -z "$CS_DEC_TRIM" ]]; then
        echo "ERROR: --decision 裁决内容不能为空白。" >&2
        exit 1
      fi
    fi

    if [[ -n "$CS_SPEC_ARG" ]]; then
      if ! TARGET_SPEC_FILE="$(resolve_input_file "$CS_SPEC_ARG")" || ! TARGET_SPEC_REL="$(to_repo_rel_path "$TARGET_SPEC_FILE")"; then
        echo "ERROR: 找不到有效的仓库内契约蓝图: $CS_SPEC_ARG" >&2
        exit 1
      fi
      TARGET_SPEC_DIR="$(spec_state_dir_for "$TARGET_SPEC_REL")"
      ensure_safe_state_dir "$TARGET_SPEC_DIR"
      ensure_safe_state_path "${TARGET_SPEC_DIR}/SPEC_APPROVED"
      ensure_safe_state_path "${TARGET_SPEC_DIR}/human-decisions.md"
      if [[ ! -f "${TARGET_SPEC_DIR}/spec-state.env" ]]; then
        echo "ERROR: '${TARGET_SPEC_REL}' 不存在进行中的契约深审会话。" >&2
        exit 1
      fi
      safe_source_state_file "${TARGET_SPEC_DIR}/spec-state.env"
      CUR_TARGET_HASH="$(file_sha256 "$TARGET_SPEC_FILE")"
      if [[ -f "${TARGET_SPEC_DIR}/SPEC_APPROVED" ]] && [[ "$(cat "${TARGET_SPEC_DIR}/SPEC_APPROVED")" == "$CUR_TARGET_HASH" ]]; then
        if (( CS_HAS_DECISION == 1 )); then
          echo "ERROR: 契约蓝图 '${TARGET_SPEC_REL}' 已持有有效 SPEC_APPROVED 印章，拒绝静默丢弃 --decision。" >&2
          exit 1
        fi
        echo "[Info] 契约蓝图 '${TARGET_SPEC_REL}' 已持有有效 SPEC_APPROVED 印章，无需解锁。"
        exit 0
      fi
      if [[ "${SPEC_HALTED_42:-0}" != "1" ]] && (( ${SPEC_ROUND:-0} < ${SPEC_MAX_ROUNDS:-2} )); then
        if (( CS_HAS_DECISION == 1 )); then
          echo "ERROR: 契约蓝图 '${TARGET_SPEC_REL}' 尚未触发硬熔断，拒绝静默丢弃 --decision（请直接运行 ${SPEC_NEXT_CMD:-contract-spec-r2}，或在熔断后再传 --decision）。" >&2
          exit 1
        fi
        echo "[Info] 契约蓝图 '${TARGET_SPEC_REL}' 尚未触发硬熔断，请直接按流程运行: scripts/local-peer-review.sh ${SPEC_NEXT_CMD:-contract-spec-r2} ${TARGET_SPEC_REL}"
        exit 0
      fi
      if (( ${SPEC_ROUND:-0} >= 5 )); then
        echo "ERROR: 契约蓝图单次封账会话已达 5 轮物理上限，请执行 reset 后重新梳理架构。" >&2
        exit 1
      fi
      NEW_SPEC_MAX=$(( ${SPEC_ROUND:-2} + 1 ))
      PRE_SPEC_DEC="$(spec_decision_cksum "$TARGET_SPEC_DIR")"
      NEW_SPEC_REG_DEC="${SPEC_APPROVED_DECISION_CKSUM:-}"
      if [[ "$PRE_SPEC_DEC" != "$NEW_SPEC_REG_DEC" ]]; then
        echo "ERROR: ${TARGET_SPEC_DIR}/human-decisions.md 存在未经登记的私改内容或已缺失，拒绝继续续审授权！" >&2
        exit 1
      fi
      if (( CS_HAS_DECISION == 1 )); then
        CS_DEC_FLAT="$(printf '%s' "$CS_DECISION" | tr '\r\n' '  ' | awk '{ gsub(/[[:blank:]]+/, " "); sub(/^[[:blank:]]+/, ""); sub(/[[:blank:]]+$/, ""); print }')"
        printf -- '- [Round %d -> %d 人类拍板裁决] %s\n' "${SPEC_ROUND:-2}" "$NEW_SPEC_MAX" "$CS_DEC_FLAT" >> "${TARGET_SPEC_DIR}/human-decisions.md"
        NEW_SPEC_REG_DEC="$(spec_decision_cksum "$TARGET_SPEC_DIR")"
      fi
      {
        printf 'SPEC_REL_PATH=%q\n' "${SPEC_REL_PATH:-$TARGET_SPEC_REL}"
        printf 'SPEC_R1_SHA256=%q\n' "${SPEC_R1_SHA256:-}"
        printf 'SPEC_LAST_SHA256=%q\n' "${SPEC_LAST_SHA256:-}"
        printf 'SPEC_LAST_VERDICT_FILE=%q\n' "${SPEC_LAST_VERDICT_FILE:-${TARGET_SPEC_DIR}/spec-r2-verdict.md}"
        printf 'SPEC_CONSUMED_REBUTTAL_CKSUM=%q\n' "${SPEC_CONSUMED_REBUTTAL_CKSUM:-}"
        printf 'SPEC_APPROVED_DECISION_CKSUM=%q\n' "$NEW_SPEC_REG_DEC"
        printf 'SPEC_CONSUMED_DECISION_CKSUM=%q\n' "${SPEC_CONSUMED_DECISION_CKSUM:-}"
        printf 'SPEC_BLOCKER_COUNT=%d\n' "${SPEC_BLOCKER_COUNT:-1}"
        printf 'SPEC_ROUND=%d\n' "${SPEC_ROUND:-2}"
        printf 'SPEC_MAX_ROUNDS=%d\n' "$NEW_SPEC_MAX"
        printf 'SPEC_HALTED_42=0\n'
        printf 'SPEC_NEXT_CMD=%q\n' "contract-spec-r3"
        printf 'SPEC_R1_VERDICT=%q\n' "${SPEC_R1_VERDICT:-CHANGES_REQUESTED}"
        printf 'SPEC_R2_VERDICT=%q\n' "${SPEC_R2_VERDICT:-CHANGES_REQUESTED}"
      } > "${TARGET_SPEC_DIR}/spec-state.env"
      orca_checkpoint "in-progress" "人类已授权解锁契约蓝图第 ${NEW_SPEC_MAX} 轮封账续审 (${TARGET_SPEC_REL})"
      echo "[契约蓝图封账续审已授权] 已保留原契约封账账单并解锁第 ${NEW_SPEC_MAX} 轮收口额度$( (( CS_HAS_DECISION == 1 )) && printf '（已写入人类权威拍板裁决至 %s/human-decisions.md，将自动注入下一轮评审 Prompt）' "$TARGET_SPEC_DIR" )（请运行: scripts/local-peer-review.sh contract-spec-r3 ${TARGET_SPEC_REL}）。"
      exit 0
    fi
    ensure_safe_state_dir "$STATE_DIR"
    ensure_safe_state_path "${STATE_DIR}/human-decisions.md"
    if [[ ! -f "${STATE_DIR}/state.env" ]] || [[ ! -f "${STATE_DIR}/r1-ledger.md" ]]; then
      echo "ERROR: 当前分支不存在进行中的封账评审会话，无需 continue-sealed（请直接运行 r1）。" >&2
      exit 1
    fi
    safe_source_state_file "${STATE_DIR}/state.env"
    if [[ "${HALTED_42:-0}" == "1" ]] && plan_state_run "is-plan-rebased" "$STATE_DIR" "${PLAN_BOUND_REV:-0}" "${PLAN_BOUND_SHA:-}"; then
      if (( CS_HAS_DECISION == 1 )); then
        echo "ERROR: 当前分支计划已换版，解除熔断将按新批准计划重启 R1（无需 --decision，请直接执行 continue-sealed --human-approved 后跑 r1）。" >&2
        exit 1
      fi
      rm -f "${STATE_DIR}/APPROVED" "${STATE_DIR}/state.env" "${STATE_DIR}/rebuttal.md" "${STATE_DIR}/human-decisions.md" "${STATE_DIR}"/r*-*
      echo "[人类授权按新计划重启 R1] 已解除硬熔断并保留新批准的计划状态，请直接运行: scripts/local-peer-review.sh r1"
      exit 0
    fi
    CS_HEAD_SHA="$(git rev-parse HEAD)"
    plan_state_run "verify-bound" "$STATE_DIR" "${PLAN_BOUND_REV:-0}" "${PLAN_BOUND_SHA:-}" "${PLAN_SPEC_EXEMPT:-0}" "SKIP" "${PLAN_BOUND_SPEC_B64:-}" "$REPO_ROOT" "$SPEC_STATE_ROOT" "SKIP" "$CS_HEAD_SHA"
    if is_head_approved; then
      if (( CS_HAS_DECISION == 1 )); then
        echo "ERROR: 当前 HEAD 已持有有效 APPROVED 通行证，拒绝静默丢弃 --decision。" >&2
        exit 1
      fi
      echo "[Info] 当前 HEAD 已持有有效 APPROVED 通行证，无需解锁。"
      exit 0
    fi
    if [[ "${HALTED_42:-0}" != "1" ]] && (( ${ROUND_COUNT:-0} < ${MAX_ROUNDS:-2} )); then
      if (( CS_HAS_DECISION == 1 )); then
        echo "ERROR: 当前分支尚未触发硬熔断，拒绝静默丢弃 --decision（请直接运行 ${NEXT_CMD:-r2}，或在熔断后再传 --decision）。" >&2
        exit 1
      fi
      echo "[Info] 当前分支尚未触发硬熔断，可直接按流程运行: scripts/local-peer-review.sh ${NEXT_CMD:-r2}"
      exit 0
    fi
    if (( ${ROUND_COUNT:-0} >= 5 )); then
      echo "ERROR: 单次封账会话累计核销已达 5 轮物理上限，说明实现方向需重新梳理，请执行 scripts/local-peer-review.sh reset 后重开 r1。" >&2
      exit 1
    fi
    NEW_MAX=$(( ${ROUND_COUNT:-2} + 1 ))
    PRE_DEC_CKSUM="$(decision_cksum)"
    NEW_REG_DEC="${APPROVED_DECISION_CKSUM:-}"
    if [[ "$PRE_DEC_CKSUM" != "$NEW_REG_DEC" ]]; then
      echo "ERROR: ${STATE_DIR}/human-decisions.md 存在未经登记的私改内容或已缺失，拒绝继续续审授权！" >&2
      exit 1
    fi
    if (( CS_HAS_DECISION == 1 )); then
      CS_DEC_FLAT="$(printf '%s' "$CS_DECISION" | tr '\r\n' '  ' | awk '{ gsub(/[[:blank:]]+/, " "); sub(/^[[:blank:]]+/, ""); sub(/[[:blank:]]+$/, ""); print }')"
      printf -- '- [Round %d -> %d 人类拍板裁决] %s\n' "${ROUND_COUNT:-2}" "$NEW_MAX" "$CS_DEC_FLAT" >> "${STATE_DIR}/human-decisions.md"
      NEW_REG_DEC="$(decision_cksum)"
    fi
    {
      printf 'PARENT_REF=%q\n' "${PARENT_REF:-}"
      printf 'REVIEW_MODE=%q\n' "${REVIEW_MODE:-standard}"
      printf 'CONTRACT_HIT_SUMMARY=%q\n' "${CONTRACT_HIT_SUMMARY:-}"
      printf 'MERGE_BASE=%q\n' "${MERGE_BASE:-}"
      printf 'PRE_FIX_SHA=%q\n' "${PRE_FIX_SHA:-}"
      printf 'POST_FIX_SHA=%q\n' "${POST_FIX_SHA:-}"
      printf 'LAST_REVIEWED_SHA=%q\n' "${LAST_REVIEWED_SHA:-${POST_FIX_SHA:-$PRE_FIX_SHA}}"
      printf 'LAST_VERDICT_FILE=%q\n' "${LAST_VERDICT_FILE:-${STATE_DIR}/r2-verdict.md}"
      printf 'CONSUMED_REBUTTAL_CKSUM=%q\n' "${CONSUMED_REBUTTAL_CKSUM:-}"
      printf 'APPROVED_DECISION_CKSUM=%q\n' "$NEW_REG_DEC"
      printf 'CONSUMED_DECISION_CKSUM=%q\n' "${CONSUMED_DECISION_CKSUM:-}"
      printf 'R1_BLOCKER_COUNT=%d\n' "${R1_BLOCKER_COUNT:-1}"
      printf 'ROUND_COUNT=%d\n' "${ROUND_COUNT:-2}"
      printf 'MAX_ROUNDS=%d\n' "$NEW_MAX"
      printf 'HALTED_42=0\n'
      printf 'SAVED_ALLOW_GOV=%q\n' "${SAVED_ALLOW_GOV:-0}"
      printf 'PLAN_BOUND_REV=%q\n' "${PLAN_BOUND_REV:-0}"
      printf 'PLAN_BOUND_SHA=%q\n' "${PLAN_BOUND_SHA:-}"
      printf 'PLAN_SPEC_EXEMPT=%q\n' "${PLAN_SPEC_EXEMPT:-0}"
      printf 'PLAN_BOUND_SPEC_B64=%q\n' "${PLAN_BOUND_SPEC_B64:-}"
      printf 'NEXT_CMD=%q\n' "r3"
      printf 'R1_VERDICT=%q\n' "${R1_VERDICT:-CHANGES_REQUESTED}"
      printf 'R2_VERDICT=%q\n' "${R2_VERDICT:-CHANGES_REQUESTED}"
    } > "${STATE_DIR}/state.env"
    orca_checkpoint "in-progress" "人类已授权解锁第 ${NEW_MAX} 轮封账增量续审"
    echo "[封账续审已授权] 已保留原 R1 封账账单 (${STATE_DIR}/r1-ledger.md) 免受移动球门干扰，并单次解锁第 ${NEW_MAX} 轮增量收口额度$( (( CS_HAS_DECISION == 1 )) && printf '（已写入人类权威拍板裁决至 %s/human-decisions.md，将自动注入下一轮评审 Prompt，无需修改代码亦可直接重审）' "$STATE_DIR" )（请运行: scripts/local-peer-review.sh r3）。"
    ;;

  status)
    validate_reviewer_settings || exit 1
    HEAD_NOW="$(git rev-parse HEAD 2>/dev/null || echo unknown)"
    ST_MODE="$(resolve_peer_review_mode)"
    ST_HOST="$(detect_host_generator)"
    ST_REV="$(select_peer_cli_candidate "$ST_MODE" "$ST_HOST" "1" "STANDARD")"
    echo "分支: ${CURRENT_BRANCH} | HEAD: ${HEAD_NOW:0:7} | 状态目录: ${STATE_DIR}"
    echo "评审配置: mode=${ST_MODE} | host=${ST_HOST} | reviewer=${ST_REV} | effort(FAST/STANDARD/DEEP)=$(resolve_profile_raw_effort FAST)/$(resolve_profile_raw_effort STANDARD)/$(resolve_profile_raw_effort DEEP)"
    ensure_safe_state_dir "$STATE_DIR" "plan-state.json"
    ensure_safe_state_path "${STATE_DIR}/state.env"
    ensure_safe_state_path "${STATE_DIR}/APPROVED"
    ensure_safe_state_path "${STATE_DIR}/human-decisions.md"
    [[ -f "${STATE_DIR}/state.env" ]] && cat "${STATE_DIR}/state.env" || echo "尚未发起本地封账评审。"
    ST_REG_DEC=""
    if [[ -f "${STATE_DIR}/state.env" ]]; then
      ST_REG_DEC="$(safe_source_state_file "${STATE_DIR}/state.env" 2>/dev/null || true; printf '%s' "${APPROVED_DECISION_CKSUM:-}")"
    fi
    ST_CUR_DEC="$(decision_cksum)"
    if [[ -n "$ST_CUR_DEC" || -n "$ST_REG_DEC" ]]; then
      if [[ -n "$ST_REG_DEC" && "$ST_CUR_DEC" == "$ST_REG_DEC" ]]; then
        echo "HUMAN_DECISIONS=$(wc -l < "${STATE_DIR}/human-decisions.md" | tr -d '[:space:]')"
      else
        echo "HUMAN_DECISIONS=UNREGISTERED_OR_TAMPERED"
      fi
    fi
    plan_state_run "status" "$STATE_DIR"
    if [[ -f "${STATE_DIR}/APPROVED" ]]; then
      APP_SHA="$(cat "${STATE_DIR}/APPROVED")"
      if ! plan_state_run "check-approval-allowed" "$STATE_DIR"; then
        echo "APPROVAL_STATUS=INVALIDATED_BY_PLAN_STATE (计划状态已驳回或异常，旧通行证无效)"
      elif [[ "$APP_SHA" == "$HEAD_NOW" ]]; then
        echo "APPROVAL_STATUS=VALID (${APP_SHA:0:7})"
      else
        echo "APPROVAL_STATUS=STALE (获批快照 ${APP_SHA:0:7} != 当前 HEAD ${HEAD_NOW:0:7}，需重跑 r1)"
      fi
    fi
    ensure_safe_state_dir "$SPEC_STATE_ROOT"
    for senv in "${SPEC_STATE_ROOT}"/spec-*/spec-state.env; do
      [[ -e "$senv" || -L "$senv" ]] || continue
      ensure_safe_state_path "$senv"
      [[ -f "$senv" ]] || continue
      sdir="$(dirname "$senv")"
      (
        safe_source_state_file "$senv"
        [[ -n "${SPEC_REL_PATH:-}" ]] && [[ -f "${REPO_ROOT}/${SPEC_REL_PATH}" ]] || exit 0
        cur_sh="$(file_sha256 "${REPO_ROOT}/${SPEC_REL_PATH}")"
        if [[ -f "${sdir}/SPEC_APPROVED" ]]; then
          if [[ "$(cat "${sdir}/SPEC_APPROVED")" == "$cur_sh" ]]; then
            echo "SPEC_APPROVAL_STATUS[${SPEC_REL_PATH}]=VALID"
          else
            echo "SPEC_APPROVAL_STATUS[${SPEC_REL_PATH}]=STALE (蓝图内容已变更，需重跑 contract-spec)"
          fi
        elif [[ "${SPEC_HALTED_42:-0}" == "1" ]]; then
          echo "SPEC_APPROVAL_STATUS[${SPEC_REL_PATH}]=HALTED_42"
        else
          echo "SPEC_APPROVAL_STATUS[${SPEC_REL_PATH}]=PENDING (${SPEC_NEXT_CMD:-contract-spec-r2})"
        fi
        st_sp_cur="$(spec_decision_cksum "$sdir")"
        st_sp_reg="${SPEC_APPROVED_DECISION_CKSUM:-}"
        if [[ -n "$st_sp_cur" || -n "$st_sp_reg" ]]; then
          if [[ -n "$st_sp_reg" && "$st_sp_cur" == "$st_sp_reg" ]]; then
            echo "SPEC_HUMAN_DECISIONS[${SPEC_REL_PATH}]=$(wc -l < "${sdir}/human-decisions.md" | tr -d '[:space:]')"
          else
            echo "SPEC_HUMAN_DECISIONS[${SPEC_REL_PATH}]=UNREGISTERED_OR_TAMPERED"
          fi
        fi
      )
    done
    ;;

  minors)
    minor_ledger_run "print" "" "" "" ""
    ;;

  post-merge-sync-check)
    shift
    python3 - "$REPO_ROOT" ${@+"$@"} <<'PY'
import argparse, json, pathlib, re, subprocess, sys

HEX40_RE = re.compile(r"^[0-9a-f]{40}$")


def git_run(cwd, *args, input_text=None):
    r = subprocess.run(["git", *args], cwd=str(cwd), input=input_text, text=True, capture_output=True)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def valid_branch(cwd, bname):
    if not bname or bname.startswith("-") or any(c.isspace() or ord(c) < 32 for c in bname):
        return False
    return git_run(cwd, "check-ref-format", "--branch", bname)[0] == 0


def read_ref_oid(cwd, ref_name):
    rc, out, err = git_run(cwd, "for-each-ref", "--format=%(refname)%09%(objectname)", ref_name)
    if rc != 0:
        return "error", err or f"for-each-ref rc={rc}"
    if not out:
        return "missing", ""
    exact = []
    for ln in out.splitlines():
        if "\t" not in ln:
            return "error", f"malformed ref output for {ref_name}"
        rn, oid = ln.split("\t", 1)
        if rn.strip() == ref_name:
            exact.append(oid.strip())
    if not exact:
        return "missing", ""
    if len(exact) != 1 or not HEX40_RE.match(exact[0]):
        return "error", f"malformed ref output for {ref_name}"
    return "ok", exact[0]


def strict_json_loads(raw_txt):
    def no_dup_pairs(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError(f"malformed_stack_json:duplicate_json_key:{k!r}")
            obj[k] = v
        return obj

    def reject_const(tok):
        raise ValueError(f"malformed_stack_json:invalid_json_constant:{tok!r}")

    try:
        return json.loads(raw_txt, object_pairs_hook=no_dup_pairs, parse_constant=reject_const)
    except json.JSONDecodeError as exc:
        raise ValueError(f"malformed_stack_json:invalid_json:{exc}") from exc


def load_open_entries(cwd, stack_json_path, effective_trunk="", remote="origin"):
    if stack_json_path:
        raw_txt = pathlib.Path(stack_json_path).read_text("utf-8")
        data = strict_json_loads(raw_txt)
    else:
        r = subprocess.run(["gh", "stack", "view", "--json"], cwd=str(cwd), text=True, capture_output=True)
        if r.returncode != 0:
            raise RuntimeError(f"gh stack view --json failed: {r.stderr.strip() or r.stdout.strip()}")
        data = strict_json_loads(r.stdout)
    if not isinstance(data, dict):
        raise ValueError("malformed_stack_json:root_not_object")
    json_trunk = ""
    if "trunk" in data:
        raw_trunk = data["trunk"]
        if not isinstance(raw_trunk, str) or raw_trunk != raw_trunk.strip() or not valid_branch(cwd, raw_trunk):
            raise ValueError(f"malformed_stack_json:invalid_trunk:{raw_trunk!r}")
        json_trunk = raw_trunk
    resolved_trunk = (effective_trunk or json_trunk or detect_trunk(cwd, remote)).strip()
    if not valid_branch(cwd, resolved_trunk):
        raise ValueError(f"malformed_stack_json:invalid_trunk:{resolved_trunk!r}")
    raw_branches = data.get("branches")
    if not isinstance(raw_branches, list) or not raw_branches:
        raise ValueError("malformed_stack_json:branches_missing_or_empty")
    entries = []
    closed_unmerged = []
    seen = set()
    for idx, br in enumerate(raw_branches):
        if not isinstance(br, dict):
            raise ValueError(f"malformed_stack_entry:{idx}:not_object")
        raw_name = br.get("name")
        if not isinstance(raw_name, str):
            raise ValueError(f"malformed_stack_entry:{idx}:missing_branch_name")
        if raw_name != raw_name.strip() or not valid_branch(cwd, raw_name):
            raise ValueError(f"malformed_stack_entry:{idx}:invalid_branch_name:{raw_name!r}")
        bn = raw_name
        if bn == resolved_trunk or (json_trunk and bn == json_trunk):
            raise ValueError(f"malformed_stack_entry:{idx}:branch_matches_trunk:{bn}")
        if bn in seen:
            raise ValueError(f"malformed_stack_entry:{idx}:duplicate_branch:{bn}")
        seen.add(bn)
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
            closed_unmerged.append(br)
            continue
        entries.append(br)
    return data, entries, closed_unmerged


def detect_trunk(cwd, remote):
    rc, sym, _ = git_run(cwd, "symbolic-ref", "--quiet", "--short", f"refs/remotes/{remote}/HEAD")
    if rc == 0 and sym.startswith(f"{remote}/"):
        return sym[len(remote) + 1:]
    for cand in ("main", "master"):
        if read_ref_oid(cwd, f"refs/remotes/{remote}/{cand}")[0] == "ok":
            return cand
    return "main"


def main():
    repo_root = pathlib.Path(sys.argv[1])
    ap = argparse.ArgumentParser(prog="post-merge-sync-check")
    ap.add_argument("--target", default=str(repo_root))
    ap.add_argument("--remote", default="origin")
    ap.add_argument("--trunk", default="")
    ap.add_argument("--stack-json", default="")
    ap.add_argument("--pre-merge-oids", action="append", default=[])
    ap.add_argument("--pre-merge-baseline", default="")
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--align-local", action="store_true")
    ap.add_argument("--snapshot-baseline", default="")
    args = ap.parse_args(sys.argv[2:])
    cwd = pathlib.Path(args.target)
    if not args.remote or args.remote.startswith("-"):
        raise ValueError(f"Invalid git remote: {args.remote!r}")
    if args.trunk and (args.trunk != args.trunk.strip() or not valid_branch(cwd, args.trunk)):
        raise ValueError(f"Invalid trunk branch name: {args.trunk!r}")
    if args.snapshot_baseline:
        _, open_entries, closed_unmerged = load_open_entries(cwd, args.stack_json, effective_trunk=args.trunk, remote=args.remote)
        if closed_unmerged:
            raise ValueError(f"closed_unmerged_pr:{','.join(str(br['name']) for br in closed_unmerged)}")
        bnames = [str(br["name"]).strip() for br in open_entries]
        for bn in bnames:
            if not valid_branch(cwd, bn):
                raise ValueError(f"Invalid stack branch name: {bn!r}")
        snap = {}
        if bnames:
            rc, out, err = git_run(cwd, "ls-remote", "--heads", "--", args.remote, *[f"refs/heads/{bn}" for bn in bnames])
            if rc != 0:
                raise RuntimeError(f"git ls-remote failed for {args.remote}: {err or f'rc={rc}'}")
            live = {}
            for ln in out.splitlines():
                parts = ln.split("\t", 1)
                if len(parts) == 2 and HEX40_RE.match(parts[0].strip()) and parts[1].startswith("refs/heads/"):
                    live[parts[1][len("refs/heads/"):]] = parts[0].strip()
            missing = [bn for bn in bnames if bn not in live]
            if missing:
                raise RuntimeError(f"Live remote {args.remote} missing open stack branch(es): {', '.join(missing)}")
            snap = {bn: live[bn] for bn in bnames}
        txt = json.dumps(snap, ensure_ascii=False, indent=2) + "\n"
        if args.snapshot_baseline == "-":
            sys.stdout.write(txt)
        else:
            p = pathlib.Path(args.snapshot_baseline)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(txt, encoding="utf-8")
            print(json.dumps({"snapshot_path": args.snapshot_baseline, "branches": snap}, ensure_ascii=False, indent=2))
        return
    pre_oids = {}
    if args.pre_merge_baseline:
        raw_b = strict_json_loads(pathlib.Path(args.pre_merge_baseline).read_text("utf-8"))
        if not isinstance(raw_b, dict):
            raise ValueError("--pre-merge-baseline must be a JSON object")
        for rk, rv in raw_b.items():
            if not isinstance(rk, str) or rk != rk.strip() or not valid_branch(cwd, rk):
                raise ValueError(f"Invalid --pre-merge-baseline branch name: {rk!r}")
            if not isinstance(rv, str) or not HEX40_RE.match(rv):
                raise ValueError(f"Invalid --pre-merge-baseline SHA for {rk!r}: {rv!r}")
            pre_oids[rk] = rv
    for item in args.pre_merge_oids:
        raw_parts = str(item).split(",")
        if not raw_parts or any(not p.strip() for p in raw_parts):
            raise ValueError(f"Invalid empty --pre-merge-oids entry: {item!r}")
        for raw_part in raw_parts:
            part = raw_part.strip()
            if "=" not in part:
                raise ValueError(f"Invalid --pre-merge-oids entry: {part!r}")
            bn, sha = part.split("=", 1)
            bn_s, sha_s = bn.strip(), sha.strip()
            if not bn_s or not valid_branch(cwd, bn_s):
                raise ValueError(f"Invalid --pre-merge-oids branch name: {bn_s!r}")
            if not HEX40_RE.match(sha_s):
                raise ValueError(f"Invalid --pre-merge-oids SHA for {bn_s!r}: {sha_s!r}")
            if bn_s in pre_oids:
                raise ValueError(f"Duplicate/conflicting pre-merge OID for branch {bn_s!r}")
            pre_oids[bn_s] = sha_s
    rc_st, st_out, st_err = git_run(cwd, "status", "--porcelain")
    if rc_st != 0:
        print(json.dumps({"action": "abort_status_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": [], "reason": st_err or f"git_status_rc_{rc_st}"}, ensure_ascii=False, indent=2))
        return
    if st_out:
        print(json.dumps({"action": "abort_dirty", "safe_to_skip_sync": False, "aligned_branches": [], "branches": [], "reason": "dirty_worktree"}, ensure_ascii=False, indent=2))
        return
    if not args.no_fetch:
        rc_f, _, f_err = git_run(cwd, "fetch", "--no-prune", "--", args.remote)
        if rc_f != 0:
            print(json.dumps({"action": "abort_fetch_failed", "safe_to_skip_sync": False, "aligned_branches": [], "branches": [], "reason": f_err or "git_fetch_failed"}, ensure_ascii=False, indent=2))
            return
    try:
        data, open_entries, closed_unmerged = load_open_entries(cwd, args.stack_json, effective_trunk=args.trunk, remote=args.remote)
    except (ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"action": "abort_invalid_stack", "safe_to_skip_sync": False, "aligned_branches": [], "branches": [], "reason": str(exc)}, ensure_ascii=False, indent=2))
        return
    trunk_name = (args.trunk or str(data.get("trunk") or "") or detect_trunk(cwd, args.remote)).strip()
    if not valid_branch(cwd, trunk_name):
        raise ValueError(f"Invalid trunk branch name: {trunk_name!r}")
    if closed_unmerged:
        print(json.dumps({
            "action": "abort_closed_unmerged",
            "safe_to_skip_sync": False,
            "aligned_branches": [],
            "branches": [{"branch": str(br["name"]), "status": "closed_unmerged", "reason": "pr_closed_not_merged"} for br in closed_unmerged],
            "reason": "closed_unmerged_pr",
        }, ensure_ascii=False, indent=2))
        return
    if not open_entries:
        print(json.dumps({"action": "stack_complete_prune", "safe_to_skip_sync": True, "aligned_branches": [], "branches": [], "reason": "all_merged"}, ensure_ascii=False, indent=2))
        return
    live_remote_oids = None
    if not args.no_fetch:
        live_refs = list(dict.fromkeys([f"refs/heads/{trunk_name}"] + [f"refs/heads/{str(br['name']).strip()}" for br in open_entries]))
        rc_ls, ls_out, ls_err = git_run(cwd, "ls-remote", "--heads", "--", args.remote, *live_refs)
        if rc_ls != 0:
            print(json.dumps({"action": "abort_fetch_failed", "safe_to_skip_sync": False, "aligned_branches": [], "branches": [], "reason": ls_err or f"git_ls_remote_rc_{rc_ls}"}, ensure_ascii=False, indent=2))
            return
        live_remote_oids = {}
        for ln in ls_out.splitlines():
            parts = ln.split("\t", 1)
            if len(parts) == 2 and HEX40_RE.match(parts[0].strip()) and parts[1].startswith("refs/heads/"):
                live_remote_oids[parts[1][len("refs/heads/"):]] = parts[0].strip()
    trunk_ref = f"refs/remotes/{args.remote}/{trunk_name}"
    t_state, t_oid = read_ref_oid(cwd, trunk_ref)
    if t_state == "error":
        print(json.dumps({"action": "abort_ref_read_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": [], "reason": t_oid}, ensure_ascii=False, indent=2))
        return
    if live_remote_oids is not None:
        if trunk_name not in live_remote_oids:
            t_state, t_oid = "missing", ""
        elif t_state != "ok" or t_oid != live_remote_oids[trunk_name]:
            print(json.dumps({"action": "abort_fetch_failed", "safe_to_skip_sync": False, "aligned_branches": [], "branches": [], "reason": f"stale_remote_tracking_ref:{trunk_ref}"}, ensure_ascii=False, indent=2))
            return
    missing_trunk_reason = f"missing_remote_trunk:{trunk_ref}" if t_state == "missing" else ""
    br_reports, prev_oid = [], (t_oid if t_state == "ok" else "")
    for idx, br in enumerate(open_entries):
        bn = str(br["name"]).strip()
        if not valid_branch(cwd, bn):
            print(json.dumps({"action": "abort_ref_read_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": f"invalid_branch:{bn}"}, ensure_ascii=False, indent=2))
            return
        rem_ref = f"refs/remotes/{args.remote}/{bn}"
        r_state, rem_oid = read_ref_oid(cwd, rem_ref)
        if r_state == "error":
            print(json.dumps({"action": "abort_ref_read_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": rem_oid}, ensure_ascii=False, indent=2))
            return
        if live_remote_oids is not None:
            if bn not in live_remote_oids:
                r_state, rem_oid = "missing", ""
            elif r_state != "ok" or rem_oid != live_remote_oids[bn]:
                print(json.dumps({"action": "abort_fetch_failed", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": f"stale_remote_tracking_ref:{rem_ref}"}, ensure_ascii=False, indent=2))
                return
        sync_reason = None
        if br.get("needsRebase") is not False:
            sync_reason = "needs_rebase"
        elif r_state == "missing":
            sync_reason = "remote_branch_missing"
        elif not prev_oid:
            sync_reason = missing_trunk_reason or ("remote_not_on_trunk" if idx == 0 else "remote_chain_broken")
        else:
            rc_anc, _, anc_err = git_run(cwd, "merge-base", "--is-ancestor", prev_oid, rem_oid)
            if rc_anc > 1 or rc_anc < 0:
                print(json.dumps({"action": "abort_ref_read_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": anc_err or f"merge_base_rc_{rc_anc}"}, ensure_ascii=False, indent=2))
                return
            if rc_anc == 1:
                sync_reason = "remote_not_on_trunk" if idx == 0 else "remote_chain_broken"
        prev_oid = rem_oid if r_state == "ok" else ""
        l_state, loc_oid = read_ref_oid(cwd, f"refs/heads/{bn}")
        if l_state == "error":
            print(json.dumps({"action": "abort_ref_read_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": loc_oid}, ensure_ascii=False, indent=2))
            return
        if r_state == "missing":
            if l_state == "ok":
                pre_oid = str(pre_oids.get(bn, "")).strip()
                if not HEX40_RE.match(pre_oid):
                    br_reports.append({"branch": bn, "status": "unverified_local", "reason": "missing_pre_merge_oid", "local_oid": loc_oid, "remote_oid": ""})
                elif loc_oid != pre_oid:
                    br_reports.append({"branch": bn, "status": "unverified_local", "reason": "local_oid_mismatch", "local_oid": loc_oid, "pre_merge_oid": pre_oid, "remote_oid": ""})
                else:
                    br_reports.append({"branch": bn, "status": "needs_sync", "reason": sync_reason or "remote_branch_missing", "local_oid": loc_oid})
            else:
                br_reports.append({"branch": bn, "status": "needs_sync", "reason": sync_reason or "remote_branch_missing"})
            continue
        if l_state == "missing":
            if sync_reason:
                br_reports.append({"branch": bn, "status": "needs_sync", "reason": sync_reason, "remote_oid": rem_oid})
            else:
                br_reports.append({"branch": bn, "status": "local_missing", "remote_oid": rem_oid})
        elif loc_oid == rem_oid:
            if sync_reason:
                br_reports.append({"branch": bn, "status": "needs_sync", "reason": sync_reason, "local_oid": loc_oid, "remote_oid": rem_oid})
            else:
                br_reports.append({"branch": bn, "status": "already_aligned", "local_oid": loc_oid, "remote_oid": rem_oid})
        else:
            rc_lt, loc_tree, lt_err = git_run(cwd, "rev-parse", "--verify", "--quiet", f"{loc_oid}^{{tree}}")
            rc_rt, rem_tree, rt_err = git_run(cwd, "rev-parse", "--verify", "--quiet", f"{rem_oid}^{{tree}}")
            if rc_lt != 0 or rc_rt != 0 or not HEX40_RE.match(loc_tree) or not HEX40_RE.match(rem_tree):
                print(json.dumps({"action": "abort_ref_read_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": lt_err or rt_err or "tree_read_failed"}, ensure_ascii=False, indent=2))
                return
            pre_oid = str(pre_oids.get(bn, "")).strip()
            if not HEX40_RE.match(pre_oid):
                br_reports.append({"branch": bn, "status": "unverified_local", "reason": "missing_pre_merge_oid", "local_oid": loc_oid, "remote_oid": rem_oid})
            elif loc_oid != pre_oid:
                br_reports.append({"branch": bn, "status": "unverified_local", "reason": "local_oid_mismatch", "local_oid": loc_oid, "pre_merge_oid": pre_oid, "remote_oid": rem_oid})
            elif loc_tree != rem_tree:
                br_reports.append({"branch": bn, "status": "unverified_local", "reason": "tree_mismatch", "local_tree": loc_tree, "remote_tree": rem_tree})
            elif sync_reason:
                br_reports.append({"branch": bn, "status": "needs_sync", "reason": sync_reason, "local_oid": loc_oid, "remote_oid": rem_oid})
            else:
                br_reports.append({"branch": bn, "status": "safe_align_non_ff", "local_oid": loc_oid, "remote_oid": rem_oid, "tree_oid": rem_tree})
    if any(b["status"] == "unverified_local" for b in br_reports):
        res = {"action": "abort_unverified_local", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports}
    elif any(b["status"] == "needs_sync" for b in br_reports):
        res = {"action": "run_stack_sync", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports}
        if missing_trunk_reason:
            res["reason"] = missing_trunk_reason
    elif all(b["status"] == "already_aligned" for b in br_reports):
        res = {"action": "skip_sync_already_aligned", "safe_to_skip_sync": True, "aligned_branches": [], "branches": br_reports}
    else:
        aligned = []
        if args.align_local:
            rc_st2, st_out2, st_err2 = git_run(cwd, "status", "--porcelain")
            if rc_st2 != 0:
                print(json.dumps({"action": "abort_status_error", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": st_err2 or f"git_status_recheck_rc_{rc_st2}"}, ensure_ascii=False, indent=2))
                return
            if st_out2:
                print(json.dumps({"action": "abort_dirty", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": "dirty_worktree_recheck"}, ensure_ascii=False, indent=2))
                return
            tx = ["start", f"verify {trunk_ref} {t_oid}"]
            to_align = []
            for b in br_reports:
                rem_b_ref = f"refs/remotes/{args.remote}/{b['branch']}"
                if rem_b_ref != trunk_ref:
                    tx.append(f"verify {rem_b_ref} {b['remote_oid']}")
                if b["status"] == "safe_align_non_ff":
                    tx.append(f"update refs/heads/{b['branch']} {b['remote_oid']} {b['local_oid']}")
                    to_align.append(str(b["branch"]))
                elif b["status"] == "local_missing":
                    tx.append(f"create refs/heads/{b['branch']} {b['remote_oid']}")
                    to_align.append(str(b["branch"]))
                elif b["status"] == "already_aligned":
                    tx.append(f"verify refs/heads/{b['branch']} {b['local_oid']}")
            tx.extend(["prepare", "commit"])
            rc_tx, _, tx_err = git_run(cwd, "update-ref", "--stdin", input_text="\n".join(tx) + "\n")
            if rc_tx != 0:
                print(json.dumps({"action": "abort_concurrent_update", "safe_to_skip_sync": False, "aligned_branches": [], "branches": br_reports, "reason": tx_err or f"update_ref_rc_{rc_tx}"}, ensure_ascii=False, indent=2))
                return
            aligned = to_align
        res = {"action": "align_local_skip_sync", "safe_to_skip_sync": True, "aligned_branches": aligned, "branches": br_reports}
    print(json.dumps(res, ensure_ascii=False, indent=2))


try:
    main()
except (OSError, ValueError, RuntimeError) as exc:
    sys.stderr.write(f"[ERROR] {exc}\n")
    sys.exit(1)
PY
    ;;

  reset)
    ensure_safe_state_dir "$STATE_DIR"
    ensure_safe_state_dir "$SPEC_STATE_ROOT"
    if [[ "${2:-}" == "--all" ]]; then
      plan_state_run "reset-plan" "$STATE_DIR"
      rm -rf "$SPEC_STATE_ROOT"
      orca_checkpoint "in-progress" "人类已重置分支与全部契约蓝图封账评审熔断锁"
      echo "已重置分支 ${CURRENT_BRANCH} 及当前 Worktree 全部契约蓝图的本地封账评审状态（已拒绝的 PLAN_REJECTED 仍保留至新计划获批）。"
    elif [[ -n "${2:-}" ]]; then
      NORM_RESET_ARG="${2#./}"
      NORM_RESET_ARG="${NORM_RESET_ARG#/}"
      if RESET_SPEC_FILE="$(resolve_input_file "$2" 2>/dev/null)" && RESET_SPEC_REL="$(to_repo_rel_path "$RESET_SPEC_FILE" 2>/dev/null)"; then
        rm -rf "$(spec_state_dir_for "$RESET_SPEC_REL")"
        orca_checkpoint "in-progress" "人类已重置契约蓝图封账评审状态 (${RESET_SPEC_REL})"
        echo "已重置契约蓝图 '${RESET_SPEC_REL}' 的封账深审状态。"
      elif [[ -n "$NORM_RESET_ARG" ]] && [[ -d "$(spec_state_dir_for "$NORM_RESET_ARG")" ]]; then
        RESET_SPEC_REL="$NORM_RESET_ARG"
        rm -rf "$(spec_state_dir_for "$RESET_SPEC_REL")"
        orca_checkpoint "in-progress" "人类已重置契约蓝图封账评审状态 (${RESET_SPEC_REL})"
        echo "已清理已删除契约蓝图 '${RESET_SPEC_REL}' 的历史封账深审状态。"
      else
        echo "ERROR: 找不到要重置的仓库内契约蓝图或对应评审记录: $2" >&2
        exit 1
      fi
    else
      plan_state_run "reset-plan" "$STATE_DIR"
      orca_checkpoint "in-progress" "人类已重置本地封账评审熔断锁"
      echo "已重置分支 ${CURRENT_BRANCH} 的本地代码封账评审状态（已拒绝的 PLAN_REJECTED 仍保留至新计划获批；如需重置契约蓝图请传 reset <spec.md> 或 reset --all）。"
    fi
    ;;

  *)
    echo "用法: scripts/local-peer-review.sh {plan <plan.md> | contract-spec <design.md> [ctx...] | contract-spec-r2 <design.md> | contract-spec-r3 <design.md> | contract-r1 [parent-branch] | r1 [parent-branch] | r2 | r3 | continue-sealed --human-approved [--decision \"<text>\" | --decision-file <path>] [spec.md] | status | minors | post-merge-sync-check [opts...] | reset}"
    exit 1
    ;;
esac
```

#### 2.5 生成联动 Orca 看板的发版预检与四维完备性「一图一测」引擎 `scripts/release-preflight.sh`（赋予 `chmod +x`）

纯 Bash 3.2 + Python 3.9+ 标准库零依赖实现，自动同步 Orca 卡片状态并在 3 轮发版自愈熔断时点亮 Orca `--unread` 提醒：

```bash
#!/usr/bin/env bash
set -euo pipefail

# scripts/release-preflight.sh — Orca 舰队封版快照预检、SemVer 分层增量基线、四维「一图一测」与独立无状态多模态验图引擎 (v2.4)
# 退出码契约:
#   0  当前子阶段校验/验图通过
#   1  确定性门禁或完备性校验未通过（缺项/孤儿改动文件/白屏重图/缺少重载持久化/遥测报错/验图打回）
#   2  未找到可用多模态验图 CLI（或 cross 模式下无合规异构 CLI）
#   3  验图 CLI 限流或异常中断（不扣减 3 轮发版自愈计数，可直接重试）
#   42 发版实机验收连续满 3 轮自愈仍未全绿（或验图子进程违反只读红线擅自修改工作区/.wt-meta），触发硬熔断并点亮 Orca 未读提醒交人类裁决

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  REPO_ROOT="$(git rev-parse --show-toplevel)"
else
  REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)"
fi
cd "$REPO_ROOT"

SUBCMD="${1:-help}"
case "$SUBCMD" in
  publish-plan|verify-artifacts|verify-dmg|verify-evidence|judge|record-build|init-matrix|sync-version|reset)
    _early_skip_val=""
    _early_end_opts=0
    for _early_arg in "${@:2}"; do
      if [[ -n "$_early_skip_val" ]]; then
        _early_skip_val=""
        continue
      fi
      if (( _early_end_opts == 0 )); then
        case "$_early_arg" in
          --) _early_end_opts=1; continue ;;
          --remote-release-json|--remote-run-status|--base-tag) _early_skip_val="$_early_arg"; continue ;;
          -*) continue ;;
        esac
      fi
      if [[ "$_early_arg" =~ ^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-(rc|alpha|beta)\.(0|[1-9][0-9]*))?$ ]]; then
        _early_qa="${REPO_ROOT}/.wt-meta/release-qa/${_early_arg}"
        if [[ ! -L "${REPO_ROOT}/.wt-meta" && ! -L "${REPO_ROOT}/.wt-meta/release-qa" && ! -L "$_early_qa" && ! -L "${_early_qa}/publish-plan.json" ]]; then
          rm -f "${_early_qa}/publish-plan.json" 2>/dev/null || true
        fi
        break
      fi
    done
    ;;
esac

if [[ "${LPR_STRICT_PATH:-0}" != "1" ]]; then
  for extra_bin in \
    "$HOME/.local/bin" \
    "/opt/homebrew/bin" \
    "/usr/local/bin" \
    "$HOME/.bun/bin" \
    "$HOME/.npm-global/bin" \
    "$HOME/Library/pnpm" \
    "$HOME/.local/share/pnpm" \
    "$HOME/.cargo/bin"; do
    if [[ -d "$extra_bin" ]] && [[ ":${PATH}:" != *":${extra_bin}:"* ]]; then
      PATH="${PATH}:${extra_bin}"
    fi
  done
  if [[ -d "$HOME/.nvm/versions/node" ]]; then
    NVM_LATEST_BIN="$(ls -1d "$HOME/.nvm/versions/node/"*/bin 2>/dev/null | tail -n 1 || true)"
    if [[ -n "$NVM_LATEST_BIN" ]] && [[ ":${PATH}:" != *":${NVM_LATEST_BIN}:"* ]]; then
      PATH="${PATH}:${NVM_LATEST_BIN}"
    fi
  fi
  export PATH
fi

if [[ -L ".wt-meta" ]] || [[ -L ".wt-meta/env.sh" ]]; then
  echo "WARNING: 跳过符号链接环境文件 .wt-meta/env.sh（安全防逃逸策略禁止软链接）。" >&2
elif [[ -f ".wt-meta/env.sh" ]]; then
  # shellcheck disable=SC1091
  source ".wt-meta/env.sh"
fi

ensure_safe_state_path() {
  local sp="$1"
  local base_stop="${2:-$REPO_ROOT}"
  local cur="$sp"
  [[ "$cur" != /* ]] && cur="${base_stop}/${cur#./}"
  while [[ -n "$cur" && "$cur" != "/" && "$cur" != "." ]]; do
    if [[ -L "$cur" ]]; then
      echo "ERROR: 拒绝访问包含符号链接的状态路径: ${sp} (发现软链接组件: ${cur})" >&2
      exit 1
    fi
    [[ "$cur" == "$base_stop" ]] && break
    cur="$(dirname "$cur")"
  done
}

safe_source_state_file() {
  local sf="$1"
  ensure_safe_state_path "$sf"
  # shellcheck disable=SC1090
  source "$sf"
}

DEFAULT_RELEASE_BUILD_CMD="<Initializer Agent 填入阶段 1 实测通过的全量测试与生产构建命令，如 pnpm test && pnpm build>"
# 发版二进制资产发布方策略（热升级时由 yh-wf.py 无损保留）：
# 可选值: external-deploy（独立部署仓签发分发）| ci-workflow（本仓 Tag CI 分发）| source-only（纯源码无附件）| local-explicit（显式授权本机上传）| ""（安全默认禁用本机上传）
DEFAULT_RELEASE_ASSET_PUBLISHER=""
DEFAULT_PEER_CMD=""

validate_release_asset_publisher() {
  local raw="$1"
  case "$raw" in
    ""|external-deploy|ci-workflow|local-explicit|source-only) return 0 ;;
    *)
      echo "ERROR: 无效的发版资产发布方策略 '${raw}'（仅允许 external-deploy | ci-workflow | local-explicit | source-only，留空为安全默认禁用本地上传）！" >&2
      return 1
      ;;
  esac
}

resolve_orca_bin() {
  if command -v orca-ide >/dev/null 2>&1; then
    echo "orca-ide"
  elif [[ "$(uname -s)" == "Darwin" ]] && command -v orca >/dev/null 2>&1; then
    echo "orca"
  else
    echo ""
  fi
}

orca_checkpoint() {
  [[ "${RELEASE_OFFLINE:-0}" == "1" || "${ORCA_OFFLINE:-0}" == "1" ]] && return 0
  local status="$1"
  local comment="$2"
  local unread_flag="${3:-}"
  local orca_bin
  orca_bin="$(resolve_orca_bin)"
  if [[ -n "$orca_bin" ]]; then
    if [[ "$unread_flag" == "--unread" ]]; then
      "$orca_bin" worktree set --worktree active --workspace-status "$status" --comment "$comment" --unread --json >/dev/null 2>&1 || true
    else
      "$orca_bin" worktree set --worktree active --workspace-status "$status" --comment "$comment" --json >/dev/null 2>&1 || true
    fi
  fi
}

detect_trunk_ref() {
  local sym trunk
  sym="$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null || true)"
  if [[ -n "$sym" ]] && git show-ref --verify --quiet "refs/remotes/${sym}"; then
    echo "$sym"
    return 0
  fi
  for trunk in main master; do
    if git show-ref --verify --quiet "refs/remotes/origin/${trunk}"; then
      echo "origin/${trunk}"
      return 0
    elif git show-ref --verify --quiet "refs/heads/${trunk}"; then
      echo "$trunk"
      return 0
    fi
  done
  echo "HEAD"
}

detect_host_generator() {
  if [[ -n "${GENERATOR_FAMILY:-}" ]]; then
    local gf_norm
    gf_norm="$(printf '%s' "$GENERATOR_FAMILY" | tr '[:upper:]' '[:lower:]')"
    case "$gf_norm" in
      agy|antigravity)                echo "agy"; return 0 ;;
      claude|claude-code|claude_code) echo "claude"; return 0 ;;
      codex)                          echo "codex"; return 0 ;;
      opencode)                       echo "opencode"; return 0 ;;
      gemin[i])                       echo "agy"; return 0 ;;
      *)
        echo "WARNING: 未识别的 GENERATOR_FAMILY='${GENERATOR_FAMILY}'，继续检测宿主环境变量..." >&2
        ;;
    esac
  fi
  if [[ -n "${CODEX_SANDBOX:-}${CODEX_THREAD_ID:-}${CODEX_CI:-}" ]]; then
    echo "codex"
  elif [[ -n "${CLAUDECODE:-}${CLAUDE_CODE_ENTRYPOINT:-}" ]]; then
    echo "claude"
  elif [[ -n "${ANTIGRAVITY_CLI:-}${ANTIGRAVITY_AGENT:-}" ]]; then
    echo "agy"
  elif [[ -n "${OPENCODE_PID:-}${OPENCODE:-}" ]]; then
    echo "opencode"
  else
    echo "unknown"
  fi
}

is_supported_peer_cli() {
  case "$1" in
    agy|claude|codex|opencode) return 0 ;;
    *) return 1 ;;
  esac
}

is_supported_peer_effort() {
  case "$1" in
    minimal|low|medium|high|xhigh|max) return 0 ;;
    *) return 1 ;;
  esac
}

PEER_ALL_KEYS=(
  PEER_REVIEW_MODE PEER_AGENT PEER_FOR_AGY PEER_FOR_CLAUDE PEER_FOR_CODEX PEER_FOR_OPENCODE
  PEER_FALLBACK_ORDER PEER_STRICT PEER_EFFORT PEER_EFFORT_FAST PEER_EFFORT_STANDARD PEER_EFFORT_DEEP
  PEER_MODEL PEER_AGY_MODEL PEER_AGY_FAST_MODEL PEER_AGY_DEEP_MODEL
  PEER_CLAUDE_MODEL PEER_CLAUDE_FAST_MODEL PEER_CLAUDE_DEEP_MODEL
  PEER_CODEX_MODEL PEER_CODEX_FAST_MODEL PEER_CODEX_DEEP_MODEL
  PEER_OPENCODE_MODEL PEER_OPENCODE_FAST_MODEL PEER_OPENCODE_DEEP_MODEL PEER_OPENCODE_EFFORT_VARIANT
)

record_initial_env_peer_sources() {
  local k is_nonempty
  for k in "${PEER_ALL_KEYS[@]}"; do
    is_nonempty=""
    eval "is_nonempty=\${${k}:+x}"
    if [[ -n "$is_nonempty" ]]; then
      printf -v "PEER_SRC_${k}" '%s' "1"
    fi
  done
}

load_reviewer_config_from() {
  local conf_path="$1"
  local layer_id="$2"
  local conf_dir
  conf_dir="$(dirname "$conf_path")"
  if [[ -L "$conf_path" ]] || [[ -L "$conf_dir" ]]; then
    echo "WARNING: 跳过符号链接评审配置路径 ${conf_path}（安全防逃逸策略要求常规目录与常规文件，请勿使用软链接）。" >&2
    return 0
  fi
  [[ -f "$conf_path" ]] || return 0
  local parsed_lines line cfg_key cfg_val cur_src
  parsed_lines="$(awk '
    function trim(s) {
      sub(/^[ \t\r]+/, "", s)
      sub(/[ \t\r]+$/, "", s)
      return s
    }
    {
      raw = $0
      sub(/\r$/, "", raw)
      s = trim(raw)
      if (s == "" || substr(s, 1, 1) == "#") next
      if (substr(s, 1, 7) == "export " || substr(s, 1, 7) == "export\t") {
        s = trim(substr(s, 8))
      }
      eq = index(s, "=")
      if (eq <= 1) next
      k = trim(substr(s, 1, eq - 1))
      if (k !~ /^PEER_(REVIEW_MODE|AGENT|STRICT|FALLBACK_ORDER|FOR_(AGY|CLAUDE|CODEX|OPENCODE)|MODEL|EFFORT|EFFORT_(FAST|STANDARD|DEEP)|(AGY|CLAUDE|CODEX|OPENCODE)_(MODEL|FAST_MODEL|DEEP_MODEL)|OPENCODE_EFFORT_VARIANT)$/) {
        next
      }
      v = trim(substr(s, eq + 1))
      q1 = substr(v, 1, 1)
      if (q1 == "\"" || q1 == "\047") {
        endq = 0
        for (i = 2; i <= length(v); i++) {
          ch = substr(v, i, 1)
          if (ch == "\\" && q1 == "\"" && i < length(v)) {
            i++
            continue
          }
          if (ch == q1) {
            endq = i
            break
          }
        }
        if (endq == 0) next
        rest = trim(substr(v, endq + 1))
        if (rest != "" && substr(rest, 1, 1) != "#") next
        v = substr(v, 2, endq - 2)
      } else {
        if (substr(v, 1, 1) == "#") {
          v = ""
        } else {
          sub(/[ \t]+#.*$/, "", v)
          v = trim(v)
        }
      }
      if (k == "PEER_FALLBACK_ORDER") gsub(/[ \t]+/, "", v)
      if (v ~ /[\$\140;|&<>()\\]/ || v ~ /[[:cntrl:]]/) next
      if (v !~ /^[A-Za-z0-9_.\/:@#+,=-]*$/) next
      print k "=" v
    }
  ' "$conf_path")"
  while IFS= read -r line; do
    [[ -n "$line" ]] || continue
    cfg_key="${line%%=*}"
    cfg_val="${line#*=}"
    cur_src=""
    eval "cur_src=\${PEER_SRC_${cfg_key}:-}"
    if [[ -z "$cur_src" ]] || [[ "$cur_src" == "$layer_id" ]]; then
      if [[ -n "$cfg_val" ]]; then
        printf -v "$cfg_key" '%s' "$cfg_val"
        printf -v "PEER_SRC_${cfg_key}" '%s' "$layer_id"
      elif [[ "$cur_src" == "$layer_id" ]]; then
        printf -v "$cfg_key" '%s' ""
        printf -v "PEER_SRC_${cfg_key}" '%s' ""
      fi
    fi
  done <<< "$parsed_lines"
}

resolve_primary_worktree_root() {
  { GIT_CONFIG_NOSYSTEM=1 git -c core.fsmonitor=false -c core.quotepath=false worktree list --porcelain 2>/dev/null || true; } | awk '
    /^worktree / && !seen { wt = substr($0, 10); seen = 1; next }
    seen && /^bare$/ { wt = ""; exit }
    seen && /^$/ { exit }
    END { if (wt != "") print wt }
  '
}

load_reviewer_config() {
  local global_cfg_root="${XDG_CONFIG_HOME:-$HOME/.config}"
  local primary_wt_root=""
  load_reviewer_config_from "${REPO_ROOT}/.wt-meta/reviewer.env" "2"
  primary_wt_root="$(resolve_primary_worktree_root || true)"
  if [[ -n "$primary_wt_root" ]] && [[ ! -L "$primary_wt_root" ]] && [[ -d "$primary_wt_root" ]] && ! [[ "$primary_wt_root" -ef "$REPO_ROOT" ]]; then
    load_reviewer_config_from "${primary_wt_root}/.wt-meta/reviewer.env" "3"
  fi
  load_reviewer_config_from "${global_cfg_root}/yh-workflow/reviewer.env" "4"
}

if [[ -z "${PEER_REVIEW_MODE:-}" ]] && [[ "${ALLOW_SELF_REVIEW:-0}" == "1" ]]; then
  PEER_REVIEW_MODE="self"
fi
record_initial_env_peer_sources
load_reviewer_config

resolve_layered_nonempty_key() {
  local layer k src val
  for layer in 1 2 3 4; do
    for k in "$@"; do
      [[ -n "$k" ]] || continue
      src=""
      val=""
      eval "src=\${PEER_SRC_${k}:-}"
      if [[ "$src" == "$layer" ]]; then
        eval "val=\${${k}:-}"
        if [[ -n "$val" ]]; then
          echo "$val"
          return 0
        fi
      fi
    done
  done
  echo ""
  return 0
}

resolve_peer_review_mode() {
  local raw_mode="${PEER_REVIEW_MODE:-}"
  if [[ -z "$raw_mode" ]]; then
    echo "self"
    return 0
  fi
  case "$raw_mode" in
    self|cross)
      echo "$raw_mode"
      return 0
      ;;
    off|none|disable|disabled|false|0)
      echo "ERROR: PEER_REVIEW_MODE='${raw_mode}' 已明确禁用！发版多模态裁判不支持关闭（off），仅支持 'self'（默认，同端无状态独立验图）与 'cross'（跨家族异构验图）。" >&2
      return 1
      ;;
    *)
      echo "ERROR: 无效的 PEER_REVIEW_MODE='${raw_mode}'！仅支持 'self'（默认）或 'cross'。" >&2
      return 1
      ;;
  esac
}

validate_reviewer_settings() {
  resolve_peer_review_mode >/dev/null || return 1
  local var_name var_val tok valid_fb_cnt=0
  for var_name in PEER_AGENT PEER_FOR_AGY PEER_FOR_CLAUDE PEER_FOR_CODEX PEER_FOR_OPENCODE; do
    var_val=""
    eval "var_val=\${${var_name}:-}"
    if [[ -n "$var_val" ]] && ! is_supported_peer_cli "$var_val"; then
      echo "ERROR: ${var_name}='${var_val}' 不受支持！可用验图 CLI 仅限: agy / claude / codex / opencode。" >&2
      return 1
    fi
  done
  for var_name in PEER_EFFORT PEER_EFFORT_FAST PEER_EFFORT_STANDARD PEER_EFFORT_DEEP; do
    var_val=""
    eval "var_val=\${${var_name}:-}"
    if [[ -n "$var_val" ]] && ! is_supported_peer_effort "$var_val"; then
      echo "ERROR: ${var_name}='${var_val}' 不受支持！可用推理强度 (effort) 仅限: minimal / low / medium / high / xhigh / max。" >&2
      return 1
    fi
  done
  if [[ -n "${PEER_FALLBACK_ORDER:-}" ]]; then
    local -a fb_check=()
    IFS=',' read -r -a fb_check <<< "$PEER_FALLBACK_ORDER"
    for tok in "${fb_check[@]+"${fb_check[@]}"}"; do
      tok="${tok// /}"
      [[ -z "$tok" ]] && continue
      if ! is_supported_peer_cli "$tok"; then
        echo "ERROR: PEER_FALLBACK_ORDER 包含不支持的 CLI '${tok}'（仅限 agy,claude,codex,opencode）。" >&2
        return 1
      fi
      valid_fb_cnt=$(( valid_fb_cnt + 1 ))
    done
    if (( valid_fb_cnt == 0 )); then
      echo "ERROR: PEER_FALLBACK_ORDER 不能为空列表（示例: claude,codex,agy,opencode）。" >&2
      return 1
    fi
  fi
  return 0
}

resolve_profile_raw_effort() {
  local profile="${1:-STANDARD}"
  local prof_key="PEER_EFFORT_STANDARD" def_eff="high" picked=""
  case "$profile" in
    FAST) prof_key="PEER_EFFORT_FAST"; def_eff="medium" ;;
    DEEP) prof_key="PEER_EFFORT_DEEP"; def_eff="xhigh" ;;
  esac
  picked="$(resolve_layered_nonempty_key "$prof_key" "PEER_EFFORT")"
  echo "${picked:-$def_eff}"
}

map_effort_for_cli() {
  local cli="$1"
  local raw_eff="$2"
  case "$cli" in
    agy|claude)
      [[ "$raw_eff" == "minimal" ]] && echo "low" || echo "$raw_eff"
      ;;
    codex)
      [[ "$raw_eff" == "max" ]] && echo "xhigh" || echo "$raw_eff"
      ;;
    opencode)
      case "$raw_eff" in
        minimal) echo "low" ;;
        xhigh)   echo "high" ;;
        *)       echo "$raw_eff" ;;
      esac
      ;;
    *)
      echo "$raw_eff"
      ;;
  esac
}

resolve_model_for_cli() {
  local cli="$1"
  local profile="${2:-STANDARD}"
  local cli_upper="" prof_key=""
  case "$cli" in
    agy)      cli_upper="AGY" ;;
    claude)   cli_upper="CLAUDE" ;;
    codex)    cli_upper="CODEX" ;;
    opencode) cli_upper="OPENCODE" ;;
    *)        echo ""; return 0 ;;
  esac
  if [[ "$profile" == "FAST" ]]; then
    prof_key="PEER_${cli_upper}_FAST_MODEL"
  elif [[ "$profile" == "DEEP" ]]; then
    prof_key="PEER_${cli_upper}_DEEP_MODEL"
  fi
  if [[ -n "$prof_key" ]]; then
    resolve_layered_nonempty_key "$prof_key" "PEER_${cli_upper}_MODEL" "PEER_MODEL"
  else
    resolve_layered_nonempty_key "PEER_${cli_upper}_MODEL" "PEER_MODEL"
  fi
}

format_effective_effort_for_banner() {
  local cli="$1"
  local mdl="$2"
  local eff="$3"
  case "$cli" in
    agy)
      if [[ -n "$mdl" ]] && ! agy_supports_effort_flag "$mdl"; then
        echo "model-baked"
      else
        echo "$eff"
      fi
      ;;
    opencode)
      if [[ -z "$mdl" || "$mdl" == *"#"* || "${PEER_OPENCODE_EFFORT_VARIANT:-1}" == "0" ]]; then
        echo "cli-default"
      else
        echo "$eff"
      fi
      ;;
    *)
      echo "$eff"
      ;;
  esac
}

infer_model_vendor_family() {
  local m
  m="$(printf '%s' "${1:-}" | tr '[:upper:]' '[:lower:]')"
  case "$m" in
    "") echo "unknown" ;;
    *anthropic*|*claude*|*opus*|*sonnet*|*haiku*|*fable*) echo "anthropic" ;;
    *openai*|*gpt*|*codex*|*chatgpt*|o[1-9]*|*[/.:]o[1-9]*) echo "openai" ;;
    *gemin[i]*|*gemma*|google/*|*/google/*) echo "google" ;;
    *deepseek*) echo "deepseek" ;;
    *qwen*|*qwq*) echo "qwen" ;;
    *zhipu*|*chatglm*|glm*|*[/.:-]glm*) echo "glm" ;;
    *moonshot*|*kimi*) echo "moonshot" ;;
    *xai*|*grok*) echo "xai" ;;
    *llama*|meta/*|*/meta/*|*meta.llama*) echo "meta" ;;
    *mistral*|*codestral*|*pixtral*|*ministral*) echo "mistral" ;;
    *) echo "unknown" ;;
  esac
}

detect_host_vendor_family() {
  local host_cli="$1"
  if [[ -n "${GENERATOR_MODEL:-}" ]]; then
    infer_model_vendor_family "$GENERATOR_MODEL"
    return 0
  fi
  local gf_lc
  gf_lc="$(printf '%s' "${GENERATOR_FAMILY:-}" | tr '[:upper:]' '[:lower:]')"
  case "$gf_lc" in
    gemin[i]|google) echo "google"; return 0 ;;
  esac
  case "$host_cli" in
    claude) echo "anthropic" ;;
    codex)  echo "openai" ;;
    *)      echo "unknown" ;;
  esac
}

resolve_cli_vendor_family() {
  local cli="$1"
  local profile="${2:-STANDARD}"
  local mdl
  mdl="$(resolve_model_for_cli "$cli" "$profile")"
  if [[ -n "$mdl" ]]; then
    infer_model_vendor_family "$mdl"
    return 0
  fi
  case "$cli" in
    claude) echo "anthropic" ;;
    codex)  echo "openai" ;;
    *)      echo "unknown" ;;
  esac
}

extract_inline_cmd_model() {
  local raw_cmd="$1"
  local prev_flag="" tok
  for tok in $raw_cmd; do
    tok="${tok#\"}"
    tok="${tok%\"}"
    tok="${tok#\'}"
    tok="${tok%\'}"
    if [[ -n "$prev_flag" ]]; then
      echo "$tok"
      return 0
    fi
    case "$tok" in
      --model|-m) prev_flag="1" ;;
      --model=*)  tok="${tok#--model=}"; tok="${tok#\"}"; tok="${tok%\"}"; tok="${tok#\'}"; tok="${tok%\'}"; echo "$tok"; return 0 ;;
      -m=*)       tok="${tok#-m=}"; tok="${tok#\"}"; tok="${tok%\"}"; tok="${tok#\'}"; tok="${tok%\'}"; echo "$tok"; return 0 ;;
    esac
  done
  echo ""
}

snapshot_worktree_fingerprint() {
  local allowed_out="${1:-}"
  local -a safe_git=(git -c core.fsmonitor=false -c core.hooksPath=/dev/null -c core.quotepath=false)
  local -a raw_git=(git -c core.fsmonitor=false -c core.quotepath=false)
  local grel gp gcommon gcommon_hooks ghooks ghooks_cfg hslot htag hdir hmode cfg_entry cfg_key cfg_esc wti_line wti_p rcfg_primary rcfg_global_root rcfg_dir rcfg_path
  {
    GIT_CONFIG_NOSYSTEM=1 "${safe_git[@]}" rev-parse HEAD 2>/dev/null || echo "NO_HEAD"
    { GIT_CONFIG_NOSYSTEM=1 "${safe_git[@]}" status --porcelain --untracked-files=normal 2>/dev/null || true; } | awk 'substr($0, 4) !~ /^\.wt-meta(\/|$)/ {print}'
    { GIT_CONFIG_NOSYSTEM=1 "${safe_git[@]}" diff --binary --no-ext-diff --no-textconv 2>/dev/null || true; } | cksum
    { GIT_CONFIG_NOSYSTEM=1 "${safe_git[@]}" diff --cached --binary --no-ext-diff --no-textconv 2>/dev/null || true; } | cksum
    gp="$(GIT_CONFIG_NOSYSTEM=1 "${raw_git[@]}" rev-parse --git-path config 2>/dev/null || true)"
    if [[ -n "$gp" ]]; then
      if [[ -L "$gp" ]]; then
        printf 'GL:config->%s\n' "$(readlink "$gp" 2>/dev/null || true)"
      elif [[ -f "$gp" ]]; then
        if GIT_CONFIG_NOSYSTEM=1 "${raw_git[@]}" config --file "$gp" --null --list >/dev/null 2>&1; then
          printf 'GCFG:'
          {
            { GIT_CONFIG_NOSYSTEM=1 "${raw_git[@]}" config --file "$gp" --null --list 2>/dev/null || true; } | while IFS= read -r -d '' cfg_entry; do
              cfg_key="${cfg_entry%%$'\n'*}"
              case "$cfg_key" in
                branch.*|remote.*.gh-resolved|worktrunk.*) continue ;;
              esac
              cfg_esc="${cfg_entry//\\/\\\\}"
              cfg_esc="${cfg_esc//$'\n'/\\n}"
              cfg_esc="${cfg_esc//$'\r'/\\r}"
              printf 'GC:%s\n' "$cfg_esc"
            done || true
          } | cksum
        else
          printf 'GCFG_ERR:'
          cksum "$gp" 2>/dev/null || printf 'GUNREADABLE:config\n'
        fi
      fi
    fi
    for grel in config.worktree HEAD info/attributes info/exclude; do
      gp="$(GIT_CONFIG_NOSYSTEM=1 "${raw_git[@]}" rev-parse --git-path "$grel" 2>/dev/null || true)"
      [[ -n "$gp" ]] || continue
      if [[ -L "$gp" ]]; then
        printf 'GL:%s->%s\n' "$grel" "$(readlink "$gp" 2>/dev/null || true)"
      elif [[ -f "$gp" ]]; then
        cksum "$gp" 2>/dev/null || printf 'GUNREADABLE:%s\n' "$grel"
      fi
    done
    gcommon="$(GIT_CONFIG_NOSYSTEM=1 "${raw_git[@]}" rev-parse --git-common-dir 2>/dev/null || true)"
    if [[ -n "$gcommon" && "$gcommon" != /* ]]; then
      gcommon="${REPO_ROOT}/${gcommon}"
    fi
    gcommon_hooks="${gcommon:+${gcommon%/}/hooks}"
    ghooks_cfg="$(GIT_CONFIG_NOSYSTEM=1 "${raw_git[@]}" config --get core.hooksPath 2>/dev/null || true)"
    ghooks=""
    if [[ -n "$ghooks_cfg" ]]; then
      ghooks="$(GIT_CONFIG_NOSYSTEM=1 "${raw_git[@]}" config --path --get core.hooksPath 2>/dev/null || printf '%s' "$ghooks_cfg")"
      if [[ -n "$ghooks" && "$ghooks" != /* ]]; then
        ghooks="${REPO_ROOT}/${ghooks}"
      fi
    fi
    printf 'GHCFG:%s\n' "$ghooks_cfg"
    for hslot in "DEFAULT:${gcommon_hooks}" "ACTIVE:${ghooks}"; do
      htag="${hslot%%:*}"
      hdir="${hslot#*:}"
      [[ -n "$hdir" ]] || continue
      if [[ "$htag" == "ACTIVE" && -n "$gcommon_hooks" ]]; then
        if [[ "$hdir" == "$gcommon_hooks" ]] || { [[ ! -L "$hdir" && ! -L "$gcommon_hooks" && -e "$hdir" && -e "$gcommon_hooks" && "$hdir" -ef "$gcommon_hooks" ]]; }; then
          continue
        fi
      fi
      if [[ -L "$hdir" ]]; then
        printf 'GHL:%s->%s\n' "$htag" "$(readlink "$hdir" 2>/dev/null || true)"
      elif [[ -d "$hdir" ]]; then
        {
          { find "$hdir" -maxdepth 3 \( -type f -o -type l -o -type d \) -print0 2>/dev/null || true; } | while IFS= read -r -d '' hf; do
            if [[ -L "$hf" ]]; then
              printf 'HL:%s:%s->%s\n' "$htag" "${hf#"$hdir"}" "$(readlink "$hf" 2>/dev/null || true)"
            elif [[ -d "$hf" ]]; then
              printf 'HD:%s:%s\n' "$htag" "${hf#"$hdir"}"
            else
              [[ -x "$hf" ]] && hmode="x" || hmode="-"
              printf 'HF:%s:%s:%s:' "$htag" "$hmode" "${hf#"$hdir"}"
              cksum "$hf" 2>/dev/null || printf 'HUNREADABLE\n'
            fi
          done || true
        } | LC_ALL=C sort
      elif [[ -e "$hdir" ]]; then
        printf 'GHE:%s\n' "$htag"
      fi
    done
    {
      { GIT_CONFIG_NOSYSTEM=1 "${safe_git[@]}" ls-files -o --exclude-standard -z 2>/dev/null || true; } | while IFS= read -r -d '' uf; do
        if [[ -L "$uf" ]]; then
          printf 'L:%s->%s\n' "$uf" "$(readlink "$uf" 2>/dev/null || true)"
          continue
        fi
        [[ -n "$allowed_out" && "$uf" -ef "$allowed_out" ]] && continue
        if [[ -f "$uf" ]]; then
          cksum "$uf" 2>/dev/null || printf 'UNREADABLE:%s\n' "$uf"
        fi
      done || true
    } | LC_ALL=C sort
    {
      { GIT_CONFIG_NOSYSTEM=1 "${safe_git[@]}" ls-files -o -i --exclude-standard --directory -z 2>/dev/null || true; } | while IFS= read -r -d '' igf; do
        case "$igf" in
          .wt-meta|.wt-meta/*) continue ;;
        esac
        if [[ -L "${igf%/}" ]]; then
          printf 'IL:%s->%s\n' "$igf" "$(readlink "${igf%/}" 2>/dev/null || true)"
        elif [[ -f "$igf" ]]; then
          [[ -n "$allowed_out" && "$igf" -ef "$allowed_out" ]] && continue
          cksum "$igf" 2>/dev/null || printf 'IUNREADABLE:%s\n' "$igf"
        else
          printf 'ID:%s\n' "$igf"
        fi
      done || true
    } | LC_ALL=C sort
    if [[ -f "${REPO_ROOT}/.worktreeinclude" && ! -L "${REPO_ROOT}/.worktreeinclude" ]]; then
      while IFS= read -r wti_line || [[ -n "$wti_line" ]]; do
        wti_line="${wti_line%$'\r'}"
        [[ -z "$wti_line" || "$wti_line" == "#"* || "$wti_line" == *".."* ]] && continue
        wti_p="${REPO_ROOT}/${wti_line}"
        if [[ -L "$wti_p" ]]; then
          printf 'WL:%s->%s\n' "$wti_line" "$(readlink "$wti_p" 2>/dev/null || true)"
        elif [[ -f "$wti_p" ]]; then
          [[ -n "$allowed_out" && "$wti_p" -ef "$allowed_out" ]] && continue
          cksum "$wti_p" 2>/dev/null || printf 'WUNREADABLE:%s\n' "$wti_line"
        fi
      done < "${REPO_ROOT}/.worktreeinclude"
    fi
    if [[ -L "${REPO_ROOT}/.wt-meta" ]]; then
      printf 'L:.wt-meta->%s\n' "$(readlink "${REPO_ROOT}/.wt-meta" 2>/dev/null || true)"
    elif [[ -d "${REPO_ROOT}/.wt-meta" ]]; then
      {
        { find "${REPO_ROOT}/.wt-meta" \( -path '*/.wt-meta/release-qa/*/isolated-home' -o -path '*/.wt-meta/release-qa/*/staged-app' \) -prune -o \( -type f -o -type l -o -type d \) -print0 2>/dev/null || true; } | while IFS= read -r -d '' mf; do
          if [[ -L "$mf" ]]; then
            printf 'L:%s->%s\n' "$mf" "$(readlink "$mf" 2>/dev/null || true)"
            continue
          fi
          if [[ -d "$mf" ]]; then
            printf 'D:%s\n' "$mf"
            continue
          fi
          [[ -n "$allowed_out" && "$mf" -ef "$allowed_out" ]] && continue
          cksum "$mf" 2>/dev/null || printf 'UNREADABLE:%s\n' "$mf"
        done || true
      } | LC_ALL=C sort
    fi
    rcfg_primary="$(resolve_primary_worktree_root || true)"
    if [[ -n "$rcfg_primary" ]]; then
      if [[ -L "$rcfg_primary" ]]; then
        printf 'RCFG_PROOTL:%s\n' "$(readlink "$rcfg_primary" 2>/dev/null || true)"
      elif [[ -d "$rcfg_primary" ]] && ! [[ "$rcfg_primary" -ef "$REPO_ROOT" ]]; then
        rcfg_dir="${rcfg_primary}/.wt-meta"
        rcfg_path="${rcfg_dir}/reviewer.env"
        if [[ -L "$rcfg_dir" ]]; then
          printf 'RCFG_DIRL:L3->%s\n' "$(readlink "$rcfg_dir" 2>/dev/null || true)"
        elif [[ -L "$rcfg_path" ]]; then
          printf 'RCFG_FILEL:L3->%s\n' "$(readlink "$rcfg_path" 2>/dev/null || true)"
        elif [[ -f "$rcfg_path" ]]; then
          printf 'RCFG_F:L3:'
          cksum "$rcfg_path" 2>/dev/null || printf 'RCFG_UNREADABLE\n'
        elif [[ -e "$rcfg_path" ]]; then
          printf 'RCFG_OTHER:L3\n'
        else
          printf 'RCFG_ABSENT:L3\n'
        fi
      fi
    fi
    rcfg_global_root="${XDG_CONFIG_HOME:-$HOME/.config}"
    rcfg_dir="${rcfg_global_root}/yh-workflow"
    rcfg_path="${rcfg_dir}/reviewer.env"
    if [[ -L "$rcfg_global_root" ]]; then
      printf 'RCFG_GROOTL:%s\n' "$(readlink "$rcfg_global_root" 2>/dev/null || true)"
    fi
    if [[ -L "$rcfg_dir" ]]; then
      printf 'RCFG_DIRL:L4->%s\n' "$(readlink "$rcfg_dir" 2>/dev/null || true)"
    elif [[ -L "$rcfg_path" ]]; then
      printf 'RCFG_FILEL:L4->%s\n' "$(readlink "$rcfg_path" 2>/dev/null || true)"
    elif [[ -f "$rcfg_path" ]]; then
      printf 'RCFG_F:L4:'
      cksum "$rcfg_path" 2>/dev/null || printf 'RCFG_UNREADABLE\n'
    elif [[ -e "$rcfg_path" ]]; then
      printf 'RCFG_OTHER:L4\n'
    else
      printf 'RCFG_ABSENT:L4\n'
    fi
  } | cksum | awk '{print $1 ":" $2}'
}

select_peer_cli_candidate() {
  local mode="$1"
  local host_gen="$2"
  local non_fatal="${3:-0}"
  local profile="${4:-STANDARD}"
  local strict="${PEER_STRICT:-0}"
  local order_csv="${PEER_FALLBACK_ORDER:-claude,codex,agy,opencode}"
  local pref="" host_upper="" cand host_vendor cand_vendor cand_mdl
  local -a fb_arr=()
  IFS=',' read -r -a fb_arr <<< "$order_csv"

  if [[ "$mode" == "self" ]]; then
    if [[ -n "${PEER_AGENT:-}" ]]; then
      if command -v "$PEER_AGENT" >/dev/null 2>&1; then
        echo "$PEER_AGENT"
        return 0
      elif [[ "$strict" == "1" ]]; then
        [[ "$non_fatal" == "1" ]] && { echo "none-in-PATH"; return 0; }
        echo "ERROR: PEER_STRICT=1 且显式指定的 PEER_AGENT='${PEER_AGENT}' 未在 PATH 中安装！" >&2
        return 2
      else
        [[ "$non_fatal" != "1" ]] && echo "WARNING: 指定的 PEER_AGENT='${PEER_AGENT}' 未安装，按 PEER_FALLBACK_ORDER 自动回退..." >&2
      fi
    elif is_supported_peer_cli "$host_gen" && command -v "$host_gen" >/dev/null 2>&1; then
      echo "$host_gen"
      return 0
    fi

    for cand in "${fb_arr[@]+"${fb_arr[@]}"}"; do
      cand="${cand// /}"
      [[ -z "$cand" ]] && continue
      if command -v "$cand" >/dev/null 2>&1; then
        echo "$cand"
        return 0
      fi
    done

    [[ "$non_fatal" == "1" ]] && { echo "none-in-PATH"; return 0; }
    echo "ERROR: 未在 PATH 中找到任何可用验图 CLI（支持: agy / claude / codex / opencode）！请至少安装其中一个客户端或显式设置 PEER_REVIEW_CMD。" >&2
    return 2
  fi

  # mode == "cross"（严格跨模型家族异构交叉验图: Generator != Judge）
  host_vendor="$(detect_host_vendor_family "$host_gen")"
  local layered_agent=""
  layered_agent="$(resolve_layered_nonempty_key "PEER_AGENT")"
  if [[ "$host_gen" == "unknown" ]] && [[ -z "$layered_agent" ]]; then
    [[ "$non_fatal" == "1" ]] && { echo "unknown-host-require-PEER_AGENT"; return 0; }
    echo "ERROR: PEER_REVIEW_MODE=cross 要求异构交叉验图 (Generator != Judge)，但当前终端未暴露宿主环境变量 (host=unknown)，无法自动证明异构性！请显式设置异构的 PEER_AGENT / PEER_REVIEW_CMD（或 GENERATOR_FAMILY），或切换为 PEER_REVIEW_MODE=self。" >&2
    return 2
  fi

  case "$host_gen" in
    agy)      host_upper="AGY" ;;
    claude)   host_upper="CLAUDE" ;;
    codex)    host_upper="CODEX" ;;
    opencode) host_upper="OPENCODE" ;;
  esac
  if [[ -n "$host_upper" ]]; then
    pref="$(resolve_layered_nonempty_key "PEER_FOR_${host_upper}" "PEER_AGENT")"
  else
    pref="$layered_agent"
  fi
  if [[ -n "$pref" ]] && [[ "$host_gen" != "unknown" ]] && [[ "$pref" == "$host_gen" ]]; then
    [[ "$non_fatal" == "1" ]] && { echo "conflict-same-as-host(${pref})"; return 0; }
    echo "ERROR: PEER_REVIEW_MODE=cross 要求异构交叉验图 (Generator != Judge)，但首选 CLI '${pref}' 与当前编码宿主 (${host_gen}) 同源！请改配异构 CLI 或切换为 PEER_REVIEW_MODE=self。" >&2
    return 2
  fi

  if [[ -n "$pref" ]]; then
    cand_vendor="$(resolve_cli_vendor_family "$pref" "$profile")"
    cand_mdl="$(resolve_model_for_cli "$pref" "$profile")"
    if [[ "$host_vendor" != "unknown" ]] && [[ "$cand_vendor" != "unknown" ]] && [[ "$host_vendor" == "$cand_vendor" ]]; then
      [[ "$non_fatal" == "1" ]] && { echo "conflict-same-vendor-family(${pref}:${cand_vendor})"; return 0; }
      echo "ERROR: PEER_REVIEW_MODE=cross 要求跨模型家族异构验图，但 ${pref} 当前模型 (${cand_mdl:-cli-default}, family=${cand_vendor}) 与宿主 (${host_gen}, family=${host_vendor}) 同属一个模型家族！" >&2
      return 2
    fi
    if command -v "$pref" >/dev/null 2>&1; then
      echo "$pref"
      return 0
    elif [[ "$strict" == "1" ]] || [[ "$host_gen" == "unknown" ]] || [[ "$host_vendor" == "unknown" ]]; then
      [[ "$non_fatal" == "1" ]] && { echo "none-in-PATH"; return 0; }
      echo "ERROR: 指定的异构验图 CLI '${pref}' 未在 PATH 中安装（PEER_STRICT=${strict}, host=${host_gen}），禁止回退至未经异构证明的 CLI！" >&2
      return 2
    else
      [[ "$non_fatal" != "1" ]] && echo "WARNING: 首选异构验图 CLI '${pref}' 未安装，按 PEER_FALLBACK_ORDER 继续寻找异构引擎..." >&2
    fi
  fi

  if [[ "$host_gen" == "unknown" ]] || [[ "$host_vendor" == "unknown" ]]; then
    [[ "$non_fatal" == "1" ]] && { echo "unknown-host-vendor-require-PEER_FOR"; return 0; }
    echo "ERROR: PEER_REVIEW_MODE=cross 下当前宿主 (${host_gen}, vendor=${host_vendor}) 为多模型客户端或未知宿主，无法在自动回退列表中证明跨模型家族异构性！请显式设置 PEER_FOR_AGY / PEER_FOR_OPENCODE / PEER_AGENT（或 GENERATOR_MODEL），或切换为 PEER_REVIEW_MODE=self。" >&2
    return 2
  fi

  for cand in "${fb_arr[@]+"${fb_arr[@]}"}"; do
    cand="${cand// /}"
    [[ -z "$cand" ]] && continue
    [[ "$cand" == "$host_gen" ]] && continue
    cand_vendor="$(resolve_cli_vendor_family "$cand" "$profile")"
    [[ "$cand_vendor" == "unknown" ]] && continue
    [[ "$cand_vendor" == "$host_vendor" ]] && continue
    if command -v "$cand" >/dev/null 2>&1; then
      echo "$cand"
      return 0
    fi
  done

  [[ "$non_fatal" == "1" ]] && { echo "none-heterogeneous-in-PATH"; return 0; }
  echo "ERROR: PEER_REVIEW_MODE=cross 下未找到与当前宿主 (${host_gen}, family=${host_vendor}) 跨模型家族异构的已安装验图 CLI！请安装/配置另一家族模型或切换为 PEER_REVIEW_MODE=self。" >&2
  return 2
}

require_clean_tracked_tree() {
  local dirty
  dirty="$(git -c core.quotepath=false status --porcelain --untracked-files=normal | awk 'substr($0, 4) !~ /^\.wt-meta(\/|$)/ {print}')"
  if [[ -n "$dirty" ]]; then
    echo "ERROR: 当前发版 Workspace 存在未提交改动，请先提交后再执行发版门禁：" >&2
    echo "$dirty" >&2
    exit 1
  fi
}

require_release_branch() {
  local expected_tag="$1"
  local cur_branch
  cur_branch="$(git symbolic-ref --quiet --short HEAD 2>/dev/null || echo detached)"
  if [[ "$cur_branch" != "release/${expected_tag}" ]]; then
    echo "ERROR: 严禁在主干或普通分支 (${cur_branch}) 直接执行发版硬化！必须先在 Orca 新建绑定分支 release/${expected_tag} 的瞬态 Workspace。" >&2
    exit 1
  fi
}

ensure_safe_qa_dir() {
  local qdir="$1"
  ensure_safe_state_path "${qdir}/evidence"
  if [[ -d "$qdir" ]]; then
    local qsym
    qsym="$(find "$qdir" -mindepth 1 -maxdepth 1 -type l -print -quit 2>/dev/null || true)"
    if [[ -n "$qsym" ]]; then
      echo "ERROR: 拒绝访问包含符号链接的发版状态目录: ${qdir} (发现软链接条目: ${qsym})" >&2
      exit 1
    fi
  fi
  if [[ -d "${qdir}/evidence" ]]; then
    local esym
    esym="$(find "${qdir}/evidence" -type l -print -quit 2>/dev/null || true)"
    if [[ -n "$esym" ]]; then
      echo "ERROR: 拒绝访问包含符号链接的实机证据目录: ${qdir}/evidence (发现软链接条目: ${esym})" >&2
      exit 1
    fi
  fi
}

validate_tag_and_qa_dir() {
  local raw_tag="$1"
  if [[ ! "$raw_tag" =~ ^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-(rc|alpha|beta)\.(0|[1-9][0-9]*))?$ ]]; then
    echo "ERROR: 版本标签 '${raw_tag}' 不符合严格 SemVer 规范（示例: v0.1.2 或 v1.2.0-rc.1）！" >&2
    exit 1
  fi
  QA_DIR="${REPO_ROOT}/.wt-meta/release-qa/${raw_tag}"
  ensure_safe_qa_dir "$QA_DIR"
  mkdir -p "${QA_DIR}/evidence"
}

agy_supports_effort_flag() {
  local mdl="${1:-}"
  case "$mdl" in
    *-none|*-minimal|*-low|*-medium|*-high|*-xhigh|*-max|*orchestrator*)
      return 1
      ;;
    *)
      return 0
      ;;
  esac
}

run_agy_with_effort_guard() {
  local mdl="$1"
  local eff="$2"
  local print_body="$3"
  shift 3
  local -a base_args=("$@")
  if ! agy_supports_effort_flag "$mdl" || [[ -z "$eff" ]]; then
    agy "${base_args[@]}" --print="$print_body" </dev/null
    return $?
  fi
  local err_tmp rc=0
  err_tmp="$(mktemp "${TMPDIR:-/tmp}/yh-agy-judge-err.XXXXXX")"
  agy "${base_args[@]}" --effort "$eff" --print="$print_body" </dev/null 2>"$err_tmp" || rc=$?
  if (( rc != 0 )) && grep -Eiq -e 'invalid model selection|--effort.*(not supported|invalid|unknown|allowed choices)|(unknown|invalid|unsupported).*--effort' "$err_tmp" 2>/dev/null; then
    if [[ "$eff" == "xhigh" || "$eff" == "max" ]]; then
      rc=0
      : > "$err_tmp"
      agy "${base_args[@]}" --effort "high" --print="$print_body" </dev/null 2>"$err_tmp" || rc=$?
    fi
    if (( rc != 0 )) && grep -Eiq -e 'invalid model selection|--effort.*(not supported|invalid|unknown|allowed choices)|(unknown|invalid|unsupported).*--effort' "$err_tmp" 2>/dev/null; then
      rm -f "$err_tmp"
      agy "${base_args[@]}" --print="$print_body" </dev/null
      return $?
    fi
  fi
  [[ -s "$err_tmp" ]] && cat "$err_tmp" >&2
  rm -f "$err_tmp"
  return "$rc"
}

run_claude_with_effort_guard() {
  local eff="$1"
  local prompt_file="$2"
  local instruction="$3"
  shift 3
  local -a base_args=("$@")
  if [[ -z "$eff" ]]; then
    env -u CLAUDECODE -u CLAUDE_CODE_EFFORT_LEVEL claude "${base_args[@]}" -- "$instruction" < "$prompt_file"
    return $?
  fi
  local err_tmp rc=0
  err_tmp="$(mktemp "${TMPDIR:-/tmp}/yh-claude-judge-err.XXXXXX")"
  env -u CLAUDECODE -u CLAUDE_CODE_EFFORT_LEVEL claude "${base_args[@]}" --effort "$eff" -- "$instruction" < "$prompt_file" 2>"$err_tmp" || rc=$?
  if (( rc != 0 )) && grep -Eiq -e '--effort.*(not supported|invalid|unknown|allowed choices)|(unknown|invalid|unsupported).*--effort' "$err_tmp" 2>/dev/null; then
    if [[ "$eff" == "xhigh" || "$eff" == "max" ]]; then
      rc=0
      : > "$err_tmp"
      env -u CLAUDECODE -u CLAUDE_CODE_EFFORT_LEVEL claude "${base_args[@]}" --effort "high" -- "$instruction" < "$prompt_file" 2>"$err_tmp" || rc=$?
    fi
    if (( rc != 0 )) && grep -Eiq -e '--effort.*(not supported|invalid|unknown|allowed choices)|(unknown|invalid|unsupported).*--effort' "$err_tmp" 2>/dev/null; then
      rm -f "$err_tmp"
      env -u CLAUDECODE -u CLAUDE_CODE_EFFORT_LEVEL claude "${base_args[@]}" -- "$instruction" < "$prompt_file"
      return $?
    fi
  fi
  [[ -s "$err_tmp" ]] && cat "$err_tmp" >&2
  rm -f "$err_tmp"
  return "$rc"
}

run_codex_with_effort_guard() {
  local eff="$1"
  local prompt_file="$2"
  shift 2
  local -a base_args=("$@")
  if [[ -z "$eff" ]]; then
    codex exec "${base_args[@]}" -- - < "$prompt_file"
    return $?
  fi
  local err_tmp rc=0
  err_tmp="$(mktemp "${TMPDIR:-/tmp}/yh-codex-judge-err.XXXXXX")"
  codex exec "${base_args[@]}" -c "model_reasoning_effort=\"${eff}\"" -- - < "$prompt_file" 2>"$err_tmp" || rc=$?
  if (( rc != 0 )) && grep -Eiq -e 'model_reasoning_effort|reasoning[._-]effort|(unsupported|invalid|unknown)[[:space:]]+(value|variant|effort)|unknown variant' "$err_tmp" 2>/dev/null; then
    if [[ "$eff" == "xhigh" || "$eff" == "max" ]]; then
      rc=0
      : > "$err_tmp"
      codex exec "${base_args[@]}" -c 'model_reasoning_effort="high"' -- - < "$prompt_file" 2>"$err_tmp" || rc=$?
    fi
    if (( rc != 0 )) && grep -Eiq -e 'model_reasoning_effort|reasoning[._-]effort|(unsupported|invalid|unknown)[[:space:]]+(value|variant|effort)|unknown variant' "$err_tmp" 2>/dev/null; then
      rm -f "$err_tmp"
      codex exec "${base_args[@]}" -- - < "$prompt_file"
      return $?
    fi
  fi
  [[ -s "$err_tmp" ]] && cat "$err_tmp" >&2
  rm -f "$err_tmp"
  return "$rc"
}

invoke_qa_judge_family() {
  local family="$1"
  local prompt_file="$2"
  local img_list="$3"
  local resolved_model="${4:-}"
  local mapped_effort="${5:-high}"
  local help_out img_line
  case "$family" in
    agy)
      local prompt_dir prompt_bytes agy_print_arg
      prompt_dir="$(cd "$(dirname "$prompt_file")" && pwd)"
      local -a agy_args=(--sandbox --disable-slash-commands --add-dir "$REPO_ROOT")
      if [[ "$prompt_dir" != "$REPO_ROOT" && "$prompt_dir" != "$REPO_ROOT/"* ]]; then
        agy_args+=(--add-dir "$prompt_dir")
      fi
      [[ -n "$resolved_model" ]] && agy_args+=(--model "$resolved_model")
      prompt_bytes="$(wc -c < "$prompt_file" | tr -d '[:space:]')"
      if [[ "${prompt_bytes:-0}" =~ ^[0-9]+$ ]] && (( prompt_bytes <= 100000 )); then
        agy_print_arg="$(printf '%s

请务必使用只读文件查看工具逐一读取核验上方验收矩阵中列出的本地实机截图（PNG）与遥测证据文件，严禁跳过看图；核验完毕后在最后一行单独输出 VERDICT: APPROVED 或 VERDICT: CHANGES_REQUESTED。' "$(cat "$prompt_file")")"
      else
        agy_print_arg="你是独立无状态只读多模态发版质量终审官（严禁修改任何文件）。请完整读取本地验收矩阵输入文件 ${prompt_file}，并逐一查看核验其中列出的全部本地实机截图（PNG）与遥测证据文件，最后一行单独输出 VERDICT: APPROVED 或 VERDICT: CHANGES_REQUESTED。"
      fi
      run_agy_with_effort_guard "$resolved_model" "$mapped_effort" "$agy_print_arg" "${agy_args[@]}"
      ;;
    claude)
      local -a claude_args=(-p)
      [[ -n "$resolved_model" ]] && claude_args+=(--model "$resolved_model")
      help_out="$(env -u CLAUDECODE -u CLAUDE_CODE_EFFORT_LEVEL claude --help 2>&1 || true)"
      [[ "$help_out" == *"--no-session-persistence"* ]] && claude_args+=(--no-session-persistence)
      [[ "$help_out" == *"--disable-slash-commands"* ]] && claude_args+=(--disable-slash-commands)
      [[ "$help_out" == *"--permission-mode"* ]] && claude_args+=(--permission-mode plan)
      [[ "$help_out" == *"--tools"* ]] && claude_args+=(--tools "Read,Glob,Grep")
      [[ "$help_out" == *"--disallowedTools"* ]] && claude_args+=(--disallowedTools "Bash,Edit,Write,NotebookEdit,WebFetch")
      local claude_eff=""
      [[ -n "$mapped_effort" && "$help_out" == *"--effort"* ]] && claude_eff="$mapped_effort"
      if [[ "$help_out" == *"--allowedTools"* ]]; then
        claude_args+=(--allowedTools "Read,Glob,Grep")
        run_claude_with_effort_guard "$claude_eff" "$prompt_file" "请严格审阅标准输入中的发版验收矩阵并读取列出的本地实机截图与回执文件，最后一行单独输出 VERDICT: APPROVED 或 VERDICT: CHANGES_REQUESTED" "${claude_args[@]}"
      else
        run_claude_with_effort_guard "$claude_eff" "$prompt_file" "请严格审阅标准输入中的发版验收矩阵与证据摘要，最后一行单独输出 VERDICT: APPROVED 或 VERDICT: CHANGES_REQUESTED" "${claude_args[@]}"
      fi
      ;;
    codex)
      local -a codex_args=(--ephemeral --sandbox read-only)
      [[ -n "$resolved_model" ]] && codex_args+=(-m "$resolved_model")
      help_out="$(codex exec --help 2>&1 || true)"
      if [[ -n "$img_list" ]] && [[ "$help_out" == *"--image"* ]]; then
        while IFS= read -r img_line; do
          [[ -n "$img_line" ]] && codex_args+=(--image "$img_line")
        done <<< "$img_list"
      fi
      run_codex_with_effort_guard "$mapped_effort" "$prompt_file" "${codex_args[@]}"
      ;;
    opencode)
      local -a oc_args=(--archived)
      help_out="$(opencode run --help 2>&1 || true)"
      [[ "$help_out" == *"--agent"* ]] && oc_args+=(--agent plan)
      if [[ -n "$resolved_model" ]]; then
        local oc_model_arg="$resolved_model"
        if [[ "$oc_model_arg" != *"#"* ]] && [[ "${PEER_OPENCODE_EFFORT_VARIANT:-1}" != "0" ]] && [[ -n "$mapped_effort" ]]; then
          oc_model_arg="${oc_model_arg}#${mapped_effort}"
        fi
        oc_args+=(--model "$oc_model_arg")
      fi
      local -a oc_file_args=(--file "$prompt_file")
      if [[ -n "$img_list" ]]; then
        local oc_cnt=0
        while IFS= read -r img_line; do
          if [[ -n "$img_line" ]] && (( oc_cnt < 10 )); then
            oc_file_args+=(--file "$img_line")
            oc_cnt=$(( oc_cnt + 1 ))
          fi
        done <<< "$img_list"
      fi
      opencode run "${oc_args[@]}" "请严格核查附件中的发版实机一图一测验收账本与截图，最后一行单独输出 VERDICT: APPROVED 或 VERDICT: CHANGES_REQUESTED" "${oc_file_args[@]}" </dev/null
      ;;
    *)
      return 1
      ;;
  esac
}

is_unreplaced_initializer_placeholder() {
  local v="$1"
  [[ "$v" == "<Initializer Agent "* ]] && [[ "$v" == *">" ]] && [[ "${v:1:${#v}-2}" != *"<"* ]] && [[ "${v:1:${#v}-2}" != *">"* ]] && [[ "$v" != *$'\n'* ]]
}

cmd_has_executable_tokens() {
  python3 -c "
import re, sys
dlr, bt = chr(36), chr(96)
redir_re = re.compile(r'^(?:&>>|&>|(?:[0-9]+|\{[A-Za-z_][A-Za-z0-9_]*\})?(?:<<-|<<<|<<|<>|<&|>>|>&|>\||<|>))')
assign_re = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*(?:\[[^\n\r\]]+\])?\+?=')

def fold_cmd(cmd):
    out, q, i, n = [], '', 0, len(cmd)
    while i < n:
        ch = cmd[i]
        if q == \"'\":
            out.append(ch)
            if ch == \"'\":
                q = ''
            i += 1
            continue
        if q == '\"':
            if ch == '\\\\':
                if i + 1 < n and cmd[i + 1] == '\\n':
                    i += 2
                    continue
                if i + 2 < n and cmd[i + 1] == '\\r' and cmd[i + 2] == '\\n':
                    i += 3
                    continue
                if i + 1 < n:
                    out.extend((ch, cmd[i + 1]))
                    i += 2
                    continue
            out.append(ch)
            if ch == '\"':
                q = ''
            i += 1
            continue
        if ch == '\\\\':
            if i + 1 < n and cmd[i + 1] == '\\n':
                i += 2
                continue
            if i + 2 < n and cmd[i + 1] == '\\r' and cmd[i + 2] == '\\n':
                i += 3
                continue
            if i + 1 < n:
                out.extend((ch, cmd[i + 1]))
                i += 2
                continue
        if ch in (\"'\", '\"'):
            q = ch
            out.append(ch)
            i += 1
            continue
        if ch == '#' and (not out or out[-1] in ' \\t\\n\\r;&|()'):
            while i < n and cmd[i] != '\\n':
                i += 1
            continue
        out.append(ch)
        i += 1
    return ''.join(out)

def skip_cmd_subst(s, start_i):
    i, n, depth, q = start_i + 2, len(s), 1, ''
    cs_op, ar_op = dlr + '(', dlr + '(('
    while i < n and depth > 0:
        ch = s[i]
        if q == \"'\":
            if ch == \"'\":
                q = ''
            i += 1
            continue
        if q == '\"':
            if ch == '\\\\' and i + 1 < n:
                i += 2
                continue
            if s.startswith(cs_op, i) and not s.startswith(ar_op, i):
                i = skip_cmd_subst(s, i)
                continue
            if ch == '\"':
                q = ''
            i += 1
            continue
        if ch == '\\\\' and i + 1 < n:
            i += 2
            continue
        if ch in (\"'\", '\"'):
            q = ch
            i += 1
            continue
        if ch == '#' and (i == 0 or s[i - 1] in ' \\t\\n;&|('):
            while i < n and s[i] != '\\n':
                i += 1
            continue
        if s.startswith(cs_op, i) and not s.startswith(ar_op, i):
            i = skip_cmd_subst(s, i)
            continue
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
        i += 1
    return i

def find_hds(ln):
    hds, q, ad, i, n = [], '', 0, 0, len(ln)
    while i < n:
        ch = ln[i]
        if q == \"'\":
            if ch == \"'\":
                q = ''
            i += 1
            continue
        if q == '\"':
            if ch == '\\\\' and i + 1 < n:
                i += 2
                continue
            if ch == '\"':
                q = ''
            i += 1
            continue
        if ch == '\\\\' and i + 1 < n:
            i += 2
            continue
        if ch in (\"'\", '\"'):
            q = ch
            i += 1
            continue
        if ch == '#' and (i == 0 or ln[i - 1] in ' \\t;&|()'):
            break
        if ln[i : i + 2] == '((':
            ad += 1
            i += 2
            continue
        if ad > 0 and ln[i : i + 2] == '))':
            ad -= 1
            i += 2
            continue
        if ad == 0 and ln[i : i + 2] == '<<':
            if (i > 0 and ln[i - 1] == '<') or (i + 2 < n and ln[i + 2] == '<'):
                while i < n and ln[i] == '<':
                    i += 1
                continue
            j = i + 2
            st = False
            if j < n and ln[j] == '-':
                st = True
                j += 1
            while j < n and ln[j] in ' \\t':
                j += 1
            dc, dq = [], ''
            while j < n:
                c = ln[j]
                if dq == \"'\":
                    if c == \"'\":
                        dq = ''
                    else:
                        dc.append(c)
                    j += 1
                    continue
                if dq == '\"':
                    if c == '\"':
                        dq = ''
                        j += 1
                        continue
                    if c == '\\\\' and j + 1 < n and ln[j + 1] in ('\"', '\\\\', dlr, bt):
                        dc.append(ln[j + 1])
                        j += 2
                        continue
                    dc.append(c)
                    j += 1
                    continue
                if c in ' \\t\\r;&|()<>':
                    break
                if c in (\"'\", '\"'):
                    dq = c
                    j += 1
                    continue
                if c == '\\\\' and j + 1 < n:
                    dc.append(ln[j + 1])
                    j += 2
                    continue
                dc.append(c)
                j += 1
            if dc and dq == '':
                hds.append((st, ''.join(dc)))
            i = j
            continue
        i += 1
    return hds

def strip_hds(sc):
    kept, q, hq = [], '', []
    for ln in sc.split('\\n'):
        if hq:
            st, hd = hq[0]
            chk = ln.lstrip('\\t') if st else ln
            if chk.rstrip('\\r') == hd:
                hq.pop(0)
            continue
        wq, i, n = bool(q), 0, len(ln)
        while i < n:
            c = ln[i]
            if q == \"'\":
                if c == \"'\":
                    q = ''
                i += 1
                continue
            if q == '\"':
                if c == '\\\\' and i + 1 < n:
                    i += 2
                    continue
                if c == '\"':
                    q = ''
                i += 1
                continue
            if c == '\\\\' and i + 1 < n:
                i += 2
                continue
            if c in (\"'\", '\"'):
                q = c
                i += 1
                continue
            if c == '#' and (i == 0 or ln[i - 1] in ' \\t;&|()'):
                break
            i += 1
        kept.append(ln)
        if not wq and q == '':
            hq.extend(find_hds(ln))
    return '\\n'.join(kept)

def consume_word(s, start_i):
    n, i, chars, had_q = len(s), start_i, [], False
    cs_open, arith_open, param_open, ansi_q = dlr + '(', dlr + '((', dlr + '{', dlr + \"'\"
    while i < n:
        ch = s[i]
        if ch in ' \\t\\r\\n;&|()<>':
            break
        if ch == \"'\":
            had_q = True
            i += 1
            while i < n and s[i] != \"'\":
                chars.append(s[i])
                i += 1
            if i < n:
                i += 1
            continue
        if ch == '\"':
            had_q = True
            i += 1
            while i < n and s[i] != '\"':
                if s[i] == '\\\\' and i + 1 < n:
                    if s[i + 1] in ('\"', '\\\\', dlr, bt):
                        chars.append(s[i + 1])
                    else:
                        chars.extend((s[i], s[i + 1]))
                    i += 2
                    continue
                if s.startswith(cs_open, i) and not s.startswith(arith_open, i):
                    i = skip_cmd_subst(s, i)
                    chars.append('__SUBST__')
                    continue
                chars.append(s[i])
                i += 1
            if i < n:
                i += 1
            continue
        if s.startswith(ansi_q, i):
            had_q = True
            i += 2
            while i < n and s[i] != \"'\":
                if s[i] == '\\\\' and i + 1 < n:
                    chars.append(s[i + 1])
                    i += 2
                    continue
                chars.append(s[i])
                i += 1
            if i < n:
                i += 1
            continue
        if s.startswith(cs_open, i) and not s.startswith(arith_open, i):
            i = skip_cmd_subst(s, i)
            chars.append('__SUBST__')
            continue
        if s.startswith(param_open, i):
            db, j, bq = 1, i + 2, ''
            while j < n and db > 0:
                bc = s[j]
                if bq == \"'\":
                    if bc == \"'\":
                        bq = ''
                    j += 1
                    continue
                if bq == '\"':
                    if bc == '\\\\' and j + 1 < n:
                        j += 2
                        continue
                    if bc == '\"':
                        bq = ''
                    j += 1
                    continue
                if bc == '\\\\' and j + 1 < n:
                    j += 2
                    continue
                if bc in (\"'\", '\"'):
                    bq = bc
                elif bc == '{':
                    db += 1
                elif bc == '}':
                    db -= 1
                j += 1
            chars.append(s[i:j])
            i = j
            continue
        if ch == bt:
            j = i + 1
            while j < n and s[j] != bt:
                if s[j] == '\\\\' and j + 1 < n:
                    j += 2
                    continue
                j += 1
            chars.append('__SUBST__')
            i = j + 1 if j < n else n
            continue
        if ch == '\\\\' and i + 1 < n:
            had_q = True
            chars.append(s[i + 1])
            i += 2
            continue
        chars.append(ch)
        i += 1
    return i, ''.join(chars), had_q

def skip_parens(s, oi):
    i, n, dp, q = oi + 1, len(s), 1, ''
    cs_op, ar_op, aq = dlr + '(', dlr + '((', dlr + \"'\"
    while i < n and dp > 0:
        c = s[i]
        if q == \"'\":
            if c == \"'\":
                q = ''
            i += 1
            continue
        if q == '\"':
            if c == '\\\\' and i + 1 < n:
                i += 2
                continue
            if s.startswith(cs_op, i) and not s.startswith(ar_op, i):
                i = skip_cmd_subst(s, i)
                continue
            if c == '\"':
                q = ''
            i += 1
            continue
        if s.startswith(aq, i):
            i += 2
            while i < n and s[i] != \"'\":
                i += 2 if (s[i] == '\\\\' and i + 1 < n) else 1
            if i < n:
                i += 1
            continue
        if c == '\\\\' and i + 1 < n:
            i += 2
            continue
        if c in (\"'\", '\"'):
            q = c
            i += 1
            continue
        if c == '#' and (i == 0 or s[i - 1] in ' \\t\\r\\n;&|()'):
            while i < n and s[i] != '\\n':
                i += 1
            continue
        if c == '(':
            dp += 1
        elif c == ')':
            dp -= 1
        i += 1
    return i

def skip_func_body(s, pos):
    n, i = len(s), pos
    while i < n:
        while i < n and s[i] in ' \\t\\r\\n':
            i += 1
        if i < n and s[i] == '#':
            while i < n and s[i] != '\\n':
                i += 1
            continue
        break
    if i >= n:
        return None
    if s[i] == '(':
        ei = skip_parens(s, i)
    elif s[i] == '{' and (i + 1 >= n or s[i + 1] in ' \\t\\r\\n;'):
        dp, j = 1, i + 1
        while j < n and dp > 0:
            c = s[j]
            if c in ' \\t\\r\\n;&|':
                j += 1
                continue
            if c == '(':
                j = skip_parens(s, j)
                continue
            if c == ')':
                j += 1
                continue
            if c == '#':
                while j < n and s[j] != '\\n':
                    j += 1
                continue
            mr = redir_re.match(s[j:])
            if mr:
                j += mr.end()
                while j < n and s[j] in ' \\t':
                    j += 1
                if j < n and s[j] not in '\\r\\n;&|()':
                    j, _, _ = consume_word(s, j)
                continue
            nj, wt, hq = consume_word(s, j)
            if nj <= j:
                j += 1
                continue
            if not hq and wt == '{':
                dp += 1
            elif not hq and wt == '}':
                dp -= 1
            j = nj
        ei = j
    elif s.startswith('[[', i) and (i + 2 >= n or s[i + 2] in ' \\t\\r\\n'):
        j = i + 2
        while j < n:
            if s[j] in ' \\t\\r\\n':
                j += 1
                continue
            nj, wt, hq = consume_word(s, j)
            if nj <= j:
                j += 1
                continue
            j = nj
            if not hq and wt == ']]':
                break
        ei = j
    else:
        return None
    while ei < n:
        while ei < n and s[ei] in ' \\t':
            ei += 1
        mtr = redir_re.match(s[ei:])
        if not mtr:
            break
        ei += mtr.end()
        while ei < n and s[ei] in ' \\t':
            ei += 1
        if ei < n and s[ei] not in '\\r\\n;&|()':
            ei, _, _ = consume_word(s, ei)
    return ei

def try_skip_assign(s, pos):
    n = len(s)
    mid = re.match(r'^[A-Za-z_][A-Za-z0-9_]*', s[pos:])
    if not mid:
        return None
    j = pos + mid.end()
    if j < n and s[j] == '[':
        db, q = 1, ''
        j += 1
        while j < n and db > 0:
            c = s[j]
            if q == \"'\":
                if c == \"'\":
                    q = ''
                j += 1
                continue
            if q == '\"':
                if c == '\\\\' and j + 1 < n:
                    j += 2
                    continue
                if c == '\"':
                    q = ''
                j += 1
                continue
            if c == '\\\\' and j + 1 < n:
                j += 2
                continue
            if c in (\"'\", '\"'):
                q = c
                j += 1
                continue
            if c in '\\r\\n':
                return None
            if c == '[':
                db += 1
            elif c == ']':
                db -= 1
            j += 1
        if db != 0:
            return None
    if j < n and s[j] == '+':
        j += 1
    if j >= n or s[j] != '=':
        return None
    j += 1
    if j < n and s[j] == '(':
        return skip_parens(s, j)
    if j < n and s[j] not in ' \\t\\r\\n;&|()<>':
        ew, _, _ = consume_word(s, j)
        return ew
    return j

folded = fold_cmd(sys.argv[1])
if not folded.strip():
    sys.exit(1)
s = strip_hds(folded)
i, n, found, at_cs, in_tp = 0, len(s), False, True, False
while i < n:
    ch = s[i]
    if ch in ' \\t\\r':
        i += 1
        continue
    if ch in '\\n;()':
        at_cs, in_tp = True, False
        i += 1
        continue
    if ch == '|':
        at_cs, in_tp = True, False
        i += 2 if (i + 1 < n and s[i + 1] in '|&') else 1
        continue
    if ch == '&' and not (i + 1 < n and s[i + 1] == '>'):
        at_cs, in_tp = True, False
        i += 2 if (i + 1 < n and s[i + 1] == '&') else 1
        continue
    if ch == '#':
        while i < n and s[i] != '\\n':
            i += 1
        continue
    if s.startswith('((', i):
        found = True
        break
    mr = redir_re.match(s[i:])
    if mr:
        i += mr.end()
        while i < n and s[i] in ' \\t':
            i += 1
        if i < n and s[i] not in '\\r\\n;&|()':
            i, _, _ = consume_word(s, i)
        continue
    if at_cs:
        ae = try_skip_assign(s, i)
        if ae is not None:
            i = ae
            continue
    ni, wt, hq = consume_word(s, i)
    if ni <= i:
        i += 1
        continue
    raw_sp = s[i:ni]
    i = ni
    if not hq and wt in ('{', '}', '!'):
        at_cs, in_tp = True, False
        continue
    if not hq and at_cs and wt == 'time':
        in_tp = True
        continue
    if in_tp and not hq and wt in ('-p', '--'):
        if wt == '--':
            in_tp = False
        continue
    in_tp = False
    if not hq and at_cs and wt == 'function':
        k = i
        while k < n and s[k] in ' \\t':
            k += 1
        fe, fn, fq = consume_word(s, k)
        if fe > k and not fq and fn not in ('{', '}', '(', ')', ';'):
            k = fe
            while k < n and s[k] in ' \\t':
                k += 1
            if s.startswith('()', k):
                k += 2
            elif k < n and s[k] == '(':
                pk = k + 1
                while pk < n and s[pk] in ' \\t':
                    pk += 1
                if pk < n and s[pk] == ')':
                    k = pk + 1
            fbe = skip_func_body(s, k)
            if fbe is not None:
                i, at_cs = fbe, True
                continue
        break
    if not hq and at_cs and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]*', wt):
        k = i
        while k < n and s[k] in ' \\t':
            k += 1
        if k < n and s[k] == '(':
            pk = k + 1
            while pk < n and s[pk] in ' \\t':
                pk += 1
            if pk < n and s[pk] == ')':
                fbe = skip_func_body(s, pk + 1)
                if fbe is not None:
                    i, at_cs = fbe, True
                    continue
    if at_cs and assign_re.match(raw_sp):
        continue
    found = True
    break
sys.exit(0 if found else 1)
" "$1"
}

run_heterogeneous_judge() {
  local prompt_file="$1"
  local output_file="$2"
  local img_csv="$3"
  local profile="${4:-STANDARD}"
  validate_reviewer_settings || exit 1
  local mode host_gen raw_effort res_model res_effort eff_banner chosen_cli pre_fp post_fp
  local active_cmd="${PEER_REVIEW_CMD:-$DEFAULT_PEER_CMD}"
  local cli_rc=0 sel_rc=0
  mode="$(resolve_peer_review_mode)"
  host_gen="$(detect_host_generator)"
  raw_effort="$(resolve_profile_raw_effort "$profile")"
  rm -f "$output_file"

  if [[ -n "$active_cmd" ]] && ! is_unreplaced_initializer_placeholder "$active_cmd"; then
    if ! cmd_has_executable_tokens "$active_cmd"; then
      echo "ERROR: PEER_REVIEW_CMD / DEFAULT_PEER_CMD 不能仅包含空白字符或纯注释！" >&2
      exit 1
    fi
    local cmd_head="${active_cmd%% *}"
    cmd_head="${cmd_head##*/}"
    case "$cmd_head" in
      gemin[i])
        echo "ERROR: 旧版 ${cmd_head} CLI 已退役！请改用 agy（Antigravity CLI），或清空 PEER_REVIEW_CMD / DEFAULT_PEER_CMD 交由 v2.4 自动路由。" >&2
        exit 1
        ;;
    esac
    local host_vendor cmd_vendor="" inline_mdl=""
    host_vendor="$(detect_host_vendor_family "$host_gen")"
    if is_supported_peer_cli "$active_cmd"; then
      cmd_vendor="$(resolve_cli_vendor_family "$active_cmd" "$profile")"
    elif is_supported_peer_cli "$cmd_head"; then
      inline_mdl="$(extract_inline_cmd_model "$active_cmd")"
      if [[ -n "$inline_mdl" ]]; then
        cmd_vendor="$(infer_model_vendor_family "$inline_mdl")"
      else
        cmd_vendor="$(resolve_cli_vendor_family "$cmd_head" "$profile")"
      fi
    fi
    if [[ "$mode" == "cross" ]] && { { [[ "$host_gen" != "unknown" ]] && [[ "$cmd_head" == "$host_gen" ]]; } || { [[ "$host_vendor" != "unknown" ]] && [[ -n "$cmd_vendor" ]] && [[ "$cmd_vendor" != "unknown" ]] && [[ "$cmd_vendor" == "$host_vendor" ]]; }; }; then
      if [[ -n "${PEER_REVIEW_CMD:-}" ]]; then
        echo "ERROR: PEER_REVIEW_MODE=cross 要求跨模型家族异构多模态验图，但 PEER_REVIEW_CMD (${active_cmd}) 与当前宿主 (${host_gen}, family=${host_vendor}) 同源！" >&2
        exit 2
      fi
      echo "[Peer Review] DEFAULT_PEER_CMD (${cmd_head}) 与当前宿主 (${host_gen}) 同源，自动切换至 cross 异构路由..." >&2
    elif [[ "$mode" == "cross" ]] && [[ -z "${PEER_REVIEW_CMD:-}" ]] && { [[ "$host_gen" == "unknown" ]] || [[ "$host_vendor" == "unknown" ]] || [[ -z "$cmd_vendor" ]] || [[ "$cmd_vendor" == "unknown" ]]; }; then
      echo "[Peer Review] 跳过未经跨家族异构证明的 DEFAULT_PEER_CMD (${cmd_head})，转交 cross 严格校验..." >&2
    else
      pre_fp="$(snapshot_worktree_fingerprint "$output_file")" || { rm -f "$output_file"; echo "ERROR [硬熔断 exit=42]: 工作区只读指纹采样失败！" >&2; orca_checkpoint "in-review" "工作区只读指纹采样异常硬熔断，等待人类核查" "--unread"; exit 42; }
      if is_supported_peer_cli "$active_cmd"; then
        if ! command -v "$active_cmd" >/dev/null 2>&1; then
          echo "ERROR: 指定的验图 CLI (${active_cmd}) 未在 PATH 中安装！" >&2
          exit 2
        fi
        res_model="$(resolve_model_for_cli "$active_cmd" "$profile")"
        res_effort="$(map_effort_for_cli "$active_cmd" "$raw_effort")"
        eff_banner="$(format_effective_effort_for_banner "$active_cmd" "$res_model" "$res_effort")"
        echo "[Peer Review] mode=${mode} | host=${host_gen} | reviewer=${active_cmd} | profile=${profile} | model=${res_model:-cli-default} | effort=${eff_banner}" >&2
        invoke_qa_judge_family "$active_cmd" "$prompt_file" "$img_csv" "$res_model" "$res_effort" | tee "$output_file" || cli_rc=$?
      else
        echo "[Peer Review] mode=${mode} | host=${host_gen} | reviewer=custom-cmd | profile=${profile} | model=${PEER_MODEL:-custom} | effort=${raw_effort}" >&2
        ( eval "$active_cmd" ) < "$prompt_file" | tee "$output_file" || cli_rc=$?
      fi
      post_fp="$(snapshot_worktree_fingerprint "$output_file")" || { rm -f "$output_file"; echo "ERROR [硬熔断 exit=42]: 工作区只读指纹采样失败！" >&2; orca_checkpoint "in-review" "工作区只读指纹采样异常硬熔断，等待人类核查" "--unread"; exit 42; }
      if [[ "$pre_fp" != "$post_fp" ]]; then
        rm -f "$output_file"
        echo "ERROR [硬熔断 exit=42]: 只读验图红线违规！验图子进程擅自修改了工作区文件、未跟踪文件或发版印章，严禁自动重跑覆盖现场，请人工核查以下变更：" >&2
        GIT_CONFIG_NOSYSTEM=1 git -c core.fsmonitor=false -c core.hooksPath=/dev/null -c core.quotepath=false status --short >&2 || true
        orca_checkpoint "in-review" "只读验图红线违规硬熔断，等待人类核查" "--unread"
        exit 42
      fi
      if (( cli_rc != 0 )); then
        echo "ERROR: 多模态验图 CLI 异常退出 (exit=${cli_rc})，本轮不扣减自愈轮次，可直接重跑！" >&2
        exit 3
      fi
      return 0
    fi
  fi

  chosen_cli="$(select_peer_cli_candidate "$mode" "$host_gen" "0" "$profile")" || sel_rc=$?
  if (( sel_rc != 0 )); then
    exit "$sel_rc"
  fi
  res_model="$(resolve_model_for_cli "$chosen_cli" "$profile")"
  res_effort="$(map_effort_for_cli "$chosen_cli" "$raw_effort")"
  eff_banner="$(format_effective_effort_for_banner "$chosen_cli" "$res_model" "$res_effort")"
  echo "[Peer Review] mode=${mode} | host=${host_gen} | reviewer=${chosen_cli} | profile=${profile} | model=${res_model:-cli-default} | effort=${eff_banner}" >&2
  pre_fp="$(snapshot_worktree_fingerprint "$output_file")" || { rm -f "$output_file"; echo "ERROR [硬熔断 exit=42]: 工作区只读指纹采样失败！" >&2; orca_checkpoint "in-review" "工作区只读指纹采样异常硬熔断，等待人类核查" "--unread"; exit 42; }
  invoke_qa_judge_family "$chosen_cli" "$prompt_file" "$img_csv" "$res_model" "$res_effort" | tee "$output_file" || cli_rc=$?
  post_fp="$(snapshot_worktree_fingerprint "$output_file")" || { rm -f "$output_file"; echo "ERROR [硬熔断 exit=42]: 工作区只读指纹采样失败！" >&2; orca_checkpoint "in-review" "工作区只读指纹采样异常硬熔断，等待人类核查" "--unread"; exit 42; }
  if [[ "$pre_fp" != "$post_fp" ]]; then
    rm -f "$output_file"
    echo "ERROR [硬熔断 exit=42]: 只读验图红线违规！验图子进程 (${chosen_cli}) 擅自修改了工作区文件、未跟踪文件或发版印章，严禁自动重跑覆盖现场，请人工核查以下变更：" >&2
    GIT_CONFIG_NOSYSTEM=1 git -c core.fsmonitor=false -c core.hooksPath=/dev/null -c core.quotepath=false status --short >&2 || true
    orca_checkpoint "in-review" "只读验图红线违规硬熔断，等待人类核查" "--unread"
    exit 42
  fi
  if (( cli_rc != 0 )); then
    echo "ERROR: 多模态验图 CLI (${chosen_cli}) 异常退出 (exit=${cli_rc})，本轮不扣减自愈轮次！" >&2
    exit 3
  fi
  return 0
}

if [[ "$SUBCMD" != "help" && "$SUBCMD" != "-h" && "$SUBCMD" != "--help" ]]; then
  validate_reviewer_settings || exit 1
fi

compute_qa_matrix_seal() {
  local qa_d="$1"
  python3 -c '
import hashlib, json, os, stat, sys
qd = sys.argv[1]
h = hashlib.sha256()
for fn in ("scope.json", "build.json", "matrix.json"):
    p = os.path.join(qd, fn)
    if os.path.lexists(p):
        st = os.lstat(p).st_mode
        if not stat.S_ISREG(st):
            sys.exit(1)
        with open(p, "rb") as fh:
            h.update(fn.encode("utf-8") + b"\0" + fh.read() + b"\0")
ev_d = os.path.join(qd, "evidence")
if os.path.lexists(ev_d):
    if os.path.islink(ev_d) or not os.path.isdir(ev_d):
        sys.exit(1)
    for wroot, wdirs, wfiles in os.walk(ev_d, topdown=True, followlinks=False):
        wdirs.sort()
        for d in wdirs:
            if os.path.islink(os.path.join(wroot, d)):
                sys.exit(1)
        rel_d = os.path.relpath(wroot, ev_d).replace("\\", "/")
        if rel_d != ".":
            h.update(b"evdir:" + rel_d.encode("utf-8") + b"\0")
        for fn in sorted(wfiles):
            ep = os.path.join(wroot, fn)
            if not stat.S_ISREG(os.lstat(ep).st_mode):
                sys.exit(1)
            rel_ep = os.path.relpath(ep, ev_d).replace("\\", "/")
            with open(ep, "rb") as ef:
                h.update(b"ev:" + rel_ep.encode("utf-8") + b"\0" + ef.read() + b"\0")
dmg_p = os.path.join(qd, "dmg-verified.json")
if os.path.lexists(dmg_p):
    if not stat.S_ISREG(os.lstat(dmg_p).st_mode):
        sys.exit(1)
    try:
        d_obj = json.load(open(dmg_p, "r", encoding="utf-8"))
        if not isinstance(d_obj, dict):
            sys.exit(1)
        if isinstance(d_obj.get("local_qa_artifacts"), list):
            lqa = d_obj["local_qa_artifacts"]
        elif isinstance(d_obj.get("artifacts"), list):
            lqa = d_obj["artifacts"]
        elif d_obj.get("artifact_role", "local_qa") == "local_qa" and d_obj.get("dmg_filename"):
            lqa = [d_obj]
        else:
            lqa = []
        pairs = sorted((str(x.get("dmg_filename", "")), str(x.get("sha256", "")).lower()) for x in lqa if isinstance(x, dict) and x.get("dmg_filename"))
        for dfn, dsh in pairs:
            h.update(b"dmg_qa:" + dfn.encode("utf-8") + b"\0" + dsh.encode("utf-8") + b"\0")
    except Exception:
        sys.exit(1)
nd_p = os.path.join(qd, "LOCAL_DIST_ARTIFACTS.json")
if os.path.lexists(nd_p):
    if not stat.S_ISREG(os.lstat(nd_p).st_mode):
        sys.exit(1)
    try:
        n_obj = json.load(open(nd_p, "r", encoding="utf-8"))
        if not isinstance(n_obj, dict) or not isinstance(n_obj.get("artifacts"), list):
            sys.exit(1)
        npairs = sorted((str(x.get("filename", "")), str(x.get("sha256", "")).lower()) for x in n_obj["artifacts"] if isinstance(x, dict) and x.get("filename"))
        for nfn, nsh in npairs:
            h.update(b"nd_qa:" + nfn.encode("utf-8") + b"\0" + nsh.encode("utf-8") + b"\0")
    except Exception:
        sys.exit(1)
print(h.hexdigest())
' "$qa_d"
}

exact_token_file_matches() {
  local fp="$1"
  local expected_val="$2"
  [[ -n "$expected_val" && -f "$fp" && ! -L "$fp" ]] || return 1
  python3 -c '
import os, stat, sys
p, exp = sys.argv[1], sys.argv[2].encode("utf-8")
try:
    st = os.lstat(p)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
        sys.exit(1)
    raw = open(p, "rb").read()
except OSError:
    sys.exit(1)
sys.exit(0 if raw in (exp, exp + b"\n") else 1)
' "$fp" "$expected_val"
}

qa_approved_is_fresh() {
  local qa_d="$1"
  local expected_sha="$2"
  local cur_seal=""
  exact_token_file_matches "${qa_d}/EVIDENCE_VERIFIED" "$expected_sha" || return 1
  exact_token_file_matches "${qa_d}/QA_APPROVED" "$expected_sha" || return 1
  cur_seal="$(compute_qa_matrix_seal "$qa_d")" || return 1
  [[ -n "$cur_seal" ]] || return 1
  exact_token_file_matches "${qa_d}/EVIDENCE_SEAL" "$cur_seal" || return 1
  exact_token_file_matches "${qa_d}/QA_APPROVED_SEAL" "$cur_seal" || return 1
  return 0
}

qa_file_sha256() {
  python3 - "$1" <<'PY'
import hashlib, sys
with open(sys.argv[1], "rb") as fh:
    print(hashlib.sha256(fh.read()).hexdigest())
PY
}

qa_decision_cksum() {
  local qa_dir="$1"
  local dfile="${qa_dir}/human-decisions.md"
  if [[ -e "$dfile" || -L "$dfile" ]]; then
    ensure_safe_state_path "$dfile"
  fi
  if [[ -f "$dfile" ]] && [[ -s "$dfile" ]]; then
    qa_file_sha256 "$dfile"
  else
    echo ""
  fi
}

qa_reset_state_vars() {
  QA_ROUND=0
  QA_MAX_ROUNDS=3
  QA_HALTED_42=0
  PRE_EV_ROUND=0
  PRE_EV_VERDICT=""
  PRE_EV_SHA=""
  LAST_VERDICT=""
  LAST_SHA=""
  LAST_JUDGE_VERDICT=""
  LAST_JUDGE_SHA=""
  QA_APPROVED_DECISION_CKSUM=""
  QA_CONSUMED_DECISION_CKSUM=""
}

qa_write_state_file() {
  local sf="$1"
  ensure_safe_state_path "$sf"
  {
    printf 'QA_ROUND=%d\n' "${QA_ROUND:-0}"
    printf 'QA_MAX_ROUNDS=%d\n' "${QA_MAX_ROUNDS:-3}"
    printf 'QA_HALTED_42=%d\n' "${QA_HALTED_42:-0}"
    printf 'LAST_VERDICT=%q\n' "${LAST_VERDICT:-}"
    printf 'LAST_SHA=%q\n' "${LAST_SHA:-}"
    printf 'LAST_JUDGE_VERDICT=%q\n' "${LAST_JUDGE_VERDICT:-}"
    printf 'LAST_JUDGE_SHA=%q\n' "${LAST_JUDGE_SHA:-}"
    printf 'PRE_EV_ROUND=%d\n' "${PRE_EV_ROUND:-0}"
    printf 'PRE_EV_VERDICT=%q\n' "${PRE_EV_VERDICT:-}"
    printf 'PRE_EV_SHA=%q\n' "${PRE_EV_SHA:-}"
    printf 'QA_APPROVED_DECISION_CKSUM=%q\n' "${QA_APPROVED_DECISION_CKSUM:-}"
    printf 'QA_CONSUMED_DECISION_CKSUM=%q\n' "${QA_CONSUMED_DECISION_CKSUM:-}"
  } > "$sf"
}

qa_resolve_minor_ledger_base() {
  local gcommon=""
  gcommon="$(GIT_CONFIG_NOSYSTEM=1 git -C "$REPO_ROOT" rev-parse --git-common-dir 2>/dev/null || true)"
  if [[ -n "$gcommon" && "$gcommon" != /* ]]; then
    gcommon="${REPO_ROOT}/${gcommon}"
  fi
  if [[ -n "$gcommon" ]]; then
    local trimmed="${gcommon%/}"
    if [[ -L "$trimmed" ]]; then
      echo "ERROR: 拒绝访问符号链接 Git 公共目录: ${gcommon}" >&2
      return 1
    fi
    if [[ -d "$trimmed" ]]; then
      local canon_common=""
      canon_common="$(cd "$trimmed" 2>/dev/null && pwd -P || true)"
      if [[ -n "$canon_common" ]]; then
        printf '%s\n' "$canon_common"
        return 0
      fi
    fi
  fi
  printf '%s\n' "$REPO_ROOT"
}

qa_minor_ledger_run() {
  local mode="$1"
  local verdict_file="${2:-}"
  local branch_name="${3:-}"
  local head_sha="${4:-}"
  local round_tag="${5:-}"
  local ledger_base=""
  ledger_base="$(qa_resolve_minor_ledger_base)" || return 1
  local ledger_dir=""
  if [[ "$ledger_base" -ef "$REPO_ROOT" ]]; then
    ledger_dir="${ledger_base}/.wt-meta"
  else
    ledger_dir="${ledger_base}/yh-workflow"
  fi
  local ledger_file="${ledger_dir}/minor-ledger.md"
  local lock_file="${ledger_dir}/minor-ledger.lock"
  ensure_safe_state_path "$ledger_file" "$ledger_base"
  ensure_safe_state_path "$lock_file" "$ledger_base"
  local short_sha="${head_sha:0:7}"
  python3 - "$mode" "$ledger_base" "$ledger_dir" "$verdict_file" "$branch_name" "$short_sha" "$round_tag" <<'PY'
import errno, fcntl, os, re, stat, sys

mode, ledger_base, ledger_dir, verdict_file, branch_name, short_sha, round_tag = sys.argv[1:8]
ledger_file = os.path.join(ledger_dir, "minor-ledger.md")
lock_file = os.path.join(ledger_dir, "minor-ledger.lock")
HEADER = (
    "# Minor Review Ledger (Non-Blocking P2 / P3 — Batch Cleanup Backlog)\n"
    "\n"
    "<!-- Persistent Git-common-dir untracked backlog (survives linked worktree removal & isolated from .wt-meta fingerprints). Do NOT fix during PR landing. -->\n"
    "\n"
)
MINOR_LINE_RE = re.compile(r"^- \[P[23]\] \([^)]*\) (.+)$")
RAW_MINOR_RE = re.compile(r"^[ \t]*[-*][ \t]*\[([Pp][23])\][ \t]*(.+)$")
TRAILER_RE = re.compile(r"^(?:BLOCKER_COUNT|UNRESOLVED_COUNT|NEW_REGRESSIONS|ESCALATION_REASON|VERDICT):")

def fail_symlink(path, bad):
    sys.stderr.write("ERROR: 拒绝访问包含符号链接的状态路径: %s (发现软链接组件: %s)\n" % (path, bad))
    sys.exit(1)

def check_no_symlink_chain(target, stop_dir):
    cur = os.path.normpath(target)
    stop_norm = os.path.normpath(stop_dir)
    while cur and cur != "/" and cur != ".":
        if os.path.islink(cur):
            fail_symlink(target, cur)
        if cur == stop_norm:
            break
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent

def norm_body(text):
    return re.sub(r"[ \t]+", " ", text).strip()

def open_nofollow(path, flags, perm=0o644):
    of = flags | getattr(os, "O_NOFOLLOW", 0)
    try:
        return os.open(path, of, perm)
    except OSError as exc:
        if exc.errno in (errno.ELOOP, errno.EMLINK):
            fail_symlink(path, path)
        raise

check_no_symlink_chain(ledger_file, ledger_base)
check_no_symlink_chain(lock_file, ledger_base)

if mode == "tail":
    if not os.path.lexists(ledger_file):
        sys.exit(0)
    rfd = open_nofollow(ledger_file, os.O_RDONLY, 0o644)
    with os.fdopen(rfd, "r", encoding="utf-8", errors="replace") as rf:
        items = [ln.rstrip("\r\n") for ln in rf if MINOR_LINE_RE.match(ln.rstrip("\r\n"))]
    if items:
        print("\n".join(items[-40:]))
    sys.exit(0)

new_entries = []
if mode == "record" and verdict_file and os.path.isfile(verdict_file):
    in_minor = False
    with open(verdict_file, "r", encoding="utf-8", errors="replace") as vf:
        for raw_ln in vf:
            raw = raw_ln.rstrip("\r\n")
            u = raw.upper()
            if re.match(r"^===[ \t]*NON_BLOCKING_MINORS", u):
                in_minor = True
                continue
            if in_minor and (u.startswith("===") or TRAILER_RE.match(u)):
                in_minor = False
                continue
            if not in_minor:
                continue
            m = RAW_MINOR_RE.match(raw)
            if not m:
                continue
            sev = "[" + m.group(1).upper() + "]"
            body = norm_body(m.group(2))
            if body and not re.match(r"^(?:NONE|无)$", body, flags=re.I):
                new_entries.append((sev, body))

if not new_entries:
    sys.exit(0)

os.makedirs(ledger_dir, exist_ok=True)
check_no_symlink_chain(ledger_file, ledger_base)
check_no_symlink_chain(lock_file, ledger_base)
lock_fd = open_nofollow(lock_file, os.O_CREAT | os.O_RDWR, 0o600)
try:
    fcntl.flock(lock_fd, fcntl.LOCK_EX)
    check_no_symlink_chain(ledger_file, ledger_base)
    lfd = open_nofollow(ledger_file, os.O_CREAT | os.O_RDWR, 0o644)
    try:
        st = os.fstat(lfd)
        if not stat.S_ISREG(st.st_mode):
            sys.stderr.write("ERROR: Minor 台账路径不是常规文件: %s\n" % ledger_file)
            sys.exit(1)
        with os.fdopen(lfd, "r+", encoding="utf-8", errors="replace") as lf:
            lfd = -1
            existing_txt = lf.read()
            seen_bodies = set()
            for eln in existing_txt.splitlines():
                em = MINOR_LINE_RE.match(eln)
                if em:
                    seen_bodies.add(norm_body(em.group(1)))
            chunks = []
            if not existing_txt:
                chunks.append(HEADER)
            new_cnt = 0
            for sev, body in new_entries:
                if body not in seen_bodies:
                    seen_bodies.add(body)
                    chunks.append("- %s (%s@%s %s) %s\n" % (sev, branch_name, short_sha, round_tag, body))
                    new_cnt += 1
            if chunks:
                lf.seek(0, os.SEEK_END)
                lf.write("".join(chunks))
                lf.flush()
            if new_cnt > 0:
                print("[Minor Ledger] 已自动登记 %d 条发版非阻断 P2/P3 项至共享台账 %s。" % (new_cnt, ledger_file))
    finally:
        if lfd >= 0:
            os.close(lfd)
finally:
    fcntl.flock(lock_fd, fcntl.LOCK_UN)
    os.close(lock_fd)
PY
}

qa_check_peer_review_status() {
  local head_sha="$1"
  local br=""
  br="$(git symbolic-ref --quiet --short HEAD 2>/dev/null || git rev-parse --abbrev-ref HEAD 2>/dev/null || echo detached)"
  local slug=""
  slug="$(printf '%s' "$br" | tr '/:@ ' '----')"
  local app_file="${REPO_ROOT}/.wt-meta/peer-review/${slug}/APPROVED"
  if [[ -e "$app_file" || -L "$app_file" ]]; then
    ensure_safe_state_path "$app_file"
    if [[ -f "$app_file" ]]; then
      local app_sha=""
      app_sha="$(tr -d '[:space:]' < "$app_file" 2>/dev/null || true)"
      if [[ "$app_sha" == "$head_sha" ]]; then
        printf 'APPROVED (%s)\n' "${head_sha:0:7}"
        return 0
      fi
    fi
  fi
  printf 'NOT_VERIFIED_AT_HEAD\n'
}

case "$SUBCMD" in
  init-matrix)
    TAG="${2:?用法: scripts/release-preflight.sh init-matrix <vX.Y.Z> [--base-tag <vA.B.C>] [--full-since-stable] [--default-base] [--allow-historical-sha]}"
    shift 2
    OVERRIDE_BASE_TAG="${RELEASE_BASE_TAG:-}"
    FORCE_FULL_STABLE="${RELEASE_FULL_STABLE_DIFF:-0}"
    RESET_DEFAULT_BASE="0"
    ALLOW_HIST_SHA="${ALLOW_HISTORICAL_RELEASE_SHA:-0}"
    while (( $# > 0 )); do
      case "$1" in
        --base-tag)
          OVERRIDE_BASE_TAG="${2:?--base-tag 需要传入基准标签名}"
          FORCE_FULL_STABLE="0"
          RESET_DEFAULT_BASE="0"
          shift 2
          ;;
        --full-since-stable)
          FORCE_FULL_STABLE="1"
          OVERRIDE_BASE_TAG=""
          RESET_DEFAULT_BASE="0"
          shift
          ;;
        --default-base)
          RESET_DEFAULT_BASE="1"
          OVERRIDE_BASE_TAG=""
          FORCE_FULL_STABLE="0"
          shift
          ;;
        --allow-historical-sha)
          ALLOW_HIST_SHA="1"
          shift
          ;;
        *)
          echo "ERROR: init-matrix 未知参数 '$1'（支持: --base-tag <vA.B.C> | --full-since-stable | --default-base | --allow-historical-sha）" >&2
          exit 1
          ;;
      esac
    done
    validate_tag_and_qa_dir "$TAG"
    require_release_branch "$TAG"
    require_clean_tracked_tree

    if [[ "${RELEASE_OFFLINE:-0}" != "1" ]] && git remote get-url origin >/dev/null 2>&1; then
      git fetch origin --prune --tags --quiet 2>/dev/null || git fetch origin --tags --quiet 2>/dev/null || true
    fi

    if git rev-parse -q --verify "refs/tags/${TAG}" >/dev/null 2>&1; then
      echo "ERROR: 本地或远端已存在同名标签 '${TAG}'！严禁覆盖或复用已发标签，请递增版本号。" >&2
      exit 1
    fi

    TRUNK_REF="$(detect_trunk_ref)"
    if [[ "${RELEASE_OFFLINE:-0}" != "1" ]] && [[ "$TRUNK_REF" == origin/* ]] && git remote get-url origin >/dev/null 2>&1; then
      git fetch origin "${TRUNK_REF#origin/}" --quiet 2>/dev/null || true
    fi
    FREEZE_SHA="$(git merge-base HEAD "$TRUNK_REF" 2>/dev/null || git rev-parse HEAD)"
    HEAD_SHA="$(git rev-parse HEAD)"
    validate_release_asset_publisher "${RELEASE_ASSET_PUBLISHER:-$DEFAULT_RELEASE_ASSET_PUBLISHER}" || exit 1

    orca_checkpoint "in-progress" "正在初始化 ${TAG} 封版快照账本 (FREEZE_SHA=${FREEZE_SHA:0:7})"

    python3 - "$REPO_ROOT" "$QA_DIR" "$TAG" "$TRUNK_REF" "$FREEZE_SHA" "$HEAD_SHA" "$OVERRIDE_BASE_TAG" "$FORCE_FULL_STABLE" "$RESET_DEFAULT_BASE" "$ALLOW_HIST_SHA" "${RELEASE_ASSET_PUBLISHER:-}" "${DEFAULT_RELEASE_ASSET_PUBLISHER:-}" <<'PY'
import fnmatch
import glob
import json
import os
import re
import subprocess
import sys

repo_root, qa_dir, tag, trunk_ref, freeze_sha, head_sha, override_base_tag, force_full_stable, reset_default_base, allow_hist_sha, env_asset_pub, cfg_asset_pub = sys.argv[1:13]

scope_file = os.path.join(qa_dir, "scope.json")
existing_freeze = None
prev_scope = {}
if os.path.isfile(scope_file):
    try:
        with open(scope_file, "r", encoding="utf-8") as _sf:
            prev_scope = json.load(_sf) or {}
            existing_freeze = prev_scope.get("freeze_sha")
    except Exception:
        prev_scope = {}
if reset_default_base != "1" and not override_base_tag and force_full_stable != "1":
    if prev_scope.get("baseline_mode") == "custom_base_delta" and prev_scope.get("diff_base_tag"):
        override_base_tag = str(prev_scope["diff_base_tag"])
    elif prev_scope.get("sticky_full_since_stable") is True:
        force_full_stable = "1"

if existing_freeze is None and allow_hist_sha != "1" and trunk_ref not in ("HEAD", "HEAD~1"):
    try:
        trunk_sha = subprocess.check_output(
            ["git", "-C", repo_root, "rev-parse", "--verify", "%s^{commit}" % trunk_ref],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except Exception:
        trunk_sha = ""
    if trunk_sha and trunk_sha != freeze_sha:
        behind_cnt = int(
            subprocess.check_output(
                ["git", "-C", repo_root, "rev-list", "--count", "%s..%s" % (freeze_sha, trunk_sha)],
                text=True,
            ).strip()
        )
        if behind_cnt > 0:
            sys.stderr.write(
                "ERROR [发版基线过期阻断]: 当前发版分支基线 (%s) 落后于最新主干 %s (%s，相差 %d 个提交)！很可能从过期的本地主干切出了发版分支。请先 git fetch origin 并基于最新 %s 重建或变基 release/%s（若确需锁定历史旧提交发维护补丁版，请传 --allow-historical-sha 或设置 ALLOW_HISTORICAL_RELEASE_SHA=1）。\n"
                % (freeze_sha[:8], trunk_ref, trunk_sha[:8], behind_cnt, trunk_ref, tag)
            )
            sys.exit(1)

effective_freeze = existing_freeze or freeze_sha

SEMVER_RE = re.compile(r"^v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-(rc|alpha|beta)\.(0|[1-9]\d*))?$")
STAGE_RANK = {"alpha": 1, "beta": 2, "rc": 3, None: 4}

def parse_sv(t):
    m = SEMVER_RE.match(t)
    if not m:
        return None
    maj, min_, pat, pre_kind, pre_num = m.groups()
    return (int(maj), int(min_), int(pat), STAGE_RANK[pre_kind], int(pre_num or 0))

def tag_commit_ref(t):
    return ("refs/tags/%s^{commit}" % t) if t and not t.startswith("refs/") else t

def tag_tree_ref(t):
    return ("refs/tags/%s" % t) if t and not t.startswith("refs/") else t

target_key = parse_sv(tag)
if not target_key:
    sys.stderr.write("ERROR: Invalid SemVer tag: %s\n" % tag)
    sys.exit(1)

raw_tags = subprocess.check_output(["git", "-C", repo_root, "tag", "-l", "v*"], text=True).splitlines()
stable_tags = []
all_valid = []
valid_tag_map = {}
for rt in raw_tags:
    rt = rt.strip()
    k = parse_sv(rt)
    if k:
        all_valid.append((k, rt))
        valid_tag_map[rt] = k
        if k[3] == 4:
            stable_tags.append((k, rt))

all_valid.sort()
stable_tags.sort()

allow_maint = os.environ.get("ALLOW_MAINTENANCE_PATCH", "0") == "1"
if all_valid and not allow_maint and target_key <= all_valid[-1][0]:
    sys.stderr.write(
        "ERROR: 版本号非单调递增！目标 %s <= 现存最高版本 %s\n" % (tag, all_valid[-1][1])
    )
    sys.exit(1)
elif all_valid and allow_maint:
    same_minor = [x for x in all_valid if x[0][:2] == target_key[:2]]
    if same_minor and target_key <= same_minor[-1][0]:
        sys.stderr.write(
            "ERROR: 维护分支版本号非单调递增！目标 %s <= 同序列最高版本 %s\n" % (tag, same_minor[-1][1])
        )
        sys.exit(1)

def is_ancestor_tag(t):
    return subprocess.run(
        ["git", "-C", repo_root, "merge-base", "--is-ancestor", tag_commit_ref(t), head_sha],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ).returncode == 0

raw_prior_valid = [x for x in all_valid if x[0] < target_key]
raw_prior_stable = [x for x in stable_tags if x[0] < target_key]
anc_stables = [x for x in raw_prior_stable if is_ancestor_tag(x[1])]
floor_stable_tag = anc_stables[-1][1] if anc_stables else ""

def rc_is_valid_lineage(rc_t):
    if is_ancestor_tag(rc_t):
        return True
    rc_mb = subprocess.run(
        ["git", "-C", repo_root, "merge-base", tag_commit_ref(rc_t), head_sha],
        capture_output=True,
        text=True,
    )
    if rc_mb.returncode != 0 or not rc_mb.stdout.strip():
        return False
    mb_sha = rc_mb.stdout.strip()
    rc_only = int(
        subprocess.check_output(
            ["git", "-C", repo_root, "rev-list", "--count", "%s..%s" % (head_sha, tag_commit_ref(rc_t))],
            text=True,
        ).strip()
    )
    if rc_only > 10:
        return False
    # Fast check 1: Path-B side tag cherry-picked back to trunk has zero unmerged '+' commits in git cherry
    cherry_out = subprocess.run(
        ["git", "-C", repo_root, "cherry", head_sha, tag_commit_ref(rc_t)],
        capture_output=True,
        text=True,
    )
    if cherry_out.returncode == 0:
        unmerged_lines = [ln for ln in cherry_out.stdout.splitlines() if ln.startswith("+ ")]
        if not unmerged_lines:
            return True
    # Fast check 2: Path-B side tag squash-merged back to trunk (mb_sha after floor_stable_tag, and all side files present on trunk since mb_sha)
    st_sha = ""
    if floor_stable_tag:
        st_anc = subprocess.run(
            ["git", "-C", repo_root, "merge-base", "--is-ancestor", tag_commit_ref(floor_stable_tag), mb_sha],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if st_anc.returncode != 0:
            return False
        st_sha = subprocess.check_output(
            ["git", "-C", repo_root, "rev-parse", tag_commit_ref(floor_stable_tag)],
            text=True,
        ).strip()
    side_files = set(
        subprocess.check_output(
            ["git", "-C", repo_root, "-c", "core.quotepath=false", "diff", "--no-renames", "--name-only", mb_sha, tag_commit_ref(rc_t)],
            text=True,
        ).splitlines()
    )
    head_files = set(
        subprocess.check_output(
            ["git", "-C", repo_root, "-c", "core.quotepath=false", "diff", "--no-renames", "--name-only", mb_sha, head_sha],
            text=True,
        ).splitlines()
    )
    if not side_files or not side_files.issubset(head_files):
        return False
    if st_sha and mb_sha == st_sha and head_sha != st_sha:
        same_blob_any = False
        for sf in side_files:
            d_rc = subprocess.run(
                ["git", "-C", repo_root, "diff", "--quiet", tag_commit_ref(rc_t), head_sha, "--", sf],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            ).returncode
            if d_rc == 0:
                same_blob_any = True
                break
        if not same_blob_any:
            return False
    return True

prior_stable = [x for x in raw_prior_stable if rc_is_valid_lineage(x[1])] or raw_prior_stable
last_stable_tag = prior_stable[-1][1] if prior_stable else ""
prior_valid = [x for x in raw_prior_valid if rc_is_valid_lineage(x[1])] or raw_prior_valid
prev_any_pair = prior_valid[-1] if prior_valid else None
prev_any_tag = prev_any_pair[1] if prev_any_pair else ""

if override_base_tag:
    ov_key = valid_tag_map.get(override_base_tag)
    if not ov_key:
        sys.stderr.write("ERROR: --base-tag 指定的基准标签 '%s' 不存在或非合法 SemVer 标签！\n" % override_base_tag)
        sys.exit(1)
    if ov_key >= target_key:
        sys.stderr.write("ERROR: --base-tag 基准标签 '%s' 必须严格小于目标版本 '%s'！\n" % (override_base_tag, tag))
        sys.exit(1)
    ov_mb = subprocess.run(
        ["git", "-C", repo_root, "merge-base", tag_commit_ref(override_base_tag), head_sha],
        capture_output=True,
        text=True,
    )
    if ov_mb.returncode != 0 or not ov_mb.stdout.strip():
        sys.stderr.write("ERROR: --base-tag 基准标签 '%s' 与当前 HEAD 无共同历史祖先！\n" % override_base_tag)
        sys.exit(1)
    diff_base_tag = override_base_tag
    notes_start_tag = prev_any_tag if target_key[3] < 4 else (last_stable_tag or override_base_tag)
    baseline_mode = "custom_base_delta"
elif target_key[3] < 4:
    diff_base_tag = prev_any_tag
    notes_start_tag = prev_any_tag
    baseline_mode = "prerelease_delta" if diff_base_tag else "initial_release"
else:
    notes_start_tag = last_stable_tag
    same_xyz_rc = [x for x in prior_valid if x[0][:3] == target_key[:3] and x[0][3] == 3]
    if same_xyz_rc and force_full_stable != "1" and rc_is_valid_lineage(same_xyz_rc[-1][1]):
        diff_base_tag = same_xyz_rc[-1][1]
        baseline_mode = "rc_promoted_delta"
    else:
        diff_base_tag = last_stable_tag
        baseline_mode = "strict_delta" if diff_base_tag else "initial_release"

last_tag = diff_base_tag

if diff_base_tag:
    # Diff refs/tags/<diff_base_tag>^{commit}..head_sha on release/vX.Y.Z: immune to same-named branch ambiguity while excluding concurrent commits on origin/main
    diff_files = subprocess.check_output(
        ["git", "-C", repo_root, "-c", "core.quotepath=false", "diff", "--no-renames", "--diff-filter=ACMRDT", "--name-only", tag_commit_ref(diff_base_tag), head_sha],
        text=True,
    ).splitlines()
else:
    diff_files = subprocess.check_output(
        ["git", "-C", repo_root, "-c", "core.quotepath=false", "ls-files"],
        text=True,
    ).splitlines()

if last_stable_tag and last_stable_tag != diff_base_tag:
    stable_cycle_diff = subprocess.check_output(
        ["git", "-C", repo_root, "-c", "core.quotepath=false", "diff", "--no-renames", "--diff-filter=ACMRDT", "--name-only", tag_commit_ref(last_stable_tag), head_sha],
        text=True,
    ).splitlines()
else:
    stable_cycle_diff = list(diff_files)

PURE_MANIFEST_AND_GOV_FILES = {
    "AGENTS.md",
    "CLAUDE.md",
    "REVIEW.md",
    "CONCEPTS.md",
    "CHANGELOG.md",
    "orca.yaml", ".gitignore",
    ".worktreeinclude",
    ".mcp.json",
    "scripts/local-peer-review.sh",
    "scripts/release-preflight.sh",
    "package.json",
    "Cargo.toml",
    "src-tauri/Cargo.toml",
    "pyproject.toml",
    "go.mod",
}

_TAURI_CONF_RE = re.compile(r"(^|/)(?:src-tauri/)?tauri(?:\.[A-Za-z0-9_.-]+)?\.conf\.json$")
_tauri_conf_cache = {}

def _strip_tauri_ver(obj):
    if not isinstance(obj, dict):
        return obj
    cp = dict(obj)
    cp.pop("version", None)
    if isinstance(cp.get("package"), dict):
        pcp = dict(cp["package"])
        pcp.pop("version", None)
        cp["package"] = pcp
    return cp

def is_version_only_tauri_conf(p, base_ref=None):
    ref = diff_base_tag if base_ref is None else base_ref
    ck = (ref, p)
    if ck in _tauri_conf_cache:
        return _tauri_conf_cache[ck]
    if not ref:
        res = True
    else:
        try:
            old_raw = subprocess.check_output(
                ["git", "-C", repo_root, "show", "%s:%s" % (tag_tree_ref(ref), p)],
                stderr=subprocess.DEVNULL,
                text=True,
            )
            new_raw = subprocess.check_output(
                ["git", "-C", repo_root, "show", "%s:%s" % (head_sha, p)],
                stderr=subprocess.DEVNULL,
                text=True,
            )
            res = _strip_tauri_ver(json.loads(old_raw)) == _strip_tauri_ver(json.loads(new_raw))
        except Exception:
            res = False
    _tauri_conf_cache[ck] = res
    return res

def is_non_prod(p, base_ref=None):
    if p.startswith((".github/", ".agents/", ".claude/", ".config/", "docs/", ".wt-meta/")):
        return True
    if p in PURE_MANIFEST_AND_GOV_FILES:
        return True
    if p == "scripts/verify-playbooks.py" and os.path.isfile(os.path.join(repo_root, "MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md")) and os.path.isfile(os.path.join(repo_root, "ORCA_FLEET_GOVERNANCE_PLAYBOOK.md")) and os.path.isfile(os.path.join(repo_root, "scripts", "yh-wf.py")):
        return True
    if _TAURI_CONF_RE.search(p) and is_version_only_tauri_conf(p, base_ref=base_ref):
        return True
    if re.search(r"(\.md$|\.lockb?$|(^|/)(package-lock\.json|npm-shrinkwrap\.json|pnpm-lock\.yaml|shrinkwrap\.yaml|go\.sum|Cargo\.lock|Package\.resolved)$|\.snap$)", p):
        return True
    if re.search(r"((^|/)(tests?|__tests__|e2e|fixtures)/|(^|/)(playwright|vitest|jest|cypress)\.config\.[A-Za-z0-9]+$|(^|/)test_[^/]+\.py$|_test\.(go|py|rs)$|\.(test|spec)\.[A-Za-z0-9]+$|Tests?\.(java|kt|cs)$)", p):
        return True
    return False

changed_prod = sorted([f for f in diff_files if f and not is_non_prod(f, base_ref=diff_base_tag)])
full_cycle_source = stable_cycle_diff if (target_key[3] == 4 and last_stable_tag) else diff_files
full_cycle_base = last_stable_tag if (target_key[3] == 4 and last_stable_tag) else diff_base_tag
full_cycle_prod = sorted({f for f in full_cycle_source if f and not is_non_prod(f, base_ref=full_cycle_base)} | set(changed_prod))
migration_files = sorted({f for f in full_cycle_source if re.search(r"(migrations?/|schema\.prisma$|\.sql$|alembic/)", f, re.I)})
env_templates = sorted({f for f in full_cycle_source if re.search(r"^\.env\.(example|sample|template)", os.path.basename(f))})

is_stage_promotion = bool(prev_any_pair and target_key[:3] == prev_any_pair[0][:3] and target_key[3] > prev_any_pair[0][3])

if target_key[3] < 4 and prev_any_tag and not is_stage_promotion:
    rc_head_diff = subprocess.check_output(
        ["git", "-C", repo_root, "-c", "core.quotepath=false", "diff", "--no-renames", "--diff-filter=ACMRDT", "--name-only", tag_commit_ref(prev_any_tag), head_sha],
        text=True,
    ).splitlines()
    rc_real_changes = [
        f for f in rc_head_diff
        if f and (not is_non_prod(f, base_ref=prev_any_tag) or re.search(r"(migrations?/|schema\.prisma$|\.sql$|alembic/)", f, re.I) or re.search(r"^\.env\.(example|sample|template)", os.path.basename(f)))
    ]
    if not rc_real_changes:
        sys.stderr.write("ERROR: 自上个标签 %s 以来无任何新增实质代码提交（快照 %s），禁止空发重复预发布标签！\n" % (prev_any_tag, effective_freeze[:7]))
        sys.exit(1)

if target_key[3] == 4 and last_stable_tag and not is_stage_promotion:
    if not full_cycle_prod and not migration_files and not env_templates:
        del_diff = subprocess.check_output(
            ["git", "-C", repo_root, "-c", "core.quotepath=false", "diff", "--no-renames", "--diff-filter=D", "--name-only", tag_commit_ref(last_stable_tag), head_sha],
            text=True,
        ).splitlines()
        del_prod = [f for f in del_diff if f and not is_non_prod(f, base_ref=last_stable_tag)]
        if not del_prod:
            sys.stderr.write("ERROR: 自上个正式标签 %s 以来无任何新增实质代码提交（快照 %s），禁止空发重复版本！\n" % (last_stable_tag, effective_freeze[:7]))
            sys.exit(1)

stub_pattern = re.compile(r"(TODO\(stub\)|FIXME\(stub\)|NOT_IMPLEMENTED_STUB|\bunimplemented!\s*\()")
exposed_stubs = []
for rel in full_cycle_prod:
    ab = os.path.join(repo_root, rel)
    if not os.path.islink(ab) and os.path.isfile(ab):
        try:
            with open(ab, "r", encoding="utf-8", errors="ignore") as fh:
                for idx, line in enumerate(fh, 1):
                    if stub_pattern.search(line):
                        exposed_stubs.append("%s:%d" % (rel, idx))
        except OSError:
            pass

if exposed_stubs:
    sys.stderr.write("ERROR [R2 半截工程拦截]: 生产代码中检测到未拔除的 Wave-1 临时桩标记: %s\n" % ", ".join(exposed_stubs[:10]))
    sys.exit(1)

def _select_entrypoint_files(prod_list):
    ep_rx = re.compile(
        r"((^|/)(main|index|app|server|cli|mod|lib|routes?|router|page|layout)\.[A-Za-z0-9]+$|^src/[^/]+\.[A-Za-z0-9]+$|^src-tauri/src/[^/]+\.rs$|^cmd/[^/]+/[^/]+\.go$|^bin/[^/]+$)",
        re.I,
    )
    matched = [f for f in prod_list if ep_rx.search(f)]
    if matched:
        return sorted(matched)
    if not prod_list:
        return []
    min_d = min(f.count("/") for f in prod_list)
    return sorted([f for f in prod_list if f.count("/") == min_d])[:10]

entrypoint_files = []
if baseline_mode == "initial_release" and len(changed_prod) > 25:
    baseline_mode = "initial_golden_plus_entrypoints"
    entrypoint_files = _select_entrypoint_files(changed_prod)

golden_path = os.path.join(repo_root, "docs", "GOLDEN_JOURNEYS.md")
golden_ids = []
if not os.path.islink(golden_path) and os.path.isfile(golden_path):
    with open(golden_path, "r", encoding="utf-8") as gf:
        for line in gf:
            m = re.match(r"^(?:###\s+|[-*]\s+\*\*)(S\d{2,})\b", line.strip())
            if m and m.group(1) not in golden_ids:
                golden_ids.append(m.group(1))

def discover_tauri_version_confs():
    found = []
    esc_root = glob.escape(repo_root)
    for pat in ("src-tauri/tauri.conf.json", "src-tauri/tauri.*.conf.json", "tauri.conf.json", "tauri.*.conf.json"):
        for ab in sorted(glob.glob(os.path.join(esc_root, pat))):
            if os.path.islink(ab) or not os.path.isfile(ab):
                continue
            rel = os.path.relpath(ab, repo_root).replace("\\", "/")
            if rel in found:
                continue
            try:
                with open(ab, "r", encoding="utf-8") as tf:
                    td = json.load(tf)
                if isinstance(td, dict) and ("version" in td or (isinstance(td.get("package"), dict) and "version" in td["package"])):
                    found.append(rel)
            except Exception:
                found.append(rel)
    return found

def _step_toml_ml_im(raw_line, state_str):
    if "|" in state_str:
        ml_delim, arr_s = state_str.split("|", 1)
        arr_depth = int(arr_s[4:] if arr_s.startswith("ARR:") else arr_s)
    elif state_str.startswith("ARR:"):
        ml_delim, arr_depth = "", int(state_str[4:])
    else:
        ml_delim, arr_depth = state_str, 0
    i, n, in_sq, in_dq = 0, len(raw_line), False, False
    while i < n:
        if ml_delim:
            if ml_delim == '"""' and raw_line[i] == "\\":
                i += 2
                continue
            if raw_line.startswith(ml_delim, i):
                ml_delim = ""
                i += 3
                continue
            i += 1
        else:
            ch = raw_line[i]
            if not in_sq and not in_dq and ch == "#":
                break
            if not in_sq and not in_dq and raw_line.startswith('"""', i):
                ml_delim = '"""'
                i += 3
                continue
            if not in_dq and not in_sq and raw_line.startswith("'" * 3, i):
                ml_delim = "'" * 3
                i += 3
                continue
            if ch == '"' and not in_sq:
                in_dq = not in_dq
            elif ch == "'" and not in_dq:
                in_sq = not in_sq
            elif ch == "\\" and in_dq:
                i += 2
                continue
            elif not in_sq and not in_dq:
                if ch == "[":
                    arr_depth += 1
                elif ch == "]":
                    arr_depth = max(0, arr_depth - 1)
            i += 1
    if ml_delim and arr_depth > 0:
        return "%s|ARR:%d" % (ml_delim, arr_depth)
    if ml_delim:
        return ml_delim
    if arr_depth > 0:
        return "ARR:%d" % arr_depth
    return ""

def _parse_toml_sec_im(raw_line):
    s = raw_line.strip()
    if not s.startswith("["):
        return None
    is_aot = s.startswith("[[")
    i = 2 if is_aot else 1
    n = len(s)
    segs = []
    while True:
        while i < n and s[i] in (" ", "\t"):
            i += 1
        if i >= n:
            return "[invalid]"
        if s[i] == '"':
            i += 1
            buf = []
            closed = False
            while i < n:
                ch = s[i]
                if ch == "\\":
                    if i + 1 >= n:
                        return "[invalid]"
                    nx = s[i + 1]
                    esc_map = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                    if nx in esc_map:
                        buf.append(esc_map[nx])
                        i += 2
                        continue
                    if nx in ("u", "U"):
                        hl = 4 if nx == "u" else 8
                        hs = s[i + 2 : i + 2 + hl]
                        if len(hs) != hl or not re.fullmatch(r"[0-9A-Fa-f]+", hs):
                            return "[invalid]"
                        buf.append(chr(int(hs, 16)))
                        i += 2 + hl
                        continue
                    return "[invalid]"
                if ch == '"':
                    closed = True
                    i += 1
                    break
                buf.append(ch)
                i += 1
            if not closed:
                return "[invalid]"
            segs.append("".join(buf))
        elif s[i] == "'":
            end_q = s.find("'", i + 1)
            if end_q == -1:
                return "[invalid]"
            segs.append(s[i + 1 : end_q])
            i = end_q + 1
        else:
            m_bk = re.match(r"[A-Za-z0-9_-]+", s[i:])
            if not m_bk:
                return "[invalid]"
            segs.append(m_bk.group(0))
            i += len(m_bk.group(0))
        while i < n and s[i] in (" ", "\t"):
            i += 1
        if i < n and s[i] == ".":
            i += 1
            continue
        break
    if not segs:
        return "[invalid]"
    if is_aot:
        if not s.startswith("]]", i):
            return "[invalid]"
        i += 2
    else:
        if i >= n or s[i] != "]" or s.startswith("]]", i):
            return "[invalid]"
        i += 1
    tail = s[i:].strip()
    if tail and not tail.startswith("#"):
        return None if tail.startswith(",") else "[invalid]"
    norm_segs = [sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in segs]
    norm = ".".join(norm_segs)
    return ("[[" + norm + "]]") if is_aot else norm

def _split_toml_norm_sec(sec_s):
    if sec_s.startswith("["):
        return None
    if not sec_s:
        return []
    out, i, n = [], 0, len(sec_s)
    while i < n:
        if sec_s[i] == '"':
            j = i + 1
            buf = []
            while j < n:
                if sec_s[j] == "\\" and j + 1 < n:
                    buf.append(sec_s[j : j + 2])
                    j += 2
                    continue
                if sec_s[j] == '"':
                    break
                buf.append(sec_s[j])
                j += 1
            out.append(json.loads('"' + "".join(buf) + '"'))
            i = j + 1
        else:
            j = sec_s.find(".", i)
            if j == -1:
                out.append(sec_s[i:])
                break
            out.append(sec_s[i:j])
            i = j
        if i < n and sec_s[i] == ".":
            i += 1
    return out

def _parse_toml_kv_assignment(raw_line, cur_sec):
    sec_segs = _split_toml_norm_sec(cur_sec)
    if sec_segs is None:
        return None
    ln = raw_line.rstrip("\r\n")
    n = len(ln)
    i = 0
    while i < n and ln[i] in (" ", "\t"):
        i += 1
    if i >= n or ln[i] in ("#", "["):
        return None
    ksegs = []
    while True:
        while i < n and ln[i] in (" ", "\t"):
            i += 1
        if i >= n:
            return None
        if ln[i] == '"':
            i += 1
            buf = []
            closed = False
            while i < n:
                ch = ln[i]
                if ch == "\\":
                    if i + 1 >= n:
                        return None
                    nx = ln[i + 1]
                    esc_map = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                    if nx in esc_map:
                        buf.append(esc_map[nx])
                        i += 2
                        continue
                    if nx in ("u", "U"):
                        hl = 4 if nx == "u" else 8
                        hs = ln[i + 2 : i + 2 + hl]
                        if len(hs) != hl or not re.fullmatch(r"[0-9A-Fa-f]+", hs):
                            return None
                        buf.append(chr(int(hs, 16)))
                        i += 2 + hl
                        continue
                    return None
                if ch == '"':
                    closed = True
                    i += 1
                    break
                buf.append(ch)
                i += 1
            if not closed:
                return None
            ksegs.append("".join(buf))
        elif ln[i] == "'":
            eq_q = ln.find("'", i + 1)
            if eq_q == -1:
                return None
            ksegs.append(ln[i + 1 : eq_q])
            i = eq_q + 1
        else:
            m_bk = re.match(r"[A-Za-z0-9_-]+", ln[i:])
            if not m_bk:
                return None
            ksegs.append(m_bk.group(0))
            i += len(m_bk.group(0))
        while i < n and ln[i] in (" ", "\t"):
            i += 1
        if i < n and ln[i] == ".":
            i += 1
            continue
        break
    if not ksegs or i >= n or ln[i] != "=":
        return None
    full_segs = sec_segs + ksegs
    norm_parent = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in full_segs[:-1])
    leaf = full_segs[-1]
    vi = i + 1
    while vi < n and ln[vi] in (" ", "\t"):
        vi += 1
    rhs = ln[vi:]
    dq3, sq3 = '"' * 3, "'" * 3
    str_val, pre_s, suf_s = None, "", ""
    if rhs.startswith(dq3):
        ci = vi + 3
        vbuf = []
        closed_s = False
        while ci < n:
            if ln.startswith(dq3, ci):
                closed_s = True
                break
            if ln[ci] == "\\":
                if ci + 1 >= n:
                    break
                nx = ln[ci + 1]
                esc_map = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                if nx in esc_map:
                    vbuf.append(esc_map[nx])
                    ci += 2
                    continue
                if nx in ("u", "U"):
                    hl = 4 if nx == "u" else 8
                    hs = ln[ci + 2 : ci + 2 + hl]
                    if len(hs) == hl and re.fullmatch(r"[0-9A-Fa-f]+", hs):
                        vbuf.append(chr(int(hs, 16)))
                        ci += 2 + hl
                        continue
                closed_s = False
                break
            vbuf.append(ln[ci])
            ci += 1
        if closed_s:
            tail_s = ln[ci + 3 :].strip()
            if not tail_s or tail_s.startswith("#"):
                str_val = "".join(vbuf)
                pre_s = ln[: vi + 3]
                suf_s = ln[ci:]
    elif rhs.startswith(sq3):
        end_i = ln.find(sq3, vi + 3)
        if end_i != -1:
            tail_s = ln[end_i + 3 :].strip()
            if not tail_s or tail_s.startswith("#"):
                str_val = ln[vi + 3 : end_i]
                pre_s = ln[: vi + 3]
                suf_s = ln[end_i:]
    elif rhs.startswith('"'):
        ci = vi + 1
        vbuf = []
        closed_s = False
        while ci < n:
            if ln[ci] == '"':
                closed_s = True
                break
            if ln[ci] == "\\":
                if ci + 1 >= n:
                    break
                nx = ln[ci + 1]
                esc_map = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                if nx in esc_map:
                    vbuf.append(esc_map[nx])
                    ci += 2
                    continue
                if nx in ("u", "U"):
                    hl = 4 if nx == "u" else 8
                    hs = ln[ci + 2 : ci + 2 + hl]
                    if len(hs) == hl and re.fullmatch(r"[0-9A-Fa-f]+", hs):
                        vbuf.append(chr(int(hs, 16)))
                        ci += 2 + hl
                        continue
                closed_s = False
                break
            vbuf.append(ln[ci])
            ci += 1
        if closed_s:
            tail_s = ln[ci + 1 :].strip()
            if not tail_s or tail_s.startswith("#"):
                str_val = "".join(vbuf)
                pre_s = ln[: vi + 1]
                suf_s = ln[ci:]
    elif rhs.startswith("'"):
        end_i = ln.find("'", vi + 1)
        if end_i != -1:
            tail_s = ln[end_i + 1 :].strip()
            if not tail_s or tail_s.startswith("#"):
                str_val = ln[vi + 1 : end_i]
                pre_s = ln[: vi + 1]
                suf_s = ln[end_i:]
    is_ws_inherit = False
    if full_segs == ["package", "version", "workspace"]:
        if re.match(r"^true(?:\s*(?:#.*)?)$", rhs):
            is_ws_inherit = True
    elif full_segs == ["package", "version"] and rhs.startswith("{"):
        if re.match(r"""^\{\s*(?:workspace|"workspace"|'workspace')\s*=\s*true\s*,?\s*\}(?:\s*(?:#.*)?)$""", rhs):
            is_ws_inherit = True
    return norm_parent, leaf, str_val, pre_s, suf_s, is_ws_inherit

def _parse_toml_line_kvs(raw_line, cur_sec):
    base_kv = _parse_toml_kv_assignment(raw_line, cur_sec)
    if base_kv is None:
        return []
    eff_sec, leaf, sval, pre_s, suf_s, is_ws_inh = base_kv
    if is_ws_inh or sval is not None:
        return [base_kv]
    ln = raw_line.rstrip("\r\n")
    sec_segs = _split_toml_norm_sec(cur_sec)
    if sec_segs is None:
        return [base_kv]
    p_segs = _split_toml_norm_sec(eff_sec)
    if p_segs is None:
        return [base_kv]
    table_segs = p_segs + [leaf]
    norm_tbl = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in table_segs)
    # Locate top-level '=' after key to inspect RHS
    i, n = 0, len(ln)
    while i < n and ln[i] in (" ", "\t"):
        i += 1
    while i < n:
        if ln[i] == '"':
            i += 1
            while i < n and ln[i] != '"':
                i += 2 if ln[i] == "\\" else 1
            i += 1
        elif ln[i] == "'":
            eq_i = ln.find("'", i + 1)
            i = (eq_i + 1) if eq_i != -1 else n
        elif ln[i] == "=":
            break
        else:
            i += 1
    if i >= n or ln[i] != "=":
        return [base_kv]
    vi = i + 1
    while vi < n and ln[vi] in (" ", "\t"):
        vi += 1
    if vi >= n or ln[vi] != "{":
        return [base_kv]

    def _scan_inline_tbl(open_b, parent_s):
        idx_c = open_b + 1
        depth_b = 1
        depth_a = 0
        q_c = ""
        entries_sp = []
        ent_start = idx_c
        while idx_c < n and depth_b > 0:
            ch = ln[idx_c]
            dq3 = '"' * 3
            sq3 = "'" * 3
            if q_c:
                if q_c in ('"', dq3) and ch == "\\":
                    idx_c += 2
                    continue
                if ln.startswith(q_c, idx_c):
                    idx_c += len(q_c)
                    q_c = ""
                    continue
                idx_c += 1
                continue
            if ch == "#":
                break
            if ln.startswith(dq3, idx_c) or ln.startswith(sq3, idx_c):
                q_c = ln[idx_c : idx_c + 3]
                idx_c += 3
                continue
            if ch in ('"', "'"):
                q_c = ch
                idx_c += 1
                continue
            if ch == "[":
                depth_a += 1
            elif ch == "]":
                depth_a = max(0, depth_a - 1)
            elif ch == "{":
                depth_b += 1
            elif ch == "}":
                depth_b -= 1
                if depth_b == 0:
                    entries_sp.append((ent_start, idx_c))
                    break
            elif ch == "," and depth_b == 1 and depth_a == 0:
                entries_sp.append((ent_start, idx_c))
                ent_start = idx_c + 1
            idx_c += 1
        if depth_b != 0:
            t_norm = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in parent_s)
            return [(t_norm, "version", None, "", "", False)], idx_c
        tail_after = ln[idx_c + 1 :].strip() if open_b == vi else ""
        if open_b == vi and tail_after and not tail_after.startswith("#"):
            t_norm = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in parent_s)
            return [(t_norm, "version", None, "", "", False)], idx_c + 1
        res_kvs = []
        for es, ee in entries_sp:
            sub_raw = ln[es:ee]
            if not sub_raw.strip():
                continue
            # Parse key path inside ln[es:ee]
            ki = es
            while ki < ee and ln[ki] in (" ", "\t"):
                ki += 1
            ks = []
            ok_k = True
            while True:
                while ki < ee and ln[ki] in (" ", "\t"):
                    ki += 1
                if ki >= ee:
                    ok_k = False
                    break
                if ln[ki] == '"':
                    ki += 1
                    kb = []
                    cl_k = False
                    while ki < ee:
                        if ln[ki] == "\\" and ki + 1 < ee:
                            nx = ln[ki + 1]
                            em = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                            if nx in em:
                                kb.append(em[nx])
                                ki += 2
                                continue
                            if nx in ("u", "U"):
                                hl = 4 if nx == "u" else 8
                                hs = ln[ki + 2 : ki + 2 + hl]
                                if len(hs) == hl and re.fullmatch(r"[0-9A-Fa-f]+", hs):
                                    kb.append(chr(int(hs, 16)))
                                    ki += 2 + hl
                                    continue
                            ok_k = False
                            break
                        if ln[ki] == '"':
                            cl_k = True
                            ki += 1
                            break
                        kb.append(ln[ki])
                        ki += 1
                    if not cl_k or not ok_k:
                        ok_k = False
                        break
                    ks.append("".join(kb))
                elif ln[ki] == "'":
                    eqp = ln.find("'", ki + 1, ee)
                    if eqp == -1:
                        ok_k = False
                        break
                    ks.append(ln[ki + 1 : eqp])
                    ki = eqp + 1
                else:
                    mb = re.match(r"[A-Za-z0-9_-]+", ln[ki:ee])
                    if not mb:
                        ok_k = False
                        break
                    ks.append(mb.group(0))
                    ki += len(mb.group(0))
                while ki < ee and ln[ki] in (" ", "\t"):
                    ki += 1
                if ki < ee and ln[ki] == ".":
                    ki += 1
                    continue
                break
            if not ok_k or not ks or ki >= ee or ln[ki] != "=":
                t_norm = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in parent_s)
                res_kvs.append((t_norm, "version", None, "", "", False))
                continue
            f_segs = parent_s + ks
            np_s = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in f_segs[:-1])
            lf_s = f_segs[-1]
            rvi = ki + 1
            while rvi < ee and ln[rvi] in (" ", "\t"):
                rvi += 1
            sub_rhs = ln[rvi:ee].strip()
            if f_segs == ["package", "version", "workspace"] and sub_rhs == "true":
                res_kvs.append((np_s, lf_s, None, "", "", True))
                continue
            if f_segs == ["package", "version"] and sub_rhs.startswith("{"):
                if re.match(r"""^\{\s*(?:workspace|"workspace"|'workspace')\s*=\s*true\s*,?\s*\}$""", sub_rhs):
                    res_kvs.append((np_s, lf_s, None, "", "", True))
                    continue
            if rvi < ee and ln[rvi] == "{":
                sub_items, _ = _scan_inline_tbl(rvi, f_segs)
                res_kvs.extend(sub_items)
                continue
            # Parse scalar string literal inside ln[rvi:ee]
            dq3, sq3 = '"' * 3, "'" * 3
            sv_out, pr_out, sf_out = None, "", ""
            if ln.startswith(dq3, rvi) and rvi + 3 <= ee:
                ci = rvi + 3
                vb = []
                cls = False
                while ci < ee:
                    if ln.startswith(dq3, ci) and ci + 3 <= ee:
                        cls = True
                        break
                    if ln[ci] == "\\":
                        if ci + 1 >= ee:
                            break
                        nx = ln[ci + 1]
                        em = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                        if nx in em:
                            vb.append(em[nx])
                            ci += 2
                            continue
                        if nx in ("u", "U"):
                            hl = 4 if nx == "u" else 8
                            hs = ln[ci + 2 : ci + 2 + hl]
                            if len(hs) == hl and re.fullmatch(r"[0-9A-Fa-f]+", hs):
                                vb.append(chr(int(hs, 16)))
                                ci += 2 + hl
                                continue
                        cls = False
                        break
                    vb.append(ln[ci])
                    ci += 1
                if cls and not ln[ci + 3 : ee].strip():
                    sv_out = "".join(vb)
                    pr_out = ln[: rvi + 3]
                    sf_out = ln[ci:]
            elif ln.startswith(sq3, rvi) and rvi + 3 <= ee:
                endi = ln.find(sq3, rvi + 3, ee)
                if endi != -1 and not ln[endi + 3 : ee].strip():
                    sv_out = ln[rvi + 3 : endi]
                    pr_out = ln[: rvi + 3]
                    sf_out = ln[endi:]
            elif rvi < ee and ln[rvi] == '"':
                ci = rvi + 1
                vb = []
                cls = False
                while ci < ee:
                    if ln[ci] == '"':
                        cls = True
                        break
                    if ln[ci] == "\\":
                        if ci + 1 >= ee:
                            break
                        nx = ln[ci + 1]
                        em = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                        if nx in em:
                            vb.append(em[nx])
                            ci += 2
                            continue
                        if nx in ("u", "U"):
                            hl = 4 if nx == "u" else 8
                            hs = ln[ci + 2 : ci + 2 + hl]
                            if len(hs) == hl and re.fullmatch(r"[0-9A-Fa-f]+", hs):
                                vb.append(chr(int(hs, 16)))
                                ci += 2 + hl
                                continue
                        cls = False
                        break
                    vb.append(ln[ci])
                    ci += 1
                if cls and not ln[ci + 1 : ee].strip():
                    sv_out = "".join(vb)
                    pr_out = ln[: rvi + 1]
                    sf_out = ln[ci:]
            elif rvi < ee and ln[rvi] == "'":
                endi = ln.find("'", rvi + 1, ee)
                if endi != -1 and not ln[endi + 1 : ee].strip():
                    sv_out = ln[rvi + 1 : endi]
                    pr_out = ln[: rvi + 1]
                    sf_out = ln[endi:]
            res_kvs.append((np_s, lf_s, sv_out, pr_out, sf_out, False))
        return res_kvs, idx_c + 1

    scanned, _ = _scan_inline_tbl(vi, table_segs)
    return scanned if scanned else [base_kv]

def _parse_cargo_raw_im(raw_txt):
    if not raw_txt:
        return False, "", None, None
    has_p, p_nm, p_v, w_v, cs, mls = False, "", None, None, "", ""
    for ln in raw_txt.splitlines():
        if mls:
            mls = _step_toml_ml_im(ln, mls)
            continue
        sh = _parse_toml_sec_im(ln)
        if sh is not None:
            cs = sh
            if cs == "package" or cs.startswith("package."):
                has_p = True
            continue
        for eff_sec, leaf, sval, _, _, _ in _parse_toml_line_kvs(ln, cs):
            if eff_sec == "package" or eff_sec.startswith("package."):
                has_p = True
            if eff_sec == "package" and leaf == "name" and sval is not None and not p_nm:
                p_nm = sval
            elif eff_sec == "package" and leaf == "version" and sval is not None and p_v is None:
                p_v = sval
            elif eff_sec == "workspace.package" and leaf == "version" and sval is not None and w_v is None:
                w_v = sval
        mls = _step_toml_ml_im(ln, mls)
    return has_p, p_nm, p_v, w_v

def _quick_cargo_info(rel_p):
    ab = os.path.join(repo_root, rel_p)
    if not os.path.isfile(ab):
        return False, "", None, None
    with open(ab, "r", encoding="utf-8", errors="ignore") as _cf:
        return _parse_cargo_raw_im(_cf.read())

def _git_cargo_info_im(gref, rel_p):
    try:
        out_s = subprocess.check_output(
            ["git", "-C", repo_root, "show", "%s:%s" % (gref, rel_p)],
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return _parse_cargo_raw_im(out_s)
    except Exception:
        return False, "", None, None

def _lock_has_local_pkg(lock_rel, pkg_nm):
    lp = os.path.join(repo_root, lock_rel)
    if not pkg_nm or not os.path.isfile(lp):
        return False
    in_pkg, cur_nm, has_src = False, "", False
    for ln in open(lp, "r", encoding="utf-8", errors="ignore"):
        sh = _parse_toml_sec_im(ln)
        if sh is not None:
            if in_pkg and cur_nm == pkg_nm and not has_src:
                return True
            in_pkg = (sh == "[[package]]")
            cur_nm, has_src = "", False
            continue
        if in_pkg:
            if re.match(r"""^\s*(?:source|"source"|'source')\s*=""", ln):
                has_src = True
            mn = re.match(r"""^\s*(?:name|"name"|'name')\s*=\s*["']([^"']+)["']""", ln)
            if mn and not cur_nm:
                cur_nm = mn.group(1)
    return in_pkg and cur_nm == pkg_nm and not has_src

_r_hp, _, _, _r_wv = _quick_cargo_info("Cargo.toml")
_, _t_nm, _t_pv, _ = _quick_cargo_info("src-tauri/Cargo.toml")
_indep_root_ws = (not _r_hp) and bool(_r_wv) and bool(_t_pv) and (_r_wv != _t_pv) and (_r_wv != tag[1:])
if _indep_root_ws:
    _im_refs = []
    for _bt in (diff_base_tag, last_tag, last_stable_tag):
        if _bt:
            _tr = tag_tree_ref(_bt)
            if _tr not in _im_refs:
                _im_refs.append(_tr)
    for _hr in ("HEAD", "HEAD~1", "HEAD~2", "HEAD~3"):
        _im_refs.append(_hr)
    for _gr in _im_refs:
        _, _, _, _sr_w = _git_cargo_info_im(_gr, "Cargo.toml")
        _, _, _st_p, _ = _git_cargo_info_im(_gr, "src-tauri/Cargo.toml")
        if _sr_w and _st_p and _sr_w == _st_p:
            _indep_root_ws = False
            break

manifests = []
if os.path.isfile(os.path.join(repo_root, "package.json")):
    manifests.append("package.json")
    if os.path.isfile(os.path.join(repo_root, "package-lock.json")):
        manifests.append("package-lock.json")
if os.path.isfile(os.path.join(repo_root, "Cargo.toml")) and not _indep_root_ws:
    manifests.append("Cargo.toml")
if os.path.isfile(os.path.join(repo_root, "src-tauri/Cargo.toml")):
    manifests.append("src-tauri/Cargo.toml")
if ("Cargo.toml" in manifests or "src-tauri/Cargo.toml" in manifests) and os.path.isfile(os.path.join(repo_root, "Cargo.lock")):
    if "Cargo.toml" in manifests or _lock_has_local_pkg("Cargo.lock", _t_nm):
        manifests.append("Cargo.lock")
if "src-tauri/Cargo.toml" in manifests and os.path.isfile(os.path.join(repo_root, "src-tauri/Cargo.lock")):
    if _lock_has_local_pkg("src-tauri/Cargo.lock", _t_nm):
        manifests.append("src-tauri/Cargo.lock")
def _im_is_safe_rel_path(rel_p, want_dir=False):
    import stat as _im_pstat
    rr_real = os.path.realpath(repo_root)
    cur_p = repo_root
    parts = [pt for pt in rel_p.replace("\\", "/").split("/") if pt and pt != "."]
    if not parts or any(pt == ".." for pt in parts):
        return False
    for idx_p, pt in enumerate(parts):
        cur_p = os.path.join(cur_p, pt)
        if not os.path.lexists(cur_p) or os.path.islink(cur_p):
            return False
        st_m = os.lstat(cur_p).st_mode
        is_last = (idx_p == len(parts) - 1)
        if not is_last:
            if not _im_pstat.S_ISDIR(st_m):
                return False
        else:
            if want_dir and not _im_pstat.S_ISDIR(st_m):
                return False
            if (not want_dir) and not _im_pstat.S_ISREG(st_m):
                return False
    rp = os.path.realpath(cur_p)
    return rp == rr_real or rp.startswith(rr_real + os.sep)

for t_cand in discover_tauri_version_confs():
    if t_cand not in manifests:
        manifests.append(t_cand)
    t_abs = os.path.join(repo_root, t_cand)
    if _im_is_safe_rel_path(t_cand, want_dir=False):
        try:
            td_o = json.load(open(t_abs, "r", encoding="utf-8"))
            tv_r = td_o.get("version") if isinstance(td_o, dict) and "version" in td_o else (td_o.get("package", {}).get("version") if isinstance(td_o, dict) and isinstance(td_o.get("package"), dict) else None)
            if isinstance(tv_r, str) and tv_r.strip().lower().endswith(".json"):
                ref_abs = os.path.normpath(os.path.join(os.path.dirname(t_abs), tv_r.strip()))
                ref_rel = os.path.relpath(ref_abs, repo_root).replace("\\", "/")
                if _im_is_safe_rel_path(ref_rel, want_dir=False) and ref_rel not in manifests:
                    manifests.append(ref_rel)
        except Exception:
            pass
if os.path.isfile(os.path.join(repo_root, "pyproject.toml")):
    manifests.append("pyproject.toml")

tag_policy = os.environ.get("RELEASE_TAG_POLICY", "").strip()
ci_creates_release = False
wf_dir_p = os.path.join(repo_root, ".github", "workflows")
wf_files = []
if _im_is_safe_rel_path(".github/workflows", want_dir=True):
    try:
        for _wfn in sorted(os.listdir(wf_dir_p)):
            if not _wfn.startswith(".") and (_wfn.endswith(".yml") or _wfn.endswith(".yaml")):
                _wf_rel = ".github/workflows/" + _wfn
                if _im_is_safe_rel_path(_wf_rel, want_dir=False):
                    wf_files.append(os.path.join(repo_root, _wf_rel))
    except OSError:
        wf_files = []
has_controlled_tag_gate = any(
    _im_is_safe_rel_path(sp, want_dir=False)
    for sp in ("scripts/verify-release-ci.mjs", "scripts/verify-release-ci.js", "scripts/verify-release-ci.sh", "scripts/verify-release-ci.py")
)
import pathlib, shlex
from typing import Dict, List, Optional, Tuple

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

def _wf_creates_release_for_tag(wtxt: str, t: str, repo_slug: str = "") -> bool:
    return workflow_creates_semver_release(wtxt, target_tags=(t,), repo_slug=repo_slug)

_im_repo_slug = ""
try:
    _ro_u = subprocess.check_output(["git", "-C", repo_root, "config", "--get", "remote.origin.url"], stderr=subprocess.DEVNULL, text=True).strip()
    if _ro_u:
        _im_repo_slug = _parse_git_remote_repo_slug(_ro_u)
except Exception:
    _im_repo_slug = ""
if not _im_repo_slug:
    try:
        for _rnm in subprocess.check_output(["git", "-C", repo_root, "remote"], stderr=subprocess.DEVNULL, text=True).splitlines():
            _rnm = _rnm.strip()
            if _rnm and _rnm != "origin":
                _ru_u = subprocess.check_output(["git", "-C", repo_root, "config", "--get", "remote.%s.url" % _rnm], stderr=subprocess.DEVNULL, text=True).strip()
                _im_repo_slug = _parse_git_remote_repo_slug(_ru_u)
                if _im_repo_slug:
                    break
    except Exception:
        pass

for wf in wf_files:
    if os.path.basename(wf) == "agent-pr-gate.yml" or os.path.islink(wf) or not os.path.isfile(wf):
        continue
    try:
        wtxt = open(wf, "r", encoding="utf-8", errors="ignore").read()
    except OSError:
        continue
    if wtxt.startswith("\ufeff"):
        wtxt = wtxt[1:]
    clean_lns = [_strip_yaml_line_comment(ln) for ln in wtxt.splitlines() if not ln.lstrip().startswith("#")]
    wclean = "\n".join(clean_lns)
    if "verify-release-ci" in wclean or "verify-master-ci" in wclean:
        has_controlled_tag_gate = True
    if _wf_creates_release_for_tag(wtxt, tag, _im_repo_slug):
        ci_creates_release = True
if tag_policy not in ("trunk-first", "adaptive"):
    tag_policy = "trunk-first" if has_controlled_tag_gate else "adaptive"

allowed_asset_pubs = ("external-deploy", "ci-workflow", "local-explicit", "source-only")
ep_clean = env_asset_pub.strip()
cp_clean = cfg_asset_pub.strip()
if ep_clean:
    if ep_clean not in allowed_asset_pubs:
        sys.stderr.write("ERROR: 无效的 RELEASE_ASSET_PUBLISHER='%s'\n" % ep_clean)
        sys.exit(1)
    asset_publisher = ep_clean
    asset_publisher_source = "env"
elif cp_clean:
    if cp_clean not in allowed_asset_pubs:
        sys.stderr.write("ERROR: 无效的 DEFAULT_RELEASE_ASSET_PUBLISHER='%s'\n" % cp_clean)
        sys.exit(1)
    asset_publisher = cp_clean
    asset_publisher_source = "repo_config"
elif ci_creates_release:
    asset_publisher = "ci-workflow"
    asset_publisher_source = "ci_workflow_detected"
else:
    asset_publisher = "unspecified"
    asset_publisher_source = "default_fail_closed"
local_asset_upload_allowed = (asset_publisher == "local-explicit")

doc_coverage_script = ""
for dc_cand in ("scripts/release-doc-coverage.mjs", "scripts/release-doc-coverage.js", "scripts/release-doc-coverage.ts", "scripts/release-doc-coverage.py"):
    dc_ab = os.path.join(repo_root, dc_cand)
    if not os.path.islink(dc_ab) and os.path.isfile(dc_ab):
        doc_coverage_script = dc_cand
        break

scope_data = {
    "tag": tag,
    "last_tag": last_tag,
    "diff_base_tag": diff_base_tag,
    "last_stable_tag": last_stable_tag,
    "notes_start_tag": notes_start_tag,
    "trunk_ref": trunk_ref,
    "freeze_sha": effective_freeze,
    "init_head_sha": head_sha,
    "baseline_mode": baseline_mode,
    "entrypoint_files": entrypoint_files,
    "sticky_full_since_stable": (force_full_stable == "1"),
    "tag_policy": tag_policy,
    "ci_creates_release": ci_creates_release,
    "asset_publisher": asset_publisher,
    "asset_publisher_source": asset_publisher_source,
    "local_asset_upload_allowed": local_asset_upload_allowed,
    "doc_coverage_script": doc_coverage_script,
    "changed_prod_files": changed_prod,
    "full_cycle_prod_count": len(full_cycle_prod),
    "migration_files": migration_files,
    "env_templates_changed": env_templates,
    "golden_ids": golden_ids,
    "detected_manifests": manifests,
}
import hashlib, time as _im_time
_im_tx = "%d.%d.%s" % (os.getpid(), _im_time.time_ns(), os.urandom(4).hex())
scope_tmp = "%s.tmp.%s" % (scope_file, _im_tx)
with open(scope_tmp, "w", encoding="utf-8") as sf:
    json.dump(scope_data, sf, indent=2, ensure_ascii=False)
os.replace(scope_tmp, scope_file)
stale_plan_p = os.path.join(qa_dir, "publish-plan.json")
if os.path.lexists(stale_plan_p):
    os.unlink(stale_plan_p)

def _im_compute_qa_seal(qd):
    import stat as _seal_stat
    h = hashlib.sha256()
    for fn in ("scope.json", "build.json", "matrix.json"):
        p = os.path.join(qd, fn)
        if os.path.lexists(p):
            if not _seal_stat.S_ISREG(os.lstat(p).st_mode):
                return None
            with open(p, "rb") as fh:
                h.update(fn.encode("utf-8") + b"\0" + fh.read() + b"\0")
    ev_d = os.path.join(qd, "evidence")
    if os.path.lexists(ev_d):
        if os.path.islink(ev_d) or not os.path.isdir(ev_d):
            return None
        for wroot, wdirs, wfiles in os.walk(ev_d, topdown=True, followlinks=False):
            wdirs.sort()
            for d in wdirs:
                if os.path.islink(os.path.join(wroot, d)):
                    return None
            rel_d = os.path.relpath(wroot, ev_d).replace("\\", "/")
            if rel_d != ".":
                h.update(b"evdir:" + rel_d.encode("utf-8") + b"\0")
            for fn in sorted(wfiles):
                ep = os.path.join(wroot, fn)
                if not _seal_stat.S_ISREG(os.lstat(ep).st_mode):
                    return None
                rel_ep = os.path.relpath(ep, ev_d).replace("\\", "/")
                with open(ep, "rb") as ef:
                    h.update(b"ev:" + rel_ep.encode("utf-8") + b"\0" + ef.read() + b"\0")
    dmg_p = os.path.join(qd, "dmg-verified.json")
    if os.path.lexists(dmg_p):
        if not _seal_stat.S_ISREG(os.lstat(dmg_p).st_mode):
            return None
        try:
            d_obj = json.load(open(dmg_p, "r", encoding="utf-8"))
            if not isinstance(d_obj, dict):
                return None
            if isinstance(d_obj.get("local_qa_artifacts"), list):
                lqa = d_obj["local_qa_artifacts"]
            elif isinstance(d_obj.get("artifacts"), list):
                lqa = d_obj["artifacts"]
            elif d_obj.get("artifact_role", "local_qa") == "local_qa" and d_obj.get("dmg_filename"):
                lqa = [d_obj]
            else:
                lqa = []
            pairs = sorted((str(x.get("dmg_filename", "")), str(x.get("sha256", "")).lower()) for x in lqa if isinstance(x, dict) and x.get("dmg_filename"))
            for dfn, dsh in pairs:
                h.update(b"dmg_qa:" + dfn.encode("utf-8") + b"\0" + dsh.encode("utf-8") + b"\0")
        except Exception:
            return None
    nd_p = os.path.join(qd, "LOCAL_DIST_ARTIFACTS.json")
    if os.path.lexists(nd_p):
        if not _seal_stat.S_ISREG(os.lstat(nd_p).st_mode):
            return None
        try:
            n_obj = json.load(open(nd_p, "r", encoding="utf-8"))
            if not isinstance(n_obj, dict) or not isinstance(n_obj.get("artifacts"), list):
                return None
            npairs = sorted((str(x.get("filename", "")), str(x.get("sha256", "")).lower()) for x in n_obj["artifacts"] if isinstance(x, dict) and x.get("filename"))
            for nfn, nsh in npairs:
                h.update(b"nd_qa:" + nfn.encode("utf-8") + b"\0" + nsh.encode("utf-8") + b"\0")
        except Exception:
            return None
    return h.hexdigest()

def _im_sync_existing_ledgers():
    dmg_lp = os.path.join(qa_dir, "dmg-verified.json")
    nd_lp = os.path.join(qa_dir, "LOCAL_DIST_ARTIFACTS.json")
    dist_sp = os.path.join(qa_dir, "SHA256SUMS.txt")
    dmg_qa_items = []
    dmg_rem_items = []
    nd_items = []
    ledgers_valid = True
    import stat as _im_lstat
    for lp_chk in (dmg_lp, nd_lp):
        if os.path.lexists(lp_chk) and (os.path.islink(lp_chk) or not _im_lstat.S_ISREG(os.lstat(lp_chk).st_mode)):
            ledgers_valid = False
    if ledgers_valid and os.path.isfile(dmg_lp):
        try:
            d_obj = json.load(open(dmg_lp, "r", encoding="utf-8"))
            if isinstance(d_obj, dict) and d_obj.get("verified_sha") == head_sha:
                d_dirty = (d_obj.get("asset_publisher") != asset_publisher)
                d_obj["asset_publisher"] = asset_publisher
                if isinstance(d_obj.get("local_qa_artifacts"), list):
                    raw_dl = d_obj["local_qa_artifacts"]
                elif isinstance(d_obj.get("artifacts"), list):
                    raw_dl = d_obj["artifacts"]
                elif d_obj.get("dmg_filename") and d_obj.get("sha256") and d_obj.get("artifact_role", "local_qa") == "local_qa":
                    raw_dl = [dict(d_obj)]
                else:
                    raw_dl = []
                if isinstance(d_obj.get("remote_official_artifacts"), list):
                    dmg_rem_items = [rx for rx in d_obj["remote_official_artifacts"] if isinstance(rx, dict) and rx.get("dmg_filename")]
                for dx in raw_dl:
                    if isinstance(dx, dict) and dx.get("dmg_filename") and dx.get("sha256"):
                        nd_flag = bool(asset_publisher == "local-explicit" and dx.get("mounted_ok") is True and dx.get("codesign") == "verified_strict")
                        if dx.get("distributable") is not nd_flag:
                            dx["distributable"] = nd_flag
                            d_dirty = True
                        dmg_qa_items.append(dx)
                if d_obj.get("local_qa_artifacts") != dmg_qa_items:
                    d_obj["local_qa_artifacts"] = dmg_qa_items
                    d_dirty = True
                if d_obj.get("artifacts") != dmg_qa_items:
                    d_obj["artifacts"] = dmg_qa_items
                    d_dirty = True
                new_dd = [x for x in dmg_qa_items if x.get("distributable") is True]
                if d_obj.get("distributable_artifacts") != new_dd:
                    d_obj["distributable_artifacts"] = new_dd
                    d_dirty = True
                if d_obj.get("artifact_role", "local_qa") == "local_qa" and d_obj.get("dmg_filename"):
                    td_flag = bool(asset_publisher == "local-explicit" and d_obj.get("mounted_ok") is True and d_obj.get("codesign") == "verified_strict")
                    if d_obj.get("distributable") is not td_flag:
                        d_obj["distributable"] = td_flag
                        d_dirty = True
                if d_dirty:
                    dtmp = "%s.tmp.%s" % (dmg_lp, _im_tx)
                    with open(dtmp, "w", encoding="utf-8") as dfh:
                        json.dump(d_obj, dfh, indent=2)
                    os.replace(dtmp, dmg_lp)
            else:
                ledgers_valid = False
        except Exception:
            ledgers_valid = False
    if ledgers_valid and os.path.isfile(nd_lp):
        try:
            n_obj = json.load(open(nd_lp, "r", encoding="utf-8"))
            if isinstance(n_obj, dict) and n_obj.get("verified_sha") == head_sha and isinstance(n_obj.get("artifacts"), list):
                n_dirty = (n_obj.get("asset_publisher") != asset_publisher)
                n_obj["asset_publisher"] = asset_publisher
                for nx in n_obj["artifacts"]:
                    if isinstance(nx, dict) and nx.get("filename") and nx.get("sha256"):
                        nn_flag = bool(asset_publisher == "local-explicit")
                        if nx.get("distributable") is not nn_flag:
                            nx["distributable"] = nn_flag
                            n_dirty = True
                        nd_items.append(nx)
                if n_dirty:
                    ntmp = "%s.tmp.%s" % (nd_lp, _im_tx)
                    with open(ntmp, "w", encoding="utf-8") as nfh:
                        json.dump(n_obj, nfh, indent=2)
                    os.replace(ntmp, nd_lp)
            else:
                ledgers_valid = False
        except Exception:
            ledgers_valid = False
    has_uns_dmg = any(not (x.get("mounted_ok") is True and x.get("codesign") == "verified_strict") for x in dmg_qa_items)
    if ledgers_valid and asset_publisher == "local-explicit" and not has_uns_dmg and (dmg_qa_items or nd_items):
        pairs = []
        disk_ok = True
        for dx in dmg_qa_items:
            dp = str(dx.get("dmg_path", ""))
            if not dp or os.path.islink(dp) or not os.path.isfile(dp):
                disk_ok = False
                break
            hh = hashlib.sha256(open(dp, "rb").read()).hexdigest()
            if hh.lower() != str(dx.get("sha256", "")).lower():
                disk_ok = False
                break
            pairs.append((dx["sha256"], dx["dmg_filename"]))
        if disk_ok:
            for nx in nd_items:
                np = str(nx.get("path", ""))
                if not np or os.path.islink(np) or not os.path.isfile(np):
                    disk_ok = False
                    break
                hh = hashlib.sha256(open(np, "rb").read()).hexdigest()
                if hh.lower() != str(nx.get("sha256", "")).lower():
                    disk_ok = False
                    break
                pairs.append((nx["sha256"], nx["filename"]))
        if disk_ok and pairs:
            dist_tmp = "%s.tmp.%s" % (dist_sp, _im_tx)
            with open(dist_tmp, "w", encoding="utf-8") as sfh:
                for sh_v, fn_v in pairs:
                    sfh.write("%s  %s\n" % (sh_v, fn_v))
            os.replace(dist_tmp, dist_sp)
        elif os.path.lexists(dist_sp):
            os.unlink(dist_sp)
    elif os.path.lexists(dist_sp):
        os.unlink(dist_sp)

    qa_app_p = os.path.join(qa_dir, "QA_APPROVED")
    qa_seal_p = os.path.join(qa_dir, "QA_APPROVED_SEAL")
    ev_ver_p = os.path.join(qa_dir, "EVIDENCE_VERIFIED")
    ev_seal_p = os.path.join(qa_dir, "EVIDENCE_SEAL")
    rep_md_p = os.path.join(qa_dir, "RELEASE_VERIFICATION.md")
    mat_p = os.path.join(qa_dir, "matrix.json")
    def _im_exact_tok(fp, exp_s):
        if not exp_s or not os.path.lexists(fp) or os.path.islink(fp) or not _im_lstat.S_ISREG(os.lstat(fp).st_mode):
            return False
        eb = exp_s.encode("utf-8")
        return open(fp, "rb").read() in (eb, eb + b"\n")

    cur_seal = _im_compute_qa_seal(qa_dir)
    if (
        cur_seal is not None
        and _im_exact_tok(ev_ver_p, head_sha)
        and os.path.lexists(ev_seal_p)
        and not os.path.islink(ev_seal_p)
        and _im_lstat.S_ISREG(os.lstat(ev_seal_p).st_mode)
        and not _im_exact_tok(ev_seal_p, cur_seal)
    ):
        for stale_f in (ev_ver_p, ev_seal_p):
            if os.path.lexists(stale_f) and not os.path.islink(stale_f):
                os.unlink(stale_f)
    qa_fresh = (
        cur_seal is not None
        and _im_exact_tok(ev_ver_p, head_sha)
        and _im_exact_tok(ev_seal_p, cur_seal)
        and _im_exact_tok(qa_app_p, head_sha)
        and _im_exact_tok(qa_seal_p, cur_seal)
    )
    if qa_fresh and os.path.lexists(mat_p) and not os.path.islink(mat_p) and _im_lstat.S_ISREG(os.lstat(mat_p).st_mode):
        try:
            mat_d = json.load(open(mat_p, "r", encoding="utf-8"))
            m_items = mat_d.get("items", []) if isinstance(mat_d, dict) else []
            pass_cnt = sum(1 for x in m_items if isinstance(x, dict) and str(x.get("status") or "").strip() == "PASS")
            skip_cnt = sum(1 for x in m_items if isinstance(x, dict) and str(x.get("status") or "").strip() == "SKIP_EXTERNAL")
            summary_str = ("%d/%d PASS" % (pass_cnt, len(m_items))) if skip_cnt == 0 else ("%d PASS + %d SKIP_EXTERNAL (contract-tested) / %d total" % (pass_cnt, skip_cnt, len(m_items)))
            b_label = "%s (diff base: `%s`, release-notes base: `%s`)" % (
                scope_data.get("baseline_mode", "strict_delta"),
                scope_data.get("diff_base_tag") or scope_data.get("last_tag") or "INITIAL",
                scope_data.get("notes_start_tag") or scope_data.get("last_stable_tag") or "INITIAL",
            )
            rep_lines = [
                "### Internal QA Verification Report (%s) — Do Not Paste Into Public Release Body" % tag,
                "- Verified Commit: `%s` (Freeze Anchor: `%s`, Baseline: %s)" % (head_sha[:7], str(scope_data.get("freeze_sha", ""))[:7], b_label),
                "- Asset Publisher Policy: `%s` (CI creates Release: `%s`)" % (asset_publisher, str(bool(ci_creates_release)).lower()),
                "- Feature & Golden Journey Matrix: **%s** (100%% diff traceability, persistence reload & zero-error telemetry)" % summary_str,
            ]
            for art in dmg_qa_items:
                rep_lines.append("- Local QA Build (non-distributable=%s): `%s` (`SHA256: %s`, codesign: `%s`)" % (str(not bool(art.get("distributable", False))).lower(), art.get("dmg_filename"), art.get("sha256"), art.get("codesign")))
            for rart in dmg_rem_items:
                rep_lines.append("- Remote Official Audited Artifact (read-only): `%s` (`SHA256: %s`, codesign: `%s`)" % (rart.get("dmg_filename"), rart.get("sha256"), rart.get("codesign")))
            for nart in nd_items:
                rep_lines.append("- Local Non-DMG Verified Artifact (distributable=%s): `%s` (`SHA256: %s`)" % (str(bool(nart.get("distributable", False))).lower(), nart.get("filename"), nart.get("sha256")))
            if scope_data.get("migration_files") or scope_data.get("env_templates_changed"):
                rep_lines.append("- Migration / Env Notice: touched `%s`" % ", ".join(scope_data.get("migration_files", []) + scope_data.get("env_templates_changed", [])))
            rep_tmp = "%s.tmp.%s" % (rep_md_p, _im_tx)
            with open(rep_tmp, "w", encoding="utf-8") as rfh:
                rfh.write("\n".join(rep_lines) + "\n")
            os.replace(rep_tmp, rep_md_p)
        except Exception:
            pass
    else:
        for stale_q in (qa_app_p, qa_seal_p, rep_md_p):
            if os.path.lexists(stale_q) and not os.path.islink(stale_q):
                os.unlink(stale_q)

_im_sync_existing_ledgers()

matrix_file = os.path.join(qa_dir, "matrix.json")
if not os.path.isfile(matrix_file):
    skeleton = {
        "tag": tag,
        "tested_sha": "",
        "items": [],
    }
    with open(matrix_file, "w", encoding="utf-8") as mf:
        json.dump(skeleton, mf, indent=2, ensure_ascii=False)

print("FREEZE_SHA=%s" % scope_data["freeze_sha"])
print("LAST_TAG=%s" % (last_tag or "NONE_FIRST_RELEASE"))
print("DIFF_BASE_TAG=%s" % (diff_base_tag or "NONE_FIRST_RELEASE"))
print("LAST_STABLE_TAG=%s" % (last_stable_tag or "NONE_FIRST_STABLE"))
print("NOTES_START_TAG=%s" % (notes_start_tag or "NONE_FIRST_RELEASE"))
print("BASELINE_MODE=%s" % baseline_mode)
print("TAG_POLICY=%s" % tag_policy)
print("CI_CREATES_RELEASE=%s" % ("true" if ci_creates_release else "false"))
print("ASSET_PUBLISHER=%s" % asset_publisher)
print("ASSET_PUBLISHER_SOURCE=%s" % asset_publisher_source)
print("LOCAL_ASSET_UPLOAD_ALLOWED=%s" % ("true" if local_asset_upload_allowed else "false"))
if doc_coverage_script:
    print("DOC_COVERAGE_SCRIPT=%s" % doc_coverage_script)
print("CHANGED_PROD_COUNT=%d" % len(changed_prod))
print("GOLDEN_JOURNEYS_COUNT=%d" % len(golden_ids))
print("MANIFESTS=%s" % (",".join(manifests) if manifests else "NONE_TAG_ONLY"))
if not golden_ids:
    print("GOLDEN_STATUS=MISSING_NEEDS_INIT (请先初始化 docs/GOLDEN_JOURNEYS.md 定义至少 S01..S03 核心黄金主干)")
if migration_files or env_templates:
    print("MIGRATION_OR_ENV_ALERT=%s" % ",".join(migration_files + env_templates))
PY
    ;;

  sync-version)
    TAG="${2:?用法: scripts/release-preflight.sh sync-version <vX.Y.Z>}"
    validate_tag_and_qa_dir "$TAG"
    require_release_branch "$TAG"
    RAW_VER="${TAG#v}"

    python3 - "$REPO_ROOT" "$RAW_VER" "$QA_DIR" <<'PY'
import glob
import json
import os
import re
import stat
import subprocess
import sys
import time

repo_root, ver, qa_dir = sys.argv[1:4]
real_repo_root = os.path.realpath(repo_root)
updated = []
staged_writes = {}

def _check_manifest_path_safe(rel_p):
    norm_rel = rel_p.replace("\\", "/").strip("/")
    parts = [pt for pt in norm_rel.split("/") if pt and pt != "."]
    if not parts:
        raise ValueError("Empty manifest path: %s" % rel_p)
    cur = repo_root
    for idx_p, part in enumerate(parts):
        if part == "..":
            raise ValueError("Refusing parent traversal in manifest path: %s" % rel_p)
        cur = os.path.join(cur, part)
        if os.path.lexists(cur):
            st_m = os.lstat(cur).st_mode
            if stat.S_ISLNK(st_m):
                raise ValueError("Refusing to traverse or modify symlinked manifest path: %s" % rel_p)
            if idx_p < len(parts) - 1:
                if not stat.S_ISDIR(st_m):
                    raise ValueError("Parent component is not a directory in manifest path: %s" % rel_p)
            else:
                if not stat.S_ISREG(st_m):
                    raise ValueError("Refusing to read or overwrite non-regular manifest file: %s" % rel_p)
    rp = os.path.realpath(cur)
    if os.path.commonpath([real_repo_root, rp]) != real_repo_root:
        raise ValueError("Manifest path escapes repository root: %s" % rel_p)
    return cur

def _is_safe_manifest_file(rel_p):
    p = os.path.join(repo_root, rel_p)
    if not os.path.lexists(p):
        return False
    _check_manifest_path_safe(rel_p)
    return stat.S_ISREG(os.lstat(p).st_mode)

def _read_manifest_text(rel_p, newline=None):
    if rel_p in staged_writes:
        return staged_writes[rel_p]
    p = _check_manifest_path_safe(rel_p)
    with open(p, "r", encoding="utf-8", newline=newline) as fh:
        return fh.read()

for pkg_rel in ("package.json",):
    if _is_safe_manifest_file(pkg_rel):
        raw = _read_manifest_text(pkg_rel)
        data = json.loads(raw)
        if isinstance(data, dict) and "version" in data:
            old_ver = str(data["version"])
            if old_ver != ver:
                pat = re.compile(r'^([ \t]{0,4}"version"\s*:\s*")' + re.escape(old_ver) + r'(")', re.M)
                new_raw, n = pat.subn(r"\g<1>" + ver + r"\2", raw, count=1)
                ok = False
                if n == 1:
                    try:
                        ok = str(json.loads(new_raw).get("version")) == ver
                    except Exception:
                        ok = False
                if not ok:
                    data["version"] = ver
                    new_raw = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
                staged_writes[pkg_rel] = new_raw
            updated.append(pkg_rel)

lock_rel = "package-lock.json"
if "package.json" in updated and _is_safe_manifest_file(lock_rel):
    ldata = json.loads(_read_manifest_text(lock_rel))
    lchanged = False
    has_lver = False
    if isinstance(ldata, dict):
        if "version" in ldata:
            has_lver = True
            if str(ldata["version"]) != ver:
                ldata["version"] = ver
                lchanged = True
        pkgs = ldata.get("packages")
        if isinstance(pkgs, dict) and isinstance(pkgs.get(""), dict) and "version" in pkgs[""]:
            has_lver = True
            if str(pkgs[""]["version"]) != ver:
                pkgs[""]["version"] = ver
                lchanged = True
    if has_lver:
        if lchanged:
            staged_writes[lock_rel] = json.dumps(ldata, indent=2, ensure_ascii=False) + "\n"
        updated.append(lock_rel)

tauri_cands = []
esc_root = glob.escape(repo_root)
for pat in ("src-tauri/tauri.conf.json", "src-tauri/tauri.*.conf.json", "tauri.conf.json", "tauri.*.conf.json"):
    for ab in sorted(glob.glob(os.path.join(esc_root, pat))):
        rel = os.path.relpath(ab, repo_root).replace("\\", "/")
        if _is_safe_manifest_file(rel) and rel not in tauri_cands:
            tauri_cands.append(rel)

def _sync_json_pkg_version_file(pkg_rel_p):
    raw_j = staged_writes[pkg_rel_p] if pkg_rel_p in staged_writes else _read_manifest_text(pkg_rel_p)
    jdata = json.loads(raw_j)
    if not isinstance(jdata, dict) or "version" not in jdata or not isinstance(jdata["version"], str):
        sys.stderr.write("ERROR: Tauri 版本引用目标 %s 缺少有效的字符串 version 字段！\n" % pkg_rel_p)
        sys.exit(1)
    old_jv = str(jdata["version"])
    if old_jv != ver:
        jpat = re.compile(r'^([ \t]{0,4}"version"\s*:\s*")' + re.escape(old_jv) + r'(")', re.M)
        new_jraw, jn = jpat.subn(r"\g<1>" + ver + r"\2", raw_j, count=1)
        jok = False
        if jn == 1:
            try:
                jok = str(json.loads(new_jraw).get("version")) == ver
            except Exception:
                jok = False
        if not jok:
            jdata["version"] = ver
            new_jraw = json.dumps(jdata, indent=2, ensure_ascii=False) + "\n"
        staged_writes[pkg_rel_p] = new_jraw
    if pkg_rel_p not in updated:
        updated.append(pkg_rel_p)

for tauri_rel in tauri_cands:
    if _is_safe_manifest_file(tauri_rel):
        data = json.loads(_read_manifest_text(tauri_rel))
        if not isinstance(data, dict):
            continue
        changed = False
        t_has_top = "version" in data
        t_has_pkg = (not t_has_top) and isinstance(data.get("package"), dict) and "version" in data["package"]
        if t_has_top or t_has_pkg:
            cur_tv = data["version"] if t_has_top else data["package"]["version"]
            if isinstance(cur_tv, str) and cur_tv.strip().lower().endswith(".json"):
                t_abs_dir = os.path.dirname(_check_manifest_path_safe(tauri_rel))
                ref_abs_p = os.path.normpath(os.path.join(t_abs_dir, cur_tv.strip()))
                ref_rel_p = os.path.relpath(ref_abs_p, repo_root).replace("\\", "/")
                if ref_rel_p.startswith("..") or not os.path.lexists(ref_abs_p):
                    sys.stderr.write("ERROR: %s version 引用路径越界或目标文件不存在: %r\n" % (tauri_rel, cur_tv))
                    sys.exit(1)
                _check_manifest_path_safe(ref_rel_p)
                _sync_json_pkg_version_file(ref_rel_p)
                if tauri_rel not in updated:
                    updated.append(tauri_rel)
            else:
                if cur_tv != ver:
                    if t_has_top:
                        data["version"] = ver
                    else:
                        data["package"]["version"] = ver
                    changed = True
                if tauri_rel not in updated:
                    updated.append(tauri_rel)
        if changed:
            staged_writes[tauri_rel] = json.dumps(data, indent=2, ensure_ascii=False) + "\n"

def _step_toml_ml(raw_line, state_str):
    if "|" in state_str:
        ml_delim, arr_s = state_str.split("|", 1)
        arr_depth = int(arr_s[4:] if arr_s.startswith("ARR:") else arr_s)
    elif state_str.startswith("ARR:"):
        ml_delim, arr_depth = "", int(state_str[4:])
    else:
        ml_delim, arr_depth = state_str, 0
    i, n, in_sq, in_dq = 0, len(raw_line), False, False
    while i < n:
        if ml_delim:
            if ml_delim == '"""' and raw_line[i] == "\\":
                i += 2
                continue
            if raw_line.startswith(ml_delim, i):
                ml_delim = ""
                i += 3
                continue
            i += 1
        else:
            ch = raw_line[i]
            if not in_sq and not in_dq and ch == "#":
                break
            if not in_sq and not in_dq and raw_line.startswith('"""', i):
                ml_delim = '"""'
                i += 3
                continue
            if not in_dq and not in_sq and raw_line.startswith("'" * 3, i):
                ml_delim = "'" * 3
                i += 3
                continue
            if ch == '"' and not in_sq:
                in_dq = not in_dq
            elif ch == "'" and not in_dq:
                in_sq = not in_sq
            elif ch == "\\" and in_dq:
                i += 2
                continue
            elif not in_sq and not in_dq:
                if ch == "[":
                    arr_depth += 1
                elif ch == "]":
                    arr_depth = max(0, arr_depth - 1)
            i += 1
    if ml_delim and arr_depth > 0:
        return "%s|ARR:%d" % (ml_delim, arr_depth)
    if ml_delim:
        return ml_delim
    if arr_depth > 0:
        return "ARR:%d" % arr_depth
    return ""

def _parse_toml_sec(raw_line):
    s = raw_line.strip()
    if not s.startswith("["):
        return None
    is_aot = s.startswith("[[")
    i = 2 if is_aot else 1
    n = len(s)
    segs = []
    while True:
        while i < n and s[i] in (" ", "\t"):
            i += 1
        if i >= n:
            return "[invalid]"
        if s[i] == '"':
            i += 1
            buf = []
            closed = False
            while i < n:
                ch = s[i]
                if ch == "\\":
                    if i + 1 >= n:
                        return "[invalid]"
                    nx = s[i + 1]
                    esc_map = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                    if nx in esc_map:
                        buf.append(esc_map[nx])
                        i += 2
                        continue
                    if nx in ("u", "U"):
                        hl = 4 if nx == "u" else 8
                        hs = s[i + 2 : i + 2 + hl]
                        if len(hs) != hl or not re.fullmatch(r"[0-9A-Fa-f]+", hs):
                            return "[invalid]"
                        buf.append(chr(int(hs, 16)))
                        i += 2 + hl
                        continue
                    return "[invalid]"
                if ch == '"':
                    closed = True
                    i += 1
                    break
                buf.append(ch)
                i += 1
            if not closed:
                return "[invalid]"
            segs.append("".join(buf))
        elif s[i] == "'":
            end_q = s.find("'", i + 1)
            if end_q == -1:
                return "[invalid]"
            segs.append(s[i + 1 : end_q])
            i = end_q + 1
        else:
            m_bk = re.match(r"[A-Za-z0-9_-]+", s[i:])
            if not m_bk:
                return "[invalid]"
            segs.append(m_bk.group(0))
            i += len(m_bk.group(0))
        while i < n and s[i] in (" ", "\t"):
            i += 1
        if i < n and s[i] == ".":
            i += 1
            continue
        break
    if not segs:
        return "[invalid]"
    if is_aot:
        if not s.startswith("]]", i):
            return "[invalid]"
        i += 2
    else:
        if i >= n or s[i] != "]" or s.startswith("]]", i):
            return "[invalid]"
        i += 1
    tail = s[i:].strip()
    if tail and not tail.startswith("#"):
        return None if tail.startswith(",") else "[invalid]"
    norm_segs = [sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in segs]
    norm = ".".join(norm_segs)
    return ("[[" + norm + "]]") if is_aot else norm

def _split_toml_norm_sec(sec_s):
    if sec_s.startswith("["):
        return None
    if not sec_s:
        return []
    out, i, n = [], 0, len(sec_s)
    while i < n:
        if sec_s[i] == '"':
            j = i + 1
            buf = []
            while j < n:
                if sec_s[j] == "\\" and j + 1 < n:
                    buf.append(sec_s[j : j + 2])
                    j += 2
                    continue
                if sec_s[j] == '"':
                    break
                buf.append(sec_s[j])
                j += 1
            out.append(json.loads('"' + "".join(buf) + '"'))
            i = j + 1
        else:
            j = sec_s.find(".", i)
            if j == -1:
                out.append(sec_s[i:])
                break
            out.append(sec_s[i:j])
            i = j
        if i < n and sec_s[i] == ".":
            i += 1
    return out

def _parse_toml_kv_assignment(raw_line, cur_sec):
    sec_segs = _split_toml_norm_sec(cur_sec)
    if sec_segs is None:
        return None
    ln = raw_line.rstrip("\r\n")
    n = len(ln)
    i = 0
    while i < n and ln[i] in (" ", "\t"):
        i += 1
    if i >= n or ln[i] in ("#", "["):
        return None
    ksegs = []
    while True:
        while i < n and ln[i] in (" ", "\t"):
            i += 1
        if i >= n:
            return None
        if ln[i] == '"':
            i += 1
            buf = []
            closed = False
            while i < n:
                ch = ln[i]
                if ch == "\\":
                    if i + 1 >= n:
                        return None
                    nx = ln[i + 1]
                    esc_map = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                    if nx in esc_map:
                        buf.append(esc_map[nx])
                        i += 2
                        continue
                    if nx in ("u", "U"):
                        hl = 4 if nx == "u" else 8
                        hs = ln[i + 2 : i + 2 + hl]
                        if len(hs) != hl or not re.fullmatch(r"[0-9A-Fa-f]+", hs):
                            return None
                        buf.append(chr(int(hs, 16)))
                        i += 2 + hl
                        continue
                    return None
                if ch == '"':
                    closed = True
                    i += 1
                    break
                buf.append(ch)
                i += 1
            if not closed:
                return None
            ksegs.append("".join(buf))
        elif ln[i] == "'":
            eq_q = ln.find("'", i + 1)
            if eq_q == -1:
                return None
            ksegs.append(ln[i + 1 : eq_q])
            i = eq_q + 1
        else:
            m_bk = re.match(r"[A-Za-z0-9_-]+", ln[i:])
            if not m_bk:
                return None
            ksegs.append(m_bk.group(0))
            i += len(m_bk.group(0))
        while i < n and ln[i] in (" ", "\t"):
            i += 1
        if i < n and ln[i] == ".":
            i += 1
            continue
        break
    if not ksegs or i >= n or ln[i] != "=":
        return None
    full_segs = sec_segs + ksegs
    norm_parent = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in full_segs[:-1])
    leaf = full_segs[-1]
    vi = i + 1
    while vi < n and ln[vi] in (" ", "\t"):
        vi += 1
    rhs = ln[vi:]
    dq3, sq3 = '"' * 3, "'" * 3
    str_val, pre_s, suf_s = None, "", ""
    if rhs.startswith(dq3):
        ci = vi + 3
        vbuf = []
        closed_s = False
        while ci < n:
            if ln.startswith(dq3, ci):
                closed_s = True
                break
            if ln[ci] == "\\":
                if ci + 1 >= n:
                    break
                nx = ln[ci + 1]
                esc_map = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                if nx in esc_map:
                    vbuf.append(esc_map[nx])
                    ci += 2
                    continue
                if nx in ("u", "U"):
                    hl = 4 if nx == "u" else 8
                    hs = ln[ci + 2 : ci + 2 + hl]
                    if len(hs) == hl and re.fullmatch(r"[0-9A-Fa-f]+", hs):
                        vbuf.append(chr(int(hs, 16)))
                        ci += 2 + hl
                        continue
                closed_s = False
                break
            vbuf.append(ln[ci])
            ci += 1
        if closed_s:
            tail_s = ln[ci + 3 :].strip()
            if not tail_s or tail_s.startswith("#"):
                str_val = "".join(vbuf)
                pre_s = ln[: vi + 3]
                suf_s = ln[ci:]
    elif rhs.startswith(sq3):
        end_i = ln.find(sq3, vi + 3)
        if end_i != -1:
            tail_s = ln[end_i + 3 :].strip()
            if not tail_s or tail_s.startswith("#"):
                str_val = ln[vi + 3 : end_i]
                pre_s = ln[: vi + 3]
                suf_s = ln[end_i:]
    elif rhs.startswith('"'):
        ci = vi + 1
        vbuf = []
        closed_s = False
        while ci < n:
            if ln[ci] == '"':
                closed_s = True
                break
            if ln[ci] == "\\":
                if ci + 1 >= n:
                    break
                nx = ln[ci + 1]
                esc_map = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                if nx in esc_map:
                    vbuf.append(esc_map[nx])
                    ci += 2
                    continue
                if nx in ("u", "U"):
                    hl = 4 if nx == "u" else 8
                    hs = ln[ci + 2 : ci + 2 + hl]
                    if len(hs) == hl and re.fullmatch(r"[0-9A-Fa-f]+", hs):
                        vbuf.append(chr(int(hs, 16)))
                        ci += 2 + hl
                        continue
                closed_s = False
                break
            vbuf.append(ln[ci])
            ci += 1
        if closed_s:
            tail_s = ln[ci + 1 :].strip()
            if not tail_s or tail_s.startswith("#"):
                str_val = "".join(vbuf)
                pre_s = ln[: vi + 1]
                suf_s = ln[ci:]
    elif rhs.startswith("'"):
        end_i = ln.find("'", vi + 1)
        if end_i != -1:
            tail_s = ln[end_i + 1 :].strip()
            if not tail_s or tail_s.startswith("#"):
                str_val = ln[vi + 1 : end_i]
                pre_s = ln[: vi + 1]
                suf_s = ln[end_i:]
    is_ws_inherit = False
    if full_segs == ["package", "version", "workspace"]:
        if re.match(r"^true(?:\s*(?:#.*)?)$", rhs):
            is_ws_inherit = True
    elif full_segs == ["package", "version"] and rhs.startswith("{"):
        if re.match(r"""^\{\s*(?:workspace|"workspace"|'workspace')\s*=\s*true\s*,?\s*\}(?:\s*(?:#.*)?)$""", rhs):
            is_ws_inherit = True
    return norm_parent, leaf, str_val, pre_s, suf_s, is_ws_inherit

def _parse_toml_line_kvs(raw_line, cur_sec):
    base_kv = _parse_toml_kv_assignment(raw_line, cur_sec)
    if base_kv is None:
        return []
    eff_sec, leaf, sval, pre_s, suf_s, is_ws_inh = base_kv
    if is_ws_inh or sval is not None:
        return [base_kv]
    ln = raw_line.rstrip("\r\n")
    sec_segs = _split_toml_norm_sec(cur_sec)
    if sec_segs is None:
        return [base_kv]
    p_segs = _split_toml_norm_sec(eff_sec)
    if p_segs is None:
        return [base_kv]
    table_segs = p_segs + [leaf]
    norm_tbl = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in table_segs)
    # Locate top-level '=' after key to inspect RHS
    i, n = 0, len(ln)
    while i < n and ln[i] in (" ", "\t"):
        i += 1
    while i < n:
        if ln[i] == '"':
            i += 1
            while i < n and ln[i] != '"':
                i += 2 if ln[i] == "\\" else 1
            i += 1
        elif ln[i] == "'":
            eq_i = ln.find("'", i + 1)
            i = (eq_i + 1) if eq_i != -1 else n
        elif ln[i] == "=":
            break
        else:
            i += 1
    if i >= n or ln[i] != "=":
        return [base_kv]
    vi = i + 1
    while vi < n and ln[vi] in (" ", "\t"):
        vi += 1
    if vi >= n or ln[vi] != "{":
        return [base_kv]

    def _scan_inline_tbl(open_b, parent_s):
        idx_c = open_b + 1
        depth_b = 1
        depth_a = 0
        q_c = ""
        entries_sp = []
        ent_start = idx_c
        while idx_c < n and depth_b > 0:
            ch = ln[idx_c]
            dq3 = '"' * 3
            sq3 = "'" * 3
            if q_c:
                if q_c in ('"', dq3) and ch == "\\":
                    idx_c += 2
                    continue
                if ln.startswith(q_c, idx_c):
                    idx_c += len(q_c)
                    q_c = ""
                    continue
                idx_c += 1
                continue
            if ch == "#":
                break
            if ln.startswith(dq3, idx_c) or ln.startswith(sq3, idx_c):
                q_c = ln[idx_c : idx_c + 3]
                idx_c += 3
                continue
            if ch in ('"', "'"):
                q_c = ch
                idx_c += 1
                continue
            if ch == "[":
                depth_a += 1
            elif ch == "]":
                depth_a = max(0, depth_a - 1)
            elif ch == "{":
                depth_b += 1
            elif ch == "}":
                depth_b -= 1
                if depth_b == 0:
                    entries_sp.append((ent_start, idx_c))
                    break
            elif ch == "," and depth_b == 1 and depth_a == 0:
                entries_sp.append((ent_start, idx_c))
                ent_start = idx_c + 1
            idx_c += 1
        if depth_b != 0:
            t_norm = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in parent_s)
            return [(t_norm, "version", None, "", "", False)], idx_c
        tail_after = ln[idx_c + 1 :].strip() if open_b == vi else ""
        if open_b == vi and tail_after and not tail_after.startswith("#"):
            t_norm = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in parent_s)
            return [(t_norm, "version", None, "", "", False)], idx_c + 1
        res_kvs = []
        for es, ee in entries_sp:
            sub_raw = ln[es:ee]
            if not sub_raw.strip():
                continue
            # Parse key path inside ln[es:ee]
            ki = es
            while ki < ee and ln[ki] in (" ", "\t"):
                ki += 1
            ks = []
            ok_k = True
            while True:
                while ki < ee and ln[ki] in (" ", "\t"):
                    ki += 1
                if ki >= ee:
                    ok_k = False
                    break
                if ln[ki] == '"':
                    ki += 1
                    kb = []
                    cl_k = False
                    while ki < ee:
                        if ln[ki] == "\\" and ki + 1 < ee:
                            nx = ln[ki + 1]
                            em = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                            if nx in em:
                                kb.append(em[nx])
                                ki += 2
                                continue
                            if nx in ("u", "U"):
                                hl = 4 if nx == "u" else 8
                                hs = ln[ki + 2 : ki + 2 + hl]
                                if len(hs) == hl and re.fullmatch(r"[0-9A-Fa-f]+", hs):
                                    kb.append(chr(int(hs, 16)))
                                    ki += 2 + hl
                                    continue
                            ok_k = False
                            break
                        if ln[ki] == '"':
                            cl_k = True
                            ki += 1
                            break
                        kb.append(ln[ki])
                        ki += 1
                    if not cl_k or not ok_k:
                        ok_k = False
                        break
                    ks.append("".join(kb))
                elif ln[ki] == "'":
                    eqp = ln.find("'", ki + 1, ee)
                    if eqp == -1:
                        ok_k = False
                        break
                    ks.append(ln[ki + 1 : eqp])
                    ki = eqp + 1
                else:
                    mb = re.match(r"[A-Za-z0-9_-]+", ln[ki:ee])
                    if not mb:
                        ok_k = False
                        break
                    ks.append(mb.group(0))
                    ki += len(mb.group(0))
                while ki < ee and ln[ki] in (" ", "\t"):
                    ki += 1
                if ki < ee and ln[ki] == ".":
                    ki += 1
                    continue
                break
            if not ok_k or not ks or ki >= ee or ln[ki] != "=":
                t_norm = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in parent_s)
                res_kvs.append((t_norm, "version", None, "", "", False))
                continue
            f_segs = parent_s + ks
            np_s = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in f_segs[:-1])
            lf_s = f_segs[-1]
            rvi = ki + 1
            while rvi < ee and ln[rvi] in (" ", "\t"):
                rvi += 1
            sub_rhs = ln[rvi:ee].strip()
            if f_segs == ["package", "version", "workspace"] and sub_rhs == "true":
                res_kvs.append((np_s, lf_s, None, "", "", True))
                continue
            if f_segs == ["package", "version"] and sub_rhs.startswith("{"):
                if re.match(r"""^\{\s*(?:workspace|"workspace"|'workspace')\s*=\s*true\s*,?\s*\}$""", sub_rhs):
                    res_kvs.append((np_s, lf_s, None, "", "", True))
                    continue
            if rvi < ee and ln[rvi] == "{":
                sub_items, _ = _scan_inline_tbl(rvi, f_segs)
                res_kvs.extend(sub_items)
                continue
            # Parse scalar string literal inside ln[rvi:ee]
            dq3, sq3 = '"' * 3, "'" * 3
            sv_out, pr_out, sf_out = None, "", ""
            if ln.startswith(dq3, rvi) and rvi + 3 <= ee:
                ci = rvi + 3
                vb = []
                cls = False
                while ci < ee:
                    if ln.startswith(dq3, ci) and ci + 3 <= ee:
                        cls = True
                        break
                    if ln[ci] == "\\":
                        if ci + 1 >= ee:
                            break
                        nx = ln[ci + 1]
                        em = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                        if nx in em:
                            vb.append(em[nx])
                            ci += 2
                            continue
                        if nx in ("u", "U"):
                            hl = 4 if nx == "u" else 8
                            hs = ln[ci + 2 : ci + 2 + hl]
                            if len(hs) == hl and re.fullmatch(r"[0-9A-Fa-f]+", hs):
                                vb.append(chr(int(hs, 16)))
                                ci += 2 + hl
                                continue
                        cls = False
                        break
                    vb.append(ln[ci])
                    ci += 1
                if cls and not ln[ci + 3 : ee].strip():
                    sv_out = "".join(vb)
                    pr_out = ln[: rvi + 3]
                    sf_out = ln[ci:]
            elif ln.startswith(sq3, rvi) and rvi + 3 <= ee:
                endi = ln.find(sq3, rvi + 3, ee)
                if endi != -1 and not ln[endi + 3 : ee].strip():
                    sv_out = ln[rvi + 3 : endi]
                    pr_out = ln[: rvi + 3]
                    sf_out = ln[endi:]
            elif rvi < ee and ln[rvi] == '"':
                ci = rvi + 1
                vb = []
                cls = False
                while ci < ee:
                    if ln[ci] == '"':
                        cls = True
                        break
                    if ln[ci] == "\\":
                        if ci + 1 >= ee:
                            break
                        nx = ln[ci + 1]
                        em = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                        if nx in em:
                            vb.append(em[nx])
                            ci += 2
                            continue
                        if nx in ("u", "U"):
                            hl = 4 if nx == "u" else 8
                            hs = ln[ci + 2 : ci + 2 + hl]
                            if len(hs) == hl and re.fullmatch(r"[0-9A-Fa-f]+", hs):
                                vb.append(chr(int(hs, 16)))
                                ci += 2 + hl
                                continue
                        cls = False
                        break
                    vb.append(ln[ci])
                    ci += 1
                if cls and not ln[ci + 1 : ee].strip():
                    sv_out = "".join(vb)
                    pr_out = ln[: rvi + 1]
                    sf_out = ln[ci:]
            elif rvi < ee and ln[rvi] == "'":
                endi = ln.find("'", rvi + 1, ee)
                if endi != -1 and not ln[endi + 1 : ee].strip():
                    sv_out = ln[rvi + 1 : endi]
                    pr_out = ln[: rvi + 1]
                    sf_out = ln[endi:]
            res_kvs.append((np_s, lf_s, sv_out, pr_out, sf_out, False))
        return res_kvs, idx_c + 1

    scanned, _ = _scan_inline_tbl(vi, table_segs)
    return scanned if scanned else [base_kv]

def bump_toml_section(path_rel, target_sections):
    if not _is_safe_manifest_file(path_rel):
        return
    lines = _read_manifest_text(path_rel, newline="").splitlines(True)
    cur_sec = ""
    ml_state = ""
    seen_in_sec = set()
    found = False
    changed = False
    out = []
    for line in lines:
        if ml_state:
            ml_state = _step_toml_ml(line, ml_state)
            out.append(line)
            continue
        sec_hdr = _parse_toml_sec(line)
        if sec_hdr is not None:
            cur_sec = sec_hdr
            out.append(line)
            continue
        orig_line = line
        for eff_sec, leaf, sval, pre_s, suf_s, is_ws_inh in _parse_toml_line_kvs(orig_line, cur_sec):
            if eff_sec in target_sections and leaf == "version" and eff_sec not in seen_in_sec and not is_ws_inh:
                if sval is None:
                    sys.stderr.write("ERROR: %s [%s] version 字段必须为单行字符串字面量，禁止跨行或非字符串复杂表达式！\n" % (path_rel, eff_sec))
                    sys.exit(1)
                seen_in_sec.add(eff_sec)
                found = True
                if sval != ver:
                    eol = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else "")
                    line = "%s%s%s%s" % (pre_s, ver, suf_s, eol)
                    changed = True
                break
        ml_state = _step_toml_ml(orig_line, ml_state)
        out.append(line)
    if found:
        if changed:
            staged_writes[path_rel] = "".join(out)
        updated.append(path_rel)

_SKIP_CARGO_DIRS = {".git", "target", "node_modules", ".wt-meta", ".wt-target"}

def _extract_toml_ws_excludes(raw_txt, base_dir):
    m_ex = re.search(r"(?ms)^\s*\[workspace\b[^\]]*\].*?^\s*exclude\s*=\s*\[(.*?)\]", raw_txt)
    out_ex = []
    if m_ex:
        for em in re.finditer(r"""["']([^"']+)["']""", m_ex.group(1)):
            raw_ep = em.group(1).strip().strip("/")
            if raw_ep:
                out_ex.append(os.path.normpath(os.path.join(base_dir, raw_ep)))
    return out_ex

def _path_is_ws_excluded(abs_cand, ex_list):
    import fnmatch
    nc = os.path.normpath(abs_cand)
    for ex_p in ex_list:
        if "*" in ex_p or "?" in ex_p or "[" in ex_p:
            if fnmatch.fnmatch(nc, ex_p) or fnmatch.fnmatch(os.path.dirname(nc), ex_p):
                return True
        elif nc == ex_p or nc.startswith(ex_p + os.sep):
            return True
    return False

def _parse_cargo_pkg_meta(raw_txt):
    cur_s, ml_s = "", ""
    p_name, p_ver, ws_ver, uses_ws, has_ws_tbl = "", None, None, False, False
    for ln in raw_txt.splitlines():
        if ml_s:
            ml_s = _step_toml_ml(ln, ml_s)
            continue
        sh = _parse_toml_sec(ln)
        if sh is not None:
            cur_s = sh
            if sh == "workspace" or sh.startswith("workspace."):
                has_ws_tbl = True
            continue
        for eff_sec, leaf, sval, _, _, is_ws_inh in _parse_toml_line_kvs(ln, cur_s):
            if eff_sec == "workspace" or eff_sec.startswith("workspace."):
                has_ws_tbl = True
            if eff_sec == "package" and leaf == "name" and sval and not p_name:
                p_name = sval
            elif eff_sec == "package" and leaf == "version" and sval is not None and p_ver is None:
                p_ver = sval
            elif eff_sec == "workspace.package" and leaf == "version" and sval is not None and ws_ver is None:
                ws_ver = sval
            if is_ws_inh:
                uses_ws = True
        ml_s = _step_toml_ml(ln, ml_s)
    return p_name, p_ver, ws_ver, uses_ws, has_ws_tbl

def collect_cargo_sync_identities(cargo_rel):
    """Inspect on-disk (pre-bump) Cargo tree to return `(bumped_pairs, unbumped_local_pairs)` as `Set[(name, old_ver)]`."""
    if not _is_safe_manifest_file(cargo_rel):
        return set(), set()
    p = os.path.join(repo_root, cargo_rel)
    raw_root = _read_manifest_text(cargo_rel)
    p_name, p_ver, ws_ver, root_uses_ws, _ = _parse_cargo_pkg_meta(raw_root)
    base_d = os.path.dirname(p) or repo_root
    ws_excludes = _extract_toml_ws_excludes(raw_root, base_d)
    bumped_pairs = set()
    bumped_manifest_abspaths = {os.path.abspath(p)}
    if p_name:
        eff_rv = ws_ver if (root_uses_ws and ws_ver) else p_ver
        if eff_rv:
            bumped_pairs.add((p_name, eff_rv))
    if ws_ver:
        for wroot, wdirs, wfiles in os.walk(base_d, followlinks=False):
            wdirs[:] = sorted(d for d in wdirs if d not in _SKIP_CARGO_DIRS and not os.path.islink(os.path.join(wroot, d)))
            if "Cargo.toml" not in wfiles:
                continue
            mp = os.path.join(wroot, "Cargo.toml")
            if os.path.islink(mp) or os.path.abspath(mp) == os.path.abspath(p):
                continue
            mp_rel = os.path.relpath(mp, repo_root).replace("\\", "/")
            if not _is_safe_manifest_file(mp_rel) or _path_is_ws_excluded(os.path.dirname(mp), ws_excludes):
                continue
            mn_val, m_pver, _, m_uses_ws, m_has_ws = _parse_cargo_pkg_meta(_read_manifest_text(mp_rel))
            if mn_val and m_uses_ws and not m_has_ws:
                bumped_pairs.add((mn_val, ws_ver))
                bumped_manifest_abspaths.add(os.path.abspath(mp))
    return bumped_pairs, bumped_manifest_abspaths

def collect_all_local_cargo_identities():
    all_local = {}
    for wroot, wdirs, wfiles in os.walk(repo_root, followlinks=False):
        wdirs[:] = sorted(d for d in wdirs if d not in _SKIP_CARGO_DIRS and not os.path.islink(os.path.join(wroot, d)))
        if "Cargo.toml" not in wfiles:
            continue
        mp = os.path.join(wroot, "Cargo.toml")
        if os.path.islink(mp):
            continue
        mp_rel = os.path.relpath(mp, repo_root).replace("\\", "/")
        if not _is_safe_manifest_file(mp_rel):
            continue
        mn_val, m_pver, _, _, _ = _parse_cargo_pkg_meta(_read_manifest_text(mp_rel))
        if mn_val and m_pver:
            all_local[os.path.abspath(mp)] = (mn_val, m_pver)
    return all_local

def sync_cargo_lock(lock_rel, bumped_pairs, unbumped_pairs):
    if not bumped_pairs or not _is_safe_manifest_file(lock_rel):
        return
    src_txt = staged_writes[lock_rel] if lock_rel in staged_writes else _read_manifest_text(lock_rel, newline="")
    raw_lines = src_txt.splitlines(True)
    blocks = []
    cur = []
    for ln in raw_lines:
        if _parse_toml_sec(ln) is not None and cur:
            blocks.append(cur)
            cur = [ln]
        else:
            cur.append(ln)
    if cur:
        blocks.append(cur)
    bumped_names = {nm for nm, _ in bumped_pairs}
    sourceless_by_name = {}
    for b_idx, blk in enumerate(blocks):
        if _parse_toml_sec(blk[0]) != "[[package]]":
            continue
        if any(re.match(r"""^\s*(?:source|"source"|'source')\s*=""", bln) for bln in blk[1:]):
            continue
        bn, bv = "", None
        for bln in blk[1:]:
            mn = re.match(r"""^\s*(?:name|"name"|'name')\s*=\s*["']([^"']+)["']""", bln)
            if mn and not bn:
                bn = mn.group(1)
            mv = re.match(r"""^\s*(?:version|"version"|'version')\s*=\s*["']([^"']+)["']""", bln)
            if mv and bv is None:
                bv = mv.group(1)
        if bn and bv is not None:
            sourceless_by_name.setdefault(bn, []).append((b_idx, bv))

    changed = False
    matched_any = False
    rewritten_old_pairs = set()
    for bn in bumped_names:
        cands = sourceless_by_name.get(bn, [])
        if not cands:
            continue
        exact_hits = [(bi, bv) for bi, bv in cands if (bn, bv) in bumped_pairs or bv == ver]
        if not exact_hits:
            non_excl = [(bi, bv) for bi, bv in cands if (bn, bv) not in unbumped_pairs]
            if len(non_excl) == 1:
                exact_hits = non_excl
        for bi, old_bv in exact_hits:
            blk = blocks[bi]
            for i in range(1, len(blk)):
                mv = re.match(r"""^(\s*(?:version|"version"|'version')\s*=\s*["'])([^"']+)(["'].*)$""", blk[i].rstrip("\r\n"))
                if mv:
                    matched_any = True
                    if mv.group(2) != ver:
                        eol = "\r\n" if blk[i].endswith("\r\n") else ("\n" if blk[i].endswith("\n") else "")
                        blk[i] = "%s%s%s%s" % (mv.group(1), ver, mv.group(3), eol)
                        rewritten_old_pairs.add((bn, old_bv))
                        changed = True
                    break

    if rewritten_old_pairs:
        for blk in blocks:
            if _parse_toml_sec(blk[0]) != "[[package]]":
                continue
            in_deps = False
            for i in range(1, len(blk)):
                ln_i = blk[i]
                if not in_deps:
                    if re.match(r"""^\s*(?:dependencies|"dependencies"|'dependencies')\s*=\s*\[""", ln_i):
                        in_deps = True
                if in_deps:
                    new_ln = ln_i
                    for r_nm, r_old_v in rewritten_old_pairs:
                        dep_pat = re.compile('(["\'])' + re.escape(r_nm + " " + r_old_v) + r'(\1)')
                        new_ln = dep_pat.sub(lambda m, nn=r_nm, nv=ver: "%s%s %s%s" % (m.group(1), nn, nv, m.group(2)), new_ln)
                    if new_ln != ln_i:
                        blk[i] = new_ln
                        changed = True
                    # Check if ']' closes dependencies array outside quotes
                    q_d = ""
                    for ch_d in new_ln:
                        if q_d:
                            if ch_d == q_d:
                                q_d = ""
                            continue
                        if ch_d in ('"', "'"):
                            q_d = ch_d
                        elif ch_d == "#":
                            break
                        elif ch_d == "]":
                            in_deps = False
                            break

    if matched_any:
        if changed:
            staged_writes[lock_rel] = "".join("".join(blk) for blk in blocks)
        if lock_rel not in updated:
            updated.append(lock_rel)

def _inspect_cargo_text(raw_text):
    if not raw_text:
        return False, None, None
    has_pkg = False
    pkg_explicit_ver = None
    ws_ver = None
    cs = ""
    ml_st = ""
    for ln in raw_text.splitlines():
        if ml_st:
            ml_st = _step_toml_ml(ln, ml_st)
            continue
        sec_hdr = _parse_toml_sec(ln)
        if sec_hdr is not None:
            cs = sec_hdr
            if cs == "package" or cs.startswith("package."):
                has_pkg = True
            continue
        for eff_sec, leaf, sval, _, _, _ in _parse_toml_line_kvs(ln, cs):
            if eff_sec == "package" or eff_sec.startswith("package."):
                has_pkg = True
            if eff_sec == "package" and leaf == "version" and sval is not None and pkg_explicit_ver is None:
                pkg_explicit_ver = sval
            elif eff_sec == "workspace.package" and leaf == "version" and sval is not None and ws_ver is None:
                ws_ver = sval
        ml_st = _step_toml_ml(ln, ml_st)
    return has_pkg, pkg_explicit_ver, ws_ver

def _inspect_cargo_manifest(rel_p):
    if not _is_safe_manifest_file(rel_p):
        return False, None, None
    return _inspect_cargo_text(_read_manifest_text(rel_p))

def _git_show_cargo(gref, rel_p):
    try:
        out_txt = subprocess.check_output(
            ["git", "-C", repo_root, "show", "%s:%s" % (gref, rel_p)],
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return _inspect_cargo_text(out_txt)
    except Exception:
        return False, None, None

def _is_indep_virtual_root_ws(target_v):
    r_has_pkg, _, r_ws_v = _inspect_cargo_manifest("Cargo.toml")
    _, t_pkg_v, _ = _inspect_cargo_manifest("src-tauri/Cargo.toml")
    if r_has_pkg or not r_ws_v or not t_pkg_v:
        return False
    if r_ws_v == t_pkg_v or r_ws_v == target_v:
        return False
    cand_refs = []
    scope_p = os.path.join(qa_dir, "scope.json")
    if os.path.isfile(scope_p):
        try:
            _sc = json.load(open(scope_p, "r", encoding="utf-8"))
            for _tk in ("diff_base_tag", "last_tag", "last_stable_tag"):
                _tv = _sc.get(_tk)
                if isinstance(_tv, str) and _tv:
                    _tr = "refs/tags/%s^{tree}" % (_tv[10:] if _tv.startswith("refs/tags/") else _tv)
                    if _tr not in cand_refs:
                        cand_refs.append(_tr)
        except Exception:
            pass
    if not cand_refs:
        try:
            _recent_tags = subprocess.check_output(
                ["git", "-C", repo_root, "for-each-ref", "--sort=-v:refname", "--format=%(refname:strip=2)", "refs/tags/v*"],
                stderr=subprocess.DEVNULL,
                text=True,
            ).splitlines()
            for _rt in _recent_tags[:3]:
                if _rt:
                    cand_refs.append("refs/tags/%s^{tree}" % _rt)
        except Exception:
            pass
    for _hr in ("HEAD", "HEAD~1", "HEAD~2", "HEAD~3"):
        cand_refs.append(_hr)
    for _gref in cand_refs:
        _, _, sr_ws = _git_show_cargo(_gref, "Cargo.toml")
        _, st_pkg, _ = _git_show_cargo(_gref, "src-tauri/Cargo.toml")
        if sr_ws and st_pkg and sr_ws == st_pkg:
            return False
    return True

_skip_independent_root_ws = _is_indep_virtual_root_ws(ver)

_all_pre_local_cargo = collect_all_local_cargo_identities()
_pre_cargo_ident_map = {}
_all_bumped_cargo_abspaths = set()
for _crel in ("Cargo.toml", "src-tauri/Cargo.toml"):
    if _crel == "Cargo.toml" and _skip_independent_root_ws:
        continue
    _bpairs, _babsp = collect_cargo_sync_identities(_crel)
    _pre_cargo_ident_map[_crel] = _bpairs
    _all_bumped_cargo_abspaths.update(_babsp)
_unbumped_cargo_pairs = {pair for ap, pair in _all_pre_local_cargo.items() if ap not in _all_bumped_cargo_abspaths}

for cargo_rel, lock_cands in (("Cargo.toml", ("Cargo.lock",)), ("src-tauri/Cargo.toml", ("src-tauri/Cargo.lock", "Cargo.lock"))):
    if cargo_rel == "Cargo.toml" and _skip_independent_root_ws:
        continue
    bump_toml_section(cargo_rel, {"package", "workspace.package"})
    if cargo_rel in updated:
        c_pairs = _pre_cargo_ident_map.get(cargo_rel, set())
        for lc in lock_cands:
            sync_cargo_lock(lc, c_pairs, _unbumped_cargo_pairs)

bump_toml_section("pyproject.toml", {"project", "tool.poetry"})

if staged_writes:
    tx_id = "%d-%d-%s" % (os.getpid(), time.time_ns(), os.urandom(4).hex())
    tmp_paths = []
    tmp_pairs = []
    swapped_baks = []
    owned_baks = []
    try:
        for idx, (rel_p, new_txt) in enumerate(staged_writes.items()):
            abs_p = _check_manifest_path_safe(rel_p)
            orig_mode = stat.S_IMODE(os.lstat(abs_p).st_mode)
            tmp_p = os.path.join(os.path.dirname(abs_p), ".sync-ver-new-%s-%d-%s" % (tx_id, idx, os.path.basename(abs_p)))
            tmp_paths.append(tmp_p)
            new_bytes = new_txt.encode("utf-8")
            tfd = os.open(tmp_p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, orig_mode)
            try:
                os.fchmod(tfd, orig_mode)
                mv = memoryview(new_bytes)
                w_off = 0
                while w_off < len(mv):
                    w_off += os.write(tfd, mv[w_off:])
            finally:
                os.close(tfd)
            tmp_pairs.append((rel_p, abs_p, tmp_p, idx, orig_mode))
        for rel_p, abs_p, tmp_p, idx, orig_mode in tmp_pairs:
            _check_manifest_path_safe(rel_p)
            bak_p = os.path.join(os.path.dirname(abs_p), ".sync-ver-bak-%s-%d-%s" % (tx_id, idx, os.path.basename(abs_p)))
            owned_baks.append(bak_p)
            try:
                os.link(abs_p, bak_p)
            except OSError:
                old_b = open(abs_p, "rb").read()
                bfd = os.open(bak_p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, orig_mode)
                bak_ok = False
                try:
                    os.fchmod(bfd, orig_mode)
                    bmv = memoryview(old_b)
                    boff = 0
                    while boff < len(bmv):
                        boff += os.write(bfd, bmv[boff:])
                    bak_ok = True
                finally:
                    os.close(bfd)
                    if not bak_ok:
                        try:
                            os.unlink(bak_p)
                        except OSError:
                            pass
            swapped_baks.append((abs_p, bak_p))
            os.replace(tmp_p, abs_p)
            if tmp_p in tmp_paths:
                tmp_paths.remove(tmp_p)
    except BaseException as exc:
        rb_errs = []
        retained_baks = set()
        for abs_p, bak_p in reversed(swapped_baks):
            try:
                if os.path.lexists(bak_p):
                    os.replace(bak_p, abs_p)
                    if os.path.lexists(bak_p):
                        os.unlink(bak_p)
            except OSError as rb_e:
                if os.path.lexists(bak_p):
                    retained_baks.add(bak_p)
                    rb_errs.append("%s (%s; backup retained at %s)" % (abs_p, rb_e, bak_p))
                else:
                    rb_errs.append("%s (%s)" % (abs_p, rb_e))
        for tp in tmp_paths:
            try:
                if os.path.lexists(tp):
                    os.unlink(tp)
            except OSError:
                pass
        for bp in owned_baks:
            if bp in retained_baks:
                continue
            try:
                if os.path.lexists(bp):
                    os.unlink(bp)
            except OSError:
                pass
        if rb_errs:
            raise RuntimeError("sync-version failed (%s) and rollback encountered errors: %s" % (exc, "; ".join(rb_errs)))
        raise
    else:
        for bp in owned_baks:
            try:
                if os.path.lexists(bp):
                    os.unlink(bp)
            except OSError:
                pass

if updated:
    print("MANIFEST_MODE=synced (%s -> %s)" % (", ".join(updated), ver))
else:
    print("MANIFEST_MODE=tag_only (未检测到版本清单文件，采用纯 Git Annotated Tag 直发模式)")
PY
    ;;

  record-build)
    TAG="${2:?用法: scripts/release-preflight.sh record-build <vX.Y.Z> [build-cmd]}"
    BUILD_CMD="${3:-${RELEASE_BUILD_CMD:-$DEFAULT_RELEASE_BUILD_CMD}}"
    validate_tag_and_qa_dir "$TAG"
    require_release_branch "$TAG"
    require_clean_tracked_tree

    LEAKED_FILES="$(git -c core.quotepath=false ls-files | awk '/(^|\/)(\.env(\.production|\.local)?|id_rsa|.*\.(pem|p12|pfx|key|mobileprovision))$/ && !/\.(example|sample|template|pub)$/ {print}')"
    if [[ -n "$LEAKED_FILES" ]]; then
      echo "ERROR [R5 密钥泄露阻断]: Git 已跟踪文件中发现疑似私钥或生产环境凭据文件：" >&2
      echo "$LEAKED_FILES" >&2
      exit 1
    fi

    if ! cmd_has_executable_tokens "$BUILD_CMD" || is_unreplaced_initializer_placeholder "$BUILD_CMD"; then
      echo "ERROR: 未配置有效的全量生产构建命令 (RELEASE_BUILD_CMD 不能为空、纯空白、纯注释或未替换占位符)！发版前严禁仅依赖差量检查，必须传入全量测试与生产构建命令。" >&2
      exit 1
    fi

    rm -f "${QA_DIR}/build.json" "${QA_DIR}/EVIDENCE_VERIFIED" "${QA_DIR}/EVIDENCE_SEAL" "${QA_DIR}/QA_APPROVED" "${QA_DIR}/QA_APPROVED_SEAL" "${QA_DIR}/RELEASE_VERIFICATION.md" "${QA_DIR}/dmg-verified.json" "${QA_DIR}/LOCAL_DIST_ARTIFACTS.json" "${QA_DIR}/SHA256SUMS.txt" "${QA_DIR}/LOCAL_QA_SHA256SUMS.txt" "${QA_DIR}/REMOTE_VERIFIED_SHA256SUMS.txt" "${QA_DIR}/publish-plan.json"
    rm -rf "${QA_DIR}/staged-app"

    orca_checkpoint "in-progress" "正在执行 ${TAG} 全量回归测试与生产级打包预演"
    BUILD_EPOCH="$(python3 -c 'import os, sys; p = sys.argv[1]; open(p, "wb").close(); ep = os.path.getmtime(p); os.unlink(p); print(repr(ep))' "${QA_DIR}/.build-epoch-probe.$$")"
    echo "=== [Gate R4 · 全量测试与生产级打包预演] 执行: ${BUILD_CMD} ==="
    BUILD_RC=0
    if CI="${CI:-true}" bash -e -o pipefail -c "$BUILD_CMD" < /dev/null; then
      BUILD_RC=0
    else
      BUILD_RC=$?
    fi
    if (( BUILD_RC != 0 )); then
      echo "ERROR: 全量生产构建或回归测试失败 (exit=${BUILD_RC})！请修复后再继续发版验收。" >&2
      exit 1
    fi

    BUILT_SHA="$(git rev-parse HEAD)"
    python3 - "${QA_DIR}/build.json" "$TAG" "$BUILT_SHA" "$BUILD_EPOCH" "$BUILD_CMD" <<'PY'
import json, sys
out_p, tag, sha, ep, cmd = sys.argv[1:6]
with open(out_p, "w", encoding="utf-8") as fh:
    json.dump({"tag": tag, "built_sha": sha, "build_epoch": float(ep), "build_cmd": cmd}, fh, indent=2)
PY
    rm -f "${QA_DIR}/EVIDENCE_VERIFIED" "${QA_DIR}/EVIDENCE_SEAL" "${QA_DIR}/QA_APPROVED" "${QA_DIR}/QA_APPROVED_SEAL" "${QA_DIR}/RELEASE_VERIFICATION.md" "${QA_DIR}/dmg-verified.json" "${QA_DIR}/LOCAL_DIST_ARTIFACTS.json" "${QA_DIR}/SHA256SUMS.txt" "${QA_DIR}/LOCAL_QA_SHA256SUMS.txt" "${QA_DIR}/REMOTE_VERIFIED_SHA256SUMS.txt" "${QA_DIR}/publish-plan.json"
    rm -rf "${QA_DIR}/staged-app"
    echo "[Gate R4/R5 通过] 已签发生产构建基线印章 (SHA=${BUILT_SHA:0:7}, epoch=${BUILD_EPOCH})。"
    ;;

  verify-dmg)
    VERIFY_DMG_ROLE="local_qa"
    SEEN_DMG_ROLE_FLAG=""
    END_DMG_OPTS=0
    TAG=""
    DMG_PATH=""
    FALLBACK_APP=""
    shift
    while (( $# > 0 )); do
      if (( END_DMG_OPTS == 0 )); then
        case "$1" in
          --remote-official)
            if [[ -n "$SEEN_DMG_ROLE_FLAG" && "$SEEN_DMG_ROLE_FLAG" != "remote_official" ]]; then
              echo "ERROR: verify-dmg 参数 --local-qa 与 --remote-official 互斥，不能同时传入！" >&2
              exit 1
            fi
            SEEN_DMG_ROLE_FLAG="remote_official"
            VERIFY_DMG_ROLE="remote_official"
            shift
            continue
            ;;
          --local-qa)
            if [[ -n "$SEEN_DMG_ROLE_FLAG" && "$SEEN_DMG_ROLE_FLAG" != "local_qa" ]]; then
              echo "ERROR: verify-dmg 参数 --local-qa 与 --remote-official 互斥，不能同时传入！" >&2
              exit 1
            fi
            SEEN_DMG_ROLE_FLAG="local_qa"
            VERIFY_DMG_ROLE="local_qa"
            shift
            continue
            ;;
          --)
            END_DMG_OPTS=1
            shift
            continue
            ;;
          -*)
            echo "ERROR: verify-dmg 未知参数 '$1'（支持: --local-qa | --remote-official | --）" >&2
            exit 1
            ;;
        esac
      fi
      if [[ -z "$TAG" ]]; then
        TAG="$1"
      elif [[ -z "$DMG_PATH" ]]; then
        DMG_PATH="$1"
      elif [[ -z "$FALLBACK_APP" ]]; then
        FALLBACK_APP="$1"
      else
        echo "ERROR: verify-dmg 多余参数 '$1'" >&2
        exit 1
      fi
      shift
    done
    if [[ "$VERIFY_DMG_ROLE" == "remote_official" ]]; then
      REQUIRE_STRICT_CODESIGN=1
    fi
    if [[ -z "$TAG" ]] || [[ -z "$DMG_PATH" ]]; then
      echo "用法: scripts/release-preflight.sh verify-dmg <vX.Y.Z> <path/to/app.dmg> [fallback.app] [--remote-official]" >&2
      exit 1
    fi
    if [[ -L "$DMG_PATH" ]]; then
      echo "ERROR: verify-dmg 拒绝符号链接 .dmg 路径（请直接传入真实 .dmg 产物文件）: $DMG_PATH" >&2
      exit 1
    fi
    validate_release_asset_publisher "${RELEASE_ASSET_PUBLISHER:-$DEFAULT_RELEASE_ASSET_PUBLISHER}" || exit 1
    validate_tag_and_qa_dir "$TAG"
    require_release_branch "$TAG"
    RAW_VER="${TAG#v}"

    if [[ ! -f "$DMG_PATH" ]] || [[ ! -s "$DMG_PATH" ]]; then
      echo "ERROR: 找不到有效的 .dmg 产物文件: $DMG_PATH" >&2
      exit 1
    fi
    HEAD_SHA="$(git rev-parse HEAD)"
    if [[ "$VERIFY_DMG_ROLE" == "local_qa" ]]; then
      if [[ ! -f "${QA_DIR}/build.json" || -L "${QA_DIR}/build.json" ]]; then
        echo "ERROR: 请先执行 record-build 生成当前提交的生产构建基线印章，再校验本地 .dmg 产物！" >&2
        exit 1
      fi
      python3 - "${QA_DIR}/build.json" "$HEAD_SHA" "$DMG_PATH" <<'PY'
import json, os, sys
bp, head_sha, dmg_p = sys.argv[1:4]
b = json.load(open(bp, "r", encoding="utf-8"))
if b.get("built_sha") != head_sha:
    sys.stderr.write("ERROR: build.json 记录 SHA (%s) != 当前 HEAD (%s)，请先重跑 record-build 重打最新 .dmg！\n" % (str(b.get("built_sha"))[:7], head_sha[:7]))
    sys.exit(1)
if os.path.getmtime(dmg_p) < float(b.get("build_epoch", 0.0)):
    sys.stderr.write("ERROR: .dmg 文件修改时间早于本次 record-build 构建时间（严禁挂载旧构建残留的陈旧 .dmg）: %s\n" % dmg_p)
    sys.exit(1)
PY
    fi

    DMG_SHA256="$(python3 - "$DMG_PATH" <<'PY'
import hashlib, sys
h = hashlib.sha256()
with open(sys.argv[1], "rb") as f:
    for chunk in iter(lambda: f.read(1048576), b""):
        h.update(chunk)
print(h.hexdigest())
PY
)"
    APP_BUNDLE_NAME=""
    CODESIGN_STATE="skipped_non_darwin"
    FOUND_APP=""
    MOUNTED_OK=0
    if [[ "$(uname -s)" == "Darwin" ]]; then
      MNT_DIR="$(mktemp -d /tmp/rc-dmg.XXXXXX)"
      cleanup_dmg() {
        if (( MOUNTED_OK == 1 )); then
          hdiutil detach "$MNT_DIR" -force >/dev/null 2>&1 || true
        fi
        rmdir "$MNT_DIR" >/dev/null 2>&1 || true
      }
      trap cleanup_dmg EXIT
      if [[ "$VERIFY_DMG_ROLE" == "remote_official" ]] || [[ "${REQUIRE_STRICT_CODESIGN:-0}" == "1" ]]; then
        if command -v hdiutil >/dev/null 2>&1 && hdiutil attach "$DMG_PATH" -nobrowse -readonly -mountpoint "$MNT_DIR" >/dev/null 2>&1; then
          MOUNTED_OK=1
          FOUND_APP="$(find "$MNT_DIR" -maxdepth 2 -name "*.app" -type d | head -n 1 || true)"
        else
          echo "ERROR: 严格验签 / --remote-official 模式下必须通过 hdiutil 实际挂载并校验 ${DMG_PATH}，禁止回退读取外部 .app 目录！" >&2
          exit 1
        fi
      elif command -v hdiutil >/dev/null 2>&1 && hdiutil attach "$DMG_PATH" -nobrowse -readonly -mountpoint "$MNT_DIR" >/dev/null 2>&1; then
        MOUNTED_OK=1
        FOUND_APP="$(find "$MNT_DIR" -maxdepth 2 -name "*.app" -type d | head -n 1 || true)"
      else
        DMG_DIR="$(cd "$(dirname "$DMG_PATH")" && pwd)"
        for cand_app in "$FALLBACK_APP" "$DMG_DIR"/*.app "$DMG_DIR"/../macos/*.app "$DMG_DIR"/../mac*/*.app; do
          if [[ -n "$cand_app" ]] && [[ -d "$cand_app" ]]; then
            FOUND_APP="$cand_app"
            break
          fi
        done
        if [[ -z "$FOUND_APP" ]]; then
          echo "ERROR: 当前终端处于受限沙箱无法调用 hdiutil 挂载 ${DMG_PATH}，且未在同级构建目录找到配套 .app 包（可在第 4 参数传入 .app 路径或在非沙箱终端执行 verify-dmg）！" >&2
          exit 1
        fi
      fi
      if [[ -z "$FOUND_APP" ]]; then
        echo "ERROR: 挂载 ${DMG_PATH} 后未在镜像内找到任何 .app 应用包！" >&2
        exit 1
      fi
      APP_BUNDLE_NAME="$(basename "$FOUND_APP")"
      # Gate R3b + R6: Info.plist 版本强核验（缺失/软链/空版本/不匹配一律阻断）与生产包零测试后门污染阻断
      python3 - "$FOUND_APP" "$RAW_VER" "${ALLOW_WEBDRIVER_IN_DMG:-0}" <<'PY'
import os, plistlib, sys
app_root, raw_ver, allow_wd = sys.argv[1:4]
plist_p = os.path.join(app_root, "Contents", "Info.plist")
if os.path.islink(plist_p) or not os.path.isfile(plist_p):
    sys.stderr.write("ERROR: 应用包缺少有效的 Contents/Info.plist（或为非法符号链接）: %s\n" % plist_p)
    sys.exit(1)
try:
    with open(plist_p, "rb") as pfh:
        pl_data = plistlib.load(pfh)
except Exception as exc:
    sys.stderr.write("ERROR: 解析 Contents/Info.plist 失败 (%s): %s\n" % (plist_p, exc))
    sys.exit(1)
b_ver = str(pl_data.get("CFBundleShortVersionString", "")).strip() if isinstance(pl_data, dict) else ""
base_ver = raw_ver.split("-", 1)[0]
if not b_ver or (b_ver != raw_ver and b_ver != base_ver):
    sys.stderr.write("ERROR: 应用包 Info.plist CFBundleShortVersionString (%r) 与目标发版号 (%s) 不一致或缺失！请先运行 sync-version 再重新打包。\n" % (b_ver, raw_ver))
    sys.exit(1)
NEEDLES = (b"TAURI_WEBDRIVER_PORT", b"tauri_plugin_wdio_webdriver")
max_n = max(len(n) for n in NEEDLES)

def scan_file(fp, rel_label):
    tail = b""
    with open(fp, "rb") as fh:
        while True:
            chunk = fh.read(4194304)
            if not chunk:
                break
            buf = tail + chunk
            for nd in NEEDLES:
                if nd in buf:
                    sys.stderr.write("ERROR [Gate R6 生产包测试后门污染阻断]: 正式 .dmg 应用二进制 (%s) 内检出测试插件符号 %s！正式生产包严禁开启 --features isolated-test，请分离纯净生产构建与实机测试构建！\n" % (rel_label, nd.decode("ascii")))
                    sys.exit(1)
            tail = buf[-max_n:]

macos_dir = os.path.join(app_root, "Contents", "MacOS")
if allow_wd != "1" and os.path.isdir(macos_dir):
    for name in sorted(os.listdir(macos_dir)):
        fp = os.path.join(macos_dir, name)
        if os.path.isfile(fp) and not os.path.islink(fp):
            scan_file(fp, "Contents/MacOS/" + name)

fw_dir = os.path.join(app_root, "Contents", "Frameworks")
if allow_wd != "1":
    if os.path.isdir(fw_dir):
        for root, _, files in os.walk(fw_dir):
            for name in sorted(files):
                fp = os.path.join(root, name)
                if (name.endswith(".dylib") or ".framework/" in fp.replace("\\", "/")) and os.path.isfile(fp) and not os.path.islink(fp):
                    scan_file(fp, os.path.relpath(fp, app_root))
PY
      DEV_ID_REQ='anchor apple generic and certificate 1[field.1.2.840.113635.100.6.2.6] and certificate leaf[field.1.2.840.113635.100.6.1.13]'
      if (( MOUNTED_OK == 1 )) && codesign --verify --deep --strict -R="$DEV_ID_REQ" "$FOUND_APP" >/dev/null 2>&1; then
        CODESIGN_STATE="verified_strict"
      elif [[ "${REQUIRE_STRICT_CODESIGN:-0}" == "1" ]]; then
        echo "ERROR: 应用未通过 Apple Developer ID Application 严格签名校验（拒绝未签名、ad-hoc、开发证书或自签名证书）！" >&2
        exit 1
      else
        CODESIGN_STATE="unsigned_or_adhoc_warning"
      fi
      if [[ "$VERIFY_DMG_ROLE" == "local_qa" ]]; then
        STAGED_DIR="${QA_DIR}/staged-app"
        rm -rf "$STAGED_DIR" && mkdir -p "$STAGED_DIR"
        ditto "$FOUND_APP" "${STAGED_DIR}/${APP_BUNDLE_NAME}"
      fi
      cleanup_dmg
      trap - EXIT
    elif [[ -n "$FALLBACK_APP" ]] && [[ -d "$FALLBACK_APP" ]]; then
      FOUND_APP="$FALLBACK_APP"
      APP_BUNDLE_NAME="$(basename "$FOUND_APP")"
      python3 - "$FOUND_APP" "$RAW_VER" "${ALLOW_WEBDRIVER_IN_DMG:-0}" <<'PY'
import os, plistlib, sys
app_root, raw_ver, allow_wd = sys.argv[1:4]
plist_p = os.path.join(app_root, "Contents", "Info.plist")
if os.path.islink(plist_p) or not os.path.isfile(plist_p):
    sys.stderr.write("ERROR: 应用包缺少有效的 Contents/Info.plist（或为非法符号链接）: %s\n" % plist_p)
    sys.exit(1)
try:
    with open(plist_p, "rb") as pfh:
        pl_data = plistlib.load(pfh)
except Exception as exc:
    sys.stderr.write("ERROR: 解析 Contents/Info.plist 失败 (%s): %s\n" % (plist_p, exc))
    sys.exit(1)
b_ver = str(pl_data.get("CFBundleShortVersionString", "")).strip() if isinstance(pl_data, dict) else ""
base_ver = raw_ver.split("-", 1)[0]
if not b_ver or (b_ver != raw_ver and b_ver != base_ver):
    sys.stderr.write("ERROR: 应用包 Info.plist CFBundleShortVersionString (%r) 与目标发版号 (%s) 不一致或缺失！请先运行 sync-version 再重新打包。\n" % (b_ver, raw_ver))
    sys.exit(1)
NEEDLES = (b"TAURI_WEBDRIVER_PORT", b"tauri_plugin_wdio_webdriver")
max_n = max(len(n) for n in NEEDLES)

def scan_file(fp, rel_label):
    tail = b""
    with open(fp, "rb") as fh:
        while True:
            chunk = fh.read(4194304)
            if not chunk:
                break
            buf = tail + chunk
            for nd in NEEDLES:
                if nd in buf:
                    sys.stderr.write("ERROR [Gate R6 生产包测试后门污染阻断]: 正式 .dmg 应用二进制 (%s) 内检出测试插件符号 %s！正式生产包严禁开启 --features isolated-test，请分离纯净生产构建与实机测试构建！\n" % (rel_label, nd.decode("ascii")))
                    sys.exit(1)
            tail = buf[-max_n:]

macos_dir = os.path.join(app_root, "Contents", "MacOS")
if allow_wd != "1" and os.path.isdir(macos_dir):
    for name in sorted(os.listdir(macos_dir)):
        fp = os.path.join(macos_dir, name)
        if os.path.isfile(fp) and not os.path.islink(fp):
            scan_file(fp, "Contents/MacOS/" + name)

fw_dir = os.path.join(app_root, "Contents", "Frameworks")
if allow_wd != "1":
    if os.path.isdir(fw_dir):
        for root, _, files in os.walk(fw_dir):
            for name in sorted(files):
                fp = os.path.join(root, name)
                if (name.endswith(".dylib") or ".framework/" in fp.replace("\\", "/")) and os.path.isfile(fp) and not os.path.islink(fp):
                    scan_file(fp, os.path.relpath(fp, app_root))
PY
      if [[ "${REQUIRE_STRICT_CODESIGN:-0}" == "1" ]]; then
        echo "ERROR: 非 macOS 宿主机无法执行 codesign 严格签名核验 (REQUIRE_STRICT_CODESIGN=1)，请切回本地 macOS 主机执行 verify-dmg！" >&2
        exit 1
      fi
    elif [[ "${ALLOW_NON_DARWIN_DMG_HASH_ONLY:-0}" != "1" ]]; then
      echo "ERROR: macOS .dmg 真包挂载、Info.plist 版本核验、codesign 签名校验与 Gate R6 二进制验毒必须在 macOS (Darwin) 宿主机执行！" >&2
      exit 1
    fi
    if [[ "${REQUIRE_STRICT_CODESIGN:-0}" == "1" ]] && [[ "$CODESIGN_STATE" != "verified_strict" ]]; then
      echo "ERROR: 严格签名校验未通过 (codesign=${CODESIGN_STATE})，拒绝放行 --remote-official / REQUIRE_STRICT_CODESIGN=1！" >&2
      exit 1
    fi

    python3 - "$QA_DIR" "$DMG_PATH" "$DMG_SHA256" "$APP_BUNDLE_NAME" "$CODESIGN_STATE" "$HEAD_SHA" "$VERIFY_DMG_ROLE" "${RELEASE_ASSET_PUBLISHER:-}" "${DEFAULT_RELEASE_ASSET_PUBLISHER:-}" "$MOUNTED_OK" <<'PY'
import json, os, sys
qa_dir, dmg_p, sha, app_name, cs, v_sha, role, env_pub, cfg_pub, mounted_ok_raw = sys.argv[1:11]
out_p = os.path.join(qa_dir, "dmg-verified.json")
local_sums_p = os.path.join(qa_dir, "LOCAL_QA_SHA256SUMS.txt")
remote_sums_p = os.path.join(qa_dir, "REMOTE_VERIFIED_SHA256SUMS.txt")
dist_sums_p = os.path.join(qa_dir, "SHA256SUMS.txt")
scope_p = os.path.join(qa_dir, "scope.json")
ci_creates = False
if os.path.isfile(scope_p):
    try:
        sc = json.load(open(scope_p, "r", encoding="utf-8"))
        ci_creates = bool(sc.get("ci_creates_release"))
    except Exception:
        ci_creates = False
eff_pub = env_pub.strip() or cfg_pub.strip() or ("ci-workflow" if ci_creates else "unspecified")
mounted_ok = (mounted_ok_raw == "1")
is_distributable = bool(role == "local_qa" and eff_pub == "local-explicit" and mounted_ok and cs == "verified_strict")

import hashlib, re as _vd_re, time as _vd_time
_vd_tx = "%d.%d.%s" % (os.getpid(), _vd_time.time_ns(), os.urandom(4).hex())
_SAFE_GH_ASSET_NAME_RE = _vd_re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9._+-]*[A-Za-z0-9])?$")
abs_dmg_p = os.path.abspath(dmg_p)
fname = os.path.basename(abs_dmg_p)
_reserved_manifests = {"sha256sums.txt", "sha256sums", "local_qa_sha256sums.txt", "remote_verified_sha256sums.txt"}
if (
    not fname
    or fname != fname.strip()
    or not _SAFE_GH_ASSET_NAME_RE.fullmatch(fname)
    or "#" in fname
    or "#" in abs_dmg_p
    or "/" in fname
    or "\\" in fname
    or ".." in fname
    or fname.lower() in _reserved_manifests
    or any(ord(c) < 32 or ord(c) == 127 for c in fname)
):
    sys.stderr.write("ERROR: .dmg 产物文件名或路径非法（需匹配 GitHub 安全资产文件名 ^[A-Za-z0-9][A-Za-z0-9._+-]*[A-Za-z0-9]$，禁止首尾句点、空格、'#'、前导连字符、'..' 或保留校验清单名）: %r\n" % dmg_p)
    sys.exit(1)
entry = {
    "dmg_path": os.path.abspath(dmg_p),
    "dmg_filename": fname,
    "sha256": sha,
    "app_bundle": app_name,
    "codesign": cs,
    "mounted_ok": mounted_ok,
    "artifact_role": role,
    "distributable": is_distributable,
}

local_qa = []
remote_off = []
prev_top = None
import stat as _vd_stat
if os.path.lexists(out_p):
    if os.path.islink(out_p) or not _vd_stat.S_ISREG(os.lstat(out_p).st_mode):
        sys.stderr.write("ERROR: dmg-verified.json 不是常规文件或为非法符号链接！\n")
        sys.exit(1)
    try:
        prev = json.load(open(out_p, "r", encoding="utf-8"))
        if not isinstance(prev, dict):
            raise ValueError("root must be object")
        if prev.get("verified_sha") == v_sha:
            prev_top = prev
            if isinstance(prev.get("local_qa_artifacts"), list):
                local_qa = [x for x in prev["local_qa_artifacts"] if isinstance(x, dict)]
            elif isinstance(prev.get("artifacts"), list):
                local_qa = [x for x in prev["artifacts"] if isinstance(x, dict)]
            if isinstance(prev.get("remote_official_artifacts"), list):
                remote_off = [x for x in prev["remote_official_artifacts"] if isinstance(x, dict)]
    except Exception as exc:
        sys.stderr.write("ERROR: 现有 dmg-verified.json 已损坏 (%s)，请先重跑 record-build 重置构建台账！\n" % exc)
        sys.exit(1)

if role == "remote_official":
    remote_off = [x for x in remote_off if x.get("dmg_filename") != fname]
    remote_off.append(entry)
else:
    local_qa = [x for x in local_qa if x.get("dmg_filename") != fname]
    local_qa.append(entry)

if role == "local_qa":
    for item in local_qa:
        item["distributable"] = bool(
            eff_pub == "local-explicit"
            and item.get("mounted_ok") is True
            and item.get("codesign") == "verified_strict"
        )
else:
    for item in local_qa:
        item["distributable"] = bool(
            eff_pub == "local-explicit"
            and item.get("distributable") is True
            and item.get("mounted_ok") is True
            and item.get("codesign") == "verified_strict"
        )
dist_list = [x for x in local_qa if x.get("distributable") is True]
top_entry = entry if (role == "local_qa" or not prev_top or prev_top.get("artifact_role") != "local_qa") else {
    "dmg_path": prev_top.get("dmg_path", entry["dmg_path"]),
    "dmg_filename": prev_top.get("dmg_filename", entry["dmg_filename"]),
    "sha256": prev_top.get("sha256", entry["sha256"]),
    "app_bundle": prev_top.get("app_bundle", entry["app_bundle"]),
    "codesign": prev_top.get("codesign", entry["codesign"]),
    "mounted_ok": bool(prev_top.get("mounted_ok", False)),
    "artifact_role": prev_top.get("artifact_role", "local_qa"),
    "distributable": bool(
        eff_pub == "local-explicit"
        and prev_top.get("distributable") is True
        and prev_top.get("mounted_ok") is True
        and prev_top.get("codesign") == "verified_strict"
    ),
}
payload = dict(top_entry)
payload["verified_sha"] = v_sha
payload["asset_publisher"] = eff_pub
payload["local_qa_artifacts"] = local_qa
payload["remote_official_artifacts"] = remote_off
payload["distributable_artifacts"] = dist_list
payload["artifacts"] = local_qa

non_dmg_qa = []
non_dmg_dist = []
non_dmg_p = os.path.join(qa_dir, "LOCAL_DIST_ARTIFACTS.json")
ndm_to_sync = None
if os.path.lexists(non_dmg_p):
    if os.path.islink(non_dmg_p) or not _vd_stat.S_ISREG(os.lstat(non_dmg_p).st_mode):
        sys.stderr.write("ERROR: LOCAL_DIST_ARTIFACTS.json 不是常规文件或为非法符号链接！\n")
        sys.exit(1)
    try:
        ndm = json.load(open(non_dmg_p, "r", encoding="utf-8"))
        if not isinstance(ndm, dict) or not isinstance(ndm.get("artifacts"), list):
            raise ValueError("invalid LOCAL_DIST_ARTIFACTS.json schema")
        if ndm.get("verified_sha") == v_sha:
            ndm_dirty = (ndm.get("asset_publisher") != eff_pub)
            ndm["asset_publisher"] = eff_pub
            for it in ndm["artifacts"]:
                if not isinstance(it, dict) or not it.get("sha256") or not it.get("filename") or not it.get("path"):
                    raise ValueError("corrupt artifact entry in LOCAL_DIST_ARTIFACTS.json")
                it_p = str(it["path"])
                if os.path.islink(it_p) or not os.path.isfile(it_p) or hashlib.sha256(open(it_p, "rb").read()).hexdigest().lower() != str(it["sha256"]).lower():
                    sys.stderr.write("ERROR: LOCAL_DIST_ARTIFACTS.json 中记录的伴生产物已缺失或磁盘摘要发生篡改 (%s)，请重新执行 verify-artifacts！\n" % it_p)
                    sys.exit(1)
                new_it_dist = bool(eff_pub == "local-explicit" and (role == "local_qa" or it.get("distributable") is True))
                if it.get("distributable") is not new_it_dist:
                    it["distributable"] = new_it_dist
                    ndm_dirty = True
                non_dmg_qa.append(it)
                if new_it_dist:
                    non_dmg_dist.append(it)
            if ndm_dirty:
                ndm_to_sync = ndm
    except SystemExit:
        raise
    except Exception as exc:
        sys.stderr.write("ERROR: 读取伴生 LOCAL_DIST_ARTIFACTS.json 失败 (%s)，请重跑 record-build 或 verify-artifacts！\n" % exc)
        sys.exit(1)

for prev_d in local_qa:
    if not (role == "local_qa" and prev_d.get("dmg_filename") == fname):
        p_dp = str(prev_d.get("dmg_path", ""))
        if not p_dp or os.path.islink(p_dp) or not os.path.isfile(p_dp) or hashlib.sha256(open(p_dp, "rb").read()).hexdigest().lower() != str(prev_d.get("sha256", "")).lower():
            sys.stderr.write("ERROR: dmg-verified.json 中记录的既有 DMG 产物已缺失或磁盘摘要变化 (%s)，请重跑 record-build 后重新验包！\n" % p_dp)
            sys.exit(1)

if role == "local_qa":
    dmg_names = set(item["dmg_filename"] for item in local_qa if item.get("dmg_filename"))
    non_dmg_names = set(item["filename"] for item in non_dmg_qa if item.get("filename"))
    overlap = sorted(dmg_names & non_dmg_names)
    if overlap:
        sys.stderr.write("ERROR: verify-dmg 与 LOCAL_DIST_ARTIFACTS.json 存在重名产物: %s\n" % ", ".join(overlap))
        sys.exit(1)

if ndm_to_sync is not None:
    ndm_tmp = "%s.tmp.%s" % (non_dmg_p, _vd_tx)
    with open(ndm_tmp, "w", encoding="utf-8") as nfh:
        json.dump(ndm_to_sync, nfh, indent=2)
    os.replace(ndm_tmp, non_dmg_p)

out_tmp = "%s.tmp.%s" % (out_p, _vd_tx)
with open(out_tmp, "w", encoding="utf-8") as fh:
    json.dump(payload, fh, indent=2)
os.replace(out_tmp, out_p)

local_qa_pairs = [(item["sha256"], item["dmg_filename"]) for item in local_qa] + [(item["sha256"], item["filename"]) for item in non_dmg_qa]
if local_qa_pairs:
    with open(local_sums_p, "w", encoding="utf-8") as sf:
        for h_hex, name_str in local_qa_pairs:
            sf.write("%s  %s\n" % (h_hex, name_str))
elif os.path.isfile(local_sums_p):
    os.unlink(local_sums_p)
if remote_off:
    with open(remote_sums_p, "w", encoding="utf-8") as rf:
        for item in remote_off:
            rf.write("%s  %s\n" % (item["sha256"], item["dmg_filename"]))
elif os.path.isfile(remote_sums_p):
    os.unlink(remote_sums_p)

has_unsigned_local_dmg = any(not (x.get("mounted_ok") is True and x.get("codesign") == "verified_strict") for x in local_qa)
combined_dist_pairs = (
    [(item["sha256"], item["dmg_filename"]) for item in dist_list]
    + [(item["sha256"], item["filename"]) for item in non_dmg_dist]
) if (eff_pub == "local-explicit" and not has_unsigned_local_dmg) else []

if role == "local_qa":
    if combined_dist_pairs:
        with open(dist_sums_p, "w", encoding="utf-8") as df:
            for h_hex, name_str in combined_dist_pairs:
                df.write("%s  %s\n" % (h_hex, name_str))
    elif os.path.isfile(dist_sums_p):
        os.unlink(dist_sums_p)
elif (eff_pub != "local-explicit" or has_unsigned_local_dmg or not combined_dist_pairs) and os.path.isfile(dist_sums_p):
    os.unlink(dist_sums_p)
plan_p = os.path.join(qa_dir, "publish-plan.json")
if os.path.isfile(plan_p):
    os.unlink(plan_p)
PY
    # 若当前 HEAD 已获 judge 签发 QA_APPROVED，同步刷新内部 QA 报告 RELEASE_VERIFICATION.md（严格区分本地验收包与远端只读复验包，禁止混写且严禁贴入外部部署模式公开正文）
    if qa_approved_is_fresh "$QA_DIR" "$HEAD_SHA" && [[ -f "${QA_DIR}/matrix.json" ]] && [[ -f "${QA_DIR}/scope.json" ]]; then
      python3 - "$QA_DIR" "$TAG" "$HEAD_SHA" <<'PY'
import json, os, sys
qa_dir, tag, sha = sys.argv[1:4]
matrix = json.load(open(os.path.join(qa_dir, "matrix.json"), "r", encoding="utf-8"))
scope = json.load(open(os.path.join(qa_dir, "scope.json"), "r", encoding="utf-8"))
d = json.load(open(os.path.join(qa_dir, "dmg-verified.json"), "r", encoding="utf-8"))
rep_pub = d.get("asset_publisher") or scope.get("asset_publisher", "unspecified")
m_items = matrix.get("items", [])
pass_cnt = sum(1 for x in m_items if isinstance(x, dict) and str(x.get("status") or "").strip() == "PASS")
skip_cnt = sum(1 for x in m_items if isinstance(x, dict) and str(x.get("status") or "").strip() == "SKIP_EXTERNAL")
summary_str = ("%d/%d PASS" % (pass_cnt, len(m_items))) if skip_cnt == 0 else ("%d PASS + %d SKIP_EXTERNAL (contract-tested) / %d total" % (pass_cnt, skip_cnt, len(m_items)))
b_label = "%s (diff base: `%s`, release-notes base: `%s`)" % (
    scope.get("baseline_mode", "strict_delta"),
    scope.get("diff_base_tag") or scope.get("last_tag") or "INITIAL",
    scope.get("notes_start_tag") or scope.get("last_stable_tag") or "INITIAL",
)
lines = [
    "### Internal QA Verification Report (%s) — Do Not Paste Into Public Release Body" % tag,
    "- Verified Commit: `%s` (Freeze Anchor: `%s`, Baseline: %s)" % (sha[:7], str(scope.get("freeze_sha", ""))[:7], b_label),
    "- Asset Publisher Policy: `%s` (CI creates Release: `%s`)" % (rep_pub, str(bool(scope.get("ci_creates_release", False))).lower()),
    "- Feature & Golden Journey Matrix: **%s** (100%% diff traceability, persistence reload & zero-error telemetry)" % summary_str,
]
local_list = d.get("local_qa_artifacts") if isinstance(d.get("local_qa_artifacts"), list) else ([d] if d.get("dmg_filename") else [])
remote_list = d.get("remote_official_artifacts") if isinstance(d.get("remote_official_artifacts"), list) else []
for art in local_list:
    lines.append("- Local QA Build (non-distributable=%s): `%s` (`SHA256: %s`, codesign: `%s`)" % (str(not bool(art.get("distributable", False))).lower(), art.get("dmg_filename"), art.get("sha256"), art.get("codesign")))
for rart in remote_list:
    lines.append("- Remote Official Audited Artifact (read-only): `%s` (`SHA256: %s`, codesign: `%s`)" % (rart.get("dmg_filename"), rart.get("sha256"), rart.get("codesign")))
import stat as _rep_stat
nd_p = os.path.join(qa_dir, "LOCAL_DIST_ARTIFACTS.json")
if os.path.lexists(nd_p) and not os.path.islink(nd_p) and _rep_stat.S_ISREG(os.lstat(nd_p).st_mode):
    nd = json.load(open(nd_p, "r", encoding="utf-8"))
    if isinstance(nd, dict) and nd.get("verified_sha") == sha and isinstance(nd.get("artifacts"), list):
        for nart in nd["artifacts"]:
            if isinstance(nart, dict) and nart.get("filename"):
                lines.append("- Local Non-DMG Verified Artifact (distributable=%s): `%s` (`SHA256: %s`)" % (str(bool(nart.get("distributable", False))).lower(), nart.get("filename"), nart.get("sha256")))
if scope.get("migration_files") or scope.get("env_templates_changed"):
    lines.append("- Migration / Env Notice: touched `%s`" % ", ".join(scope.get("migration_files", []) + scope.get("env_templates_changed", [])))
with open(os.path.join(qa_dir, "RELEASE_VERIFICATION.md"), "w", encoding="utf-8") as out:
    out.write("\n".join(lines) + "\n")
PY
    else
      rm -f "${QA_DIR}/QA_APPROVED" "${QA_DIR}/QA_APPROVED_SEAL" "${QA_DIR}/RELEASE_VERIFICATION.md" "${QA_DIR}/publish-plan.json"
    fi
    if [[ "$VERIFY_DMG_ROLE" == "remote_official" ]]; then
      echo "[远端正式 DMG 只读复验通过] ${DMG_PATH} (SHA256=${DMG_SHA256:0:16}..., codesign=${CODESIGN_STATE})，已记录至 ${QA_DIR}/REMOTE_VERIFIED_SHA256SUMS.txt（仅本地审计，严禁回传覆盖远端 Release 资产）。"
    else
      echo "[DMG 本地验收通过] ${DMG_PATH} (SHA256=${DMG_SHA256:0:16}..., codesign=${CODESIGN_STATE})，已提取至 ${QA_DIR}/staged-app 供实机一图一测（本地验收通过不代表已获 Developer ID 签名、Apple 公证、系统扩展或双架构分发资格）。"
    fi
    ;;

  verify-artifacts)
    TAG=""
    END_VA_OPTS=0
    declare -a VA_FILES=()
    shift
    while (( $# > 0 )); do
      if (( END_VA_OPTS == 0 )); then
        case "$1" in
          --)
            END_VA_OPTS=1
            shift
            continue
            ;;
          -*)
            echo "ERROR: verify-artifacts 未知选项 '$1'（用法: scripts/release-preflight.sh verify-artifacts <vX.Y.Z> [--] <file1> [file2 ...]）" >&2
            exit 1
            ;;
        esac
      fi
      if [[ -z "$TAG" ]]; then
        TAG="$1"
      else
        VA_FILES+=("$1")
      fi
      shift
    done
    if [[ -z "$TAG" ]] || (( ${#VA_FILES[@]} == 0 )); then
      echo "用法: scripts/release-preflight.sh verify-artifacts <vX.Y.Z> [--] <file1> [file2 ...]" >&2
      exit 1
    fi
    validate_release_asset_publisher "${RELEASE_ASSET_PUBLISHER:-$DEFAULT_RELEASE_ASSET_PUBLISHER}" || exit 1
    validate_tag_and_qa_dir "$TAG"
    require_release_branch "$TAG"
    if [[ ! -f "${QA_DIR}/build.json" ]]; then
      echo "ERROR: 请先执行 record-build 生成当前提交的生产构建基线印章，再校验非 DMG 本地产物！" >&2
      exit 1
    fi
    HEAD_SHA="$(git rev-parse HEAD)"
    python3 - "$QA_DIR" "$TAG" "$HEAD_SHA" "${RELEASE_ASSET_PUBLISHER:-}" "${DEFAULT_RELEASE_ASSET_PUBLISHER:-}" "${VA_FILES[@]}" <<'PY'
import hashlib, json, os, pathlib, re, sys, time as _va_time
_va_tx = "%d.%d.%s" % (os.getpid(), _va_time.time_ns(), os.urandom(4).hex())
_SAFE_GH_ASSET_NAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9._+-]*[A-Za-z0-9])?$")
qa_dir, tag, head_sha, env_pub, cfg_pub = sys.argv[1:6]
file_args = sys.argv[6:]
bp = os.path.join(qa_dir, "build.json")
b = json.load(open(bp, "r", encoding="utf-8"))
if b.get("built_sha") != head_sha:
    sys.stderr.write("ERROR: build.json 记录 SHA (%s) != 当前 HEAD (%s)，请先重跑 record-build 再执行 verify-artifacts！\n" % (str(b.get("built_sha"))[:7], head_sha[:7]))
    sys.exit(1)
build_epoch = float(b.get("build_epoch", 0.0))

scope_p = os.path.join(qa_dir, "scope.json")
ci_creates = False
if os.path.isfile(scope_p):
    try:
        sc = json.load(open(scope_p, "r", encoding="utf-8"))
        ci_creates = bool(sc.get("ci_creates_release"))
    except Exception:
        ci_creates = False
eff_pub = env_pub.strip() or cfg_pub.strip() or ("ci-workflow" if ci_creates else "unspecified")

BLOCKED_EXTS = (".dmg", ".app", ".pkg", ".mpkg")
RESERVED_NAMES = {"sha256sums.txt", "sha256sums", "local_qa_sha256sums.txt", "remote_verified_sha256sums.txt"}
seen_names = set()
entries = []
for raw_p in file_args:
    raw_norm = raw_p.rstrip("/\\") or raw_p
    abs_p = os.path.abspath(raw_norm)
    if os.path.islink(raw_norm) or os.path.islink(abs_p):
        sys.stderr.write("ERROR: verify-artifacts 拒绝符号链接产物路径（请传入真实构建产物文件）: %s\n" % raw_p)
        sys.exit(1)
    real_p = os.path.realpath(abs_p)
    fn = os.path.basename(abs_p)
    if any(part.lower().endswith(BLOCKED_EXTS) for p_chk in (abs_p, real_p) for part in pathlib.PurePath(p_chk).parts):
        sys.stderr.write("ERROR: verify-artifacts 仅适用于非 Apple 安装包产物（如 CLI/tarball/wheel/Linux/Windows 包）；不支持直接传入独立 .app/.pkg/.mpkg，macOS 桌面产物须封装为 .dmg 走 verify-dmg 严格签名核验（或由 CI / external-deploy 签名分发），拒绝: %s\n" % raw_p)
        sys.exit(1)
    if not os.path.isfile(abs_p) or os.path.getsize(abs_p) <= 0:
        sys.stderr.write("ERROR: 找不到有效的非空产物文件: %s\n" % raw_p)
        sys.exit(1)
    if os.path.getmtime(abs_p) < build_epoch:
        sys.stderr.write("ERROR: 产物文件修改时间早于本次 record-build 构建时间（严禁复用旧构建产物）: %s\n" % raw_p)
        sys.exit(1)
    if fn.lower() in RESERVED_NAMES:
        sys.stderr.write("ERROR: 产物文件名与发版校验清单保留名冲突（禁止将 %s 本身作为构建产物传入）\n" % fn)
        sys.exit(1)
    if (
        not fn
        or fn != fn.strip()
        or not _SAFE_GH_ASSET_NAME_RE.fullmatch(fn)
        or "#" in fn
        or "#" in abs_p
        or "/" in fn
        or "\\" in fn
        or ".." in fn
        or any(ord(c) < 32 or ord(c) == 127 for c in fn)
    ):
        sys.stderr.write("ERROR: 产物文件名或路径非法（需匹配 GitHub 安全资产文件名 ^[A-Za-z0-9][A-Za-z0-9._+-]*[A-Za-z0-9]$，禁止首尾句点、空格、'#'、前导连字符、'..'、控制字符或路径分隔符）: %r\n" % raw_p)
        sys.exit(1)
    if fn in seen_names:
        sys.stderr.write("ERROR: 产物文件名重复: %s\n" % fn)
        sys.exit(1)
    seen_names.add(fn)
    h = hashlib.sha256()
    with open(abs_p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1048576), b""):
            h.update(chunk)
    entries.append({
        "path": abs_p,
        "filename": fn,
        "sha256": h.hexdigest(),
        "distributable": bool(eff_pub == "local-explicit"),
    })

def _va_is_meta_only(aname):
    low = aname.strip().lower()
    if not low:
        return True
    if low in (
        "sha256sums.txt",
        "sha256sums",
        "sha512sums.txt",
        "sha512sums",
        "sha384sums.txt",
        "sha384sums",
        "sha224sums.txt",
        "sha224sums",
        "sha1sums.txt",
        "sha1sums",
        "md5sums.txt",
        "md5sums",
        "b2sums.txt",
        "b2sums",
        "sha256.txt",
        "sha512.txt",
        "sha384.txt",
        "sha224.txt",
        "sha1.txt",
        "md5.txt",
        "b2.txt",
        "sha256",
        "sha512",
        "sha384",
        "sha224",
        "sha1",
        "md5",
        "b2",
        "checksums.txt",
        "checksums",
        "checksum.txt",
        "checksum",
        "shasums.txt",
        "shasums",
        "shasums256.txt",
        "shasums512.txt",
        "local_qa_sha256sums.txt",
        "remote_verified_sha256sums.txt",
        "latest.json",
        "releases.json",
        "update.json",
        "sbom.json",
        "spdx.json",
        "cyclonedx.json",
        "provenance.json",
        "releases",
    ):
        return True
    if re.match(r"^(?:latest|alpha|beta|rc)(?:-[a-z0-9_]+)*\.(?:yml|yaml|json)$", low):
        return True
    if low.endswith((
        ".blockmap",
        ".asc",
        ".sig",
        ".minisig",
        ".gpg",
        ".pem",
        ".crt",
        ".cer",
        ".intoto.jsonl",
        ".spdx.json",
        ".sbom.json",
        ".cyclonedx.json",
        ".provenance.json",
    )):
        return True
    if re.search(
        r"\.(?:sha[-_]?(?:1|224|256|384|512)|shasums?[-_]?(?:1|224|256|384|512)?|md[-_]?5|b2|blake2[bs])(?:[-_]?sums?)?(?:\.(?:txt|sum|sums|bsd))?$",
        low,
    ):
        return True
    if low.endswith((
        ".tar.gz",
        ".tgz",
        ".tar.xz",
        ".txz",
        ".tar.bz2",
        ".tbz2",
        ".tar.zst",
        ".tzst",
        ".zip",
        ".7z",
        ".rar",
        ".dmg",
        ".pkg",
        ".mpkg",
        ".msi",
        ".msix",
        ".appx",
        ".exe",
        ".deb",
        ".rpm",
        ".apk",
        ".aab",
        ".ipa",
        ".whl",
        ".jar",
        ".war",
        ".appimage",
        ".flatpak",
        ".snap",
        ".bin",
        ".elf",
        ".so",
        ".dylib",
        ".dll",
        ".wasm",
    )):
        return False
    if re.search(
        r"(?:^|[_.-])(?:sha[-_]?(?:1|224|256|384|512)[-_]?sums?|shasums?[-_]?(?:1|224|256|384|512)?|md[-_]?5[-_]?sums?|b2[-_]?sums?|blake2[bs][-_]?sums?|checksums)(?:[_.-]v?[0-9][a-z0-9._-]*)?(?:\.(?:txt|sum|sums|bsd))?$",
        low,
    ):
        return True
    if re.search(
        r"(?:^|[_.-])(?:sha[-_]?(?:1|224|256|384|512)(?:[-_]?sums?)?|shasums?[-_]?(?:1|224|256|384|512)?|md[-_]?5(?:[-_]?sums?)?|b2(?:[-_]?sums?)?|blake2[bs](?:[-_]?sums?)?|checksums?)(?:[_.-][a-z0-9._-]+)?\.(?:txt|sum|sums|bsd)$",
        low,
    ):
        return True
    return False

if not any(not _va_is_meta_only(e["filename"]) for e in entries):
    sys.stderr.write("ERROR: verify-artifacts 至少需要传入 1 个真实可交付构建产物（禁止仅传入校验和、签名或自动更新元数据文件）！\n")
    sys.exit(1)

dmg_local_qa = []
dmg_remote_off = []
dmeta_to_sync = None
dmg_p = os.path.join(qa_dir, "dmg-verified.json")
import stat as _va_lstat
if os.path.lexists(dmg_p):
    if os.path.islink(dmg_p) or not _va_lstat.S_ISREG(os.lstat(dmg_p).st_mode):
        sys.stderr.write("ERROR: dmg-verified.json 不是常规文件或为非法符号链接！\n")
        sys.exit(1)
    try:
        dmeta = json.load(open(dmg_p, "r", encoding="utf-8"))
        if not isinstance(dmeta, dict):
            raise ValueError("dmg-verified.json root must be object")
        if dmeta.get("verified_sha") == head_sha:
            if isinstance(dmeta.get("local_qa_artifacts"), list):
                dmg_local_qa = [x for x in dmeta["local_qa_artifacts"] if isinstance(x, dict) and x.get("sha256") and x.get("dmg_filename")]
            elif isinstance(dmeta.get("artifacts"), list):
                dmg_local_qa = [x for x in dmeta["artifacts"] if isinstance(x, dict) and x.get("sha256") and x.get("dmg_filename")]
            elif dmeta.get("dmg_filename") and dmeta.get("sha256") and dmeta.get("artifact_role", "local_qa") == "local_qa":
                dmg_local_qa = [dict(dmeta)]
            for dx in dmg_local_qa:
                dp_chk = str(dx.get("dmg_path", ""))
                if not dp_chk or os.path.islink(dp_chk) or not os.path.isfile(dp_chk) or hashlib.sha256(open(dp_chk, "rb").read()).hexdigest().lower() != str(dx.get("sha256", "")).lower():
                    sys.stderr.write("ERROR: dmg-verified.json 中记录的伴生 DMG 产物已缺失或磁盘摘要发生篡改 (%s)，请重新执行 verify-dmg！\n" % dp_chk)
                    sys.exit(1)
            if isinstance(dmeta.get("remote_official_artifacts"), list):
                dmg_remote_off = [x for x in dmeta["remote_official_artifacts"] if isinstance(x, dict) and x.get("dmg_filename")]
            dmeta_dirty = (dmeta.get("asset_publisher") != eff_pub)
            dmeta["asset_publisher"] = eff_pub
            for dx in dmg_local_qa:
                new_dx_dist = bool(eff_pub == "local-explicit" and dx.get("mounted_ok") is True and dx.get("codesign") == "verified_strict")
                if dx.get("distributable") is not new_dx_dist:
                    dx["distributable"] = new_dx_dist
                    dmeta_dirty = True
            new_dmg_dist = [x for x in dmg_local_qa if x.get("distributable") is True]
            if dmeta.get("distributable_artifacts") != new_dmg_dist:
                dmeta["distributable_artifacts"] = new_dmg_dist
                dmeta_dirty = True
            dmeta["local_qa_artifacts"] = dmg_local_qa
            dmeta["artifacts"] = dmg_local_qa
            if dmeta.get("artifact_role", "local_qa") == "local_qa" and dmeta.get("dmg_filename"):
                top_dist = bool(eff_pub == "local-explicit" and dmeta.get("mounted_ok") is True and dmeta.get("codesign") == "verified_strict")
                if dmeta.get("distributable") is not top_dist:
                    dmeta["distributable"] = top_dist
                    dmeta_dirty = True
            if dmeta_dirty:
                dmeta_to_sync = dmeta
    except SystemExit:
        raise
    except Exception as exc:
        sys.stderr.write("ERROR: 读取伴生 dmg-verified.json 失败 (%s)，请重跑 record-build 或 verify-dmg！\n" % exc)
        sys.exit(1)

dmg_names = set(x["dmg_filename"] for x in dmg_local_qa)
overlap = sorted(seen_names & dmg_names)
if overlap:
    sys.stderr.write("ERROR: verify-artifacts 与 dmg-verified.json 存在重名产物: %s\n" % ", ".join(overlap))
    sys.exit(1)

if dmeta_to_sync is not None:
    dmg_tmp = "%s.tmp.%s" % (dmg_p, _va_tx)
    with open(dmg_tmp, "w", encoding="utf-8") as dfh:
        json.dump(dmeta_to_sync, dfh, indent=2)
    os.replace(dmg_tmp, dmg_p)

dmg_has_unsigned = any(not (x.get("mounted_ok") is True and x.get("codesign") == "verified_strict") for x in dmg_local_qa)
dmg_dist = [x for x in dmg_local_qa if eff_pub == "local-explicit" and x.get("mounted_ok") is True and x.get("codesign") == "verified_strict"]

out_p = os.path.join(qa_dir, "LOCAL_DIST_ARTIFACTS.json")
out_tmp = "%s.tmp.%s" % (out_p, _va_tx)
with open(out_tmp, "w", encoding="utf-8") as out:
    json.dump({"verified_sha": head_sha, "asset_publisher": eff_pub, "artifacts": entries}, out, indent=2)
os.replace(out_tmp, out_p)

local_sums_p = os.path.join(qa_dir, "LOCAL_QA_SHA256SUMS.txt")
with open(local_sums_p, "w", encoding="utf-8") as sf:
    for item in dmg_local_qa:
        sf.write("%s  %s\n" % (item["sha256"], item["dmg_filename"]))
    for item in entries:
        sf.write("%s  %s\n" % (item["sha256"], item["filename"]))

dist_sums_p = os.path.join(qa_dir, "SHA256SUMS.txt")
if eff_pub == "local-explicit" and not dmg_has_unsigned:
    with open(dist_sums_p, "w", encoding="utf-8") as df:
        for item in dmg_dist:
            df.write("%s  %s\n" % (item["sha256"], item["dmg_filename"]))
        for item in entries:
            df.write("%s  %s\n" % (item["sha256"], item["filename"]))
elif os.path.isfile(dist_sums_p):
    os.unlink(dist_sums_p)
plan_p = os.path.join(qa_dir, "publish-plan.json")
if os.path.isfile(plan_p):
    os.unlink(plan_p)

ev_ver_p = os.path.join(qa_dir, "EVIDENCE_VERIFIED")
ev_seal_p = os.path.join(qa_dir, "EVIDENCE_SEAL")
qa_app_p = os.path.join(qa_dir, "QA_APPROVED")
qa_seal_p = os.path.join(qa_dir, "QA_APPROVED_SEAL")
matrix_p = os.path.join(qa_dir, "matrix.json")
def _va_compute_qa_seal(qd):
    import stat as _seal_stat
    h = hashlib.sha256()
    for fn in ("scope.json", "build.json", "matrix.json"):
        p = os.path.join(qd, fn)
        if os.path.lexists(p):
            if not _seal_stat.S_ISREG(os.lstat(p).st_mode):
                return None
            with open(p, "rb") as fh:
                h.update(fn.encode("utf-8") + b"\0" + fh.read() + b"\0")
    ev_d = os.path.join(qd, "evidence")
    if os.path.lexists(ev_d):
        if os.path.islink(ev_d) or not os.path.isdir(ev_d):
            return None
        for wroot, wdirs, wfiles in os.walk(ev_d, topdown=True, followlinks=False):
            wdirs.sort()
            for d in wdirs:
                if os.path.islink(os.path.join(wroot, d)):
                    return None
            rel_d = os.path.relpath(wroot, ev_d).replace("\\", "/")
            if rel_d != ".":
                h.update(b"evdir:" + rel_d.encode("utf-8") + b"\0")
            for fn in sorted(wfiles):
                ep = os.path.join(wroot, fn)
                if not _seal_stat.S_ISREG(os.lstat(ep).st_mode):
                    return None
                rel_ep = os.path.relpath(ep, ev_d).replace("\\", "/")
                with open(ep, "rb") as ef:
                    h.update(b"ev:" + rel_ep.encode("utf-8") + b"\0" + ef.read() + b"\0")
    dmg_p = os.path.join(qd, "dmg-verified.json")
    if os.path.lexists(dmg_p):
        if not _seal_stat.S_ISREG(os.lstat(dmg_p).st_mode):
            return None
        try:
            d_obj = json.load(open(dmg_p, "r", encoding="utf-8"))
            if not isinstance(d_obj, dict):
                return None
            if isinstance(d_obj.get("local_qa_artifacts"), list):
                lqa = d_obj["local_qa_artifacts"]
            elif isinstance(d_obj.get("artifacts"), list):
                lqa = d_obj["artifacts"]
            elif d_obj.get("artifact_role", "local_qa") == "local_qa" and d_obj.get("dmg_filename"):
                lqa = [d_obj]
            else:
                lqa = []
            pairs = sorted((str(x.get("dmg_filename", "")), str(x.get("sha256", "")).lower()) for x in lqa if isinstance(x, dict) and x.get("dmg_filename"))
            for dfn, dsh in pairs:
                h.update(b"dmg_qa:" + dfn.encode("utf-8") + b"\0" + dsh.encode("utf-8") + b"\0")
        except Exception:
            return None
    nd_p = os.path.join(qd, "LOCAL_DIST_ARTIFACTS.json")
    if os.path.lexists(nd_p):
        if not _seal_stat.S_ISREG(os.lstat(nd_p).st_mode):
            return None
        try:
            n_obj = json.load(open(nd_p, "r", encoding="utf-8"))
            if not isinstance(n_obj, dict) or not isinstance(n_obj.get("artifacts"), list):
                return None
            npairs = sorted((str(x.get("filename", "")), str(x.get("sha256", "")).lower()) for x in n_obj["artifacts"] if isinstance(x, dict) and x.get("filename"))
            for nfn, nsh in npairs:
                h.update(b"nd_qa:" + nfn.encode("utf-8") + b"\0" + nsh.encode("utf-8") + b"\0")
        except Exception:
            return None
    return h.hexdigest()
def _va_exact_tok(fp, exp_s):
    import stat as _va_stat
    if not exp_s or not os.path.lexists(fp) or os.path.islink(fp) or not _va_stat.S_ISREG(os.lstat(fp).st_mode):
        return False
    eb = exp_s.encode("utf-8")
    return open(fp, "rb").read() in (eb, eb + b"\n")

def _va_seal_ok():
    exp_s = _va_compute_qa_seal(qa_dir)
    return (
        exp_s is not None
        and _va_exact_tok(ev_ver_p, head_sha)
        and _va_exact_tok(qa_app_p, head_sha)
        and _va_exact_tok(ev_seal_p, exp_s)
        and _va_exact_tok(qa_seal_p, exp_s)
    )
if (
    _va_seal_ok()
    and os.path.lexists(matrix_p) and not os.path.islink(matrix_p) and _va_lstat.S_ISREG(os.lstat(matrix_p).st_mode)
    and os.path.lexists(scope_p) and not os.path.islink(scope_p) and _va_lstat.S_ISREG(os.lstat(scope_p).st_mode)
):
    matrix_d = json.load(open(matrix_p, "r", encoding="utf-8"))
    scope_d = json.load(open(scope_p, "r", encoding="utf-8"))
    m_items = matrix_d.get("items", [])
    pass_cnt = sum(1 for x in m_items if isinstance(x, dict) and str(x.get("status") or "").strip() == "PASS")
    skip_cnt = sum(1 for x in m_items if isinstance(x, dict) and str(x.get("status") or "").strip() == "SKIP_EXTERNAL")
    summary_str = ("%d/%d PASS" % (pass_cnt, len(m_items))) if skip_cnt == 0 else ("%d PASS + %d SKIP_EXTERNAL (contract-tested) / %d total" % (pass_cnt, skip_cnt, len(m_items)))
    b_label = "%s (diff base: `%s`, release-notes base: `%s`)" % (
        scope_d.get("baseline_mode", "strict_delta"),
        scope_d.get("diff_base_tag") or scope_d.get("last_tag") or "INITIAL",
        scope_d.get("notes_start_tag") or scope_d.get("last_stable_tag") or "INITIAL",
    )
    rep_lines = [
        "### Internal QA Verification Report (%s) — Do Not Paste Into Public Release Body" % tag,
        "- Verified Commit: `%s` (Freeze Anchor: `%s`, Baseline: %s)" % (head_sha[:7], str(scope_d.get("freeze_sha", ""))[:7], b_label),
        "- Asset Publisher Policy: `%s` (CI creates Release: `%s`)" % (eff_pub, str(bool(scope_d.get("ci_creates_release", False))).lower()),
        "- Feature & Golden Journey Matrix: **%s** (100%% diff traceability, persistence reload & zero-error telemetry)" % summary_str,
    ]
    for art in dmg_local_qa:
        rep_lines.append("- Local QA Build (non-distributable=%s): `%s` (`SHA256: %s`, codesign: `%s`)" % (str(not bool(art.get("distributable", False))).lower(), art.get("dmg_filename"), art.get("sha256"), art.get("codesign")))
    for rart in dmg_remote_off:
        rep_lines.append("- Remote Official Audited Artifact (read-only): `%s` (`SHA256: %s`, codesign: `%s`)" % (rart.get("dmg_filename"), rart.get("sha256"), rart.get("codesign")))
    for nart in entries:
        rep_lines.append("- Local Non-DMG Verified Artifact (distributable=%s): `%s` (`SHA256: %s`)" % (str(bool(nart.get("distributable", False))).lower(), nart.get("filename"), nart.get("sha256")))
    if scope_d.get("migration_files") or scope_d.get("env_templates_changed"):
        rep_lines.append("- Migration / Env Notice: touched `%s`" % ", ".join(scope_d.get("migration_files", []) + scope_d.get("env_templates_changed", [])))
    with open(os.path.join(qa_dir, "RELEASE_VERIFICATION.md"), "w", encoding="utf-8") as rep_out:
        rep_out.write("\n".join(rep_lines) + "\n")
else:
    for _stale_va_f in (qa_app_p, qa_seal_p, os.path.join(qa_dir, "RELEASE_VERIFICATION.md")):
        if os.path.lexists(_stale_va_f) and not os.path.islink(_stale_va_f):
            os.unlink(_stale_va_f)

print("[非 DMG 产物校验通过] 已校验 %d 份产物并写入 %s (asset_publisher=%s)。" % (len(entries), out_p, eff_pub))
PY
    ;;

  verify-evidence)
    TAG="${2:?用法: scripts/release-preflight.sh verify-evidence <vX.Y.Z>}"
    validate_tag_and_qa_dir "$TAG"
    require_release_branch "$TAG"
    require_clean_tracked_tree

    HEAD_SHA="$(git rev-parse HEAD)"
    ensure_safe_state_path "${QA_DIR}/EVIDENCE_VERIFIED"
    ensure_safe_state_path "${QA_DIR}/EVIDENCE_SEAL"
    ensure_safe_state_path "${QA_DIR}/QA_APPROVED"
    ensure_safe_state_path "${QA_DIR}/QA_APPROVED_SEAL"
    rm -f "${QA_DIR}/EVIDENCE_VERIFIED" "${QA_DIR}/EVIDENCE_SEAL" "${QA_DIR}/QA_APPROVED" "${QA_DIR}/QA_APPROVED_SEAL" "${QA_DIR}/RELEASE_VERIFICATION.md" "${QA_DIR}/publish-plan.json"

    QA_STATE="${QA_DIR}/qa-state.env"
    qa_reset_state_vars
    if [[ -f "$QA_STATE" || -L "$QA_STATE" ]]; then
      safe_source_state_file "$QA_STATE"
    fi
    if [[ "${QA_HALTED_42:-0}" == "1" ]] || (( QA_ROUND >= QA_MAX_ROUNDS )); then
      orca_checkpoint "in-review" "${TAG} 实机验收已达上限 (${QA_ROUND}/${QA_MAX_ROUNDS}) 或触发止损熔断，请人类检视证据拍板" "--unread"
      echo "ERROR [发版自愈硬熔断已触发]: ${TAG} 实机验收已达上限 (${QA_ROUND}/${QA_MAX_ROUNDS}) 或触发止损熔断！已点亮 Orca 未读提醒交人类裁决（授权续审可执行: scripts/release-preflight.sh continue-sealed ${TAG} --human-approved [--decision \"<裁决>\"]）。" >&2
      exit 42
    fi

    orca_checkpoint "in-review" "正在执行 ${TAG} 四维一图一测完备性硬门禁校验"

    VE_RC=0
    if python3 - "$REPO_ROOT" "$QA_DIR" "$TAG" "$HEAD_SHA" <<'PY'
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import zlib

repo_root, qa_dir, tag, head_sha = sys.argv[1:5]
expected_ver = tag[1:] if tag.startswith("v") else tag
errors = []

scope_p = os.path.join(qa_dir, "scope.json")
build_p = os.path.join(qa_dir, "build.json")
matrix_p = os.path.join(qa_dir, "matrix.json")

import stat as _ve_top_stat
for req_p, label in ((scope_p, "init-matrix"), (build_p, "record-build"), (matrix_p, "matrix.json")):
    if not os.path.lexists(req_p) or os.path.islink(req_p) or not _ve_top_stat.S_ISREG(os.lstat(req_p).st_mode):
        sys.stderr.write("ERROR: 缺少或存在非法非普通文件 %s 阶段产物 (%s)，请按顺序执行发版预检流程！\n" % (label, req_p))
        sys.exit(1)

with open(scope_p, "r", encoding="utf-8") as _f:
    scope = json.load(_f)
with open(build_p, "r", encoding="utf-8") as _f:
    build = json.load(_f)
with open(matrix_p, "r", encoding="utf-8") as _f:
    matrix = json.load(_f)

if build.get("built_sha") != head_sha:
    errors.append("构建印章过期: build.json 记录 SHA (%s) != 当前 HEAD (%s)，修代码后必须重跑 record-build！" % (str(build.get("built_sha"))[:7], head_sha[:7]))

if matrix.get("tested_sha") != head_sha:
    errors.append("验收账本过期: matrix.json tested_sha (%s) != 当前 HEAD (%s)！" % (str(matrix.get("tested_sha"))[:7], head_sha[:7]))

build_epoch = float(build.get("build_epoch", 0.0))

def _ve_sha256(fp):
    hh = hashlib.sha256()
    with open(fp, "rb") as _fh:
        for _ch in iter(lambda: _fh.read(1048576), b""):
            hh.update(_ch)
    return hh.hexdigest()

if scope.get("tag") != tag or scope.get("init_head_sha") != head_sha:
    errors.append("预检范围账本过期: scope.json 记录 (tag=%s, sha=%s) != 当前 (%s, %s)，请先在当前 HEAD 重跑 init-matrix！" % (scope.get("tag"), str(scope.get("init_head_sha", ""))[:7], tag, head_sha[:7]))

dmg_meta_p = os.path.join(qa_dir, "dmg-verified.json")
if os.path.lexists(dmg_meta_p):
    if os.path.islink(dmg_meta_p) or not _ve_top_stat.S_ISREG(os.lstat(dmg_meta_p).st_mode):
        errors.append("DMG 验签记录安全阻断: dmg-verified.json 不是常规文件或为非法符号链接！")
    else:
        try:
            with open(dmg_meta_p, "r", encoding="utf-8") as _df:
                dmg_meta = json.load(_df)
            if not isinstance(dmg_meta, dict) or dmg_meta.get("verified_sha") != head_sha:
                errors.append("DMG 验签记录过期: dmg-verified.json SHA (%s) != 当前 HEAD (%s)，重打包后必须重新执行 verify-dmg！" % (str(dmg_meta.get("verified_sha") if isinstance(dmg_meta, dict) else "")[:7], head_sha[:7]))
            else:
                raw_d_list = dmg_meta.get("local_qa_artifacts") if "local_qa_artifacts" in dmg_meta else dmg_meta.get("artifacts", [])
                if not isinstance(raw_d_list, list):
                    errors.append("dmg-verified.json 结构损坏: local_qa_artifacts 必须为数组！")
                else:
                    for _dx in raw_d_list:
                        if not isinstance(_dx, dict):
                            errors.append("dmg-verified.json 包含非对象条目！")
                            continue
                        _dp = str(_dx.get("dmg_path", ""))
                        _dsha = str(_dx.get("sha256", "")).lower()
                        if not _dp or os.path.islink(_dp) or not os.path.isfile(_dp):
                            errors.append("DMG 产物文件缺失或为非法软链 (%s)，请重新执行 verify-dmg！" % _dp)
                        elif _ve_sha256(_dp).lower() != _dsha:
                            errors.append("DMG 产物磁盘 SHA-256 与 dmg-verified.json 不一致 (%s)，禁止验后替换产物！" % os.path.basename(_dp))
        except Exception as exc:
            errors.append("读取 dmg-verified.json 失败: %s" % exc)

non_dmg_meta_p = os.path.join(qa_dir, "LOCAL_DIST_ARTIFACTS.json")
if os.path.lexists(non_dmg_meta_p):
    if os.path.islink(non_dmg_meta_p) or not _ve_top_stat.S_ISREG(os.lstat(non_dmg_meta_p).st_mode):
        errors.append("非 DMG 产物记录安全阻断: LOCAL_DIST_ARTIFACTS.json 不是常规文件或为非法符号链接！")
    else:
        try:
            with open(non_dmg_meta_p, "r", encoding="utf-8") as _nf:
                non_dmg_meta = json.load(_nf)
            if not isinstance(non_dmg_meta, dict) or non_dmg_meta.get("verified_sha") != head_sha or not isinstance(non_dmg_meta.get("artifacts"), list):
                errors.append("非 DMG 产物校验记录过期或损坏: LOCAL_DIST_ARTIFACTS.json SHA (%s) != 当前 HEAD (%s)，重打包后必须重新执行 verify-artifacts！" % (str(non_dmg_meta.get("verified_sha") if isinstance(non_dmg_meta, dict) else "")[:7], head_sha[:7]))
            else:
                for _nx in non_dmg_meta["artifacts"]:
                    if not isinstance(_nx, dict):
                        errors.append("LOCAL_DIST_ARTIFACTS.json 包含非对象条目！")
                        continue
                    _np = str(_nx.get("path", ""))
                    _nsha = str(_nx.get("sha256", "")).lower()
                    if not _np or os.path.islink(_np) or not os.path.isfile(_np):
                        errors.append("非 DMG 产物文件缺失或为非法软链 (%s)，请重新执行 verify-artifacts！" % _np)
                    elif _ve_sha256(_np).lower() != _nsha:
                        errors.append("非 DMG 产物磁盘 SHA-256 与 LOCAL_DIST_ARTIFACTS.json 不一致 (%s)，禁止验后替换产物！" % os.path.basename(_np))
        except Exception as exc:
            errors.append("读取 LOCAL_DIST_ARTIFACTS.json 失败: %s" % exc)

# Gate R3: Multi-manifest version consistency verification (including package-lock.json & regional tauri.*.conf.json)
def check_manifests():
    import glob
    pkg_has_ver = False
    pkg_p = os.path.join(repo_root, "package.json")
    if os.path.lexists(pkg_p) and (os.path.islink(pkg_p) or not _ve_top_stat.S_ISREG(os.lstat(pkg_p).st_mode)):
        errors.append("清单路径安全阻断: package.json 不是常规文件")
    elif os.path.isfile(pkg_p):
        try:
            with open(pkg_p, "r", encoding="utf-8") as fh:
                d = json.load(fh)
            if "version" in d:
                pkg_has_ver = True
                if str(d["version"]) != expected_ver:
                    errors.append("清单版本不一致 (package.json): 当前 '%s' != 目标 '%s'（请先执行 sync-version 并重新 record-build）" % (d["version"], expected_ver))
        except Exception as exc:
            errors.append("解析 package.json 失败: %s" % exc)

    lock_p = os.path.join(repo_root, "package-lock.json")
    if pkg_has_ver and os.path.lexists(lock_p) and (os.path.islink(lock_p) or not _ve_top_stat.S_ISREG(os.lstat(lock_p).st_mode)):
        errors.append("清单路径安全阻断: package-lock.json 不是常规文件")
    elif pkg_has_ver and os.path.isfile(lock_p):
        try:
            with open(lock_p, "r", encoding="utf-8") as fh:
                ld = json.load(fh)
            if isinstance(ld, dict):
                if "version" in ld and str(ld["version"]) != expected_ver:
                    errors.append("清单版本不一致 (package-lock.json root): 当前 '%s' != 目标 '%s'（请执行 sync-version 同步锁文件根版本号）" % (ld["version"], expected_ver))
                root_pkg = ld.get("packages", {}).get("") if isinstance(ld.get("packages"), dict) else None
                if isinstance(root_pkg, dict) and "version" in root_pkg and str(root_pkg["version"]) != expected_ver:
                    errors.append("清单版本不一致 (package-lock.json packages['']): 当前 '%s' != 目标 '%s'" % (root_pkg["version"], expected_ver))
        except Exception as exc:
            errors.append("解析 package-lock.json 失败: %s" % exc)

    tauri_cands = []
    esc_root = glob.escape(repo_root)
    for pat in ("src-tauri/tauri.conf.json", "src-tauri/tauri.*.conf.json", "tauri.conf.json", "tauri.*.conf.json"):
        for ab in sorted(glob.glob(os.path.join(esc_root, pat))):
            if not os.path.islink(ab) and os.path.isfile(ab):
                rel = os.path.relpath(ab, repo_root).replace("\\", "/")
                if rel not in tauri_cands:
                    tauri_cands.append(rel)

    def _ve_is_safe_repo_rel(rel_p):
        import stat as _ve_rstat
        rr_real = os.path.realpath(repo_root)
        cur_p = repo_root
        parts = [pt for pt in rel_p.replace("\\", "/").split("/") if pt and pt != "."]
        if not parts or any(pt == ".." for pt in parts):
            return False
        for idx_p, pt in enumerate(parts):
            cur_p = os.path.join(cur_p, pt)
            if not os.path.lexists(cur_p) or os.path.islink(cur_p):
                return False
            st_m = os.lstat(cur_p).st_mode
            if idx_p < len(parts) - 1:
                if not _ve_rstat.S_ISDIR(st_m):
                    return False
            elif not _ve_rstat.S_ISREG(st_m):
                return False
        rp = os.path.realpath(cur_p)
        return rp == rr_real or rp.startswith(rr_real + os.sep)

    for tauri_rel in tauri_cands:
        tp = os.path.join(repo_root, tauri_rel)
        if os.path.isfile(tp):
            try:
                with open(tp, "r", encoding="utf-8") as fh:
                    d = json.load(fh)
                if not isinstance(d, dict):
                    continue
                tv = d.get("version") if "version" in d else (d.get("package", {}).get("version") if isinstance(d.get("package"), dict) else None)
                if isinstance(tv, str) and tv.strip().lower().endswith(".json"):
                    ref_abs = os.path.normpath(os.path.join(os.path.dirname(tp), tv.strip()))
                    ref_rel = os.path.relpath(ref_abs, repo_root).replace("\\", "/")
                    if not _ve_is_safe_repo_rel(ref_rel):
                        errors.append("Tauri 版本引用路径非法、越界或目标文件不存在 (%s -> %r)" % (tauri_rel, tv))
                    else:
                        with open(ref_abs, "r", encoding="utf-8") as rfh:
                            rd = json.load(rfh)
                        rtv = rd.get("version") if isinstance(rd, dict) else None
                        if not isinstance(rtv, str) or not rtv.strip():
                            errors.append("Tauri 版本引用目标缺少有效 version 字段 (%s -> %s)" % (tauri_rel, ref_rel))
                        elif rtv != expected_ver:
                            errors.append("清单版本不一致 (%s -> %s): 当前 '%s' != 目标 '%s'" % (tauri_rel, ref_rel, rtv, expected_ver))
                elif tv is not None and str(tv) != expected_ver:
                    errors.append("清单版本不一致 (%s): 当前 '%s' != 目标 '%s'" % (tauri_rel, tv, expected_ver))
            except Exception as exc:
                errors.append("解析 %s 失败: %s" % (tauri_rel, exc))

    def _step_toml_ml(raw_line, state_str):
        if "|" in state_str:
            ml_delim, arr_s = state_str.split("|", 1)
            arr_depth = int(arr_s[4:] if arr_s.startswith("ARR:") else arr_s)
        elif state_str.startswith("ARR:"):
            ml_delim, arr_depth = "", int(state_str[4:])
        else:
            ml_delim, arr_depth = state_str, 0
        i, n, in_sq, in_dq = 0, len(raw_line), False, False
        while i < n:
            if ml_delim:
                if ml_delim == '"""' and raw_line[i] == "\\":
                    i += 2
                    continue
                if raw_line.startswith(ml_delim, i):
                    ml_delim = ""
                    i += 3
                    continue
                i += 1
            else:
                ch = raw_line[i]
                if not in_sq and not in_dq and ch == "#":
                    break
                if not in_sq and not in_dq and raw_line.startswith('"""', i):
                    ml_delim = '"""'
                    i += 3
                    continue
                if not in_dq and not in_sq and raw_line.startswith("'" * 3, i):
                    ml_delim = "'" * 3
                    i += 3
                    continue
                if ch == '"' and not in_sq:
                    in_dq = not in_dq
                elif ch == "'" and not in_dq:
                    in_sq = not in_sq
                elif ch == "\\" and in_dq:
                    i += 2
                    continue
                elif not in_sq and not in_dq:
                    if ch == "[":
                        arr_depth += 1
                    elif ch == "]":
                        arr_depth = max(0, arr_depth - 1)
                i += 1
        if ml_delim and arr_depth > 0:
            return "%s|ARR:%d" % (ml_delim, arr_depth)
        if ml_delim:
            return ml_delim
        if arr_depth > 0:
            return "ARR:%d" % arr_depth
        return ""

    def _parse_toml_sec(raw_line):
        s = raw_line.strip()
        if not s.startswith("["):
            return None
        is_aot = s.startswith("[[")
        i = 2 if is_aot else 1
        n = len(s)
        segs = []
        while True:
            while i < n and s[i] in (" ", "\t"):
                i += 1
            if i >= n:
                return "[invalid]"
            if s[i] == '"':
                i += 1
                buf = []
                closed = False
                while i < n:
                    ch = s[i]
                    if ch == "\\":
                        if i + 1 >= n:
                            return "[invalid]"
                        nx = s[i + 1]
                        esc_map = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                        if nx in esc_map:
                            buf.append(esc_map[nx])
                            i += 2
                            continue
                        if nx in ("u", "U"):
                            hl = 4 if nx == "u" else 8
                            hs = s[i + 2 : i + 2 + hl]
                            if len(hs) != hl or not re.fullmatch(r"[0-9A-Fa-f]+", hs):
                                return "[invalid]"
                            buf.append(chr(int(hs, 16)))
                            i += 2 + hl
                            continue
                        return "[invalid]"
                    if ch == '"':
                        closed = True
                        i += 1
                        break
                    buf.append(ch)
                    i += 1
                if not closed:
                    return "[invalid]"
                segs.append("".join(buf))
            elif s[i] == "'":
                end_q = s.find("'", i + 1)
                if end_q == -1:
                    return "[invalid]"
                segs.append(s[i + 1 : end_q])
                i = end_q + 1
            else:
                m_bk = re.match(r"[A-Za-z0-9_-]+", s[i:])
                if not m_bk:
                    return "[invalid]"
                segs.append(m_bk.group(0))
                i += len(m_bk.group(0))
            while i < n and s[i] in (" ", "\t"):
                i += 1
            if i < n and s[i] == ".":
                i += 1
                continue
            break
        if not segs:
            return "[invalid]"
        if is_aot:
            if not s.startswith("]]", i):
                return "[invalid]"
            i += 2
        else:
            if i >= n or s[i] != "]" or s.startswith("]]", i):
                return "[invalid]"
            i += 1
        tail = s[i:].strip()
        if tail and not tail.startswith("#"):
            return None if tail.startswith(",") else "[invalid]"
        norm_segs = [sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in segs]
        norm = ".".join(norm_segs)
        return ("[[" + norm + "]]") if is_aot else norm

    def _split_toml_norm_sec(sec_s):
        if sec_s.startswith("["):
            return None
        if not sec_s:
            return []
        out, i, n = [], 0, len(sec_s)
        while i < n:
            if sec_s[i] == '"':
                j = i + 1
                buf = []
                while j < n:
                    if sec_s[j] == "\\" and j + 1 < n:
                        buf.append(sec_s[j : j + 2])
                        j += 2
                        continue
                    if sec_s[j] == '"':
                        break
                    buf.append(sec_s[j])
                    j += 1
                out.append(json.loads('"' + "".join(buf) + '"'))
                i = j + 1
            else:
                j = sec_s.find(".", i)
                if j == -1:
                    out.append(sec_s[i:])
                    break
                out.append(sec_s[i:j])
                i = j
            if i < n and sec_s[i] == ".":
                i += 1
        return out

    def _parse_toml_kv_assignment(raw_line, cur_sec):
        sec_segs = _split_toml_norm_sec(cur_sec)
        if sec_segs is None:
            return None
        ln = raw_line.rstrip("\r\n")
        n = len(ln)
        i = 0
        while i < n and ln[i] in (" ", "\t"):
            i += 1
        if i >= n or ln[i] in ("#", "["):
            return None
        ksegs = []
        while True:
            while i < n and ln[i] in (" ", "\t"):
                i += 1
            if i >= n:
                return None
            if ln[i] == '"':
                i += 1
                buf = []
                closed = False
                while i < n:
                    ch = ln[i]
                    if ch == "\\":
                        if i + 1 >= n:
                            return None
                        nx = ln[i + 1]
                        esc_map = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                        if nx in esc_map:
                            buf.append(esc_map[nx])
                            i += 2
                            continue
                        if nx in ("u", "U"):
                            hl = 4 if nx == "u" else 8
                            hs = ln[i + 2 : i + 2 + hl]
                            if len(hs) != hl or not re.fullmatch(r"[0-9A-Fa-f]+", hs):
                                return None
                            buf.append(chr(int(hs, 16)))
                            i += 2 + hl
                            continue
                        return None
                    if ch == '"':
                        closed = True
                        i += 1
                        break
                    buf.append(ch)
                    i += 1
                if not closed:
                    return None
                ksegs.append("".join(buf))
            elif ln[i] == "'":
                eq_q = ln.find("'", i + 1)
                if eq_q == -1:
                    return None
                ksegs.append(ln[i + 1 : eq_q])
                i = eq_q + 1
            else:
                m_bk = re.match(r"[A-Za-z0-9_-]+", ln[i:])
                if not m_bk:
                    return None
                ksegs.append(m_bk.group(0))
                i += len(m_bk.group(0))
            while i < n and ln[i] in (" ", "\t"):
                i += 1
            if i < n and ln[i] == ".":
                i += 1
                continue
            break
        if not ksegs or i >= n or ln[i] != "=":
            return None
        full_segs = sec_segs + ksegs
        norm_parent = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in full_segs[:-1])
        leaf = full_segs[-1]
        vi = i + 1
        while vi < n and ln[vi] in (" ", "\t"):
            vi += 1
        rhs = ln[vi:]
        dq3, sq3 = '"' * 3, "'" * 3
        str_val, pre_s, suf_s = None, "", ""
        if rhs.startswith(dq3):
            ci = vi + 3
            vbuf = []
            closed_s = False
            while ci < n:
                if ln.startswith(dq3, ci):
                    closed_s = True
                    break
                if ln[ci] == "\\":
                    if ci + 1 >= n:
                        break
                    nx = ln[ci + 1]
                    esc_map = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                    if nx in esc_map:
                        vbuf.append(esc_map[nx])
                        ci += 2
                        continue
                    if nx in ("u", "U"):
                        hl = 4 if nx == "u" else 8
                        hs = ln[ci + 2 : ci + 2 + hl]
                        if len(hs) == hl and re.fullmatch(r"[0-9A-Fa-f]+", hs):
                            vbuf.append(chr(int(hs, 16)))
                            ci += 2 + hl
                            continue
                    closed_s = False
                    break
                vbuf.append(ln[ci])
                ci += 1
            if closed_s:
                tail_s = ln[ci + 3 :].strip()
                if not tail_s or tail_s.startswith("#"):
                    str_val = "".join(vbuf)
                    pre_s = ln[: vi + 3]
                    suf_s = ln[ci:]
        elif rhs.startswith(sq3):
            end_i = ln.find(sq3, vi + 3)
            if end_i != -1:
                tail_s = ln[end_i + 3 :].strip()
                if not tail_s or tail_s.startswith("#"):
                    str_val = ln[vi + 3 : end_i]
                    pre_s = ln[: vi + 3]
                    suf_s = ln[end_i:]
        elif rhs.startswith('"'):
            ci = vi + 1
            vbuf = []
            closed_s = False
            while ci < n:
                if ln[ci] == '"':
                    closed_s = True
                    break
                if ln[ci] == "\\":
                    if ci + 1 >= n:
                        break
                    nx = ln[ci + 1]
                    esc_map = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                    if nx in esc_map:
                        vbuf.append(esc_map[nx])
                        ci += 2
                        continue
                    if nx in ("u", "U"):
                        hl = 4 if nx == "u" else 8
                        hs = ln[ci + 2 : ci + 2 + hl]
                        if len(hs) == hl and re.fullmatch(r"[0-9A-Fa-f]+", hs):
                            vbuf.append(chr(int(hs, 16)))
                            ci += 2 + hl
                            continue
                    closed_s = False
                    break
                vbuf.append(ln[ci])
                ci += 1
            if closed_s:
                tail_s = ln[ci + 1 :].strip()
                if not tail_s or tail_s.startswith("#"):
                    str_val = "".join(vbuf)
                    pre_s = ln[: vi + 1]
                    suf_s = ln[ci:]
        elif rhs.startswith("'"):
            end_i = ln.find("'", vi + 1)
            if end_i != -1:
                tail_s = ln[end_i + 1 :].strip()
                if not tail_s or tail_s.startswith("#"):
                    str_val = ln[vi + 1 : end_i]
                    pre_s = ln[: vi + 1]
                    suf_s = ln[end_i:]
        is_ws_inherit = False
        if full_segs == ["package", "version", "workspace"]:
            if re.match(r"^true(?:\s*(?:#.*)?)$", rhs):
                is_ws_inherit = True
        elif full_segs == ["package", "version"] and rhs.startswith("{"):
            if re.match(r"""^\{\s*(?:workspace|"workspace"|'workspace')\s*=\s*true\s*,?\s*\}(?:\s*(?:#.*)?)$""", rhs):
                is_ws_inherit = True
        return norm_parent, leaf, str_val, pre_s, suf_s, is_ws_inherit

    def _parse_toml_line_kvs(raw_line, cur_sec):
        base_kv = _parse_toml_kv_assignment(raw_line, cur_sec)
        if base_kv is None:
            return []
        eff_sec, leaf, sval, pre_s, suf_s, is_ws_inh = base_kv
        if is_ws_inh or sval is not None:
            return [base_kv]
        ln = raw_line.rstrip("\r\n")
        sec_segs = _split_toml_norm_sec(cur_sec)
        if sec_segs is None:
            return [base_kv]
        p_segs = _split_toml_norm_sec(eff_sec)
        if p_segs is None:
            return [base_kv]
        table_segs = p_segs + [leaf]
        norm_tbl = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in table_segs)
        # Locate top-level '=' after key to inspect RHS
        i, n = 0, len(ln)
        while i < n and ln[i] in (" ", "\t"):
            i += 1
        while i < n:
            if ln[i] == '"':
                i += 1
                while i < n and ln[i] != '"':
                    i += 2 if ln[i] == "\\" else 1
                i += 1
            elif ln[i] == "'":
                eq_i = ln.find("'", i + 1)
                i = (eq_i + 1) if eq_i != -1 else n
            elif ln[i] == "=":
                break
            else:
                i += 1
        if i >= n or ln[i] != "=":
            return [base_kv]
        vi = i + 1
        while vi < n and ln[vi] in (" ", "\t"):
            vi += 1
        if vi >= n or ln[vi] != "{":
            return [base_kv]

        def _scan_inline_tbl(open_b, parent_s):
            idx_c = open_b + 1
            depth_b = 1
            depth_a = 0
            q_c = ""
            entries_sp = []
            ent_start = idx_c
            while idx_c < n and depth_b > 0:
                ch = ln[idx_c]
                dq3 = '"' * 3
                sq3 = "'" * 3
                if q_c:
                    if q_c in ('"', dq3) and ch == "\\":
                        idx_c += 2
                        continue
                    if ln.startswith(q_c, idx_c):
                        idx_c += len(q_c)
                        q_c = ""
                        continue
                    idx_c += 1
                    continue
                if ch == "#":
                    break
                if ln.startswith(dq3, idx_c) or ln.startswith(sq3, idx_c):
                    q_c = ln[idx_c : idx_c + 3]
                    idx_c += 3
                    continue
                if ch in ('"', "'"):
                    q_c = ch
                    idx_c += 1
                    continue
                if ch == "[":
                    depth_a += 1
                elif ch == "]":
                    depth_a = max(0, depth_a - 1)
                elif ch == "{":
                    depth_b += 1
                elif ch == "}":
                    depth_b -= 1
                    if depth_b == 0:
                        entries_sp.append((ent_start, idx_c))
                        break
                elif ch == "," and depth_b == 1 and depth_a == 0:
                    entries_sp.append((ent_start, idx_c))
                    ent_start = idx_c + 1
                idx_c += 1
            if depth_b != 0:
                t_norm = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in parent_s)
                return [(t_norm, "version", None, "", "", False)], idx_c
            tail_after = ln[idx_c + 1 :].strip() if open_b == vi else ""
            if open_b == vi and tail_after and not tail_after.startswith("#"):
                t_norm = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in parent_s)
                return [(t_norm, "version", None, "", "", False)], idx_c + 1
            res_kvs = []
            for es, ee in entries_sp:
                sub_raw = ln[es:ee]
                if not sub_raw.strip():
                    continue
                # Parse key path inside ln[es:ee]
                ki = es
                while ki < ee and ln[ki] in (" ", "\t"):
                    ki += 1
                ks = []
                ok_k = True
                while True:
                    while ki < ee and ln[ki] in (" ", "\t"):
                        ki += 1
                    if ki >= ee:
                        ok_k = False
                        break
                    if ln[ki] == '"':
                        ki += 1
                        kb = []
                        cl_k = False
                        while ki < ee:
                            if ln[ki] == "\\" and ki + 1 < ee:
                                nx = ln[ki + 1]
                                em = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                                if nx in em:
                                    kb.append(em[nx])
                                    ki += 2
                                    continue
                                if nx in ("u", "U"):
                                    hl = 4 if nx == "u" else 8
                                    hs = ln[ki + 2 : ki + 2 + hl]
                                    if len(hs) == hl and re.fullmatch(r"[0-9A-Fa-f]+", hs):
                                        kb.append(chr(int(hs, 16)))
                                        ki += 2 + hl
                                        continue
                                ok_k = False
                                break
                            if ln[ki] == '"':
                                cl_k = True
                                ki += 1
                                break
                            kb.append(ln[ki])
                            ki += 1
                        if not cl_k or not ok_k:
                            ok_k = False
                            break
                        ks.append("".join(kb))
                    elif ln[ki] == "'":
                        eqp = ln.find("'", ki + 1, ee)
                        if eqp == -1:
                            ok_k = False
                            break
                        ks.append(ln[ki + 1 : eqp])
                        ki = eqp + 1
                    else:
                        mb = re.match(r"[A-Za-z0-9_-]+", ln[ki:ee])
                        if not mb:
                            ok_k = False
                            break
                        ks.append(mb.group(0))
                        ki += len(mb.group(0))
                    while ki < ee and ln[ki] in (" ", "\t"):
                        ki += 1
                    if ki < ee and ln[ki] == ".":
                        ki += 1
                        continue
                    break
                if not ok_k or not ks or ki >= ee or ln[ki] != "=":
                    t_norm = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in parent_s)
                    res_kvs.append((t_norm, "version", None, "", "", False))
                    continue
                f_segs = parent_s + ks
                np_s = ".".join(sg if re.fullmatch(r"[A-Za-z0-9_-]+", sg) else json.dumps(sg) for sg in f_segs[:-1])
                lf_s = f_segs[-1]
                rvi = ki + 1
                while rvi < ee and ln[rvi] in (" ", "\t"):
                    rvi += 1
                sub_rhs = ln[rvi:ee].strip()
                if f_segs == ["package", "version", "workspace"] and sub_rhs == "true":
                    res_kvs.append((np_s, lf_s, None, "", "", True))
                    continue
                if f_segs == ["package", "version"] and sub_rhs.startswith("{"):
                    if re.match(r"""^\{\s*(?:workspace|"workspace"|'workspace')\s*=\s*true\s*,?\s*\}$""", sub_rhs):
                        res_kvs.append((np_s, lf_s, None, "", "", True))
                        continue
                if rvi < ee and ln[rvi] == "{":
                    sub_items, _ = _scan_inline_tbl(rvi, f_segs)
                    res_kvs.extend(sub_items)
                    continue
                # Parse scalar string literal inside ln[rvi:ee]
                dq3, sq3 = '"' * 3, "'" * 3
                sv_out, pr_out, sf_out = None, "", ""
                if ln.startswith(dq3, rvi) and rvi + 3 <= ee:
                    ci = rvi + 3
                    vb = []
                    cls = False
                    while ci < ee:
                        if ln.startswith(dq3, ci) and ci + 3 <= ee:
                            cls = True
                            break
                        if ln[ci] == "\\":
                            if ci + 1 >= ee:
                                break
                            nx = ln[ci + 1]
                            em = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                            if nx in em:
                                vb.append(em[nx])
                                ci += 2
                                continue
                            if nx in ("u", "U"):
                                hl = 4 if nx == "u" else 8
                                hs = ln[ci + 2 : ci + 2 + hl]
                                if len(hs) == hl and re.fullmatch(r"[0-9A-Fa-f]+", hs):
                                    vb.append(chr(int(hs, 16)))
                                    ci += 2 + hl
                                    continue
                            cls = False
                            break
                        vb.append(ln[ci])
                        ci += 1
                    if cls and not ln[ci + 3 : ee].strip():
                        sv_out = "".join(vb)
                        pr_out = ln[: rvi + 3]
                        sf_out = ln[ci:]
                elif ln.startswith(sq3, rvi) and rvi + 3 <= ee:
                    endi = ln.find(sq3, rvi + 3, ee)
                    if endi != -1 and not ln[endi + 3 : ee].strip():
                        sv_out = ln[rvi + 3 : endi]
                        pr_out = ln[: rvi + 3]
                        sf_out = ln[endi:]
                elif rvi < ee and ln[rvi] == '"':
                    ci = rvi + 1
                    vb = []
                    cls = False
                    while ci < ee:
                        if ln[ci] == '"':
                            cls = True
                            break
                        if ln[ci] == "\\":
                            if ci + 1 >= ee:
                                break
                            nx = ln[ci + 1]
                            em = {'"': '"', "\\": "\\", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
                            if nx in em:
                                vb.append(em[nx])
                                ci += 2
                                continue
                            if nx in ("u", "U"):
                                hl = 4 if nx == "u" else 8
                                hs = ln[ci + 2 : ci + 2 + hl]
                                if len(hs) == hl and re.fullmatch(r"[0-9A-Fa-f]+", hs):
                                    vb.append(chr(int(hs, 16)))
                                    ci += 2 + hl
                                    continue
                            cls = False
                            break
                        vb.append(ln[ci])
                        ci += 1
                    if cls and not ln[ci + 1 : ee].strip():
                        sv_out = "".join(vb)
                        pr_out = ln[: rvi + 1]
                        sf_out = ln[ci:]
                elif rvi < ee and ln[rvi] == "'":
                    endi = ln.find("'", rvi + 1, ee)
                    if endi != -1 and not ln[endi + 1 : ee].strip():
                        sv_out = ln[rvi + 1 : endi]
                        pr_out = ln[: rvi + 1]
                        sf_out = ln[endi:]
                res_kvs.append((np_s, lf_s, sv_out, pr_out, sf_out, False))
            return res_kvs, idx_c + 1

        scanned, _ = _scan_inline_tbl(vi, table_segs)
        return scanned if scanned else [base_kv]
    def _ve_is_reg_file(abs_p):
        import stat as _ve_st
        try:
            return (not os.path.islink(abs_p)) and _ve_st.S_ISREG(os.lstat(abs_p).st_mode)
        except OSError:
            return False

    def check_toml_ver(rel_p, sections):
        ab = os.path.join(repo_root, rel_p)
        if not os.path.lexists(ab):
            return
        if not _ve_is_reg_file(ab):
            errors.append("清单路径安全阻断: %s 不是常规文件" % rel_p)
            return
        cur_sec = ""
        ml_st = ""
        seen_sec = set()
        with open(ab, "r", encoding="utf-8") as fh:
            for line in fh:
                if ml_st:
                    ml_st = _step_toml_ml(line, ml_st)
                    continue
                sec_hdr = _parse_toml_sec(line)
                if sec_hdr is not None:
                    cur_sec = sec_hdr
                    continue
                for eff_sec, leaf, sval, _, _, is_ws_inh in _parse_toml_line_kvs(line, cur_sec):
                    if eff_sec in sections and leaf == "version" and eff_sec not in seen_sec and not is_ws_inh:
                        seen_sec.add(eff_sec)
                        if sval is None:
                            errors.append("清单版本字段必须为单行字符串字面量 (%s [%s])" % (rel_p, eff_sec))
                        elif sval != expected_ver:
                            errors.append("清单版本不一致 (%s [%s]): 当前 '%s' != 目标 '%s'" % (rel_p, eff_sec, sval, expected_ver))
                ml_st = _step_toml_ml(line, ml_st)

    _skip_cargo_dirs = {".git", "target", "node_modules", ".wt-meta", ".wt-target"}
    checked_lock_files = set()

    def _ve_extract_ws_excludes(raw_txt, base_dir):
        m_ex = re.search(r"(?ms)^\s*\[workspace\b[^\]]*\].*?^\s*exclude\s*=\s*\[(.*?)\]", raw_txt)
        out_ex = []
        if m_ex:
            for em in re.finditer(r"""["']([^"']+)["']""", m_ex.group(1)):
                raw_ep = em.group(1).strip().strip("/")
                if raw_ep:
                    out_ex.append(os.path.normpath(os.path.join(base_dir, raw_ep)))
        return out_ex

    def _ve_is_ws_excluded(abs_cand, ex_list):
        import fnmatch
        nc = os.path.normpath(abs_cand)
        for ex_p in ex_list:
            if "*" in ex_p or "?" in ex_p or "[" in ex_p:
                if fnmatch.fnmatch(nc, ex_p) or fnmatch.fnmatch(os.path.dirname(nc), ex_p):
                    return True
            elif nc == ex_p or nc.startswith(ex_p + os.sep):
                return True
        return False

    def extract_local_cargo_names(cargo_rel):
        ab = os.path.join(repo_root, cargo_rel)
        if not _ve_is_reg_file(ab):
            return set(), set()
        raw_ab = open(ab, "r", encoding="utf-8", errors="ignore").read()
        names = set()
        synced_abspaths = {os.path.abspath(ab)}
        has_ws_ver = False
        cs = ""
        ml_s = ""
        p_name = ""
        p_ver = False
        for ln in raw_ab.splitlines():
            if ml_s:
                ml_s = _step_toml_ml(ln, ml_s)
                continue
            sec_hdr = _parse_toml_sec(ln)
            if sec_hdr is not None:
                cs = sec_hdr
                continue
            for eff_sec, leaf, sval, _, _, is_ws_inh in _parse_toml_line_kvs(ln, cs):
                if eff_sec == "package" and leaf == "name" and sval and not p_name:
                    p_name = sval
                elif (eff_sec == "package" and leaf == "version" and sval) or is_ws_inh:
                    p_ver = True
                elif eff_sec == "workspace.package" and leaf == "version" and sval:
                    has_ws_ver = True
            ml_s = _step_toml_ml(ln, ml_s)
        if p_name and p_ver:
            names.add(p_name)
        base_d = os.path.dirname(ab) or repo_root
        ws_excludes = _ve_extract_ws_excludes(raw_ab, base_d)
        # Always walk subtrees to validate member regular-file safety AND discover workspace-inherited members
        if has_ws_ver or os.path.abspath(base_d) == os.path.abspath(repo_root):
            for wroot, wdirs, wfiles in os.walk(base_d, followlinks=False):
                picked_d = []
                for d in sorted(wdirs):
                    if d in _skip_cargo_dirs:
                        continue
                    dp = os.path.join(wroot, d)
                    if os.path.islink(dp):
                        errors.append("清单路径安全阻断: Cargo member 目录为非法符号链接 (%s)" % os.path.relpath(dp, repo_root))
                        continue
                    picked_d.append(d)
                wdirs[:] = picked_d
                if "Cargo.toml" not in wfiles:
                    continue
                mp = os.path.join(wroot, "Cargo.toml")
                if os.path.abspath(mp) == os.path.abspath(ab):
                    continue
                if not _ve_is_reg_file(mp):
                    errors.append("清单路径安全阻断: Cargo member 清单不是常规文件或为符号链接 (%s)" % os.path.relpath(mp, repo_root))
                    continue
                if not has_ws_ver or _ve_is_ws_excluded(os.path.dirname(mp), ws_excludes):
                    continue
                mcs = ""
                mml = ""
                mn_v = ""
                u_ws = False
                m_has_ws = False
                for mln in open(mp, "r", encoding="utf-8", errors="ignore"):
                    if mml:
                        mml = _step_toml_ml(mln, mml)
                        continue
                    msec = _parse_toml_sec(mln)
                    if msec is not None:
                        mcs = msec
                        if msec == "workspace" or msec.startswith("workspace."):
                            m_has_ws = True
                        continue
                    for meff, mleaf, msval, _, _, m_ws_inh in _parse_toml_line_kvs(mln, mcs):
                        if meff == "workspace" or meff.startswith("workspace."):
                            m_has_ws = True
                        if meff == "package" and mleaf == "name" and msval and not mn_v:
                            mn_v = msval
                        if m_ws_inh:
                            u_ws = True
                    mml = _step_toml_ml(mln, mml)
                if mn_v and u_ws and not m_has_ws:
                    names.add(mn_v)
                    synced_abspaths.add(os.path.abspath(mp))
        return names, synced_abspaths

    def collect_excluded_local_cargo_pairs(synced_abspaths):
        excl_pairs = set()
        for wroot, wdirs, wfiles in os.walk(repo_root, followlinks=False):
            wdirs[:] = sorted(d for d in wdirs if d not in _skip_cargo_dirs and not os.path.islink(os.path.join(wroot, d)))
            if "Cargo.toml" not in wfiles:
                continue
            mp = os.path.join(wroot, "Cargo.toml")
            if os.path.abspath(mp) in synced_abspaths or not _ve_is_reg_file(mp):
                continue
            mcs, mml, mn_v, mp_v = "", "", "", None
            for mln in open(mp, "r", encoding="utf-8", errors="ignore"):
                if mml:
                    mml = _step_toml_ml(mln, mml)
                    continue
                msec = _parse_toml_sec(mln)
                if msec is not None:
                    mcs = msec
                    continue
                for meff, mleaf, msval, _, _, _ in _parse_toml_line_kvs(mln, mcs):
                    if meff == "package" and mleaf == "name" and msval and not mn_v:
                        mn_v = msval
                    elif meff == "package" and mleaf == "version" and msval is not None and mp_v is None:
                        mp_v = msval
                mml = _step_toml_ml(mln, mml)
            if mn_v and mp_v:
                excl_pairs.add((mn_v, mp_v))
        return excl_pairs

    def check_cargo_lock_ver(lock_rel, pkg_names, excl_pairs):
        lp = os.path.join(repo_root, lock_rel)
        if not pkg_names or not os.path.lexists(lp):
            return
        if not _ve_is_reg_file(lp):
            errors.append("清单路径安全阻断: %s 不是常规文件" % lock_rel)
            return
        blocks = []
        cur = []
        for ln in open(lp, "r", encoding="utf-8", errors="ignore"):
            if _parse_toml_sec(ln) is not None and cur:
                blocks.append(cur)
                cur = [ln]
            else:
                cur.append(ln)
        if cur:
            blocks.append(cur)
        sourceless_vers = {}
        all_pkg_pairs = set()
        sourceless_dep_refs = []
        for blk in blocks:
            if _parse_toml_sec(blk[0]) != "[[package]]":
                continue
            has_src = any(re.match(r"""^\s*(?:source|"source"|'source')\s*=""", bln) for bln in blk[1:])
            b_name = ""
            b_ver = None
            in_deps = False
            for bln in blk[1:]:
                mn = re.match(r"""^\s*(?:name|"name"|'name')\s*=\s*["']([^"']+)["']""", bln)
                if mn and not b_name:
                    b_name = mn.group(1)
                mv = re.match(r"""^\s*(?:version|"version"|'version')\s*=\s*["']([^"']+)["']""", bln)
                if mv and b_ver is None:
                    b_ver = mv.group(1)
                if not in_deps and re.match(r"""^\s*(?:dependencies|"dependencies"|'dependencies')\s*=\s*\[""", bln):
                    in_deps = True
                if in_deps:
                    for dm in re.finditer(r"""["']([A-Za-z0-9_-]+)\s+([^\s"']+)["']""", bln):
                        sourceless_dep_refs.append((dm.group(1), dm.group(2)))
                    q_d = ""
                    for ch_d in bln:
                        if q_d:
                            if ch_d == q_d:
                                q_d = ""
                            continue
                        if ch_d in ('"', "'"):
                            q_d = ch_d
                        elif ch_d == "#":
                            break
                        elif ch_d == "]":
                            in_deps = False
                            break
            if b_name and b_ver is not None:
                all_pkg_pairs.add((b_name, b_ver))
                if not has_src:
                    sourceless_vers.setdefault(b_name, []).append(b_ver)

        for p_nm in sorted(pkg_names):
            if (lock_rel, p_nm) in checked_lock_files:
                continue
            v_list = sourceless_vers.get(p_nm)
            if not v_list:
                continue
            checked_lock_files.add((lock_rel, p_nm))
            if len(v_list) != len(set(v_list)):
                errors.append("Cargo.lock 存在重复的同版本本地 [[package]] 条目 (%s [[package]] %s: %s)" % (lock_rel, p_nm, v_list))
            if expected_ver not in v_list:
                errors.append("清单版本不一致 (%s [[package]] %s): 当前 '%s' != 目标 '%s'（请执行 sync-version 同步 Cargo.lock 本地包版本）" % (lock_rel, p_nm, v_list[0], expected_ver))
            for vf in v_list:
                if vf != expected_ver and (p_nm, vf) not in excl_pairs:
                    errors.append("清单版本不一致 (%s [[package]] %s): 残留未同步版本 '%s' != 目标 '%s'" % (lock_rel, p_nm, vf, expected_ver))

        for dep_nm, dep_v in sourceless_dep_refs:
            if dep_nm in pkg_names and (dep_nm, dep_v) not in all_pkg_pairs:
                errors.append("Cargo.lock 依赖引用未同步 (%s dependencies): '%s %s' 未匹配任何有效 [[package]] 条目" % (lock_rel, dep_nm, dep_v))

    def _inspect_cargo_raw(raw_txt):
        if not raw_txt:
            return False, None, None
        has_pkg = False
        pkg_v = None
        ws_v = None
        cs = ""
        ml_st = ""
        for ln in raw_txt.splitlines():
            if ml_st:
                ml_st = _step_toml_ml(ln, ml_st)
                continue
            sec_hdr = _parse_toml_sec(ln)
            if sec_hdr is not None:
                cs = sec_hdr
                if cs == "package" or cs.startswith("package."):
                    has_pkg = True
                continue
            for eff_sec, leaf, sval, _, _, _ in _parse_toml_line_kvs(ln, cs):
                if eff_sec == "package" or eff_sec.startswith("package."):
                    has_pkg = True
                if eff_sec == "package" and leaf == "version" and sval is not None and pkg_v is None:
                    pkg_v = sval
                elif eff_sec == "workspace.package" and leaf == "version" and sval is not None and ws_v is None:
                    ws_v = sval
            ml_st = _step_toml_ml(ln, ml_st)
        return has_pkg, pkg_v, ws_v

    def _inspect_cargo_ver(rel_p):
        ab = os.path.join(repo_root, rel_p)
        if not os.path.isfile(ab):
            return False, None, None
        with open(ab, "r", encoding="utf-8", errors="ignore") as _cf:
            return _inspect_cargo_raw(_cf.read())

    def _git_cargo_ver(gref, rel_p):
        try:
            raw_out = subprocess.check_output(
                ["git", "-C", repo_root, "show", "%s:%s" % (gref, rel_p)],
                stderr=subprocess.DEVNULL,
                text=True,
            )
            return _inspect_cargo_raw(raw_out)
        except Exception:
            return False, None, None

    def _check_indep_virtual_root_ws():
        r_has_pkg, _, r_ws_v = _inspect_cargo_ver("Cargo.toml")
        _, t_pkg_v, _ = _inspect_cargo_ver("src-tauri/Cargo.toml")
        if r_has_pkg or not r_ws_v or not t_pkg_v:
            return False
        if r_ws_v == t_pkg_v or r_ws_v == expected_ver:
            return False
        cand_refs = []
        for _tk in ("diff_base_tag", "last_tag", "last_stable_tag"):
            _tv = scope.get(_tk)
            if isinstance(_tv, str) and _tv:
                _tr = "refs/tags/%s^{tree}" % (_tv[10:] if _tv.startswith("refs/tags/") else _tv)
                if _tr not in cand_refs:
                    cand_refs.append(_tr)
        for _hr in ("HEAD", "HEAD~1", "HEAD~2", "HEAD~3"):
            cand_refs.append(_hr)
        for _gref in cand_refs:
            _, _, sr_ws = _git_cargo_ver(_gref, "Cargo.toml")
            _, st_pkg, _ = _git_cargo_ver(_gref, "src-tauri/Cargo.toml")
            if sr_ws and st_pkg and sr_ws == st_pkg:
                return False
        return True

    _skip_indep_root_ws = _check_indep_virtual_root_ws()

    _ve_synced_absp = set()
    _ve_cargo_names_map = {}
    for cargo_rel in ("Cargo.toml", "src-tauri/Cargo.toml"):
        if cargo_rel == "Cargo.toml" and _skip_indep_root_ws:
            continue
        check_toml_ver(cargo_rel, {"package", "workspace.package"})
        c_names, c_absp = extract_local_cargo_names(cargo_rel)
        _ve_cargo_names_map[cargo_rel] = c_names
        _ve_synced_absp.update(c_absp)
    _ve_excl_pairs = collect_excluded_local_cargo_pairs(_ve_synced_absp)
    for cargo_rel, lock_cands in (("Cargo.toml", ("Cargo.lock",)), ("src-tauri/Cargo.toml", ("src-tauri/Cargo.lock", "Cargo.lock"))):
        if cargo_rel == "Cargo.toml" and _skip_indep_root_ws:
            continue
        c_names = _ve_cargo_names_map.get(cargo_rel, set())
        for lc in lock_cands:
            check_cargo_lock_ver(lc, c_names, _ve_excl_pairs)
    # Even when root Cargo.toml has no [package]/[workspace.package] (e.g. virtual workspace without workspace.package), scan member safety once
    if not os.path.lexists(os.path.join(repo_root, "Cargo.toml")):
        for _wroot, _wdirs, _wfiles in os.walk(repo_root, followlinks=False):
            _wdirs[:] = sorted(d for d in _wdirs if d not in _skip_cargo_dirs and not os.path.islink(os.path.join(_wroot, d)))
            if "Cargo.toml" in _wfiles and not _ve_is_reg_file(os.path.join(_wroot, "Cargo.toml")):
                errors.append("清单路径安全阻断: Cargo member 清单不是常规文件或为符号链接 (%s)" % os.path.relpath(os.path.join(_wroot, "Cargo.toml"), repo_root))
    check_toml_ver("pyproject.toml", {"project", "tool.poetry"})

check_manifests()

# Dim 1A: Golden Journeys mandatory check
golden_path = os.path.join(repo_root, "docs", "GOLDEN_JOURNEYS.md")
golden_ids = []
if os.path.isfile(golden_path):
    with open(golden_path, "r", encoding="utf-8") as gf:
        for line in gf:
            m = re.match(r"^(?:###\s+|[-*]\s+\*\*)(S\d{2,})\b", line.strip())
            if m and m.group(1) not in golden_ids:
                golden_ids.append(m.group(1))
if not golden_ids:
    errors.append("横向完备性缺失: docs/GOLDEN_JOURNEYS.md 不存在或未定义任何 S01.. 黄金冒烟主干！")

items = matrix.get("items")
if not isinstance(items, list) or len(items) == 0:
    errors.append("验收账本为空: matrix.json items 不能为空！")
    items = []

item_ids = set()
covered_files = set()
cross_item_png_hashes = {}

ALLOWED_KINDS = {"web_ui", "desktop_gui", "api_stateful", "cli_script", "internal_module"}
ALLOWED_SKIP_CATS = {"oauth_3p", "payment_qr", "sms_mfa", "hardware_usb"}

def inspect_png(abs_path):
    with open(abs_path, "rb") as fh:
        data = fh.read()
    if len(data) < 64 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return "非合法 PNG 文件头"
    pos = 8
    width = height = 0
    saw_iend = False
    idat_parts = []
    while pos + 8 <= len(data):
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        if pos + 12 + length > len(data):
            return "PNG 数据块截断损坏 (chunk=%r)" % ctype
        chunk_body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR" and len(chunk_body) >= 13:
            width, height = struct.unpack(">II", chunk_body[:8])
        elif ctype == b"IDAT":
            idat_parts.append(chunk_body)
        elif ctype == b"IEND":
            saw_iend = True
            break
    if not saw_iend:
        return "PNG 缺少尾部结束块 (IEND)，疑似截图未写完即中断"
    if width < 200 or height < 150:
        return "截图尺寸过小 (%dx%d，要求 >= 200x150)" % (width, height)
    if not idat_parts:
        return "PNG 缺少像素数据块 (IDAT)"
    try:
        raw_scan = zlib.decompress(b"".join(idat_parts))
    except zlib.error as exc:
        return "PNG IDAT 解压损坏 (%s)" % exc
    distinct_vals = len(set(raw_scan))
    recomp_len = len(zlib.compress(raw_scan, 6))
    if distinct_vals < 12 or recomp_len < 350:
        return "疑似纯白屏/纯黑屏或未渲染空白残图 (distinct_bytes=%d, compressed_entropy=%dB)" % (distinct_vals, recomp_len)
    return None

def register_item_png_hash(iid, label, abs_path):
    with open(abs_path, "rb") as _pf:
        sh = hashlib.sha256(_pf.read()).hexdigest()
    prev = cross_item_png_hashes.get(sh)
    if prev:
        if prev[0] == iid:
            errors.append("[%s] 检测到同用例内复制重命名假图 (%s 与 %s 的 PNG SHA-256 完全雷同: %s)，必须刷新/回读后独立采集！" % (iid, label, prev[1], sh[:12]))
        else:
            errors.append("[%s] 检测到跨用例复制重命名假图 (%s)！与 [%s] (%s) 的 PNG SHA-256 完全雷同 (%s)" % (iid, label, prev[0], prev[1], sh[:12]))
    else:
        cross_item_png_hashes[sh] = (iid, label)

real_qa_dir = os.path.realpath(os.path.join(qa_dir, "evidence"))

def _nonempty_str(v):
    return v.strip() if isinstance(v, str) and v.strip() else ""

def resolve_ev(rel_or_abs):
    if not isinstance(rel_or_abs, str) or not rel_or_abs.strip():
        return None
    cands = [rel_or_abs] if os.path.isabs(rel_or_abs) else [os.path.join(qa_dir, rel_or_abs), os.path.join(repo_root, rel_or_abs)]
    for cand in cands:
        if os.path.lexists(cand):
            if os.path.islink(cand):
                errors.append("证据路径安全阻断: 严禁使用软链接伪造实机证据 (%s)" % rel_or_abs)
                return None
            if os.path.isfile(cand):
                rp = os.path.realpath(cand)
                try:
                    in_qa = os.path.commonpath([real_qa_dir, rp]) == real_qa_dir
                except ValueError:
                    in_qa = False
                if not in_qa:
                    errors.append("证据路径越界阻断: 实机证据必须真实落盘于当前版本专属证据目录 %s/evidence/ 内 (%s)" % (qa_dir, rel_or_abs))
                    return None
                return rp
    return None

for idx, it in enumerate(items):
    if not isinstance(it, dict):
        errors.append("[ITEM_%d] matrix.json 条目必须为 JSON 对象" % idx)
        continue
    raw_iid = it.get("id")
    iid = _nonempty_str(raw_iid) or ("ITEM_%d" % idx)
    if not _nonempty_str(raw_iid):
        errors.append("[%s] matrix.json 条目缺少非空字符串 id" % iid)
    if iid in item_ids:
        errors.append("[%s] matrix.json 中存在重复用例 ID！" % iid)
    item_ids.add(iid)
    raw_kind_v = it.get("kind")
    raw_status_v = it.get("status")
    kind = _nonempty_str(raw_kind_v)
    status = _nonempty_str(raw_status_v)
    if isinstance(raw_kind_v, str) and raw_kind_v != raw_kind_v.strip():
        errors.append("[%s] kind=%r 含非法首尾空白字符，必须为规范枚举值" % (iid, raw_kind_v))
        continue
    if not isinstance(raw_status_v, str) or raw_status_v != raw_status_v.strip():
        errors.append("[%s] status=%r 含非法首尾空白字符或非字符串（必须精确为 PASS 或 SKIP_EXTERNAL）" % (iid, raw_status_v))
        continue

    if kind not in ALLOWED_KINDS:
        errors.append("[%s] 非法 kind='%s'（可选: %s）" % (iid, kind, ",".join(sorted(ALLOWED_KINDS))))
        continue
    if status in ("PASS", "SKIP_EXTERNAL"):
        raw_cfs = it.get("covered_files")
        if raw_cfs is not None and not isinstance(raw_cfs, list):
            errors.append("[%s] covered_files 必须为字符串数组" % iid)
        else:
            for cf in raw_cfs or []:
                if not isinstance(cf, str):
                    errors.append("[%s] covered_files 包含非字符串路径: %r" % (iid, cf))
                    continue
                norm_cf = re.sub(r"^\./+", "", cf.strip().replace("\\", "/")).lstrip("/")
                if norm_cf:
                    covered_files.add(norm_cf)

    if status == "PASS":
        if not _nonempty_str(it.get("user_journey")):
            errors.append("[%s] 缺少真实用户操作路径非空字符串描述 (user_journey)" % iid)
        if not _nonempty_str(it.get("boundary_check")):
            errors.append("[%s] 纵向完备性缺失: 未记录负向/空值/异常边界防御校验非空字符串结果 (boundary_check)" % iid)

        prim = resolve_ev(it.get("primary_evidence"))
        if not prim:
            errors.append("[%s] 找不到主实机证据文件 (primary_evidence=%s)" % (iid, it.get("primary_evidence")))
        else:
            if os.path.getmtime(prim) < build_epoch:
                errors.append("[%s] 主证据时间戳早于本次生产打包时间（陈旧截图/回执严禁复用）: %s" % (iid, prim))
            if kind in ("web_ui", "desktop_gui") and not prim.lower().endswith(".png"):
                errors.append("[%s] UI 功能 (%s) 主证据必须为真实 .png 截图: %s" % (iid, kind, prim))
            elif prim.lower().endswith(".png"):
                png_err = inspect_png(prim)
                if png_err:
                    errors.append("[%s] 主截图无效: %s (%s)" % (iid, png_err, os.path.basename(prim)))
                else:
                    register_item_png_hash(iid, "primary_evidence", prim)
            elif os.path.getsize(prim) < 16:
                errors.append("[%s] 回执证据文件过小或为空: %s" % (iid, prim))

        if kind in ("web_ui", "desktop_gui", "api_stateful"):
            pers = resolve_ev(it.get("persistence_evidence"))
            if not pers:
                errors.append("[%s] 纵向持久化缺失 (%s): 必须提供页面硬刷新/应用重启/数据库回读后的持久化证据 (persistence_evidence)！" % (iid, kind))
            else:
                if os.path.getmtime(pers) < build_epoch:
                    errors.append("[%s] 持久化证据时间戳早于本次打包时间: %s" % (iid, pers))
                if prim and os.path.samefile(pers, prim):
                    errors.append("[%s] 持久化证据不能与主截图指向同一个文件，必须刷新/回读后独立采集！" % iid)
                elif prim and _ve_sha256(pers) == _ve_sha256(prim):
                    errors.append("[%s] 持久化证据内容与主证据字节完全雷同 (SHA-256=%s)，严禁直接复制主证据伪造持久化回读！" % (iid, _ve_sha256(pers)[:12]))
                if kind in ("web_ui", "desktop_gui") and not pers.lower().endswith(".png"):
                    errors.append("[%s] UI 功能 (%s) 持久化证据必须为硬刷新/应用重启后的真实 .png 截图: %s" % (iid, kind, pers))
                elif pers.lower().endswith(".png"):
                    p_err = inspect_png(pers)
                    if p_err:
                        errors.append("[%s] 持久化截图无效: %s" % (iid, p_err))
                    else:
                        register_item_png_hash(iid, "persistence_evidence", pers)
                elif os.path.getsize(pers) < 16:
                    errors.append("[%s] 持久化回执证据过小或为空: %s" % (iid, pers))

        tel = it.get("telemetry")
        if not isinstance(tel, dict):
            errors.append("[%s] 缺少伴生遥测对象 telemetry（需记录 console_errors/uncaught_exceptions/unexpected_5xx/process_panics）" % iid)
        else:
            for tk in ("console_errors", "uncaught_exceptions", "unexpected_5xx", "process_panics"):
                val = tel.get(tk)
                if isinstance(val, bool) or not isinstance(val, int) or val != 0:
                    errors.append("[%s] 遥测零报错门禁拦截: telemetry.%s = %r (必须严格为整数 0)" % (iid, tk, val))

    elif status == "SKIP_EXTERNAL":
        cat = _nonempty_str(it.get("skip_category"))
        if cat not in ALLOWED_SKIP_CATS:
            errors.append("[%s] 非法 SKIP_EXTERNAL 豁免类别 '%s'（严禁跳过内部功能；仅限外部物理阻断: %s）" % (iid, cat, ",".join(sorted(ALLOWED_SKIP_CATS))))
        pre_ev = resolve_ev(it.get("pre_block_evidence"))
        if not pre_ev:
            errors.append("[%s] SKIP_EXTERNAL 必须提供抵达外部拦截界面前一刻的实机截图/回执 (pre_block_evidence)" % iid)
        else:
            if os.path.getmtime(pre_ev) < build_epoch:
                errors.append("[%s] SKIP_EXTERNAL 拦截前证据时间戳早于本次打包时间: %s" % (iid, pre_ev))
            if pre_ev.lower().endswith(".png"):
                pre_err = inspect_png(pre_ev)
                if pre_err:
                    errors.append("[%s] SKIP_EXTERNAL 拦截前截图无效: %s" % (iid, pre_err))
                else:
                    register_item_png_hash(iid, "pre_block_evidence", pre_ev)
            elif os.path.getsize(pre_ev) < 16:
                errors.append("[%s] SKIP_EXTERNAL 拦截前回执文件过小或为空: %s" % (iid, pre_ev))
        if not _nonempty_str(it.get("fallback_automated_test")):
            errors.append("[%s] SKIP_EXTERNAL 必须提供覆盖内部逻辑的自动化测试通过非空字符串记录 (fallback_automated_test)" % iid)
    else:
        errors.append("[%s] 状态未收敛: status='%s'（发版前所有项必须为 PASS 或合规 SKIP_EXTERNAL）" % (iid, status))

for gid in golden_ids:
    if gid not in item_ids:
        errors.append("黄金主干漏测: docs/GOLDEN_JOURNEYS.md 中的核心链路 [%s] 未出现在 matrix.json 验收结果中！" % gid)

# Live re-compute changed_prod_files across refs/tags/<diff_base_tag>..head_sha so RC self-healing commits cannot introduce untraced files or exposed TODO(stub)s
diff_base_tag = scope.get("diff_base_tag") or scope.get("last_tag", "")
last_stable_tag = scope.get("last_stable_tag", "")
b_mode = scope.get("baseline_mode", "strict_delta")
DELTA_MODES = ("strict_delta", "prerelease_delta", "rc_promoted_delta", "custom_base_delta")

def tag_commit_ref(t):
    return ("refs/tags/%s^{commit}" % t) if t and not t.startswith("refs/") else t

def tag_tree_ref(t):
    return ("refs/tags/%s" % t) if t and not t.startswith("refs/") else t

PURE_MANIFEST_AND_GOV_FILES = {
    "AGENTS.md",
    "CLAUDE.md",
    "REVIEW.md",
    "CONCEPTS.md",
    "CHANGELOG.md",
    "orca.yaml", ".gitignore",
    ".worktreeinclude",
    ".mcp.json",
    "scripts/local-peer-review.sh",
    "scripts/release-preflight.sh",
    "package.json",
    "Cargo.toml",
    "src-tauri/Cargo.toml",
    "pyproject.toml",
    "go.mod",
}

_TAURI_CONF_RE = re.compile(r"(^|/)(?:src-tauri/)?tauri(?:\.[A-Za-z0-9_.-]+)?\.conf\.json$")
_tauri_conf_cache = {}

def _strip_tauri_ver(obj):
    if not isinstance(obj, dict):
        return obj
    cp = dict(obj)
    cp.pop("version", None)
    if isinstance(cp.get("package"), dict):
        pcp = dict(cp["package"])
        pcp.pop("version", None)
        cp["package"] = pcp
    return cp

def is_version_only_tauri_conf(p, base_ref=None):
    ref = diff_base_tag if base_ref is None else base_ref
    ck = (ref, p)
    if ck in _tauri_conf_cache:
        return _tauri_conf_cache[ck]
    if not ref:
        res = True
    else:
        try:
            old_raw = subprocess.check_output(
                ["git", "-C", repo_root, "show", "%s:%s" % (tag_tree_ref(ref), p)],
                stderr=subprocess.DEVNULL,
                text=True,
            )
            new_raw = subprocess.check_output(
                ["git", "-C", repo_root, "show", "%s:%s" % (head_sha, p)],
                stderr=subprocess.DEVNULL,
                text=True,
            )
            res = _strip_tauri_ver(json.loads(old_raw)) == _strip_tauri_ver(json.loads(new_raw))
        except Exception:
            res = False
    _tauri_conf_cache[ck] = res
    return res

def is_non_prod(p, base_ref=None):
    if p.startswith((".github/", ".agents/", ".claude/", ".config/", "docs/", ".wt-meta/")):
        return True
    if p in PURE_MANIFEST_AND_GOV_FILES:
        return True
    if p == "scripts/verify-playbooks.py" and os.path.isfile(os.path.join(repo_root, "MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md")) and os.path.isfile(os.path.join(repo_root, "ORCA_FLEET_GOVERNANCE_PLAYBOOK.md")) and os.path.isfile(os.path.join(repo_root, "scripts", "yh-wf.py")):
        return True
    if _TAURI_CONF_RE.search(p) and is_version_only_tauri_conf(p, base_ref=base_ref):
        return True
    if re.search(r"(\.md$|\.lockb?$|(^|/)(package-lock\.json|npm-shrinkwrap\.json|pnpm-lock\.yaml|shrinkwrap\.yaml|go\.sum|Cargo\.lock|Package\.resolved)$|\.snap$)", p):
        return True
    if re.search(r"((^|/)(tests?|__tests__|e2e|fixtures)/|(^|/)(playwright|vitest|jest|cypress)\.config\.[A-Za-z0-9]+$|(^|/)test_[^/]+\.py$|_test\.(go|py|rs)$|\.(test|spec)\.[A-Za-z0-9]+$|Tests?\.(java|kt|cs)$)", p):
        return True
    return False

if diff_base_tag and b_mode in DELTA_MODES:
    live_diff = subprocess.check_output(
        ["git", "-C", repo_root, "-c", "core.quotepath=false", "diff", "--no-renames", "--diff-filter=ACMRDT", "--name-only", tag_commit_ref(diff_base_tag), head_sha],
        text=True,
    ).splitlines()
    live_prod_files = sorted({f for f in live_diff if f and not is_non_prod(f, base_ref=diff_base_tag)})
else:
    tracked_all = subprocess.check_output(
        ["git", "-C", repo_root, "-c", "core.quotepath=false", "ls-files"],
        text=True,
    ).splitlines()
    live_prod_files = sorted({f for f in tracked_all if f and not is_non_prod(f, base_ref=diff_base_tag)})

stub_scan_files = set(live_prod_files)
if b_mode == "rc_promoted_delta" and last_stable_tag and last_stable_tag != diff_base_tag:
    cycle_diff = subprocess.check_output(
        ["git", "-C", repo_root, "-c", "core.quotepath=false", "diff", "--no-renames", "--diff-filter=ACMRDT", "--name-only", tag_commit_ref(last_stable_tag), head_sha],
        text=True,
    ).splitlines()
    stub_scan_files.update(f for f in cycle_diff if f and not is_non_prod(f, base_ref=last_stable_tag))

stub_pattern = re.compile(r"(TODO\(stub\)|FIXME\(stub\)|NOT_IMPLEMENTED_STUB|\bunimplemented!\s*\()")
live_stubs = []
for rel in sorted(stub_scan_files):
    ab = os.path.join(repo_root, rel)
    if not os.path.islink(ab) and os.path.isfile(ab):
        try:
            with open(ab, "r", encoding="utf-8", errors="ignore") as fh:
                for lno, line in enumerate(fh, 1):
                    if stub_pattern.search(line):
                        live_stubs.append("%s:%d" % (rel, lno))
        except OSError:
            pass
if live_stubs:
    errors.append("R2 半截工程拦截: 生产代码中存在未拔除的临时桩标记: %s" % ", ".join(live_stubs[:10]))

if b_mode in DELTA_MODES + ("initial_release",):
    orphans = [f for f in live_prod_files if f not in covered_files]
    if orphans:
        errors.append("横向双向追溯失败 — 发现 %d 个未映射到任何一图一测用例的孤儿生产改动文件: %s" % (len(orphans), ", ".join(orphans[:15])))
elif b_mode == "initial_golden_plus_entrypoints":
    ep_rx = re.compile(
        r"((^|/)(main|index|app|server|cli|mod|lib|routes?|router|page|layout)\.[A-Za-z0-9]+$|^src/[^/]+\.[A-Za-z0-9]+$|^src-tauri/src/[^/]+\.rs$|^cmd/[^/]+/[^/]+\.go$|^bin/[^/]+$)",
        re.I,
    )
    req_eps = sorted([f for f in live_prod_files if ep_rx.search(f)])
    if not req_eps and live_prod_files:
        min_d = min(f.count("/") for f in live_prod_files)
        req_eps = sorted([f for f in live_prod_files if f.count("/") == min_d])[:10]
    scope_eps = [f for f in (scope.get("entrypoint_files") or []) if isinstance(f, str) and f in live_prod_files]
    for se in scope_eps:
        if se not in req_eps:
            req_eps.append(se)
    missing_eps = [f for f in req_eps if f not in covered_files]
    if missing_eps:
        errors.append("横向核心入口覆盖失败 (initial_golden_plus_entrypoints) — 发现 %d 个核心入口文件未映射到任何一图一测用例: %s" % (len(missing_eps), ", ".join(missing_eps[:15])))
    orphans_init = [f for f in live_prod_files if f not in covered_files]
    if orphans_init:
        errors.append("横向双向追溯失败 (initial_golden_plus_entrypoints) — 发现 %d 个未映射到任何一图一测用例的孤儿生产文件: %s" % (len(orphans_init), ", ".join(orphans_init[:15])))

if errors:
    sys.stderr.write("=== [一图一测四维完备性门禁未通过 (%d 项阻断)] ===\n" % len(errors))
    for e in errors:
        sys.stderr.write("  - %s\n" % e)
    sys.exit(1)

with open(os.path.join(qa_dir, "EVIDENCE_VERIFIED"), "w", encoding="utf-8") as vf:
    vf.write(head_sha + "\n")
print("[四维完备性硬校验通过] 共核验 %d 项功能/黄金链路（清单版本一致、零孤儿改动文件、持久化齐全、PNG 像素熵合规、遥测零报错）。" % len(items))
PY
    then
      VE_RC=0
    else
      VE_RC=$?
    fi
    if (( VE_RC != 0 )); then
      if [[ "${LAST_SHA:-}" != "$HEAD_SHA" ]] || { [[ "${LAST_VERDICT:-}" != "EVIDENCE_FAILED" ]] && [[ "${LAST_VERDICT:-}" != "CHANGES_REQUESTED" ]]; }; then
        PRE_EV_ROUND="$QA_ROUND"
        PRE_EV_VERDICT="${LAST_VERDICT:-}"
        PRE_EV_SHA="${LAST_SHA:-}"
        QA_ROUND=$(( QA_ROUND + 1 ))
        LAST_VERDICT="EVIDENCE_FAILED"
        LAST_SHA="$HEAD_SHA"
        if (( QA_ROUND >= QA_MAX_ROUNDS )); then
          QA_HALTED_42=1
          qa_write_state_file "$QA_STATE"
          orca_checkpoint "in-review" "${TAG} 连续 ${QA_ROUND}/${QA_MAX_ROUNDS} 轮四维完备性门禁未通过触发硬熔断，等待人类拍板" "--unread"
          echo "ERROR [发版自愈硬熔断触发]: 连续 ${QA_ROUND}/${QA_MAX_ROUNDS} 轮候选修复提交均未通过 verify-evidence 四维完备性硬门禁！立即停止打 Tag 并交人类裁决。" >&2
          exit 42
        fi
        qa_write_state_file "$QA_STATE"
      fi
      exit "$VE_RC"
    fi
    NEW_EV_SEAL="$(compute_qa_matrix_seal "$QA_DIR")" || { echo "ERROR: 生成 EVIDENCE_SEAL 失败（检测到非法符号链接或损坏台账）！" >&2; exit 1; }
    printf '%s\n' "$NEW_EV_SEAL" > "${QA_DIR}/EVIDENCE_SEAL"
    if [[ "${LAST_VERDICT:-}" == "EVIDENCE_FAILED" ]] && [[ "${LAST_SHA:-}" == "$HEAD_SHA" ]]; then
      QA_ROUND="${PRE_EV_ROUND:-0}"
      QA_HALTED_42=0
      LAST_VERDICT="${PRE_EV_VERDICT:-EVIDENCE_VERIFIED}"
      LAST_SHA="${PRE_EV_SHA:-$HEAD_SHA}"
      PRE_EV_VERDICT=""
      PRE_EV_SHA=""
      qa_write_state_file "$QA_STATE"
    fi
    ;;

  judge)
    TAG="${2:?用法: scripts/release-preflight.sh judge <vX.Y.Z>}"
    validate_tag_and_qa_dir "$TAG"
    require_release_branch "$TAG"
    require_clean_tracked_tree

    HEAD_SHA="$(git rev-parse HEAD)"
    ensure_safe_state_path "${QA_DIR}/EVIDENCE_VERIFIED"
    ensure_safe_state_path "${QA_DIR}/EVIDENCE_SEAL"
    ensure_safe_state_path "${QA_DIR}/QA_APPROVED"
    ensure_safe_state_path "${QA_DIR}/QA_APPROVED_SEAL"
    ensure_safe_state_path "${QA_DIR}/publish-plan.json"
    if [[ ! -f "${QA_DIR}/EVIDENCE_VERIFIED" || -L "${QA_DIR}/EVIDENCE_VERIFIED" ]] || [[ "$(cat "${QA_DIR}/EVIDENCE_VERIFIED")" != "$HEAD_SHA" ]]; then
      rm -f "${QA_DIR}/QA_APPROVED" "${QA_DIR}/QA_APPROVED_SEAL" "${QA_DIR}/RELEASE_VERIFICATION.md" "${QA_DIR}/publish-plan.json"
      echo "ERROR: 当前 HEAD (${HEAD_SHA:0:7}) 尚未通过确定性完备性校验，请先运行: scripts/release-preflight.sh verify-evidence ${TAG}" >&2
      exit 1
    fi
    if [[ ! -f "${QA_DIR}/EVIDENCE_SEAL" || -L "${QA_DIR}/EVIDENCE_SEAL" ]]; then
      rm -f "${QA_DIR}/EVIDENCE_VERIFIED" "${QA_DIR}/EVIDENCE_SEAL" "${QA_DIR}/QA_APPROVED" "${QA_DIR}/QA_APPROVED_SEAL" "${QA_DIR}/RELEASE_VERIFICATION.md" "${QA_DIR}/publish-plan.json"
      echo "ERROR: 缺少有效的 EVIDENCE_SEAL 完整性印章，请先重新运行: scripts/release-preflight.sh verify-evidence ${TAG}" >&2
      exit 1
    fi
    CUR_MATRIX_SEAL="$(compute_qa_matrix_seal "$QA_DIR")" || CUR_MATRIX_SEAL=""
    if [[ -z "$CUR_MATRIX_SEAL" ]] || ! exact_token_file_matches "${QA_DIR}/EVIDENCE_SEAL" "$CUR_MATRIX_SEAL"; then
      rm -f "${QA_DIR}/EVIDENCE_VERIFIED" "${QA_DIR}/EVIDENCE_SEAL" "${QA_DIR}/QA_APPROVED" "${QA_DIR}/QA_APPROVED_SEAL" "${QA_DIR}/RELEASE_VERIFICATION.md" "${QA_DIR}/publish-plan.json"
      echo "ERROR: matrix.json、scope.json、evidence/ 实机证据或本地构建产物在 verify-evidence 之后已被修改，请先重新运行: scripts/release-preflight.sh verify-evidence ${TAG}" >&2
      exit 1
    fi

    if qa_approved_is_fresh "$QA_DIR" "$HEAD_SHA"; then
      echo "[Info] 当前 HEAD (${HEAD_SHA:0:7}) 已获得独立多模态验图 APPROVED 通行证。"
      exit 0
    fi
    rm -f "${QA_DIR}/QA_APPROVED" "${QA_DIR}/QA_APPROVED_SEAL" "${QA_DIR}/RELEASE_VERIFICATION.md" "${QA_DIR}/publish-plan.json"

    QA_STATE="${QA_DIR}/qa-state.env"
    qa_reset_state_vars
    if [[ -f "$QA_STATE" || -L "$QA_STATE" ]]; then
      safe_source_state_file "$QA_STATE"
      if [[ -z "${LAST_JUDGE_VERDICT:-}" ]] && [[ "${LAST_VERDICT:-}" == "CHANGES_REQUESTED" || "${LAST_VERDICT:-}" == "APPROVED" ]]; then
        LAST_JUDGE_VERDICT="$LAST_VERDICT"
        LAST_JUDGE_SHA="${LAST_SHA:-}"
      fi
    fi

    CUR_QA_DEC_CKSUM="$(qa_decision_cksum "$QA_DIR")"
    if [[ "$CUR_QA_DEC_CKSUM" != "${QA_APPROVED_DECISION_CKSUM:-}" ]]; then
      echo "ERROR: ${QA_DIR}/human-decisions.md 存在未经登记的私改内容或已缺失，拒绝继续发版终审（仅允许通过 continue-sealed --human-approved --decision 写入人类拍板裁决）！" >&2
      exit 1
    fi

    if [[ "${QA_HALTED_42:-0}" == "1" ]] || (( QA_ROUND >= QA_MAX_ROUNDS )); then
      orca_checkpoint "in-review" "${TAG} 实机验收已达上限 (${QA_ROUND}/${QA_MAX_ROUNDS}) 或触发同构止损熔断，请人类检视截图证据拍板" "--unread"
      echo "ERROR [发版自愈硬熔断已触发]: ${TAG} 实机验收已达上限 (${QA_ROUND}/${QA_MAX_ROUNDS}) 或触发同构止损！已点亮 Orca 未读提醒交人类裁决（授权续审可执行: scripts/release-preflight.sh continue-sealed ${TAG} --human-approved [--decision \"<裁决>\"]）。" >&2
      exit 42
    fi

    HAS_FRESH_DECISION=0
    if [[ -n "$CUR_QA_DEC_CKSUM" ]] && [[ "$CUR_QA_DEC_CKSUM" != "${QA_CONSUMED_DECISION_CKSUM:-}" ]]; then
      HAS_FRESH_DECISION=1
    fi
    if [[ "${LAST_JUDGE_VERDICT:-}" == "CHANGES_REQUESTED" ]] && [[ "${LAST_JUDGE_SHA:-}" == "$HEAD_SHA" ]] && (( HAS_FRESH_DECISION == 0 )); then
      echo "ERROR: 当前提交 (${HEAD_SHA:0:7}) 已在第 ${QA_ROUND}/${QA_MAX_ROUNDS} 轮验图中被打回，尚未检测到新修复提交或新人类拍板裁决！请先提交修复与回归单测，并重跑 local-peer-review.sh、record-build 与 verify-evidence 后再调用 judge（本次未重复扣减自愈轮次）。" >&2
      exit 1
    fi

    orca_checkpoint "in-review" "正在调用独立多模态裁判终审 ${TAG} 实机截图证据 (第 $((QA_ROUND + 1))/${QA_MAX_ROUNDS} 轮)"

    IMG_LIST="$(python3 - "$REPO_ROOT" "$QA_DIR" <<'PY'
import json, os, sys
repo_root, qa_dir = sys.argv[1:3]
m = json.load(open(os.path.join(qa_dir, "matrix.json"), "r", encoding="utf-8"))
sc_p = os.path.join(qa_dir, "scope.json")
g_ids = set(json.load(open(sc_p, "r", encoding="utf-8")).get("golden_ids", [])) if os.path.isfile(sc_p) else set()
items = m.get("items", [])
ordered_items = [it for it in items if str(it.get("id", "")).strip() not in g_ids] + [it for it in items if str(it.get("id", "")).strip() in g_ids]
imgs = []
real_qa = os.path.realpath(os.path.join(qa_dir, "evidence"))
def safe_qa_file(v):
    if not isinstance(v, str) or not v:
        return None
    cands = [v] if os.path.isabs(v) else [os.path.join(qa_dir, v), os.path.join(repo_root, v)]
    for c in cands:
        if os.path.isfile(c) and not os.path.islink(c):
            rp = os.path.realpath(c)
            try:
                if os.path.commonpath([real_qa, rp]) == real_qa:
                    return rp
            except ValueError:
                pass
    return None

for k in ("primary_evidence", "persistence_evidence", "pre_block_evidence"):
    for it in ordered_items:
        v = it.get(k)
        if isinstance(v, str) and v.lower().endswith(".png"):
            p = safe_qa_file(v)
            if p and p not in imgs:
                imgs.append(p)
print("\n".join(imgs[:24]))
PY
)"

    JUDGE_PROMPT="${QA_DIR}/judge-prompt.txt"
    JUDGE_OUT="${QA_DIR}/judge-verdict.md"
    JUDGE_TMP="${QA_DIR}/judge-verdict.tmp"
    JUDGE_ERR_OUT="${QA_DIR}/judge-last-error.md"
    SEALED_VERDICT_FILE="${QA_DIR}/last-judge-verdict.md"
    ensure_safe_state_path "$JUDGE_PROMPT"
    ensure_safe_state_path "$JUDGE_OUT"
    ensure_safe_state_path "$JUDGE_TMP"
    ensure_safe_state_path "$JUDGE_ERR_OUT"
    ensure_safe_state_path "$SEALED_VERDICT_FILE"
    SEALED_PREV_VERDICT=""
    if (( QA_ROUND >= 1 )) && [[ "${LAST_JUDGE_VERDICT:-}" == "CHANGES_REQUESTED" ]]; then
      if [[ -f "$SEALED_VERDICT_FILE" && ! -L "$SEALED_VERDICT_FILE" ]]; then
        SEALED_PREV_VERDICT="$(cat "$SEALED_VERDICT_FILE")"
      elif [[ -f "$JUDGE_OUT" && ! -L "$JUDGE_OUT" ]]; then
        SEALED_PREV_VERDICT="$(cat "$JUDGE_OUT")"
      fi
    fi
    CODE_REVIEW_BRIDGE="$(qa_check_peer_review_status "$HEAD_SHA")"
    MINOR_LEDGER_TAIL="$(qa_minor_ledger_run tail || true)"
    {
      cat <<EOF
你是独立无状态只读多模态发版质量终审官（Fresh Stateless Multimodal QA Judge，零构建上下文偏见）。
目标发版标签: ${TAG} | 候选提交 SHA: ${HEAD_SHA} | CODE_REVIEW_STATUS=${CODE_REVIEW_BRIDGE}

请独立核查下方发版范围 (scope.json)、常驻黄金冒烟主干 (docs/GOLDEN_JOURNEYS.md) 与实机一图一测验收账本 (matrix.json)，并读取核验其中列出的本地实机截图/回执文件：
1. 每项功能的用户路径 (user_journey)、主证据截图/回执与重载持久化证据 (persistence_evidence) 是否真实证明业务功能闭环可用（而非停留在报错弹窗、404 页面、未登录拦截框或空壳状态）？
2. 负向/异常边界校验 (boundary_check) 是否合理覆盖？
3. 若存在 SKIP_EXTERNAL 项，其外部物理阻断理由与替代自动化测试是否真实合规（严禁借口环境未配好跳过内部功能）？

【发版 QA 终审边界铁律 — 严禁发散与越界重复审码】
- 你的职责是发版实机证据验收，严禁替代已放行的 local-peer-review.sh 对仓库既有代码做无止境的静态源码模糊测试。
- 仅限 P0/P1 级发版阻断（虚假 PASS、核心用户主干坏死、证据缺失/造假/错配、真实崩溃或数据损坏、严重安全边界绕过、不当豁免）。
- 【非安全边界防泛化 P1 门槛】：对非安全授权边界的只读提示/Linter/脚手架/诊断工具的极罕见人工合成语法边角料及 P2/P3 观察项，严禁作为发版阻断项打回，请统一写入末尾 === NON_BLOCKING_MINORS (P2/P3) === 小节（格式 "- [P2] 文件:行号 — 简述"，无则写 NONE）交由共享台账集中清理；已在下方共享台账中登记降级的 P2/P3 条目严禁重新升级为发版阻断！
- 若同一模块/启发式规则连续 2 轮出现同构边角料，请在末尾输出 ESCALATION_REASON: ISOMORPHIC_STOP_LOSS 立即触发架构止损交人类拍板，严禁陷入打地鼠循环。

若全部真实完备可安全对外发布，请在末尾输出：
=== NON_BLOCKING_MINORS (P2/P3) ===
- [P2] <file>:<line> — <non-blocking suggestion> (或 NONE)
ESCALATION_REASON: NONE
VERDICT: APPROVED
若发现确凿 P0/P1 级虚假通过、画面错误、漏测核心交互或不当豁免，请按 [Q1]..[Qk] 列出具体缺陷与复现修复指引，并在末尾输出：
=== NON_BLOCKING_MINORS (P2/P3) ===
- [P2] <file>:<line> — <non-blocking suggestion> (或 NONE)
ESCALATION_REASON: <NONE 或 ISOMORPHIC_STOP_LOSS 或 ARCH_CONTRACT_CONFLICT>
VERDICT: CHANGES_REQUESTED
EOF
      if [[ -n "$CUR_QA_DEC_CKSUM" ]] && [[ -f "${QA_DIR}/human-decisions.md" ]]; then
        cat <<'EOF'

=== 人类权威拍板裁决（最高优先级，强制遵守） ===
EOF
        cat "${QA_DIR}/human-decisions.md"
      fi
      if [[ -n "$MINOR_LEDGER_TAIL" ]]; then
        cat <<'EOF'

=== 仓库已归档非阻断 P2/P3 台账（严禁升级为发版阻断） ===
EOF
        printf '%s\n' "$MINOR_LEDGER_TAIL"
      fi
      if [[ -n "$SEALED_PREV_VERDICT" ]]; then
        cat <<EOF

【第 $(( QA_ROUND + 1 )) 轮发版封账核销铁律 — 严禁移动球门】
本次为针对上一轮打回清单（${LAST_JUDGE_SHA:0:7} → ${HEAD_SHA:0:7}）的收敛复核：
(a) 仅逐项核销下方上一轮《终审阻断清单》中的 [Q1]..[Qk] 是否已被修复（或已被上方人类拍板裁决收口）并有新鲜实机回执/回归测试支撑；
(b) 检查本次修复增量本身及新回执是否存在确凿的 P0/P1 级新退化或证据错配。
严禁对上一轮未报错的既有未改代码继续挖掘新的冷门边角料阻断放行！

=== 上一轮终审阻断清单（封账核销范围） ===
EOF
        printf '%s\n' "$SEALED_PREV_VERDICT"
      fi
      cat <<'EOF'

=== 发版范围 (scope.json) ===
EOF
      cat "${QA_DIR}/scope.json"
      cat <<'EOF'

=== 常驻黄金主干 (docs/GOLDEN_JOURNEYS.md) ===
EOF
      [[ -f "${REPO_ROOT}/docs/GOLDEN_JOURNEYS.md" ]] && cat "${REPO_ROOT}/docs/GOLDEN_JOURNEYS.md"
      cat <<'EOF'

=== 实机一图一测验收账本 (matrix.json) ===
EOF
      cat "${QA_DIR}/matrix.json"
      python3 - "$REPO_ROOT" "$QA_DIR" <<'PY'
import json, os, sys
repo_root, qa_dir = sys.argv[1:3]
with open(os.path.join(qa_dir, "matrix.json"), "r", encoding="utf-8") as fh:
    m = json.load(fh)
print("\n=== 已解析实机证据绝对路径与非图片回执摘要 ===")
real_qa = os.path.realpath(os.path.join(qa_dir, "evidence"))
for it in m.get("items", []):
    iid = it.get("id", "?")
    for k in ("primary_evidence", "persistence_evidence", "pre_block_evidence"):
        v = it.get(k)
        if not isinstance(v, str) or not v:
            continue
        p = None
        for c in ([v] if os.path.isabs(v) else [os.path.join(qa_dir, v), os.path.join(repo_root, v)]):
            if os.path.isfile(c) and not os.path.islink(c):
                rp = os.path.realpath(c)
                try:
                    if os.path.commonpath([real_qa, rp]) == real_qa:
                        p = rp
                        break
                except ValueError:
                    pass
        if p:
            print("[%s] %s -> %s" % (iid, k, p))
            if not p.lower().endswith(".png"):
                try:
                    with open(p, "r", encoding="utf-8", errors="replace") as rf:
                        snippet = rf.read(2048).strip()
                    print("--- %s content preview ---\n%s\n---" % (os.path.basename(p), snippet))
                except OSError:
                    pass
PY
    } > "$JUDGE_PROMPT"

    run_heterogeneous_judge "$JUDGE_PROMPT" "$JUDGE_TMP" "$IMG_LIST" "STANDARD"

    VERDICT="$(awk '
      {
        line = $0
        gsub(/\r$/, "", line)
        gsub(/^[ \t*\140]+|[ \t*\140]+$/, "", line)
        if (line == "VERDICT: APPROVED") res = "APPROVED"
        else if (line == "VERDICT: CHANGES_REQUESTED") res = "CHANGES_REQUESTED"
      }
      END { print res }
    ' "$JUDGE_TMP")"
    ESC_REASON="$(awk '
      {
        line = $0
        gsub(/\r$/, "", line)
        gsub(/^[ \t*\140]+|[ \t*\140]+$/, "", line)
        u = toupper(line)
        if (u ~ /^ESCALATION_REASON:[ \t]*[A-Z0-9_]+$/) {
          sub(/^ESCALATION_REASON:[ \t]*/, "", u)
          if (u == "ISOMORPHIC_STOP_LOSS" || u == "ARCH_CONTRACT_CONFLICT") esc = u
        }
      }
      END { print (esc ? esc : "NONE") }
    ' "$JUDGE_TMP")"

    if [[ "$VERDICT" != "APPROVED" ]] && [[ "$VERDICT" != "CHANGES_REQUESTED" ]]; then
      mv -f "$JUDGE_TMP" "$JUDGE_ERR_OUT" 2>/dev/null || true
      echo "ERROR: 多模态验图 CLI 未返回有效 VERDICT 标记（详见 ${JUDGE_ERR_OUT}），上一轮有效封账清单已无损保留，本轮不扣减自愈次数！" >&2
      exit 3
    fi

    mv -f "$JUDGE_TMP" "$JUDGE_OUT"
    cp -f "$JUDGE_OUT" "$SEALED_VERDICT_FILE"
    rm -f "$JUDGE_ERR_OUT"

    qa_minor_ledger_run record "$JUDGE_OUT" "$(git symbolic-ref --quiet --short HEAD 2>/dev/null || echo release)" "$HEAD_SHA" "QA-R$(( QA_ROUND + 1 ))"

    if [[ "$VERDICT" == "APPROVED" ]]; then
      QA_ROUND=0
      QA_MAX_ROUNDS=3
      QA_HALTED_42=0
      PRE_EV_ROUND=0
      PRE_EV_VERDICT=""
      PRE_EV_SHA=""
      LAST_VERDICT="$VERDICT"
      LAST_SHA="$HEAD_SHA"
      LAST_JUDGE_VERDICT="$VERDICT"
      LAST_JUDGE_SHA="$HEAD_SHA"
      QA_CONSUMED_DECISION_CKSUM="$CUR_QA_DEC_CKSUM"
      qa_write_state_file "$QA_STATE"
      echo "$HEAD_SHA" > "${QA_DIR}/QA_APPROVED"
      NEW_QA_SEAL="$(compute_qa_matrix_seal "$QA_DIR")" || { rm -f "${QA_DIR}/QA_APPROVED"; echo "ERROR: 生成 QA_APPROVED_SEAL 失败！" >&2; exit 1; }
      printf '%s\n' "$NEW_QA_SEAL" > "${QA_DIR}/QA_APPROVED_SEAL"
      python3 - "$QA_DIR" "$TAG" "$HEAD_SHA" <<'PY'
import json, os, sys
qa_dir, tag, sha = sys.argv[1:4]
matrix = json.load(open(os.path.join(qa_dir, "matrix.json"), "r", encoding="utf-8"))
scope = json.load(open(os.path.join(qa_dir, "scope.json"), "r", encoding="utf-8"))
dmg_p = os.path.join(qa_dir, "dmg-verified.json")
rep_pub = os.environ.get("RELEASE_ASSET_PUBLISHER", "").strip() or scope.get("asset_publisher", "unspecified")
m_items = matrix.get("items", [])
pass_cnt = sum(1 for x in m_items if isinstance(x, dict) and str(x.get("status") or "").strip() == "PASS")
skip_cnt = sum(1 for x in m_items if isinstance(x, dict) and str(x.get("status") or "").strip() == "SKIP_EXTERNAL")
summary_str = ("%d/%d PASS" % (pass_cnt, len(m_items))) if skip_cnt == 0 else ("%d PASS + %d SKIP_EXTERNAL (contract-tested) / %d total" % (pass_cnt, skip_cnt, len(m_items)))
b_label = "%s (diff base: `%s`, release-notes base: `%s`)" % (
    scope.get("baseline_mode", "strict_delta"),
    scope.get("diff_base_tag") or scope.get("last_tag") or "INITIAL",
    scope.get("notes_start_tag") or scope.get("last_stable_tag") or "INITIAL",
)
lines = [
    "### Internal QA Verification Report (%s) — Do Not Paste Into Public Release Body" % tag,
    "- Verified Commit: `%s` (Freeze Anchor: `%s`, Baseline: %s)" % (sha[:7], str(scope.get("freeze_sha", ""))[:7], b_label),
    "- Asset Publisher Policy: `%s` (CI creates Release: `%s`)" % (rep_pub, str(bool(scope.get("ci_creates_release", False))).lower()),
    "- Feature & Golden Journey Matrix: **%s** (100%% diff traceability, persistence reload & zero-error telemetry)" % summary_str,
]
import stat as _jg_stat
if os.path.lexists(dmg_p) and not os.path.islink(dmg_p) and _jg_stat.S_ISREG(os.lstat(dmg_p).st_mode):
    d = json.load(open(dmg_p, "r", encoding="utf-8"))
    if isinstance(d, dict) and d.get("verified_sha") == sha:
        local_list = d.get("local_qa_artifacts") if isinstance(d.get("local_qa_artifacts"), list) else ([d] if d.get("dmg_filename") and d.get("artifact_role", "local_qa") == "local_qa" else [])
        remote_list = d.get("remote_official_artifacts") if isinstance(d.get("remote_official_artifacts"), list) else []
        for art in local_list:
            lines.append("- Local QA Build (non-distributable=%s): `%s` (`SHA256: %s`, codesign: `%s`)" % (str(not bool(art.get("distributable", False))).lower(), art.get("dmg_filename"), art.get("sha256"), art.get("codesign")))
        for rart in remote_list:
            lines.append("- Remote Official Audited Artifact (read-only): `%s` (`SHA256: %s`, codesign: `%s`)" % (rart.get("dmg_filename"), rart.get("sha256"), rart.get("codesign")))
import stat as _rep_stat
nd_p = os.path.join(qa_dir, "LOCAL_DIST_ARTIFACTS.json")
if os.path.lexists(nd_p) and not os.path.islink(nd_p) and _rep_stat.S_ISREG(os.lstat(nd_p).st_mode):
    nd = json.load(open(nd_p, "r", encoding="utf-8"))
    if isinstance(nd, dict) and nd.get("verified_sha") == sha and isinstance(nd.get("artifacts"), list):
        for nart in nd["artifacts"]:
            if isinstance(nart, dict) and nart.get("filename"):
                lines.append("- Local Non-DMG Verified Artifact (distributable=%s): `%s` (`SHA256: %s`)" % (str(bool(nart.get("distributable", False))).lower(), nart.get("filename"), nart.get("sha256")))
if scope.get("migration_files") or scope.get("env_templates_changed"):
    lines.append("- Migration / Env Notice: touched `%s`" % ", ".join(scope.get("migration_files", []) + scope.get("env_templates_changed", [])))
with open(os.path.join(qa_dir, "RELEASE_VERIFICATION.md"), "w", encoding="utf-8") as out:
    out.write("\n".join(lines) + "\n")
PY
      orca_checkpoint "in-review" "${TAG} 独立多模态实机验图通过 (${HEAD_SHA:0:7})，正在执行打标与策略协同发布"
      echo "[独立多模态验图通过] 已签发发版准出证 (${HEAD_SHA:0:7}) 并生成内部 QA 报告 ${QA_DIR}/RELEASE_VERIFICATION.md！"
      exit 0
    else
      NEXT_ROUND=$(( QA_ROUND + 1 ))
      QA_ROUND="$NEXT_ROUND"
      PRE_EV_ROUND="$NEXT_ROUND"
      PRE_EV_VERDICT=""
      PRE_EV_SHA=""
      LAST_VERDICT="$VERDICT"
      LAST_SHA="$HEAD_SHA"
      LAST_JUDGE_VERDICT="$VERDICT"
      LAST_JUDGE_SHA="$HEAD_SHA"
      QA_CONSUMED_DECISION_CKSUM="$CUR_QA_DEC_CKSUM"
      rm -f "${QA_DIR}/QA_APPROVED" "${QA_DIR}/QA_APPROVED_SEAL" "${QA_DIR}/RELEASE_VERIFICATION.md" "${QA_DIR}/publish-plan.json"
      if [[ "$ESC_REASON" == "ISOMORPHIC_STOP_LOSS" || "$ESC_REASON" == "ARCH_CONTRACT_CONFLICT" ]] || (( NEXT_ROUND >= QA_MAX_ROUNDS )); then
        QA_HALTED_42=1
        qa_write_state_file "$QA_STATE"
        orca_checkpoint "in-review" "${TAG} 第 ${NEXT_ROUND}/${QA_MAX_ROUNDS} 轮实机终审未通过触发硬熔断 (${ESC_REASON})，等待人类拍板" "--unread"
        echo "ERROR [发版自愈硬熔断触发]: 第 ${NEXT_ROUND}/${QA_MAX_ROUNDS} 轮独立终审未通过 (ESCALATION_REASON=${ESC_REASON}，详见 ${JUDGE_OUT})！已点亮 Orca 未读提醒交人类裁决（授权续审可执行: scripts/release-preflight.sh continue-sealed ${TAG} --human-approved [--decision \"<裁决>\"]）。" >&2
        exit 42
      fi
      QA_HALTED_42=0
      qa_write_state_file "$QA_STATE"
      orca_checkpoint "in-progress" "${TAG} 第 ${NEXT_ROUND}/${QA_MAX_ROUNDS} 轮验图发现缺陷，正在自动补回归单测自愈修复"
      echo "[多模态验图打回 · 第 ${NEXT_ROUND}/${QA_MAX_ROUNDS} 轮] 请按 ${JUDGE_OUT} 修复缺陷并补回归测试、跑通 local-peer-review.sh 后重打真包复测！" >&2
      exit 1
    fi
    ;;

  continue-sealed)
    TAG="${2:?用法: scripts/release-preflight.sh continue-sealed <vX.Y.Z> --human-approved [--decision \"<人类裁决>\" | --decision-file <path>]}"
    validate_tag_and_qa_dir "$TAG"
    require_release_branch "$TAG"
    if [[ "${3:-}" != "--human-approved" ]]; then
      echo "ERROR: continue-sealed 仅限人类开发者明确拍板授权后调用（精确语法: scripts/release-preflight.sh continue-sealed ${TAG} --human-approved [--decision \"<人类裁决>\" | --decision-file <path>]）！严禁 Agent 未经人类当轮指令擅自解锁熔断。" >&2
      exit 1
    fi
    shift 3 || true
    CS_DECISION=""
    CS_HAS_DECISION=0
    while (( $# > 0 )); do
      case "$1" in
        --decision)
          if (( CS_HAS_DECISION == 1 )); then
            echo "ERROR: --decision / --decision-file 仅允许指定一次。" >&2
            exit 1
          fi
          if (( $# < 2 )); then
            echo "ERROR: --decision 缺少裁决内容参数。" >&2
            exit 1
          fi
          CS_DECISION="$2"
          CS_HAS_DECISION=1
          shift 2
          ;;
        --decision=*)
          if (( CS_HAS_DECISION == 1 )); then
            echo "ERROR: --decision / --decision-file 仅允许指定一次。" >&2
            exit 1
          fi
          CS_DECISION="${1#--decision=}"
          CS_HAS_DECISION=1
          shift
          ;;
        --decision-file|--decision-file=*)
          if (( CS_HAS_DECISION == 1 )); then
            echo "ERROR: --decision / --decision-file 仅允许指定一次。" >&2
            exit 1
          fi
          CS_DF=""
          if [[ "$1" == "--decision-file" ]]; then
            if (( $# < 2 )); then
              echo "ERROR: --decision-file 缺少文件路径参数。" >&2
              exit 1
            fi
            CS_DF="$2"
            shift 2
          else
            CS_DF="${1#--decision-file=}"
            shift
          fi
          if [[ -z "$CS_DF" || -L "$CS_DF" || ! -f "$CS_DF" || ! -r "$CS_DF" ]]; then
            echo "ERROR: --decision-file 必须是存在且可读的常规非软链接文件: ${CS_DF}" >&2
            exit 1
          fi
          CS_DF_BYTES="$(wc -c < "$CS_DF" | tr -d '[:space:]')"
          if (( CS_DF_BYTES > 65536 )); then
            echo "ERROR: --decision-file 超过 64 KiB 上限，请精简人类拍板裁决内容: ${CS_DF}" >&2
            exit 1
          fi
          CS_DECISION="$(cat "$CS_DF")"
          CS_HAS_DECISION=1
          ;;
        *)
          echo "ERROR: continue-sealed 未知参数: $1（支持: --decision \"<文本>\" | --decision-file <文件>）" >&2
          exit 1
          ;;
      esac
    done
    if (( CS_HAS_DECISION == 1 )); then
      CS_DEC_BYTES="$(LC_ALL=C printf '%s' "$CS_DECISION" | wc -c | tr -d '[:space:]')"
      if (( CS_DEC_BYTES > 65536 )); then
        echo "ERROR: --decision 裁决内容超过 64 KiB (65536 字节) 上限（当前 ${CS_DEC_BYTES} 字节），请精简人类拍板裁决内容。" >&2
        exit 1
      fi
      CS_DEC_TRIM="$(printf '%s' "$CS_DECISION" | tr -d '[:space:]')"
      if [[ -z "$CS_DEC_TRIM" ]]; then
        echo "ERROR: --decision 裁决内容不能为空白。" >&2
        exit 1
      fi
    fi

    QA_STATE="${QA_DIR}/qa-state.env"
    ensure_safe_state_path "$QA_STATE"
    ensure_safe_state_path "${QA_DIR}/human-decisions.md"
    if [[ ! -f "$QA_STATE" ]]; then
      echo "ERROR: ${TAG} 不存在进行中的发版终审会话，无需 continue-sealed。" >&2
      exit 1
    fi
    qa_reset_state_vars
    safe_source_state_file "$QA_STATE"
    HEAD_NOW="$(git rev-parse HEAD)"
    if qa_approved_is_fresh "$QA_DIR" "$HEAD_NOW"; then
      echo "ERROR: ${TAG} 当前 HEAD 已持有有效 QA_APPROVED 印章，禁止调用 continue-sealed。" >&2
      exit 1
    fi
    if [[ "${QA_HALTED_42:-0}" != "1" ]] && (( QA_ROUND < QA_MAX_ROUNDS )); then
      echo "ERROR: ${TAG} 发版终审尚未触发硬熔断 (${QA_ROUND}/${QA_MAX_ROUNDS})，禁止调用 continue-sealed（请直接按流程修复并重跑 judge，仅在熔断后由人类授权解锁）。" >&2
      exit 1
    fi
    if (( QA_ROUND >= 5 )); then
      echo "ERROR: ${TAG} 单次发版封账会话累计已达 5 轮物理上限，请执行 scripts/release-preflight.sh reset ${TAG} 后重新梳理发版范围。" >&2
      exit 1
    fi
    PRE_QA_DEC="$(qa_decision_cksum "$QA_DIR")"
    NEW_QA_REG_DEC="${QA_APPROVED_DECISION_CKSUM:-}"
    if [[ "$PRE_QA_DEC" != "$NEW_QA_REG_DEC" ]]; then
      echo "ERROR: ${QA_DIR}/human-decisions.md 存在未经登记的私改内容或已缺失，拒绝继续续审授权！" >&2
      exit 1
    fi
    NEW_QA_MAX=$(( QA_ROUND + 1 ))
    if (( CS_HAS_DECISION == 1 )); then
      CS_DEC_FLAT="$(printf '%s' "$CS_DECISION" | tr '\r\n' '  ' | awk '{ gsub(/[[:blank:]]+/, " "); sub(/^[[:blank:]]+/, ""); sub(/[[:blank:]]+$/, ""); print }')"
      printf -- '- [Round %d -> %d 人类拍板裁决] %s\n' "$QA_ROUND" "$NEW_QA_MAX" "$CS_DEC_FLAT" >> "${QA_DIR}/human-decisions.md"
      NEW_QA_REG_DEC="$(qa_decision_cksum "$QA_DIR")"
    fi
    QA_MAX_ROUNDS="$NEW_QA_MAX"
    QA_HALTED_42=0
    QA_APPROVED_DECISION_CKSUM="$NEW_QA_REG_DEC"
    qa_write_state_file "$QA_STATE"
    orca_checkpoint "in-progress" "人类已授权解锁 ${TAG} 第 ${NEW_QA_MAX} 轮发版封账续审"
    echo "[发版封账续审已授权] 已保留上一轮终审封账清单并解锁第 ${NEW_QA_MAX} 轮复核额度$( (( CS_HAS_DECISION == 1 )) && printf '（已写入人类权威拍板裁决至 %s/human-decisions.md，将自动注入下一轮 judge Prompt 并支持同 HEAD 直接复核）' "$QA_DIR" )（请运行: scripts/release-preflight.sh judge ${TAG}）。"
    exit 0
    ;;

  publish-plan)
    TAG=""
    REMOTE_RELEASE_JSON=""
    REMOTE_RUN_STATUS="unknown"
    OFFLINE_PLAN="0"
    shift
    # Pre-invalidate stale publish-plan.json as soon as candidate TAG is identifiable, before any option or env validation can exit early
    _pp_prev_opt=""
    for _pp_arg in "$@"; do
      if [[ -n "$_pp_prev_opt" ]]; then
        _pp_prev_opt=""
        continue
      fi
      case "$_pp_arg" in
        --remote-release-json|--remote-run-status) _pp_prev_opt="$_pp_arg" ;;
        -*) ;;
        *)
          if [[ "$_pp_arg" =~ ^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-(rc|alpha|beta)\.(0|[1-9][0-9]*))?$ ]]; then
            _cand_qa="${REPO_ROOT}/.wt-meta/release-qa/${_pp_arg}"
            if [[ ! -L "${REPO_ROOT}/.wt-meta" && ! -L "${REPO_ROOT}/.wt-meta/release-qa" && ! -L "$_cand_qa" && ! -L "${_cand_qa}/publish-plan.json" ]]; then
              rm -f "${_cand_qa}/publish-plan.json" 2>/dev/null || true
            fi
          fi
          break
          ;;
      esac
    done
    while (( $# > 0 )); do
      case "$1" in
        --remote-release-json)
          REMOTE_RELEASE_JSON="${2:?--remote-release-json 需要传入 JSON 文件路径}"
          shift 2
          ;;
        --remote-run-status)
          REMOTE_RUN_STATUS="${2:?--remote-run-status 需要传入 unknown|pending|failed|succeeded}"
          shift 2
          ;;
        --offline)
          OFFLINE_PLAN="1"
          shift
          ;;
        -*)
          echo "ERROR: publish-plan 未知参数 '$1'（支持: --remote-release-json <file> | --remote-run-status <status> | --offline）" >&2
          exit 1
          ;;
        *)
          if [[ -z "$TAG" ]]; then
            TAG="$1"
          else
            echo "ERROR: publish-plan 多余参数 '$1'" >&2
            exit 1
          fi
          shift
          ;;
      esac
    done
    if [[ -z "$TAG" ]]; then
      echo "用法: scripts/release-preflight.sh publish-plan <vX.Y.Z> [--remote-release-json <file>] [--remote-run-status <unknown|pending|failed|succeeded>] [--offline]" >&2
      exit 1
    fi
    validate_tag_and_qa_dir "$TAG"
    ensure_safe_state_path "${QA_DIR}/publish-plan.json"
    rm -f "${QA_DIR}/publish-plan.json"
    case "$REMOTE_RUN_STATUS" in
      unknown|pending|failed|succeeded) ;;
      *)
        echo "ERROR: 无效的 --remote-run-status '${REMOTE_RUN_STATUS}'（仅允许 unknown | pending | failed | succeeded）" >&2
        exit 1
        ;;
    esac
    validate_release_asset_publisher "${RELEASE_ASSET_PUBLISHER:-$DEFAULT_RELEASE_ASSET_PUBLISHER}" || exit 1
    if [[ ! -f "${QA_DIR}/scope.json" || -L "${QA_DIR}/scope.json" ]]; then
      echo "ERROR: 缺少有效的 ${QA_DIR}/scope.json，请先执行 init-matrix ${TAG}！" >&2
      exit 1
    fi
    HEAD_SHA="$(git rev-parse HEAD)"
    TMP_REM_JSON=""
    TMP_REM_ERR=""
    TMP_RUN_JSON=""
    REMOTE_PROBE_STATUS="unverified_offline"
    RUN_PROBE_STATE="not_run"
    cleanup_plan_tmp() {
      [[ -n "$TMP_REM_JSON" ]] && rm -f "$TMP_REM_JSON" >/dev/null 2>&1 || true
      [[ -n "$TMP_REM_ERR" ]] && rm -f "$TMP_REM_ERR" >/dev/null 2>&1 || true
      [[ -n "$TMP_RUN_JSON" ]] && rm -f "$TMP_RUN_JSON" >/dev/null 2>&1 || true
    }
    trap cleanup_plan_tmp EXIT
    if [[ -n "$REMOTE_RELEASE_JSON" ]]; then
      if [[ ! -f "$REMOTE_RELEASE_JSON" || -L "$REMOTE_RELEASE_JSON" ]]; then
        echo "ERROR: 找不到有效的 --remote-release-json 文件: ${REMOTE_RELEASE_JSON}" >&2
        exit 1
      fi
      REMOTE_PROBE_STATUS="from_file"
    elif [[ "$OFFLINE_PLAN" != "1" ]] && [[ "${RELEASE_OFFLINE:-0}" != "1" ]] && command -v gh >/dev/null 2>&1; then
      TMP_REM_JSON="$(mktemp /tmp/rel-remote.XXXXXX)"
      TMP_REM_ERR="$(mktemp /tmp/rel-remote-err.XXXXXX)"
      if gh release view "$TAG" --json tagName,isDraft,isPrerelease,assets > "$TMP_REM_JSON" 2> "$TMP_REM_ERR"; then
        REMOTE_PROBE_STATUS="ok"
      elif grep -qi "release not found" "$TMP_REM_ERR"; then
        printf '{"exists": false, "assets": [], "probe_status": "not_found"}\n' > "$TMP_REM_JSON"
        REMOTE_PROBE_STATUS="not_found"
      else
        printf '{"exists": false, "assets": [], "probe_status": "probe_error"}\n' > "$TMP_REM_JSON"
        REMOTE_PROBE_STATUS="probe_error"
      fi
      REMOTE_RELEASE_JSON="$TMP_REM_JSON"
    fi
    if [[ "$OFFLINE_PLAN" != "1" ]] && [[ "${RELEASE_OFFLINE:-0}" != "1" ]] && [[ "$REMOTE_PROBE_STATUS" != "probe_error" ]] && command -v gh >/dev/null 2>&1; then
      TAG_COMMIT_SHA="$(git rev-parse --verify --quiet "refs/tags/${TAG}^{commit}" 2>/dev/null || printf '%s' "$HEAD_SHA")"
      TMP_RUN_JSON="$(mktemp /tmp/rel-runs.XXXXXX)"
      if gh run list --event push --commit "$TAG_COMMIT_SHA" --limit 200 --json status,conclusion,headBranch > "$TMP_RUN_JSON" 2>/dev/null; then
        RUN_PROBE_STATE="ok"
      else
        RUN_PROBE_STATE="probe_error"
        rm -f "$TMP_RUN_JSON" >/dev/null 2>&1 || true
        TMP_RUN_JSON=""
      fi
    fi

    TAG_TREE_STATE="no_tag"
    if git rev-parse --verify --quiet "refs/tags/${TAG}^{commit}" >/dev/null 2>&1; then
      TAG_TREE="$(git rev-parse --verify --quiet "refs/tags/${TAG}^{tree}" 2>/dev/null || true)"
      HEAD_TREE="$(git rev-parse --verify --quiet "${HEAD_SHA}^{tree}" 2>/dev/null || true)"
      if [[ -n "$TAG_TREE" && -n "$HEAD_TREE" && "$TAG_TREE" == "$HEAD_TREE" ]]; then
        TAG_TREE_STATE="match"
      else
        TAG_TREE_STATE="mismatch"
      fi
    fi

    python3 - "$QA_DIR" "$TAG" "$HEAD_SHA" "${REMOTE_RELEASE_JSON:-}" "$REMOTE_RUN_STATUS" "${RELEASE_ASSET_PUBLISHER:-}" "${DEFAULT_RELEASE_ASSET_PUBLISHER:-}" "$REMOTE_PROBE_STATUS" "${ALLOW_LOCAL_ASSET_CLOBBER:-0}" "${TMP_RUN_JSON:-}" "$RUN_PROBE_STATE" "$TAG_TREE_STATE" <<'PY'
import hashlib, json, os, pathlib, re, sys

qa_dir, tag, head_sha, rem_json_path, rem_run_status, env_pub, cfg_pub, probe_status, allow_clobber, rem_runs_json_path, run_probe_state, tag_tree_state = sys.argv[1:13]
import stat as _pp_lstat
_pp_scope_p = os.path.join(qa_dir, "scope.json")
try:
    if not os.path.lexists(_pp_scope_p) or os.path.islink(_pp_scope_p) or not _pp_lstat.S_ISREG(os.lstat(_pp_scope_p).st_mode):
        raise ValueError("scope.json missing or not a regular file")
    scope = json.load(open(_pp_scope_p, "r", encoding="utf-8"))
except Exception as exc:
    sys.stderr.write("ERROR: 读取 scope.json 失败 (%s)，请先执行 init-matrix %s！\n" % (exc, tag))
    sys.exit(1)
if not isinstance(scope, dict) or scope.get("tag") != tag or scope.get("init_head_sha") != head_sha:
    sys.stderr.write(
        "ERROR: scope.json 已过期或与当前候选版本不一致 (scope.tag=%r, scope.init_head_sha=%s != HEAD %s)，请先在当前 HEAD 重新运行 init-matrix %s！\n"
        % (scope.get("tag") if isinstance(scope, dict) else None, str(scope.get("init_head_sha", "") if isinstance(scope, dict) else "")[:7], head_sha[:7], tag)
    )
    sys.exit(1)

if run_probe_state == "probe_error":
    probe_status = "probe_error"
elif run_probe_state == "ok":
    try:
        if not rem_runs_json_path or not os.path.isfile(rem_runs_json_path):
            raise ValueError("missing runs json")
        runs_list = json.load(open(rem_runs_json_path, "r", encoding="utf-8"))
        if not isinstance(runs_list, list) or any(not isinstance(r, dict) for r in runs_list):
            raise ValueError("runs payload must be list of objects")
        if len(runs_list) >= 200:
            raise ValueError("runs list hit --limit 200 truncation ceiling")
        tag_runs = []
        for r in runs_list:
            hb = r.get("headBranch")
            if hb is not None and not isinstance(hb, str):
                raise ValueError("invalid headBranch")
            if hb is None or not hb.strip() or hb.strip() == tag:
                st_raw = r.get("status")
                if not isinstance(st_raw, str) or not st_raw.strip():
                    raise ValueError("missing run status")
                tag_runs.append(r)
        _run_rank = {"unknown": 0, "succeeded": 1, "pending": 2, "failed": 3}
        live_run_status = "unknown"
        if tag_runs:
            run_classes = []
            for r in tag_runs:
                st_norm = str(r["status"]).strip().lower()
                if st_norm != "completed":
                    run_classes.append("pending")
                else:
                    c_raw = r.get("conclusion")
                    if not isinstance(c_raw, str) or not c_raw.strip():
                        raise ValueError("completed run missing conclusion")
                    c_norm = c_raw.strip().lower()
                    if c_norm not in ("success", "neutral", "skipped"):
                        run_classes.append("failed")
                    elif c_norm == "success":
                        run_classes.append("succeeded")
                    else:
                        run_classes.append("unknown")
            live_run_status = max(run_classes, key=lambda s: _run_rank.get(s, 0))
        rem_run_status = max((rem_run_status, live_run_status), key=lambda s: _run_rank.get(s, 0))
    except Exception:
        probe_status = "probe_error"

ci_creates = bool(scope.get("ci_creates_release", False))

allowed_pubs = ("external-deploy", "ci-workflow", "local-explicit", "source-only")
ep = env_pub.strip()
cp = cfg_pub.strip()
if ep:
    if ep not in allowed_pubs:
        sys.stderr.write("ERROR: 无效的 RELEASE_ASSET_PUBLISHER='%s'\n" % ep)
        sys.exit(1)
    asset_publisher = ep
    pub_source = "env"
elif cp:
    if cp not in allowed_pubs:
        sys.stderr.write("ERROR: 无效的 DEFAULT_RELEASE_ASSET_PUBLISHER='%s'\n" % cp)
        sys.exit(1)
    asset_publisher = cp
    pub_source = "repo_config"
elif ci_creates:
    asset_publisher = "ci-workflow"
    pub_source = "ci_workflow_detected"
else:
    asset_publisher = "unspecified"
    pub_source = "default_fail_closed"

local_upload_allowed = (asset_publisher == "local-explicit")
is_prerelease_tag = ("-" in tag)
expected_prerelease = bool(is_prerelease_tag)
rem_exists = False
rem_is_draft = False
rem_is_prerelease = False
rem_assets = []
rem_tag_mismatch = ""
if rem_json_path and os.path.isfile(rem_json_path):
    try:
        rdata = json.load(open(rem_json_path, "r", encoding="utf-8"))
        if not isinstance(rdata, dict):
            probe_status = "probe_error"
        else:
            if "exists" in rdata and not isinstance(rdata.get("exists"), bool):
                probe_status = "probe_error"
            if "probe_status" in rdata:
                if rdata.get("probe_status") not in ("ok", "not_found", "probe_error", "unverified_offline"):
                    probe_status = "probe_error"
                elif probe_status != "probe_error":
                    probe_status = str(rdata["probe_status"])
            if probe_status != "probe_error":
                if rdata.get("exists") is True and probe_status in ("not_found", "probe_error", "unverified_offline"):
                    probe_status = "probe_error"
                elif rdata.get("exists") is False and probe_status == "ok":
                    probe_status = "probe_error"
            if probe_status != "probe_error":
                is_neg_snap = (rdata.get("exists") is False) or (probe_status == "not_found")
                if is_neg_snap:
                    has_contradiction = (
                        ("tagName" in rdata and rdata.get("tagName") not in (None, ""))
                        or ("isDraft" in rdata and rdata.get("isDraft") is not None and rdata.get("isDraft") is not False)
                        or ("isPrerelease" in rdata and rdata.get("isPrerelease") is not None and rdata.get("isPrerelease") is not False)
                        or ("assets" in rdata and (not isinstance(rdata.get("assets"), list) or len(rdata.get("assets")) > 0))
                    )
                    if has_contradiction:
                        probe_status = "probe_error"
                    else:
                        rem_exists = False
                        if probe_status == "from_file":
                            probe_status = "not_found"
                else:
                    if "tagName" in rdata:
                        raw_tn = rdata.get("tagName")
                        if not isinstance(raw_tn, str) or not raw_tn.strip():
                            probe_status = "probe_error"
                        elif raw_tn != tag:
                            rem_tag_mismatch = raw_tn
                    if not rem_tag_mismatch and probe_status != "probe_error":
                        if rdata.get("exists") is True or "tagName" in rdata:
                            rem_exists = True
                            if probe_status == "from_file":
                                probe_status = "ok"
                        elif probe_status in ("from_file", "ok"):
                            probe_status = "probe_error"
                    if not rem_tag_mismatch and probe_status != "probe_error" and rem_exists:
                        raw_assets = rdata.get("assets")
                        schema_ok = (
                            isinstance(rdata.get("tagName"), str)
                            and rdata.get("tagName") == tag
                            and isinstance(rdata.get("isDraft"), bool)
                            and isinstance(rdata.get("isPrerelease"), bool)
                            and isinstance(raw_assets, list)
                            and all(
                                isinstance(a, dict)
                                and isinstance(a.get("name"), str)
                                and bool(a.get("name").strip())
                                and isinstance(a.get("state"), str)
                                and bool(a.get("state").strip())
                                and isinstance(a.get("size"), int)
                                and not isinstance(a.get("size"), bool)
                                and a.get("size") >= 0
                                for a in raw_assets
                            )
                        )
                        if not schema_ok:
                            probe_status = "probe_error"
                            rem_exists = False
                            rem_assets = []
                        else:
                            rem_is_draft = rdata["isDraft"]
                            rem_is_prerelease = rdata["isPrerelease"]
                            rem_assets = list(raw_assets)
    except Exception as exc:
        sys.stderr.write("ERROR: 解析远端 Release JSON 失败: %s\n" % exc)
        sys.exit(1)

if rem_tag_mismatch:
    sys.stderr.write("ERROR: 远端 Release tagName (%s) 与当前请求标签 (%s) 不一致！\n" % (rem_tag_mismatch, tag))
    sys.exit(1)

remote_verified = probe_status in ("ok", "not_found")
has_remote_assets = remote_verified and (len(rem_assets) > 0)

def _is_checksum_meta_asset(aname):
    low = aname.strip().lower()
    if not low:
        return True
    if low in (
        "sha256sums.txt",
        "sha256sums",
        "sha512sums.txt",
        "sha512sums",
        "sha384sums.txt",
        "sha384sums",
        "sha224sums.txt",
        "sha224sums",
        "sha1sums.txt",
        "sha1sums",
        "md5sums.txt",
        "md5sums",
        "b2sums.txt",
        "b2sums",
        "sha256.txt",
        "sha512.txt",
        "sha384.txt",
        "sha224.txt",
        "sha1.txt",
        "md5.txt",
        "b2.txt",
        "sha256",
        "sha512",
        "sha384",
        "sha224",
        "sha1",
        "md5",
        "b2",
        "checksums.txt",
        "checksums",
        "checksum.txt",
        "checksum",
        "shasums.txt",
        "shasums",
        "shasums256.txt",
        "shasums512.txt",
        "local_qa_sha256sums.txt",
        "remote_verified_sha256sums.txt",
        "latest.json",
        "releases.json",
        "update.json",
        "sbom.json",
        "spdx.json",
        "cyclonedx.json",
        "provenance.json",
        "releases",
    ):
        return True
    if re.match(r"^(?:latest|alpha|beta|rc)(?:-[a-z0-9_]+)*\.(?:yml|yaml|json)$", low):
        return True
    if low.endswith((
        ".blockmap",
        ".asc",
        ".sig",
        ".minisig",
        ".gpg",
        ".pem",
        ".crt",
        ".cer",
        ".intoto.jsonl",
        ".spdx.json",
        ".sbom.json",
        ".cyclonedx.json",
        ".provenance.json",
    )):
        return True
    if re.search(
        r"\.(?:sha[-_]?(?:1|224|256|384|512)|shasums?[-_]?(?:1|224|256|384|512)?|md[-_]?5|b2|blake2[bs])(?:[-_]?sums?)?(?:\.(?:txt|sum|sums|bsd))?$",
        low,
    ):
        return True
    if low.endswith((
        ".tar.gz",
        ".tgz",
        ".tar.xz",
        ".txz",
        ".tar.bz2",
        ".tbz2",
        ".tar.zst",
        ".tzst",
        ".zip",
        ".7z",
        ".rar",
        ".dmg",
        ".pkg",
        ".mpkg",
        ".msi",
        ".msix",
        ".appx",
        ".exe",
        ".deb",
        ".rpm",
        ".apk",
        ".aab",
        ".ipa",
        ".whl",
        ".jar",
        ".war",
        ".appimage",
        ".flatpak",
        ".snap",
        ".bin",
        ".elf",
        ".so",
        ".dylib",
        ".dll",
        ".wasm",
    )):
        return False
    if re.search(
        r"(?:^|[_.-])(?:sha[-_]?(?:1|224|256|384|512)[-_]?sums?|shasums?[-_]?(?:1|224|256|384|512)?|md[-_]?5[-_]?sums?|b2[-_]?sums?|blake2[bs][-_]?sums?|checksums)(?:[_.-]v?[0-9][a-z0-9._-]*)?(?:\.(?:txt|sum|sums|bsd))?$",
        low,
    ):
        return True
    if re.search(
        r"(?:^|[_.-])(?:sha[-_]?(?:1|224|256|384|512)(?:[-_]?sums?)?|shasums?[-_]?(?:1|224|256|384|512)?|md[-_]?5(?:[-_]?sums?)?|b2(?:[-_]?sums?)?|blake2[bs](?:[-_]?sums?)?|checksums?)(?:[_.-][a-z0-9._-]+)?\.(?:txt|sum|sums|bsd)$",
        low,
    ):
        return True
    return False

def _asset_state_uploaded(a):
    st = a.get("state")
    return isinstance(st, str) and st.strip().lower() == "uploaded"

def _asset_size_valid_nonzero(a):
    sz = a.get("size")
    return isinstance(sz, int) and not isinstance(sz, bool) and sz > 0

all_assets_uploaded = all(
    _asset_state_uploaded(a) and _asset_size_valid_nonzero(a)
    for a in rem_assets
)
has_deliverable_remote_asset = any(
    bool(str(a.get("name", "")).strip())
    and not _is_checksum_meta_asset(str(a.get("name", "")))
    and _asset_state_uploaded(a)
    and _asset_size_valid_nonzero(a)
    for a in rem_assets
)

if not remote_verified:
    rem_asset_state = "unverified"
elif rem_run_status == "failed":
    rem_asset_state = "ci_failed"
elif rem_run_status == "pending":
    rem_asset_state = "workflow_pending"
elif has_remote_assets and rem_is_draft:
    rem_asset_state = "draft_pending"
elif has_remote_assets and (not all_assets_uploaded or not has_deliverable_remote_asset):
    rem_asset_state = "incomplete_assets"
elif has_remote_assets and not rem_is_draft:
    rem_asset_state = "present"
else:
    rem_asset_state = "absent_or_pending"

prerelease_fix_required = bool(remote_verified and tag_tree_state != "mismatch" and rem_asset_state != "ci_failed" and rem_run_status != "failed" and rem_exists and (bool(rem_is_prerelease) != expected_prerelease))
exp_pre_str = "true" if expected_prerelease else "false"

def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()

_SAFE_GH_ASSET_NAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9._+-]*[A-Za-z0-9])?$")

def _parse_checksum_manifest(path):
    if not os.path.lexists(path) or os.path.islink(path) or not _pp_lstat.S_ISREG(os.lstat(path).st_mode):
        return None
    pairs = []
    try:
        with open(path, "r", encoding="utf-8") as fh:
            for raw_ln in fh:
                ln = raw_ln.rstrip("\r\n")
                if not ln.strip():
                    continue
                m = re.match(r"^([0-9a-fA-F]{64}) [ *](.+)$", ln)
                if not m:
                    return None
                fn_entry = m.group(2)
                if (
                    not fn_entry
                    or fn_entry != fn_entry.strip()
                    or not _SAFE_GH_ASSET_NAME_RE.fullmatch(fn_entry)
                    or "#" in fn_entry
                    or "/" in fn_entry
                    or "\\" in fn_entry
                    or ".." in fn_entry
                    or any(ord(c) < 32 or ord(c) == 127 for c in fn_entry)
                ):
                    return None
                pairs.append((m.group(1).lower(), fn_entry))
    except Exception:
        return None
    return pairs

local_qa = []
local_dmg_stale = False
local_ledger_corrupt = False
dmg_p = os.path.join(qa_dir, "dmg-verified.json")
if os.path.lexists(dmg_p):
    if os.path.islink(dmg_p) or not _pp_lstat.S_ISREG(os.lstat(dmg_p).st_mode):
        local_ledger_corrupt = True
    else:
        try:
            dmeta = json.load(open(dmg_p, "r", encoding="utf-8"))
            if not isinstance(dmeta, dict) or not isinstance(dmeta.get("verified_sha"), str):
                local_ledger_corrupt = True
            elif dmeta.get("verified_sha") == head_sha:
                if "local_qa_artifacts" in dmeta:
                    if not isinstance(dmeta.get("local_qa_artifacts"), list) or any(not isinstance(x, dict) for x in dmeta["local_qa_artifacts"]):
                        local_ledger_corrupt = True
                    else:
                        local_qa = list(dmeta["local_qa_artifacts"])
                elif "artifacts" in dmeta:
                    if not isinstance(dmeta.get("artifacts"), list) or any(not isinstance(x, dict) for x in dmeta["artifacts"]):
                        local_ledger_corrupt = True
                    else:
                        local_qa = list(dmeta["artifacts"])
                elif dmeta.get("dmg_filename") and dmeta.get("sha256") and dmeta.get("artifact_role", "local_qa") == "local_qa":
                    local_qa = [dmeta]
            else:
                local_dmg_stale = True
        except Exception:
            local_ledger_corrupt = True

non_dmg_artifacts = []
non_dmg_stale = False
non_dmg_p = os.path.join(qa_dir, "LOCAL_DIST_ARTIFACTS.json")
if not local_dmg_stale and not local_ledger_corrupt and os.path.lexists(non_dmg_p):
    if os.path.islink(non_dmg_p) or not _pp_lstat.S_ISREG(os.lstat(non_dmg_p).st_mode):
        local_ledger_corrupt = True
    else:
        try:
            ndm = json.load(open(non_dmg_p, "r", encoding="utf-8"))
            if not isinstance(ndm, dict) or not isinstance(ndm.get("verified_sha"), str) or not isinstance(ndm.get("artifacts"), list) or any(not isinstance(x, dict) for x in ndm["artifacts"]):
                local_ledger_corrupt = True
            elif ndm.get("verified_sha") == head_sha:
                non_dmg_artifacts = list(ndm["artifacts"])
            else:
                non_dmg_stale = True
        except Exception:
            local_ledger_corrupt = True

local_dmg_unsigned = any((x.get("codesign") != "verified_strict" or x.get("mounted_ok") is not True) for x in local_qa)
local_integrity_ok = False
local_distributable = []
_reserved_manifests = {"sha256sums.txt", "sha256sums", "local_qa_sha256sums.txt", "remote_verified_sha256sums.txt"}
_blocked_apple_exts = (".dmg", ".app", ".pkg", ".mpkg")
if local_upload_allowed and not local_ledger_corrupt and not local_dmg_stale and not non_dmg_stale and (local_qa or non_dmg_artifacts) and not local_dmg_unsigned:
    sums_pairs = _parse_checksum_manifest(os.path.join(qa_dir, "SHA256SUMS.txt"))
    expected_pairs = []
    seen_fn = set()
    all_match = True
    for x in local_qa:
        ap = str(x.get("dmg_path", ""))
        rec_sha = str(x.get("sha256", "")).lower()
        fn = str(x.get("dmg_filename", ""))
        if (
            not ap
            or "#" in ap
            or os.path.islink(ap)
            or not os.path.isfile(ap)
            or len(rec_sha) != 64
            or any(c not in "0123456789abcdef" for c in rec_sha)
            or not fn
            or fn != fn.strip()
            or not _SAFE_GH_ASSET_NAME_RE.fullmatch(fn)
            or "#" in fn
            or fn.lower() in _reserved_manifests
            or "/" in fn
            or "\\" in fn
            or ".." in fn
            or any(ord(c) < 32 or ord(c) == 127 for c in fn)
            or os.path.basename(ap) != fn
            or fn in seen_fn
            or _sha256_file(ap).lower() != rec_sha
        ):
            all_match = False
            break
        seen_fn.add(fn)
        expected_pairs.append((rec_sha, fn))
    if all_match:
        for x in non_dmg_artifacts:
            ap = str(x.get("path", ""))
            rec_sha = str(x.get("sha256", "")).lower()
            fn = str(x.get("filename", ""))
            real_ap = os.path.realpath(ap) if ap else ""
            if (
                not ap
                or "#" in ap
                or os.path.islink(ap)
                or not os.path.isfile(ap)
                or len(rec_sha) != 64
                or any(c not in "0123456789abcdef" for c in rec_sha)
                or not fn
                or fn != fn.strip()
                or not _SAFE_GH_ASSET_NAME_RE.fullmatch(fn)
                or "#" in fn
                or fn.lower() in _reserved_manifests
                or "/" in fn
                or "\\" in fn
                or ".." in fn
                or any(ord(c) < 32 or ord(c) == 127 for c in fn)
                or os.path.basename(ap) != fn
                or fn in seen_fn
                or any(part.lower().endswith(_blocked_apple_exts) for p_chk in (ap, real_ap) for part in pathlib.PurePath(p_chk).parts)
                or _sha256_file(ap).lower() != rec_sha
            ):
                all_match = False
                break
            seen_fn.add(fn)
            expected_pairs.append((rec_sha, fn))
    has_deliverable_local = any(not _is_checksum_meta_asset(fn_chk) for _, fn_chk in expected_pairs)
    if all_match and expected_pairs and has_deliverable_local and sums_pairs is not None and sorted(sums_pairs) == sorted(expected_pairs):
        local_integrity_ok = True
        local_distributable = list(local_qa) + list(non_dmg_artifacts)

def _pp_compute_qa_seal(qd):
    import stat as _seal_stat
    h = hashlib.sha256()
    for fn in ("scope.json", "build.json", "matrix.json"):
        p = os.path.join(qd, fn)
        if os.path.lexists(p):
            if not _seal_stat.S_ISREG(os.lstat(p).st_mode):
                return None
            with open(p, "rb") as fh:
                h.update(fn.encode("utf-8") + b"\0" + fh.read() + b"\0")
    ev_d = os.path.join(qd, "evidence")
    if os.path.lexists(ev_d):
        if os.path.islink(ev_d) or not os.path.isdir(ev_d):
            return None
        for wroot, wdirs, wfiles in os.walk(ev_d, topdown=True, followlinks=False):
            wdirs.sort()
            for d in wdirs:
                if os.path.islink(os.path.join(wroot, d)):
                    return None
            rel_d = os.path.relpath(wroot, ev_d).replace("\\", "/")
            if rel_d != ".":
                h.update(b"evdir:" + rel_d.encode("utf-8") + b"\0")
            for fn in sorted(wfiles):
                ep = os.path.join(wroot, fn)
                if not _seal_stat.S_ISREG(os.lstat(ep).st_mode):
                    return None
                rel_ep = os.path.relpath(ep, ev_d).replace("\\", "/")
                with open(ep, "rb") as ef:
                    h.update(b"ev:" + rel_ep.encode("utf-8") + b"\0" + ef.read() + b"\0")
    dmg_p = os.path.join(qd, "dmg-verified.json")
    if os.path.lexists(dmg_p):
        if not _seal_stat.S_ISREG(os.lstat(dmg_p).st_mode):
            return None
        try:
            d_obj = json.load(open(dmg_p, "r", encoding="utf-8"))
            if not isinstance(d_obj, dict):
                return None
            if isinstance(d_obj.get("local_qa_artifacts"), list):
                lqa = d_obj["local_qa_artifacts"]
            elif isinstance(d_obj.get("artifacts"), list):
                lqa = d_obj["artifacts"]
            elif d_obj.get("artifact_role", "local_qa") == "local_qa" and d_obj.get("dmg_filename"):
                lqa = [d_obj]
            else:
                lqa = []
            pairs = sorted((str(x.get("dmg_filename", "")), str(x.get("sha256", "")).lower()) for x in lqa if isinstance(x, dict) and x.get("dmg_filename"))
            for dfn, dsh in pairs:
                h.update(b"dmg_qa:" + dfn.encode("utf-8") + b"\0" + dsh.encode("utf-8") + b"\0")
        except Exception:
            return None
    nd_p = os.path.join(qd, "LOCAL_DIST_ARTIFACTS.json")
    if os.path.lexists(nd_p):
        if not _seal_stat.S_ISREG(os.lstat(nd_p).st_mode):
            return None
        try:
            n_obj = json.load(open(nd_p, "r", encoding="utf-8"))
            if not isinstance(n_obj, dict) or not isinstance(n_obj.get("artifacts"), list):
                return None
            npairs = sorted((str(x.get("filename", "")), str(x.get("sha256", "")).lower()) for x in n_obj["artifacts"] if isinstance(x, dict) and x.get("filename"))
            for nfn, nsh in npairs:
                h.update(b"nd_qa:" + nfn.encode("utf-8") + b"\0" + nsh.encode("utf-8") + b"\0")
        except Exception:
            return None
    return h.hexdigest()

import stat as _pp_stat
_ev_ver_f = os.path.join(qa_dir, "EVIDENCE_VERIFIED")
_ev_seal_f = os.path.join(qa_dir, "EVIDENCE_SEAL")
_qa_app_f = os.path.join(qa_dir, "QA_APPROVED")
_qa_seal_f = os.path.join(qa_dir, "QA_APPROVED_SEAL")
_pp_seal_now = _pp_compute_qa_seal(qa_dir)
def _pp_exact_tok(p, exp_s):
    if not exp_s or not os.path.lexists(p) or os.path.islink(p) or not _pp_stat.S_ISREG(os.lstat(p).st_mode):
        return False
    eb = exp_s.encode("utf-8")
    return open(p, "rb").read() in (eb, eb + b"\n")
qa_approved_ok = bool(
    _pp_seal_now is not None
    and _pp_exact_tok(_ev_ver_f, head_sha)
    and _pp_exact_tok(_ev_seal_f, _pp_seal_now)
    and _pp_exact_tok(_qa_app_f, head_sha)
    and _pp_exact_tok(_qa_seal_f, _pp_seal_now)
)

allow_asset_write = False
allow_supp_checksum = False
allow_asset_clobber = False
allow_local_publish = False
allow_qa_body = False
allow_text_or_draft = False

if tag_tree_state == "mismatch":
    dist_status = "blocked_tag_tree_mismatch"
    guidance = "本地标签 refs/tags/%s 指向的源码目录树与当前已验收 HEAD (%s) 不一致，严禁针对非当前候选树执行任何 Release 创建、上传或转正！" % (tag, head_sha[:7])
elif not remote_verified:
    dist_status = "blocked_remote_state_unverified"
    guidance = "无法确认远端 GitHub Release 或工作流状态（离线、gh 查询失败或快照自相矛盾，probe_status=%s），按安全默认禁止任何 Release 写入、草稿创建、上传或转正。" % probe_status
elif asset_publisher == "external-deploy":
    allow_text_or_draft = (not ci_creates) and (not rem_exists) and (rem_run_status not in ("pending", "failed"))
    if rem_asset_state == "present":
        dist_status = "distributed_by_external"
        guidance = "远端正式资产已由独立部署方发布；业务仓禁止上传、补传、覆盖或从本机改写正式资产，可按需只读复验。"
    else:
        dist_status = "pending_external_distribution"
        guidance = "待独立部署方完成签名公证与正式分发（业务仓对附件写操作恒为 0，禁止上传本地验收包、补传校验清单、覆盖资产、从本机转正或将 QA 报告写入公开正文）。"
elif asset_publisher == "ci-workflow":
    if rem_asset_state == "present":
        dist_status = "distributed_by_ci"
        guidance = "本仓 Tag CI 已挂载正式资产；禁止从本机补传本地校验清单或覆盖远端资产，可按需只读复验。"
    elif rem_asset_state == "ci_failed":
        dist_status = "ci_distribution_failed"
        guidance = "远端 Tag CI 构建或发布失败，待修复后重跑远端流水线；严禁回退上传本地未签名验收包。"
    else:
        dist_status = "pending_ci_distribution"
        guidance = "等待本仓 Tag CI 构建并发布正式资产；业务仓本机对附件写操作恒为 0。"
elif asset_publisher == "unspecified":
    allow_text_or_draft = (not ci_creates) and (not rem_exists) and (rem_run_status not in ("pending", "failed"))
    if has_remote_assets:
        dist_status = "remote_assets_present_readonly"
        guidance = "远端已存在资产且项目未显式授权本地分发；保持只读，禁止上传、补传或覆盖。"
    else:
        dist_status = "pending_distribution_policy_unspecified"
        guidance = "项目未显式声明资产发布方（安全默认禁用本地上传）；请通过 DEFAULT_RELEASE_ASSET_PUBLISHER 指定 external-deploy / ci-workflow / source-only / local-explicit。"
elif asset_publisher == "source-only":
    if has_remote_assets:
        dist_status = "blocked_source_only_has_remote_assets"
        guidance = "远端 Release 已挂载二进制或校验附件，禁止以 source-only 模式直接转正公开，请人工核对后处理。"
    elif ci_creates:
        if rem_run_status == "failed":
            dist_status = "ci_distribution_failed"
            guidance = "远端纯源码 Tag CI 发布工作流执行失败，请排查远端流水线后重试（本机不上传任何二进制附件）。"
        elif rem_run_status == "pending" or not rem_exists or rem_is_draft:
            dist_status = "pending_ci_source_only_release"
            guidance = "等待本仓 Tag CI 完成纯源码 Release 创建与公开；完成后重跑 publish-plan 校验预发布标记（本机不上传任何附件）。"
        else:
            dist_status = "ci_source_only_published"
            guidance = "纯源码 Release 已由本仓 Tag CI 正式公开；若 PRERELEASE_FIX_REQUIRED=true 请执行 gh release edit --prerelease=%s。" % exp_pre_str
    elif rem_run_status == "failed":
        dist_status = "blocked_remote_run_failed"
        guidance = "远端标签关联工作流执行失败，禁止自动继续公开 source-only Release；请先排查远端流水线状态。"
    elif rem_run_status == "pending":
        dist_status = "pending_remote_workflow"
        guidance = "远端标签关联工作流仍在运行中，暂缓公开 source-only Release，待流水线完成后重跑 publish-plan。"
    elif rem_exists and not rem_is_draft:
        dist_status = "source_only_already_published"
        guidance = "纯源码无附件 Release 已公开，无需重复创建（若 PRERELEASE_FIX_REQUIRED=true 请执行 gh release edit --prerelease=%s 并重跑 publish-plan 确认清零）。" % exp_pre_str
    else:
        allow_text_or_draft = not rem_exists
        allow_local_publish = True
        dist_status = "ready_for_source_only_release"
        if rem_exists and rem_is_draft:
            guidance = "纯源码/仅文本发布模式（远端已存在无附件草稿）：无需重复 gh release create，核对发布说明与预发布标记（--prerelease=%s）后执行 gh release edit --draft=false 公开（禁止上传二进制或贴 QA 报告）。" % exp_pre_str
        else:
            guidance = "纯源码/仅文本发布模式：允许使用仓库发布说明创建并公开无附件 Release（预发布标签须传 --prerelease，禁止上传二进制或把 QA 报告写入公开正文）。"
else:
    if ci_creates:
        dist_status = "ci_creates_release_no_local_upload"
        guidance = "仓库存在匹配当前版本标签的自动创建 Release Tag CI 工作流；避免本机抢跑建单或覆盖远端资产。"
    elif has_remote_assets and allow_clobber != "1":
        dist_status = "blocked_existing_remote_assets"
        guidance = "远端 Release 已存在正式资产，默认禁止 --clobber 覆盖（仅在人工明确确认并设置 ALLOW_LOCAL_ASSET_CLOBBER=1 时放行）。"
    elif rem_exists and not rem_is_draft and allow_clobber != "1":
        dist_status = "blocked_existing_published_release"
        guidance = "远端 Release 已处于公开非草稿状态，默认禁止向已公开 Release 事后补挂或改写二进制资产（防撞 GitHub Immutable Releases；仅在未开启不可变发布且人工确认设置 ALLOW_LOCAL_ASSET_CLOBBER=1 时放行）。"
    elif rem_run_status == "failed":
        dist_status = "blocked_remote_run_failed"
        guidance = "远端发布工作流执行失败，禁止自动回退至本机上传；请先排查远端构建状态。"
    elif rem_run_status == "pending":
        dist_status = "blocked_remote_run_pending"
        guidance = "远端标签关联工作流仍在执行中，禁止在本机抢跑上传或转正 Release；请待远端流水线结束后重跑 publish-plan。"
    elif local_ledger_corrupt:
        dist_status = "blocked_artifact_integrity_mismatch"
        guidance = "本地产物校验台账损坏或包含非法符号链接，禁止上传；请重跑 record-build 并重新执行 verify-dmg 或 verify-artifacts。"
    elif local_dmg_stale or non_dmg_stale:
        dist_status = "blocked_stale_dmg_verification"
        guidance = "本地产物校验清单对应的提交 SHA 已过期，禁止上传陈旧产物；请针对当前 HEAD 重跑 record-build 与产物校验。"
    elif not local_qa and not non_dmg_artifacts:
        dist_status = "blocked_missing_local_artifact_verification"
        guidance = "缺少当前 HEAD 的本地正式产物校验记录（macOS .dmg 请先跑 verify-dmg；非 DMG 产物请先跑 verify-artifacts），禁止本机上传二进制（无附件发布请改用 source-only）。"
    elif local_qa and local_dmg_unsigned:
        dist_status = "blocked_unsigned_local_artifact"
        guidance = "本地 .dmg 未通过实际挂载的 Apple Developer ID Application 严格签名校验，禁止直接对外分发；请先完成正式商业签名并重跑 verify-dmg，或改由独立部署仓/CI 分发。"
    elif not local_integrity_ok:
        dist_status = "blocked_artifact_integrity_mismatch"
        guidance = "本地产物文件缺失、路径含 '#' / 软链 / 类型违规（如经 LOCAL_DIST_ARTIFACTS.json 夹带 .dmg/.app/.pkg 或仅含校验元数据）、磁盘 SHA-256 与校验记录不一致或缺少匹配的 SHA256SUMS.txt，禁止上传；请重新执行 verify-dmg 或 verify-artifacts 校验当前产物。"
    else:
        allow_asset_write = True
        allow_supp_checksum = True
        allow_asset_clobber = (allow_clobber == "1")
        allow_local_publish = True
        allow_text_or_draft = not rem_exists
        dist_status = "ready_for_local_distribution"
        if not rem_exists:
            guidance = "项目已显式授权本地受控分发且本地产物磁盘摘要与签名核验一致：允许使用仓库发布说明建 --draft（预发布传 --prerelease，严禁贴 QA 报告），上传已验签产物与干净 SHA256SUMS.txt 后执行 gh release edit --draft=false 转正公开。"
        elif rem_is_draft:
            guidance = "项目已显式授权本地受控分发且远端已存在草稿 Release：跳过 gh release create，直接向现有草稿上传已验签产物与干净 SHA256SUMS.txt（若 PRERELEASE_FIX_REQUIRED=true 同步修正 --prerelease=%s），核实后执行 gh release edit --draft=false 转正公开。" % exp_pre_str
        else:
            guidance = "项目已显式授权本地受控分发且已显式开启 ALLOW_LOCAL_ASSET_CLOBBER=1：跳过建单与转正，直接向现有 Release 上传已验签产物与干净 SHA256SUMS.txt（若 PRERELEASE_FIX_REQUIRED=true 同步修正 --prerelease=%s）。" % exp_pre_str

if not qa_approved_ok:
    was_ready_to_act = bool(allow_asset_write or allow_local_publish or dist_status in ("ready_for_source_only_release", "ready_for_local_distribution"))
    allow_asset_write = False
    allow_supp_checksum = False
    allow_asset_clobber = False
    allow_local_publish = False
    allow_qa_body = False
    allow_text_or_draft = False
    if was_ready_to_act:
        dist_status = "blocked_missing_qa_approval"
        guidance = "当前 HEAD 尚未持有有效且未篡改的 QA_APPROVED + QA_APPROVED_SEAL 多模态实机准出印章（或验收后产物/证据已发生变更），禁止创建、上传或公开 GitHub Release；请先跑通 verify-evidence 与 judge。"

import time as _pp_time
_pp_tx = "%d.%d.%s" % (os.getpid(), _pp_time.time_ns(), os.urandom(4).hex())
plan = {
    "tag": tag,
    "verified_sha": head_sha,
    "qa_approved_fresh": qa_approved_ok,
    "ci_creates_release": ci_creates,
    "asset_publisher": asset_publisher,
    "asset_publisher_source": pub_source,
    "local_asset_upload_allowed": local_upload_allowed,
    "is_prerelease_tag": is_prerelease_tag,
    "expected_prerelease": expected_prerelease,
    "remote_probe_status": probe_status,
    "remote_run_status": rem_run_status,
    "remote_release_exists": rem_exists,
    "remote_release_is_draft": rem_is_draft,
    "remote_release_is_prerelease": rem_is_prerelease,
    "prerelease_fix_required": prerelease_fix_required,
    "remote_asset_count": len(rem_assets),
    "remote_asset_state": rem_asset_state,
    "local_dmg_unsigned_or_adhoc": local_dmg_unsigned,
    "local_distributable_count": len(local_distributable),
    "allow_asset_write": allow_asset_write,
    "allow_supplemental_checksum_upload": allow_supp_checksum,
    "allow_asset_clobber": allow_asset_clobber,
    "allow_local_publish_release": allow_local_publish,
    "allow_qa_report_in_release_body": allow_qa_body,
    "allow_text_only_release_or_draft": allow_text_or_draft,
    "distribution_status": dist_status,
    "publish_guidance": guidance,
}
plan_out_p = os.path.join(qa_dir, "publish-plan.json")
plan_tmp_p = "%s.tmp.%s" % (plan_out_p, _pp_tx)
with open(plan_tmp_p, "w", encoding="utf-8") as pfh:
    json.dump(plan, pfh, indent=2, ensure_ascii=False)
os.replace(plan_tmp_p, plan_out_p)

def _b(v):
    return "true" if v else "false"

print("TAG=%s" % tag)
print("QA_APPROVED_FRESH=%s" % _b(qa_approved_ok))
print("CI_CREATES_RELEASE=%s" % _b(ci_creates))
print("ASSET_PUBLISHER=%s" % asset_publisher)
print("ASSET_PUBLISHER_SOURCE=%s" % pub_source)
print("LOCAL_ASSET_UPLOAD_ALLOWED=%s" % _b(local_upload_allowed))
print("IS_PRERELEASE_TAG=%s" % _b(is_prerelease_tag))
print("EXPECTED_PRERELEASE=%s" % _b(expected_prerelease))
print("REMOTE_PROBE_STATUS=%s" % probe_status)
print("REMOTE_RELEASE_EXISTS=%s" % _b(rem_exists))
print("REMOTE_RELEASE_IS_DRAFT=%s" % _b(rem_is_draft))
print("REMOTE_RELEASE_IS_PRERELEASE=%s" % _b(rem_is_prerelease))
print("PRERELEASE_FIX_REQUIRED=%s" % _b(prerelease_fix_required))
print("REMOTE_ASSET_COUNT=%d" % len(rem_assets))
print("REMOTE_ASSET_STATE=%s" % rem_asset_state)
print("LOCAL_DMG_UNSIGNED_OR_ADHOC=%s" % _b(local_dmg_unsigned))
print("LOCAL_DISTRIBUTABLE_COUNT=%d" % len(local_distributable))
print("ALLOW_ASSET_WRITE=%s" % _b(allow_asset_write))
print("ALLOW_SUPPLEMENTAL_CHECKSUM_UPLOAD=%s" % _b(allow_supp_checksum))
print("ALLOW_ASSET_CLOBBER=%s" % _b(allow_asset_clobber))
print("ALLOW_LOCAL_PUBLISH_RELEASE=%s" % _b(allow_local_publish))
print("ALLOW_QA_REPORT_IN_RELEASE_BODY=%s" % _b(allow_qa_body))
print("ALLOW_TEXT_ONLY_RELEASE_OR_DRAFT=%s" % _b(allow_text_or_draft))
print("DISTRIBUTION_STATUS=%s" % dist_status)
print("PUBLISH_GUIDANCE=%s" % guidance)
PY
    cleanup_plan_tmp
    trap - EXIT
    ;;

  status)
    TAG="${2:?用法: scripts/release-preflight.sh status <vX.Y.Z>}"
    validate_tag_and_qa_dir "$TAG"
    ensure_safe_state_path "${QA_DIR}/qa-state.env"
    ensure_safe_state_path "${QA_DIR}/EVIDENCE_VERIFIED"
    ensure_safe_state_path "${QA_DIR}/EVIDENCE_SEAL"
    ensure_safe_state_path "${QA_DIR}/QA_APPROVED"
    ensure_safe_state_path "${QA_DIR}/QA_APPROVED_SEAL"
    HEAD_NOW="$(git rev-parse HEAD 2>/dev/null || echo unknown)"
    echo "发版标签: ${TAG} | 当前分支: $(git symbolic-ref --quiet --short HEAD 2>/dev/null || echo detached) | HEAD: ${HEAD_NOW:0:7} | ASSET_PUBLISHER_CFG: ${RELEASE_ASSET_PUBLISHER:-${DEFAULT_RELEASE_ASSET_PUBLISHER:-default_fail_closed}}"
    [[ -f "${QA_DIR}/qa-state.env" ]] && cat "${QA_DIR}/qa-state.env" || echo "QA_ROUND=0"
    ensure_safe_state_path "${QA_DIR}/publish-plan.json"
    if qa_approved_is_fresh "$QA_DIR" "$HEAD_NOW"; then
      echo "RELEASE_QA_STATUS=APPROVED (${HEAD_NOW:0:7})"
    else
      rm -f "${QA_DIR}/publish-plan.json"
      echo "RELEASE_QA_STATUS=PENDING"
    fi
    ;;

  reset)
    TAG="${2:?用法: scripts/release-preflight.sh reset <vX.Y.Z>}"
    validate_tag_and_qa_dir "$TAG"
    rm -rf "$QA_DIR"
    if [[ "${RELEASE_OFFLINE:-0}" != "1" ]] && command -v gh >/dev/null 2>&1; then
      FREEZE_ERR_TMP="$(mktemp /tmp/rel-freeze-err.XXXXXX)"
      if CUR_FREEZE_VAR="$(gh variable get RELEASE_FREEZE_TAG 2>"$FREEZE_ERR_TMP")"; then
        rm -f "$FREEZE_ERR_TMP" >/dev/null 2>&1 || true
        if [[ "$CUR_FREEZE_VAR" == "$TAG" ]]; then
          if gh variable delete RELEASE_FREEZE_TAG >/dev/null 2>&1; then
            echo "已同步解除远端主干封版软锁 (RELEASE_FREEZE_TAG=${TAG})。"
          else
            echo "WARNING: 未能自动删除远端主干封版软锁 RELEASE_FREEZE_TAG=${TAG}（请检查网络或 gh 权限后手动执行: gh variable delete RELEASE_FREEZE_TAG）。" >&2
          fi
        fi
      else
        if ! grep -Eqi "not found|HTTP 404|no variable" "$FREEZE_ERR_TMP" 2>/dev/null; then
          echo "WARNING: 查询远端主干封版软锁 RELEASE_FREEZE_TAG 失败（$(sed -n '1p' "$FREEZE_ERR_TMP" | cut -c1-160)）；若曾启用 --freeze-main 请人工核查: gh variable get RELEASE_FREEZE_TAG" >&2
        fi
        rm -f "$FREEZE_ERR_TMP" >/dev/null 2>&1 || true
      fi
    fi
    orca_checkpoint "in-progress" "已重置 ${TAG} 发版实机验收状态"
    echo "已重置 ${TAG} 的本地发版预检与实机验收状态。"
    ;;

  *)
    echo "用法: scripts/release-preflight.sh {init-matrix <vX.Y.Z> [--base-tag <vA.B.C>] [--full-since-stable] [--default-base] [--allow-historical-sha] | sync-version <vX.Y.Z> | record-build <vX.Y.Z> [cmd] | verify-dmg <vX.Y.Z> <dmg> [fallback.app] [--remote-official] | verify-artifacts <vX.Y.Z> <file...> | verify-evidence <vX.Y.Z> | judge <vX.Y.Z> | continue-sealed <vX.Y.Z> --human-approved [--decision \"<text>\" | --decision-file <path>] | publish-plan <vX.Y.Z> [--remote-release-json <file>] [--remote-run-status <status>] [--offline] | status <vX.Y.Z> | reset <vX.Y.Z>}"
    exit 1
    ;;
esac
```

### 阶段 3：无损改造存量 `AGENTS.md` + 编译内置 `/ship-stack` 与 `/ship-release` 双技能 + 落盘治理手册

#### 3.1 存量老项目 `AGENTS.md` / `CLAUDE.md` 无损改造三步法（严禁粗暴覆盖原业务规则！）

- **全新项目（无现存 `AGENTS.md` / `CLAUDE.md` / `.cursorrules`）**：直接按下方模板生成 `< 85 行` 根 `AGENTS.md` 与单行 `@AGENTS.md` 的 `CLAUDE.md`。
- **存量老项目（已有 `AGENTS.md`、`CLAUDE.md`、`.cursorrules` 或 `.github/copilot-instructions.md`）**，**必须执行以下三步「剥离保魂 + 清洗冲突 + 重铸总纲」**：
  1. **Step 1 · 原项目业务灵魂 100% 无损抽离至 `docs/PROJECT_CONTEXT.md`**：将旧文件中所有**项目专属业务架构、目录职责、命名规范、框架特殊约束**完整迁移保存到 `docs/PROJECT_CONTEXT.md`（超长子模块细则可下沉为 `<subdir>/AGENTS.md`），自检确认原有领域知识零丢失。
  2. **Step 2 · 精准剔除 4 类旧冲突习惯（含根 `AGENTS.md` 动态版本号解耦）**：仅删除允许直推 `main`/无门禁手工合入、在主目录内建 `.worktrees/` 子目录、已过期的失效测试命令，以及**在受 `Gate 1` 保护的根 `AGENTS.md` 中硬编码随每次发版改动的当前版本号（统一归口至清单文件与 Git Tag，同步更新项目内旧版多文件版本同步说明并核对单测，根除发版 PR 撞击 `Gate 1`）**。
  3. **Step 3 · 编译 `< 85 行` 根 `AGENTS.md` 总纲并统一 `CLAUDE.md` 指针（`@AGENTS.md`）**：

~~~~markdown
# AGENTS.md — Orca 舰队多 Agent 协同总纲（v2.4 分层契约深审、经验同车沉淀、零粘贴滚动合入与实机发版版）

## 1. 默认自动流水线（Orca Workspace 收到需求即自动触发，无需人类粘贴流程提示词）
1. **指令优先级**：人类当前指令与 Orca Annotate AI Diff 批注 > 战术手册（`docs/agent-playbooks/*`） > 子目录 `AGENTS.md` > `docs/PROJECT_CONTEXT.md` > 本根文件；**禁改路径与门禁红线不可逾越**。
2. **日常功能/修复分支态自动闭环（等同于内置 `/ship-stack` 技能）**：当 `HEAD` 位于常规开发分支时，自动按 4 步推进到底：
   - **① 分层前置审查与需求指北针封存（自主 `plan` 封账 vs 脊柱契约深审）**：常规单域需求先在 `<计划路径>` 固化用户需求指北针与可执行落地项，由 Agent 自主运行 `scripts/local-peer-review.sh plan <计划路径>` 交对端模型交叉评审（无需打扰人类审方案；获批后封存 `plan-state.json` 并在 `r1` 自动强制 Plan-to-Diff P1 对账，仅 `< 30 行` 小修可豁免）；**跨 Workspace 共享契约或 `docs/specs/<module>/design.md` 架构蓝图严禁跑微审，必须运行 `scripts/local-peer-review.sh contract-spec <蓝图路径>`（及 `contract-spec-r2`）挂载存量上下文完成六维深审并拿到 `SPEC_APPROVED` 印章后方可编码**。
   - **② TDD、契约黄金单测与本地封账单调收敛（补测零请示铁律）**：先 `source .wt-meta/env.sh`；提审前自检双态分支单测、并发锁释放前计数断言，**凡属 `contract-spine` / `Wave 1` 或触碰共享 Schema/Migration/IPC 路径必须附带序列化往返与缺省兼容黄金单测并跑 `contract-r1`（`r1` 检测到契约路径亦会自动升档六维深审）**；**严禁跳过 `scripts/local-peer-review.sh` 手拉自由子 Agent 评审**；单层跑 `r1`，`>= 2` 层小栈（**硬上限 ≤ 5 层，推荐 1–3 层，严禁本地攒满 10+ 层再统一提交**）先 `gh stack init "$(git rev-parse --abbrev-ref HEAD)"` 再 `gh stack add` 对父分支跑 `r1 <父分支>`。遇退出码 `1` 必须静默补修推进；仅在 `exit 42`（含同类正则/安全启发式连续 2 轮触发 `ISOMORPHIC_STOP_LOSS` 架构止损）、破坏已发布公共契约或申诉被驳回时停机等人类在 Orca 用 Annotate AI Diff 裁决。
   - **③ 小步实时建单与绑定看板**：每完成 1 层（或 2–5 层紧耦合小栈）即刻提交并落袋——单层 `git push -u origin HEAD && gh pr create`；小栈 `gh stack submit --auto --open` 并填妥各层 `Declared File Bounds`（非栈底 PR 由 CI 自动跳过重型 Gate 5，无需手动切 Draft 阻塞 Babysitter）；随后调用 Orca CLI（Linux 为 `orca-ide`，macOS 为 `orca`）执行 `<orca_bin> worktree set --worktree active --pr <底PR纯数字号> --workspace-status in-review --json`。
   - **④ 双挡位云端绿灯自动合入、P0/P1 唯一阻断线与合后防重推**：高危变更（`contract-spine` / `Gate 4b` / 鉴权计费）挂 `contract-spine` 标签用 `/ce-babysit-pr #<底PR> posture:stack-ready mode:pipeline` 停绿灯交人类拍板；常规小栈合并前快照实时远端 OID 基线，用 `gh stack bottom` + `/ce-babysit-pr #<栈底PR号> posture:stack-land mode:pipeline` 逐层滚入，**每次 `gh stack merge` 完成后先跑 `scripts/local-peer-review.sh post-merge-sync-check` 核验服务端是否已完成等树级联更新（已同步且 `local_oid == pre_merge_oid` + `local_tree == remote_tree` 时通过原子引用事务仅本地对齐并禁跑 `gh stack sync` 重推打断 CI）**，单层 PR 盯绿后 `gh pr merge <PR号> --squash` 并标记卡片 `completed`。**【云端 Review 覆盖铁律（对 `ce-babysit-pr` / `ce-resolve-pr-feedback` 生效）】**：PR 落地门禁期间**仅 P0/P1 缺陷允许改代码并推送**；一切 P2/P3 / nitpick / 非阻断防御性建议严禁触发代码 commit/push 与重跑 CI，统一记入 Minor 台账（`.git/yh-workflow/minor-ledger.md` 或仓库 `[Ledger] Minor Review Backlog` Issue）、线程回复 `Deferred to minor backlog (non-blocking P2/P3)` 并直接 resolve；同类正则/启发式安全问题严禁第 3 轮叠补丁（切换闭式机制或声明 Defense-in-Depth 边界降级 P2 台账）。
3. **封版硬化分支态自动闭环（等同于内置 `/ship-release` 技能）**：当 `HEAD` 位于 `release/v*` 分支或触发发版时，严格读取 `.agents/skills/ship-release/SKILL.md` 执行瞬态快照隔离、四维完备性实机「一图一测」、最多 3 轮带独立封账评审的自愈修复、自适应双路径打标回流与按分发策略协同发布（区分 Release 创建方与资产发布方）。

## 2. 项目业务上下文与已验证命令（由 Initializer 实测填入）
- **项目专属业务与架构规范（编码前必读）**：`<存量项目填 docs/PROJECT_CONTEXT.md；全新项目填 README.md 或对应架构文档>`
- 主干分支：`<填入 main 或 master（严禁在本文件硬编码随发版变动的当前版本号，版本号唯一真相源为清单文件与 Git Tag）>`
- 安装依赖：`<填入真实命令，如 pnpm install --frozen-lockfile>`
- 本地快速确定性校验（`LOCAL_VERIFY_CMD`）：`<填入增量 Lint + Typecheck + 单模块测试命令>`
- 合入前全量测试：`<填入真实全量命令>`
- 发版全量生产构建（`RELEASE_BUILD_CMD`）：`<填入全量测试 + 生产打包命令，如 pnpm test && pnpm build>`

## 3. Orca Worktree 隔离规范与安全红线
- **外部工作树与环境加载**：所有并行功能与 `release/vX.Y.Z` 封版任务均在 Orca 独立本地或远程 SSH Worktree 中运行（**严禁**在主仓库内建 `.worktrees/`）；严禁软链接 `node_modules`。
- **严禁绕过门禁裸合入或裸打标**：严禁直推/强推主干、严禁在未通过 `release-preflight.sh` 四维实机验图前打正式 `v*` Tag、严禁对 `>= 2` 层受管栈调普通 `gh pr merge`。
- **禁改保护路径**：无人类 `allow-governance-edit` 标签时，严禁修改 `.github/**`、`orca.yaml`、`.worktreeinclude`、`.contract-paths`、`REVIEW.md`、`AGENTS.md`、`CLAUDE.md`、`CONCEPTS.md`、`scripts/local-peer-review.sh`、`scripts/release-preflight.sh`、`.agents/skills/ship-stack/**`、`.agents/skills/ship-release/**`、`.claude/commands/ship-stack.md` 与 `.claude/commands/ship-release.md`。
- **存量雷区地图（Landmines）**：`<填入阶段 1 探测到的高危历史模块、全局单例或脆弱老测试>`。

## 4. PR 粒度、Minor 台账、经验沉淀库与战术手册按需路由
- **小步实时入干与栈深红线**：改动既有核心逻辑保持 **150–250 行/PR**（上限 400 行）；单条 `gh stack` **严禁超过 5 层（推荐 1–3 层，写完即刻 `stack-land` 落袋再开下一波，严禁攒成十几层巨栈再统一排水）**；特性开关隔离的新独立模块/新 Crate 可在本地逐模块评审后按架构子域合并提交（配合 `allow-large-pr`）避免数十次串行重型 CI；纯重构或 `git mv` 与业务修改物理拆单。
- **Minor 台账与定期清理**：本地 `local-peer-review.sh` 与云端 `ce-resolve-pr-feedback` 产出的 P2/P3 自动加锁去重归档至 **Git 公共目录持久台账** `<git-common-dir>/yh-workflow/minor-ledger.md`（跨 Worktree 回收不丢失且与 `.wt-meta` 只读指纹完全隔离，亦支持同步至 `[Ledger] Minor Review Backlog` Issue），攒批后单开 `chore/minor-cleanup` PR 统一清账。
- **问题沉淀库（编码或排障涉及相关领域前必先检索）**：`docs/solutions/`（按 `problem_type` 类别分目录存放已验证排障根因与解法，含 `module` / `tags` / `problem_type` 等 YAML frontmatter 供快速检索；新沉淀仅在本地封账前通过 `/ce-compound mode:headless` 随当前业务 PR 写入 `docs/solutions/` 并以 `git -C "$(git rev-parse --show-toplevel)"` 强制还原根治理文件与清理 `CONCEPTS.md`，严禁修改 `AGENTS.md` / `CLAUDE.md` 或新建根 `CONCEPTS.md`）。
- **场景手册**：常规并行/修 Bug → `docs/agent-playbooks/01-daily-feature-and-bugfix.md` | 上万行新模块四波次 → `docs/agent-playbooks/02-large-module-waves.md` | 上万行老代码重构 → `docs/agent-playbooks/03-large-refactoring.md` | 滚动排水与批注裁决 → `docs/agent-playbooks/04-pr-governance-and-rework.md` | 全自动发版与一图一测 → `docs/agent-playbooks/05-release-and-versioning.md`
~~~~

#### 3.2 生成仓库内置日常交付技能 `/ship-stack`（跨客户端零粘贴触发器）

同时创建 `.agents/skills/ship-stack/SKILL.md` 与 `.claude/commands/ship-stack.md`，写入以下相同内容：

~~~~markdown
---
name: ship-stack
description: 在 Orca Workspace 中将业务需求按 Plan 前置微审、单层/多层智能分流 TDD、本地无状态封账单调收敛（R1-R2-R3 零请示补测收口）、看板绑定与云端绿灯全自动合入主干。
---

请针对用户传入的业务需求，严格按以下 5 步**全程无人值守自治推进**直至全部代码合入主干：

> **【补测试与确定性修复零请示铁律】**：在流水线推进期间，凡属**「补充/强化单测与回归断言、对齐已有开关/空值/并发门禁边界、修复编译/Lint/类型错误、拆层满足 Gate 4 行数预算」**，均属于无需人类决策的确定性工程义务——**绝对禁止暂停输出 A/B/1/2 选择题等待人类拍板，必须静默直接修完并继续推进下一栈层**！全流程仅允许在以下 3 种法定情形停机呼叫人类：① `local-peer-review.sh` 返回退出码 `42` 点亮 Orca 未读提醒需 Annotate AI Diff 裁决（严禁 Agent 擅自运行 `reset` 或 `continue-sealed --human-approved` 绕过熔断）；② 修复必须破坏已合入的 `contract-spine` 公共契约、外部 API 签名或生产 DB 表结构；③ 编码方认定评审意见违背明确业务需求、写入 `rebuttal.md` 申诉后仍被驳回（或远端 CI 遭遇不可自愈的外部阻塞）。

1. **上下文加载与分层前置审查（单域 30s 微审 vs 脊柱契约 `contract-spec` 六维深审）**：
   - 先读取根 `AGENTS.md`（及其中引用的 `docs/PROJECT_CONTEXT.md`）与 `docs/solutions/`；若当前仍在 `main`/`master` 主工作树，立即停止并提示用户在 Orca 中点击 `New Workspace`。**复用已合入旧 Workspace 继续修 Bug 时**：严禁继续在已 squash 合入 `main` 的旧分支名上续写（会触发历史分叉、旧 `plan-state.json` 对账串台与 `sticky.env` 粘滞），必须先执行 `gh stack unstack --local 2>/dev/null || true && git fetch origin && git checkout -b fix/<bug-slug> origin/<主干>` 切出干净新分支后再进入编码。
   - 使用 Superpowers 评估体量与**默认 1-PR 做完即合波次**：优先规划为**独立单层 PR**（`<= 250` 行核心逻辑），每做完 1 个可独立编译测试的 PR 就立刻推云端合入主干再拉新主干做下一个；仅当存在不可拆分的强耦合依赖时才使用 **`2–3` 层紧耦合微栈（硬上限 ≤ 5 层）**，每层 150–250 行（上限 400 行且可独立绿灯合入；`tests/`、`*.test.*`、`*_test.*` 免计入 Gate 4）。**契约瘦身先入干**：避免把多层 `contract-spine` 与大段业务实现混叠在同一条 4–5 层长栈中；先单提 1 个薄契约 PR（50–150 行，并在 `.contract-paths` 登记共享契约目录避免先跑 `light` 再重跑 `heavy`）经人类确认入干，再以 1-PR 即做即合或 2–3 层非契约微栈交付业务层。**严禁把上万行大项目一次性本地攒出 10–45 层巨栈再统一提交**：必须拆成多个小波次，每完成 1 层或 2–3 层小栈立刻走完 `stack-land` 合入主干后再基于最新主干开下一波；若属特性开关隔离的全新独立 Crate/子域且已完成本地逐模块封账评审，按架构子域合并为里程碑 PR（挂 `allow-large-pr`）而非切出数十个串行重型 CI 碎片。**分层前置门禁**：若仅属单域常规功能/修复（不改跨模块共享接口、DB 表结构或 Tauri IPC 权限），在 `<plan.md>` 顶部固化用户需求指北针与可执行落地项并由 Agent 自主运行 `scripts/local-peer-review.sh plan <plan.md>` 交对端模型交叉评审（无需打扰人类审方案；获批后封存 `plan-state.json` 并在 `r1` 自动执行 Plan-to-Diff P1 对账，仅 `< 30` 行明确小修可豁免）；**若涉及跨 Worktree 公共契约、`Wave 0` 模块架构蓝图（`docs/specs/<module>/design.md`）或共享 Schema 设计，严禁使用 `plan` 微审，必须运行 `scripts/local-peer-review.sh contract-spec <design.md>`（需修订时跑 `contract-spec-r2` / `contract-spec-r3`）挂载存量上下文完成六维深审并拿到 `SPEC_APPROVED` 印章**！
2. **红绿 TDD、提审前 4 项左移测试自检与本地封账单调收敛（自动更新 Orca 卡片）**：
   - 加载 `source .wt-meta/env.sh`（若存在），记录当前分支 `BASE_BRANCH="$(git rev-parse --abbrev-ref HEAD)"`。
   - **提审前 4 项左移单测硬自检**（从源头消灭漏补测试与空壳契约漏审）：① **双态覆盖**：新增/修改布尔开关、枚举或 `Option`/`null` 参数时，单测必须同时覆盖开启与关闭（非空与 `null`）正反双路径；② **并发确定性计数断言**：锁、原子忙碌槽与去重轮询必须在释放阻塞点**之前**断言精确调用计数，严禁靠 `sleep` 猜时序；③ **契约线级黄金单测（严禁纯接口/Stub 零测试裸提）**：凡定义或修改跨模块/跨进程 DTO、IPC 命令、Proto/OpenAPI Schema、契约强类型（Newtype）或 DB Migration，**必须同单编写序列化往返黄金快照单测、旧版缺省字段反序列化兼容单测及强类型不变量单测**，并显式运行 `scripts/local-peer-review.sh contract-r1`（触碰共享契约路径时普通 `r1` 亦会自动升档六维契约深审）；④ **评审修复连坐补测**：修复 `r1`/`r2` 指出的任何逻辑或契约边界项时，**必须同 commit 绑定对应的回归/契约测试**。
   - **疑难经验封账前同车沉淀（严禁 PR 合入后再跑 `/ce-compound` 另开新 PR，严禁触碰 `AGENTS.md`）**：仅当本单真正攻克了非平凡疑难根因（如并发竞态死锁、跨端协议/编码陷阱、第三方库底层缺陷或评审暴露的隐蔽架构坑）时，在当前分支（多层栈须在 `gh stack add` 派生子层前或统一挂在栈顶层，严禁回改已有子层的父分支）**提交最终本地评审前**（无论在首轮 TDD 还是 `r2`/`r3` 修复评审暴露的深层缺陷时，均须在拿到最终 `APPROVED` 之前完成）调用 `/ce-compound mode:headless` 生成 `docs/solutions/<category>/<slug>.md`，并立即执行锚定仓库根目录与 `HEAD` 的逐文件机械防污守卫：`_root="$(git rev-parse --show-toplevel)" && [[ -n "$_root" ]] && for _gf in AGENTS.md CLAUDE.md REVIEW.md CONCEPTS.md; do if git -C "$_root" cat-file -e "HEAD:${_gf}" 2>/dev/null; then git -C "$_root" checkout -f HEAD -- "${_gf}" >/dev/null 2>&1 || true; else git -C "$_root" rm -f --ignore-unmatch -- "${_gf}" >/dev/null 2>&1 || true; rm -f "${_root}/${_gf}"; fi; done`（即便当前 Shell 位于子目录、旧版插件已 `git add` 暂存或某文件尚未入库，均逐个精确还原至 `HEAD` 并彻底清理越界新建的根 `CONCEPTS.md`），确保新增沉淀严格只落在 `docs/solutions/**/*.md` 并随当前业务提交一起接受 `local-peer-review.sh` 密钥/质量封账与同单合入；常规 CRUD、样式文案与机械配置改动直接跳过。
   - **单层模式（统一强制走 `scripts/local-peer-review.sh`，严禁手拉自由子 Agent 绕过封账熔断）**：在当前分支完成 TDD（及可选同车 `docs/solutions/` 沉淀）与 `git commit`，运行 `scripts/local-peer-review.sh r1`（非阻断 P2/P3 将自动登记至 `.git/yh-workflow/minor-ledger.md`，严禁在本单顺手修复）；若返回码 `1`（有 P0/P1 待修项），静默提交独立增量 commit（严禁 `--amend`）后运行 `scripts/local-peer-review.sh r2`；若 `r2` 判定账单单调收敛自动解锁 `r3`（返回码仍为 `1`），**严禁停机请示人类、严禁运行 `reset`**，直接针对残余尾项补齐修复与单测、独立 commit 后运行 `scripts/local-peer-review.sh r3` 拿 `APPROVED`（退出码 `3` 直接重试 CLI；仅退出码 `42`——含同类正则/安全启发式连续 2 轮触发 `ISOMORPHIC_STOP_LOSS` 止损——立即停机汇报人类切换闭式架构或划定 Defense-in-Depth 边界）。
   - **小栈堆叠模式（`2–5` 层，硬上限 ≤ 5 层）**：第 1 层运行 `gh stack init "$BASE_BRANCH"` 直接纳管当前分支，TDD 提交后按上述 `r1 -> r2 (-> r3)` 收敛闭环拿 `APPROVED`；第 2 层起运行 `gh stack add "${BASE_BRANCH}-l2"`（最多至 `l5`），每层提交后显式指定上一层父分支运行 `scripts/local-peer-review.sh r1 <上一层分支名>`（后续增量核销跑无参 `r2` / `r3`）拿到绑定当前 `HEAD` 的 `APPROVED`。满 2–5 层即立刻进入步骤 3–4 落袋，绝不在本地继续堆叠超过 5 层。
3. **非交互提交正式 Open PR 与绑定 Orca 看板（CI 分层零雪崩）**：
   - **单层模式**：`git push -u origin HEAD` 并 `gh pr create` 创建正式 Open PR（严禁 `--draft`，在创建时一次性填妥 `Declared File Bounds`——若有同车经验沉淀一并列入 `docs/solutions/`——避免创建后再 `gh pr edit` 额外触发 CI；若属脊柱契约或命中 `Gate 4b` 路径则直接附带 `--label "contract-spine"`）。
   - **小栈堆叠模式（`2–5` 层）**：运行 `gh stack submit --auto --open` 一次性创建正式 Open PR 栈，通过 `gh stack view --json` 获取各层 PR 纯数字编号并用 `gh pr edit` 填妥每层 `Declared File Bounds`（涉及契约层同步加 `--add-label "contract-spine"`）。注意：`agent-pr-gate.yml` 已内置非栈底分层放行（`base_ref != default_branch` 自动跳过 Gate 5 构建测试，仅跑秒级 Gate 0–4b），因此上层保持 **Open** 即可同时实现零重型 CI 雪崩与 `ce-babysit-pr posture:stack-land` 连续推进（无需手动转 Draft 触发 Babysitter 停机）。
   - 调用平台对应的 Orca CLI（Linux 优先 `orca-ide`，macOS 用 `orca`）执行：`<orca_bin> worktree set --worktree active --pr <底PR纯数字编号> --workspace-status in-review --json`。
4. **双挡位绿灯自动合入主干（P0/P1 唯一阻断，P2/P3 禁推只记账）**：
   - **云端评审边界覆盖**：调用 `/ce-babysit-pr` 处理远端评论时严格遵循根 `AGENTS.md` / `REVIEW.md` 的落地门禁——**仅 P0/P1 允许在本地收敛修复后单次 push**；P2/P3 / nitpick 一律登记 Minor 台账（`.git/yh-workflow/minor-ledger.md` 或仓库 `[Ledger] Minor Review Backlog` Issue）并在 PR 线程回复 `Deferred to minor backlog (non-blocking P2/P3)` 后 resolve，严禁为此触发代码 push 与重跑 CI；同类正则/启发式规则严禁超过 2 轮修补。
   - 若属 `contract-spine` 公共契约（含一切命中 CI `Gate 4b` 的 `migrations/`、`schema.prisma`、`proto/`、`openapi*`、`contracts/`、Tauri `capabilities/` 及 `.contract-paths` 变更）、破坏性 DB 迁移或核心鉴权计费修改：**必须先通过 `gh pr edit --add-label "contract-spine"` 挂载契约标签**，再调用 `/ce-babysit-pr #<底PR号> posture:stack-ready mode:pipeline` 盯修至 CI 绿灯稳态后**立即停驻交人类终审拍板（单层契约 PR 亦严禁自动执行 `gh pr merge`）**。
   - 若属常规功能/修复：
     - **多层堆叠模式**：先运行 `gh stack bottom` 切回栈底分支并通过 `gh stack view --json` 读取栈编号与栈底 PR 纯数字号 `<栈底PR纯数字号>`，同时通过实时远端查询快照合并前 OID 基线（`scripts/local-peer-review.sh post-merge-sync-check --snapshot-baseline .wt-meta/pre-merge-oids.json`），再调用 `/ce-babysit-pr #<栈底PR号> posture:stack-land mode:pipeline`，自动盯栈底 CI 绿灯 → 执行显式指定栈底目标且不带 `#` 的 `gh stack merge <栈底PR纯数字号> --yes --squash`（注意：Bash 中裸 `#123` 会被截断为注释导致无参合入整栈；若 `<栈底PR纯数字号>` 恰好与某 `stack` 编号相同，改用 `gh pr merge <栈底PR纯数字号> --squash` 规避 `gh-stack` 优先按栈编号解析的歧义）→ **合后防重推核验（云端覆盖铁律）**：先执行 `scripts/local-peer-review.sh post-merge-sync-check --pre-merge-baseline .wt-meta/pre-merge-oids.json --align-local` 核查服务端是否已自动级联更新上层（需同时满足工作区干净、`needsRebase == false`、远端祖先链成立、`local_oid == pre_merge_oid` 且 `local_tree == remote_tree`）；若返回 `align_local_skip_sync` 或 `skip_sync_already_aligned`，已通过原子 CAS 引用事务安全对齐非快进本地分支并**跳过 `gh stack sync`**（绝不二次改写 SHA 重推打断远端刚启动的 CI），仅在 `run_stack_sync` 时执行 `gh stack sync`，无法证明本地无未推送改动（`abort_unverified_local`/`abort_dirty`/`abort_concurrent_update`/`abort_ref_read_error`）时严禁覆写本地分支 → 逐层循环直至整栈 `MERGED` 入主干。
     - **单层模式**：调用 `/ce-babysit-pr #<PR号> mode:pipeline` 盯修至 CI `governance-and-verify` 绿灯稳态后，执行 `gh pr merge <PR号> --squash` 合入主干（远端分支由仓库 `delete_branch_on_merge` 自动清理；外部 Worktree 内勿传 `--delete-branch` 以免触发本地切回主干冲突）。
5. **收尾归档（严禁合入后再写文件另开 PR）**：全部层合入完成后（多层栈仅在末层落袋后跑一次 `gh stack sync --prune` 清理已合入本地分支），保持工作区干净，调用 `<orca_bin> worktree set --worktree active --workspace-status completed --comment "已自动绿灯合入主干" --unread --json`，并输出已合入 PR 列表（及已随车归档的 `docs/solutions/` 路径，若有）。
~~~~

#### 3.3 生成仓库内置全自动发版与实机「一图一测」技能 `/ship-release`

同时创建 `.agents/skills/ship-release/SKILL.md` 与 `.claude/commands/ship-release.md`，写入以下相同内容：

~~~~markdown
---
name: ship-release
description: 在 Orca 瞬态 release/vX.Y.Z Workspace 中锚定 FREEZE_SHA，全自动完成自适应版本号同步、真包/DMG 挂载、四维完备性实机一图一测、最多 3 轮带独立封账评审的自愈修复、自适应双路径打标回流与 GitHub Release 发布。
---

请针对用户指定的目标版本号 `vX.Y.Z`（若传入 `patch` / `minor` / `major`，先读取最新正式 Tag 自动推算目标 `vX.Y.Z`；可选参数 `--freeze-main`），**全程无人值守全自动推进到底**（不设机械的人工确认停顿；仅在触发退出码 `42` 连续 3 轮自愈熔断、回流主干发生代码冲突或检测到破坏性单向门故障时停机并点亮 Orca 未读提醒呼叫人类）：

1. **Orca 瞬态 `release/vX.Y.Z` 远端最新快照隔离校验（T0 强校验 `origin/<主干>`，防过期本地主干漏提交）**：
   - 加载 `source .wt-meta/env.sh`（若存在）。核对当前分支必须为 `release/vX.Y.Z`（若当前仍在 `main`/`master`，立即停止并提示用户先同步最新远端主干，再在 Orca 点击 `New Workspace` 基于 `origin/<主干>` 指定分支名 `release/vX.Y.Z` 后输入 `/ship-release vX.Y.Z`；若新 Workspace 刚切出但落后于 `origin/<主干>`，先执行 `git fetch origin && git rebase origin/<主干>`；注意：涉及 macOS `.dmg` / Tauri 桌面端实机验收时必须创建 **Local macOS Workspace**，切勿选用 Linux SSH 远程主机）。
   - **可选主干软封锁**：仅当用户显式传入 `--freeze-main` 时，执行 `gh variable set RELEASE_FREEZE_TAG --body "vX.Y.Z"`（并在第 6 步结束或熔断时校验归属后解锁 `[[ "$(gh variable get RELEASE_FREEZE_TAG 2>/dev/null || true)" == "vX.Y.Z" ]] && gh variable delete RELEASE_FREEZE_TAG`）；默认绝不锁 `main`，允许其他并行 Orca Workspace 照常合入下一版新功能。

2. **预检建账（SemVer 分层增量基线 + `refs/tags/` 消歧）、黄金主干冷启动与版本/发版文档对齐**：
   - 运行 `scripts/release-preflight.sh init-matrix vX.Y.Z`（首次执行自动校验 `FREEZE_SHA` 未落后于最新 `origin/<主干>`——若触发「发版基线过期阻断」且用户未指定锁定历史快照，立即自动执行 `git fetch origin && git rebase "origin/<主干>"` 对齐最新远端主干后重跑 `init-matrix`；所有标签对比强制走完整引用 `refs/tags/<tag>` 防同名分支歧义）：
     - **预发布版（`-alpha.N` / `-beta.N` / `-rc.N`）**：自动以现存最高前置有效标签为 `DIFF_BASE_TAG` 与 `NOTES_START_TAG`（`prerelease_delta`，仅追溯上一预发布/正式版以来的净增量生产文件 + 常驻黄金主干）；
     - **跨 RC 晋升正式版（`vX.Y.Z` 且存在同序列 `vX.Y.Z-rc.N`）**：自动启用 `rc_promoted_delta`，实机增量矩阵锚定最近 `vX.Y.Z-rc.N`（支持零业务代码改动的纯净 RC 转正，同时仍对 `LAST_STABLE_TAG..HEAD` 全周期扫描 `Gate R2` 残桩与迁移告警，并将 `NOTES_START_TAG` 锚定上一正式版 `LAST_STABLE_TAG`；若需强制全量重测可传 `--full-since-stable` 或 `--base-tag <tag>`）；
     - 同时读取输出的 `TAG_POLICY`（`adaptive` 或 `trunk-first`）、`CI_CREATES_RELEASE`、`ASSET_PUBLISHER`、`LOCAL_ASSET_UPLOAD_ALLOWED` 与 `DOC_COVERAGE_SCRIPT`。
   - 若输出提示 `GOLDEN_STATUS=MISSING_NEEDS_INIT`（首次发版尚无 `docs/GOLDEN_JOURNEYS.md`），立即扫描应用顶层路由、桌面窗口入口或 CLI 核心子命令，创建 `docs/GOLDEN_JOURNEYS.md`（使用 `### S01: <核心链路名>` 标题格式固化 3–5 条黄金冒烟主链路：冷启动、核心鉴权/主页加载、核心创建保存与持久化回读、关键配置导出）。
   - **打包前同步版本号与项目专属发版文档门禁（严禁触碰受保护根 `AGENTS.md`）**：运行 `scripts/release-preflight.sh sync-version vX.Y.Z`；若仓库存在项目级发版文档覆盖脚本或发版附属清单（如 `DOC_COVERAGE_SCRIPT=scripts/release-doc-coverage.mjs` 或 `.claude/skills/release/SKILL.md`），立即以 `--base "$NOTES_START_TAG"` 生成覆盖清单并补齐 `CHANGELOG.md`、`RELEASE_NOTES*.md`、`docs/` 等要求文件（**严禁修改受 `Gate 1` 保护的根 `AGENTS.md` / `REVIEW.md` / `.github/**`**），并在本地跑通该文档覆盖校验脚本确保零漏项。若产生了清单或发版文档变更，立即精确暂存对应路径 `git add -- <变更的清单与发版文档路径> && git commit -m "chore(release): prepare vX.Y.Z"` 并重跑一次 `scripts/release-preflight.sh init-matrix vX.Y.Z`。

3. **全量生产构建与零 Mock 真实产物拉起（严禁用 `dev` 模式或 Mock 顶替）**：
   - 执行 `scripts/release-preflight.sh record-build vX.Y.Z`（跑通 `AGENTS.md` 中的 `RELEASE_BUILD_CMD` 全量测试与生产打包，签发构建时间戳印章）；若项目配置为非 DMG 本地受控分发（`ASSET_PUBLISHER == local-explicit`，产出 CLI 二进制、tarball、wheel、Linux 或 Windows 安装包），构建完成后立即执行 `scripts/release-preflight.sh verify-artifacts vX.Y.Z <产物1> [产物2 ...]` 落盘当前 `HEAD` 的 `LOCAL_DIST_ARTIFACTS.json` 与 `SHA256SUMS.txt`（`verify-artifacts` 拒绝 `.dmg` / `.app` / `.pkg` / `.mpkg`；独立 `.app` / `.pkg` 不支持直接走 `verify-artifacts`，macOS 桌面产物须封装为 `.dmg` 走下方 `verify-dmg`，或由 CI / `external-deploy` 签名分发）。
   - 按项目交付形态拉起实机环境：
     - **macOS 桌面端（`.dmg` / Tauri 2 双轨零污染 / Electron / 原生）**：生产构建严禁开启测试插件；若本地产出 `.dmg`，执行 `scripts/release-preflight.sh verify-dmg vX.Y.Z <path/to/app.dmg>`（静默挂载核验 `Info.plist` 版本号、签名状态与 `Gate R6` 二进制零测试后门污染，将 `.app` 提取至 `.wt-meta/release-qa/vX.Y.Z/staged-app/`；注意默认放行 `unsigned_or_adhoc_warning` 仅用于本地实机 QA，绝不证明该包具备 Developer ID 签名、Apple 公证、系统扩展或 Universal 双架构，也不会生成可对外分发的 `SHA256SUMS.txt`）。若为已接入 `isolated-test` + `tauri-plugin-wdio-webdriver` 的 **Tauri 2** 应用，按 `05-release-and-versioning.md` 第四节在构建受测二进制时通过 Tauri CLI 编译期 `--config '{"identifier":"<prod.id>.verify.<tag_slug>"}'`（或 `TAURI_CONFIG`）烘焙独立 Bundle ID（防 `tauri-plugin-single-instance` `/tmp/{id}_si.sock` 冲突秒退，切勿误把 `--config` 当作已编译二进制的运行时参数），再注入独立沙箱 `HOME`（`.wt-meta/release-qa/vX.Y.Z/isolated-home`）与动态 `127.0.0.1:0` `TAURI_WEBDRIVER_PORT` 拉起同一 `HEAD` SHA 的受测进程并轮询 `/status` 就绪；其余桌面应用直接拉起提取出的真实 `.app`。
     - **Web / 全栈应用**：以 Production 模式在 `.wt-meta/env.sh` 隔离端口 `$PORT` 启动生产产物与真实本地 DB/容器。
     - **纯 Go / API 服务**：启动编译出的生产二进制并完成健康探活；**纯 CLI / 脚本仓库**：在干净的 `mktemp -d` 沙箱目录按真实安装形态调用。

4. **四维完备性「一图一测」执行与独立无状态多模态验图**：
   - 补全 `.wt-meta/release-qa/vX.Y.Z/matrix.json`（设置 `tested_sha` 为当前 `HEAD` SHA）：必须覆盖 **全部 `S01..` 黄金主链路** + **100% 映射 `scope.json` 中的每一个 `changed_prod_files`（零孤儿改动文件）**。
   - 像真实用户一样逐项实机运行并留存证据至 `.wt-meta/release-qa/vX.Y.Z/evidence/`：
     - **Tauri 2 首选（进程内零抢焦点、免 macOS TCC 录屏权限）**：通过 `isolated-test` + `tauri-plugin-wdio-webdriver` 的 W3C WebDriver 端点（或仓库内置的鉴权 Trace Proxy + `mcp-tauri-automation` / 只读日志证据 MCP）在进程内驱动真实 DOM 交互、调用 `POST /session/:id/refresh`（或重启受测实例重连同一 `isolated-home`）验证状态持久化，并调用 `GET /session/:id/screenshot`（或 `/element/:id/screenshot`）从 `WKWebView` 内存直接导出渲染 PNG 截图（全程不移动物理鼠标、不弹窗索要 macOS 录屏权限），同时汇总前端错误计数与 Rust 结构化 JSONL `app_log` / `stderr` `panic` 计数写入 `telemetry`；**未接入该插件的存量原生 macOS / 旧版 Tauri 兜底**使用 macOS 无障碍树 + 窗口级静默捕获（`osascript` + `screencapture -x -o -l <CGWindowID>` 或 `Peekaboo` CLI/MCP）；**Web 应用**优先使用 `/ce-dogfood` 或 `/ce-test-browser`；**Electron** 使用 Playwright `_electron` / CDP；**后端/CLI** 落盘真实请求响应/终端快照回执 JSON。
     - **每项 `PASS` 必须具备**：① `primary_evidence`（UI 类必为真实 `.png` 截图）；② `persistence_evidence`（UI/有状态接口必须在**硬刷新页面、重启 `.app` 窗口或重查数据库后**采集独立持久化证据，严禁与主截图共用同一文件）；③ `boundary_check`（至少 1 次空值/非法输入边界验证不崩溃）；④ `telemetry` 零报错记录（`console_errors`、`uncaught_exceptions`、`unexpected_5xx`、`process_panics` 全为 `0`）。内部功能一律禁止跳过（仅真实第三方扫码/短信/硬件外设可按白名单申报 `SKIP_EXTERNAL` 并附拦截前截图与自动化契约测试）。
   - 取证与遥测采集完毕后，先优雅关闭受测 `.app` / WebDriver 会话 / 临时验证服务进程并卸载临时挂载的 `.dmg`（避免后台进程在只读盲审期间继续刷写运行时状态），再依次运行硬门禁与独立无状态多模态验图：
     `scripts/release-preflight.sh verify-evidence vX.Y.Z && scripts/release-preflight.sh judge vX.Y.Z`（退出码 `3` 直接重试 `judge`；`judge` 仅按 P0/P1 发版 QA 边界审验、自动桥接 `local-peer-review.sh APPROVED` 状态与共享 `minor-ledger.md` 并将 `NON_BLOCKING_MINORS (P2/P3)` 归档台账，且第 2/3 轮自动封账核销防移动球门）。

5. **最多 3 轮带独立封账代码评审的自动修 Bug 自愈闭环**：
   - 若实机测试、`verify-evidence` 或 `judge` 发现缺陷（且未触发退出码 `42`）：
     1. 定位根因，在 `release/vX.Y.Z` 分支编写修复代码并**强制补写一条覆盖该缺陷的自动化回归测试**（若本次封版捕获了非平凡疑难缺陷需沉淀经验，须在 `git commit` 提审 `r1` 前调用 `/ce-compound mode:headless` 并执行根受保护文件防污守卫，严禁触碰 `AGENTS.md` / `CONCEPTS.md`），`git commit` 提交；
     2. **封版修 Bug 严禁免审（遵循补测零请示与获批后增量收敛）**：确认受测应用与临时验证服务已停止后，立即运行 `scripts/local-peer-review.sh r1`（上一提交已 `APPROVED` 时自动以 `OLD_APPROVED_SHA..HEAD` 增量封账复审免翻旧账；遇退出码 `1` 静默独立 commit 跑 `r2` 及收敛态 `r3`，严禁因补单测中途弹窗请示或擅自 `reset`；仅触发退出码 `42` 时停机等人类在 Orca 裁决）；
     3. 代码获 `APPROVED` 后，依次重跑 `init-matrix`、`record-build`（macOS `.dmg` 重跑 `verify-dmg`，非 DMG `local-explicit` 产物重跑 `verify-artifacts`）重打最新真包，更新 `tested_sha` 并重采 `matrix.json` 中**全部验收项**（含本次修复新增涉及的生产文件与全部黄金主干，确保每份证据时间戳均晚于最新 `build.json` 的 `build_epoch`）的实机截图/回执证据，再跑 `verify-evidence` 与 `judge`（连续满 3 轮未愈或触发 `ISOMORPHIC_STOP_LOSS` / `ARCH_CONTRACT_CONFLICT` 返回退出码 `42` 时，若开启过 `--freeze-main` 先核对归属后执行 `[[ "$(gh variable get RELEASE_FREEZE_TAG 2>/dev/null || true)" == "vX.Y.Z" ]] && gh variable delete RELEASE_FREEZE_TAG 2>/dev/null || true` 解锁主干，同时自动点亮 Orca 未读圆点并停机保留现场；若人类明确拍板收口，可执行 `scripts/release-preflight.sh continue-sealed vX.Y.Z --human-approved --decision "<裁决>"`（或 `--decision-file <路径>`）持久化裁决并解锁同 `HEAD` 封账复核，严禁 Agent 未经人类授权私自调用 `continue-sealed` 或 `reset`）。

6. **受控分支感知打标（`trunk-first` vs `adaptive`）、按分发策略协同发布（建单与资产发布解耦）与 Orca 看板归档**：
   - **6A · 锁定 `TAG_TARGET_SHA`（自动适配 `TAG_POLICY=trunk-first` 受控主干打标门禁与常规双路径）**：
     执行 `git fetch origin --tags` 读取最新远端主干 `LATEST_TRUNK_SHA="$(git rev-parse origin/<主干>)"`、`CANDIDATE_SHA="$(git rev-parse HEAD)"`，以及 `scope.json` 中的 `FREEZE_SHA`、`NOTES_START_TAG`、`TAG_POLICY`、`CI_CREATES_RELEASE`、`ASSET_PUBLISHER` 与 `LOCAL_ASSET_UPLOAD_ALLOWED`：
     - **发版 PR 标签安全自检**：提交发版 PR 前核查 `git diff --name-only "$FREEZE_SHA" "$CANDIDATE_SHA"` 原则上不得包含 `Gate 1` 受保护路径；仅当尚未解耦的存量仓库被既有单测强制要求同步根 `AGENTS.md` 内的纯版本号行（经 `git diff "$FREEZE_SHA" "$CANDIDATE_SHA" -- AGENTS.md` 确认仅改动版本号字面量）时，方可同时附加 `--label "allow-governance-edit"`。
     - **路径 A0（无清单仓库且零代码修改，`CANDIDATE_SHA == FREEZE_SHA`）**：无需提 PR（注意此时尚未推送 `origin/release/vX.Y.Z`，若 6B 未进入正式分发完成终态，6C 会显式补推并校验 `origin/release/vX.Y.Z` 锚点；若 `TAG_POLICY == trunk-first`，先确认 `"$FREEZE_SHA"` 上的 `ci.yml` push 工作流已跑绿），令 `TAG_TARGET_SHA="$FREEZE_SHA"`、`NEED_FORWARD_SYNC=0`。
     - **路径 A1（`LATEST_TRUNK_SHA == FREEZE_SHA` 且 `CANDIDATE_SHA != FREEZE_SHA`，或 `TAG_POLICY == trunk-first` 强制受控分支先合入再打标）**：
       - **若 `TAG_POLICY == trunk-first`（仓库配有 `verify-release-ci.*` 等受控分支 CI 证据校验，严禁走路径 B 直接对 `release/vX.Y.Z` 推 Tag！）且期间主干已前进（`LATEST_TRUNK_SHA != FREEZE_SHA`）**：若主干新提交可纳入本版，先 `git rebase "origin/<主干>"` 并删除 `scope.json` 重跑第 2–4 步（重新 `init-matrix`、`record-build`、刷新新 `HEAD` 实机截图证据、`verify-evidence` 与 `judge`，确保截图时间戳与新 `HEAD` 构建印章严格自洽）；若主干已合入下个大版本不可混入的特性，则保持本地分支仍检出在 `release/vX.Y.Z` 不变，直接将候选提交推送/合入远端受控维护分支 `git push origin HEAD:refs/heads/release/X.Y`（满足 `^release/[0-9]+\.[0-9]+$`），等待该受控分支 `ci.yml` push 全绿后执行 `git fetch origin`、校验 `git diff --quiet HEAD "origin/release/X.Y"`，令 `TAG_TARGET_SHA="$(git rev-parse origin/release/X.Y)"`、`NEED_FORWARD_SYNC=1`（6C 再将修复与版本号回流主干），跳过下方主干 PR 步骤直接进入 6B 打标。
       - 推送 `git push -u origin release/vX.Y.Z`，创建正式 PR（标题 `chore(release): vX.Y.Z`，按 `git diff --name-only "origin/<主干>...HEAD"` 精确填妥 `Declared File Bounds`，添加标签 `release-train`，若仅含版本号与发版文档变更（无封版期代码修复）则加 `skip-release-notes`），绑定 Orca `--pr <PR纯数字号>`，待 `governance-and-verify` 及仓库全部必过 PR 检查（含发版文档覆盖检查）绿灯后执行 `gh pr merge <PR号> --squash`（保持当前 Workspace 本地 `HEAD` 不切回主干且暂不删除远端 `release/vX.Y.Z`，切勿传 `--delete-branch`；若仓库开启 `delete_branch_on_merge=true` 在合入后自动清理了远端 `release/vX.Y.Z`，6C 会在未完成正式分发时自动补推恢复远端 `release/vX.Y.Z` 锚点，仅在正式分发确凿完成后保持远端清理）；合并成功后 `git fetch origin`、校验 `git diff --quiet HEAD "origin/<主干>"` 确认字节树 100% 一致，**若 `TAG_POLICY == trunk-first` 还须轮询确认合入后 `origin/<主干>` 最新提交上的 `ci.yml` push 工作流跑绿**，随后令 `TAG_TARGET_SHA="$(git rev-parse origin/<主干>)"`、`NEED_FORWARD_SYNC=0`（仅在 `TAG_POLICY == adaptive` 且 `gh pr merge` 因最后一秒其他 Workspace 插队被拒止时，方可执行 `gh pr close <PR号> 2>/dev/null || true` 转入路径 B）。
     - **路径 B（仅限 `TAG_POLICY == adaptive` 且主干已有并行新功能合入，`LATEST_TRUNK_SHA != FREEZE_SHA` 且 `CANDIDATE_SHA != FREEZE_SHA`）**：**绝不先合入主干再打标，也绝不在挂包转正前切分支覆盖本地构建产物**！先 `git push -u origin release/vX.Y.Z` 将纯净候选提交锚定至远端，令 `TAG_TARGET_SHA="$CANDIDATE_SHA"`、`NEED_FORWARD_SYNC=1`，立即进入 6B 完成打标与挂包发布。
   - **6B · 单枚推送 Annotated Tag + 先判发布策略再执行 Release 协同（严格分离「谁创建 Release」与「谁发布资产」）**：
     1. 若 `vX.Y.Z` 含预发布后缀（`-rc.` / `-alpha.` / `-beta.`）则设 `PRERELEASE_FLAG="--prerelease"`，否则设为空；执行 `git tag -a vX.Y.Z "$TAG_TARGET_SHA" -m "Release vX.Y.Z"` 并单枚推送 `git push origin "refs/tags/vX.Y.Z"`。
     2. **执行确定性发布决策门禁**：先运行 `scripts/release-preflight.sh publish-plan vX.Y.Z`，同时核对项目仓库文档/专属发版规范中的发布方声明（**优先尊重项目指定的发布方；凡 `LOCAL_ASSET_UPLOAD_ALLOWED != true` 或 `ALLOW_ASSET_WRITE != true` 时一律严禁上传、补传或覆盖任何资产！** **先判阻断再改元数据**：凡 `QA_APPROVED_FRESH != true`、`REMOTE_PROBE_STATUS` 为 `probe_error` / `offline`、`REMOTE_ASSET_STATE == ci_failed`、`REMOTE_RUN_STATUS == failed`，或 `DISTRIBUTION_STATUS` 命中任何 `blocked_*`、`ci_distribution_failed`、`remote_assets_present_readonly`、`ci_creates_release_no_local_upload`，必须**立即终止一切 `gh release` 创建、上传、转正与 `--prerelease` 元数据修改命令**，严禁对已阻断或构建失败的 Release 执行 `gh release edit --prerelease=...`！注意：任何“待分发 / 远端失败 / 阻塞”仅停止后续 Release 发布动作，**绝不中断 6C 的路径 B 主干回流与 `RELEASE_FREEZE_TAG` 解锁清理**）：
        - **模式 A（`ASSET_PUBLISHER == external-deploy`，独立部署仓负责签名、公证、校验清单与分发）**：**无论 `CI_CREATES_RELEASE` 为 `true` 或 `false`，业务仓对 GitHub Release 资产的写操作恒为 0**——只提交源码/版本改动、实机验收、双语发布说明与 Tag；**严禁**上传本地产物、**严禁**补传 `SHA256SUMS.txt`、**严禁** `--clobber` 覆盖已有资产、**严禁**从本机执行 `gh release edit --draft=false` 转正二进制 Release、**严禁**把 `.wt-meta/release-qa/vX.Y.Z/RELEASE_VERIFICATION.md` 等内部 QA 报告写入公开 Release 正文！若 `CI_CREATES_RELEASE == true`，先盯紧本仓 Tag 建单工作流（`if gh run watch <run-id> --exit-status; then RUN_STATUS=succeeded; else RUN_STATUS=failed; fi`，未完成则为 `pending`）并显式带状态重跑 `scripts/release-preflight.sh publish-plan vX.Y.Z --remote-run-status "$RUN_STATUS"`，仅当 `QA_APPROVED_FRESH == true`、`REMOTE_ASSET_STATE != ci_failed`、`REMOTE_RUN_STATUS != failed` 且 `DISTRIBUTION_STATUS` 为 `distributed_by_external` 或 `pending_external_distribution`（非 `blocked_*`）时，若 `PRERELEASE_FIX_REQUIRED == true` 方可执行 `gh release edit vX.Y.Z --prerelease="${EXPECTED_PRERELEASE}"` 并再次运行 `publish-plan` 确认 `PRERELEASE_FIX_REQUIRED == false`；仅当 `ALLOW_TEXT_ONLY_RELEASE_OR_DRAFT == true`（即 `QA_APPROVED_FRESH == true`、`CI_CREATES_RELEASE == false`、远端尚无 Release 且无运行中或失败的关联工作流）时，允许使用仓库自身的发布说明文案创建无附件草稿或纯文本说明（带 `--verify-tag ${PRERELEASE_FLAG}`，绝不挂本地包）；若远端正式资产尚未到达或外部构建失败，报告 `pending_external_distribution`（待外部部署方分发）并按项目交接规范输出固定版本 Tag 与完整提交 SHA，然后继续执行 6C（保留 `release/vX.Y.Z` Workspace 供后续复验）；若远端正式资产已挂载，仅允许按需下载做只读复验（`scripts/release-preflight.sh verify-dmg vX.Y.Z <远端签名.dmg> --remote-official`），绝不回传或覆盖任何文件。
        - **模式 B（`ASSET_PUBLISHER == ci-workflow`，本仓 Tag CI 工作流负责构建与上传正式资产）**：**严禁抢跑 `gh release create` 或从本机上传/补传本地产物与 `SHA256SUMS.txt`**！先通过 `gh run list` 与 `if gh run watch <run-id> --exit-status; then RUN_STATUS=succeeded; else RUN_STATUS=failed; fi` 盯紧本仓 Tag 工作流终态，再显式传参重跑 `scripts/release-preflight.sh publish-plan vX.Y.Z --remote-run-status "$RUN_STATUS"` 核查结果：若 `REMOTE_ASSET_STATE == ci_failed`、`REMOTE_RUN_STATUS == failed` 或命中 `ci_distribution_failed` / `blocked_*` 立即停止一切 `gh release` 操作；仅当 `QA_APPROVED_FRESH == true`、`REMOTE_ASSET_STATE != ci_failed`、`DISTRIBUTION_STATUS` 为 `distributed_by_ci` 或 `pending_ci_distribution` 且 `PRERELEASE_FIX_REQUIRED == true` 时，执行 `gh release edit vX.Y.Z --prerelease="${EXPECTED_PRERELEASE}"` 并重跑 `publish-plan` 确认清零；若 CI 失败或资产尚未到位，报告 `ci_distribution_failed` / `pending_ci_distribution` 并停止后续发布动作（严禁回退上传本地未签名验收包），随后仍须完成 6C 的主干回流与 `RELEASE_FREEZE_TAG` 解锁（保留 `release/vX.Y.Z` Workspace 便于排查重试）；待远端正式资产挂载齐备后，按需执行只读 `verify-dmg --remote-official` 核验即可，绝不补传校验文件。
        - **模式 C（`ASSET_PUBLISHER == unspecified`，未明确声明允许本地分发——安全默认禁传）**：严禁上传本地产物或从本机转正含二进制的草稿，报告 `pending_distribution_policy_unspecified`，提示项目维护者通过 `DEFAULT_RELEASE_ASSET_PUBLISHER` 明确指定 `external-deploy`、`ci-workflow`、`source-only` 或 `local-explicit`（仅当 `ALLOW_TEXT_ONLY_RELEASE_OR_DRAFT == true` 时最多允许创建无附件发布说明草稿，严禁对 `remote_assets_present_readonly` 或 `blocked_*` 状态修改远端 Release），并继续执行 6C 清理。
        - **模式 D（`ASSET_PUBLISHER == source-only`，纯源码/仅文本发布）**：零二进制上传；若 `CI_CREATES_RELEASE == true`，先执行 `if gh run watch <run-id> --exit-status; then RUN_STATUS=succeeded; else RUN_STATUS=failed; fi` 盯紧本仓 Tag 工作流完成并带状态重跑 `scripts/release-preflight.sh publish-plan vX.Y.Z --remote-run-status "$RUN_STATUS"`，**先判状态再改标记**：若 `DISTRIBUTION_STATUS` 为 `blocked_source_only_has_remote_assets`、`ci_distribution_failed`、`pending_ci_source_only_release` 或任何 `blocked_*`，立即终止一切 `gh release` 修改并在 6C 保留发版分支（严禁对误挂二进制附件的受阻 Release 执行 `--prerelease=false` 转正！）；**仅当 `DISTRIBUTION_STATUS == ci_source_only_published` 且 `QA_APPROVED_FRESH == true`** 时，若 `PRERELEASE_FIX_REQUIRED == true` 方可执行 `gh release edit vX.Y.Z --prerelease="${EXPECTED_PRERELEASE}"` 并重跑 `publish-plan` 确认 `PRERELEASE_FIX_REQUIRED == false`。若 `CI_CREATES_RELEASE == false`：遇 `blocked_source_only_has_remote_assets` / `blocked_remote_run_failed` / `pending_remote_workflow` / `blocked_*` 同样立即停止；仅当 `DISTRIBUTION_STATUS == source_only_already_published`、`QA_APPROVED_FRESH == true` 且 `PRERELEASE_FIX_REQUIRED == true` 时执行 `gh release edit vX.Y.Z --prerelease="${EXPECTED_PRERELEASE}"` 并重跑 `publish-plan` 确认清零；当 `publish-plan` 返回 `ALLOW_LOCAL_PUBLISH_RELEASE == true`（`DISTRIBUTION_STATUS == ready_for_source_only_release`，远端无二进制附件）时，若 `REMOTE_RELEASE_EXISTS == false` 则使用仓库发布说明（或 `--generate-notes ${NOTES_START_TAG:+--notes-start-tag "$NOTES_START_TAG"}`，带 `--verify-tag ${PRERELEASE_FLAG}`，严禁粘贴内部 QA 报告）创建并公开无附件 Release，若 `REMOTE_RELEASE_EXISTS == true` 且为无附件草稿则直接修正预发布标记并执行 `gh release edit vX.Y.Z --draft=false` 公开。
        - **模式 E（`ASSET_PUBLISHER == local-explicit`，项目显式授权本机受控分发）**：若此前尚未在当前 `HEAD` 执行过产物核验（或构建产物在 `judge` 后重新生成），先对 macOS `.dmg` 执行 `verify-dmg` 或对非 DMG 产物执行 `scripts/release-preflight.sh verify-artifacts vX.Y.Z <file...>`，随后运行 `scripts/release-preflight.sh status vX.Y.Z` 检查准出印章（若晚到的产物核验刷新清单导致 `QA_APPROVED_SEAL` 失效、输出 `RELEASE_QA_STATUS=PENDING`，必须先重跑 `scripts/release-preflight.sh verify-evidence vX.Y.Z && scripts/release-preflight.sh judge vX.Y.Z` 重新签发准出印章），**再重跑 `scripts/release-preflight.sh publish-plan vX.Y.Z` 刷新发布计划**；仅当最新 `publish-plan` 返回 `ALLOW_ASSET_WRITE == true`（`CI_CREATES_RELEASE == false`、远端状态已确认且无冲突正式资产、本地产物磁盘摘要与签名核验一致）时：若 `REMOTE_RELEASE_EXISTS == false`，执行 `gh release create vX.Y.Z --verify-tag --target "$TAG_TARGET_SHA" --draft ${PRERELEASE_FLAG} --generate-notes ${NOTES_START_TAG:+--notes-start-tag "$NOTES_START_TAG"} --title "vX.Y.Z"`（或 `--notes-file <仓库正式发布说明>`，严禁贴内部 QA 报告），上传已严格校验的本地产物与干净 `SHA256SUMS.txt` 后执行 `gh release edit vX.Y.Z --draft=false`（预发布加 `--latest=false`）正式公开；若 `REMOTE_RELEASE_EXISTS == true` 且 `REMOTE_RELEASE_IS_DRAFT == true`（重试续传空草稿），跳过 `gh release create` 直接向现有草稿上传已严格校验的本地产物与干净 `SHA256SUMS.txt`（若 `PRERELEASE_FIX_REQUIRED == true` 同步加 `--prerelease="${EXPECTED_PRERELEASE}"`）并执行 `gh release edit vX.Y.Z --draft=false` 正式公开（默认禁止 `--clobber` 覆盖远端已有资产或改写已公开非草稿 Release）。
   - **6C · 路径 B 主干前向回流同步与按分发态更新 Orca 看板**：
     - 若 `NEED_FORWARD_SYNC=1`：基于最新 `origin/<主干>` 切出 `git checkout -B chore/sync-release-vX.Y.Z "origin/<主干>"`，执行 `git cherry-pick -x --no-merges --empty=drop "${FREEZE_SHA}..${CANDIDATE_SHA}"` 将封版期 Bug 修复、回归测试与最新版本号回流主干，按 `git diff --name-only "origin/<主干>...HEAD"` 填妥 `Declared File Bounds` 并挂 `--label "release-train" --label "skip-release-notes"` 提正式 PR，通过 `/ce-babysit-pr #<PR号> mode:pipeline` + `gh pr merge <PR号> --squash` 合入主干（若 cherry-pick 遇同文件代码冲突，提单挂 `escalate:human` 标签并点亮 Orca `--unread` 呼叫人类处理，绝不静默丢弃修复）；合入后立即执行 `git push origin --delete chore/sync-release-vX.Y.Z 2>/dev/null || true` **并无条件执行 `git checkout release/vX.Y.Z` 切回原发版分支**（确保无论后续归档 Workspace 还是保留现场复验，当前检出分支始终精确锚定在 `release/vX.Y.Z`）。随后对 `NEED_FORWARD_SYNC=1` 与 `NEED_FORWARD_SYNC=0` 统一按 6B 分发终态收尾远端 `release/vX.Y.Z`：仅当 `QA_APPROVED_FRESH == true`、`PRERELEASE_FIX_REQUIRED == false` 已确认且正式分发已确凿完成（`distributed_by_external`、`distributed_by_ci`、`ci_source_only_published`、`source_only_already_published`，或 `ready_for_source_only_release` / `ready_for_local_distribution` 已成功转正公开）时，单独执行 `git push origin --delete release/vX.Y.Z 2>/dev/null || true`；凡处于任何待分发 / 远端草稿未转正 / 远端失败 / 只读未授权 / 预发布误标未清零 / 阻塞状态（`pending_*` / `ci_distribution_failed` / `remote_assets_present_readonly` / `ci_creates_release_no_local_upload` / `blocked_*` 或 `PRERELEASE_FIX_REQUIRED == true`），一律保留本地与远端 `release/vX.Y.Z` 分支，并显式校验 `[[ "$(git ls-remote --heads origin refs/heads/release/vX.Y.Z | awk '{print $1}')" == "$CANDIDATE_SHA" ]]`——若远端 `release/vX.Y.Z` 缺失或不一致（如路径 A0 / 路径 A1 受控维护分支 `release/X.Y` 未推过该分支，或仓库 `delete_branch_on_merge=true` 在 PR 合入后自动删除了远端头分支），立即执行 `git push origin "${CANDIDATE_SHA}:refs/heads/release/vX.Y.Z"` 补推锚定并再次用 `git ls-remote` 核实，确保后续排查重试或 `verify-dmg --remote-official` 只读复验始终持有远端与本地候选分支锚点。
     - 若开启了 `--freeze-main` 则务必先核对归属再执行 `[[ "$(gh variable get RELEASE_FREEZE_TAG 2>/dev/null || true)" == "vX.Y.Z" ]] && gh variable delete RELEASE_FREEZE_TAG` 解锁主干。调用 Orca CLI（Linux `orca-ide`，macOS `orca`）按 6B 分发状态收尾 Workspace：若正式分发已完成，执行 `<orca_bin> worktree set --worktree active --workspace-status completed --comment "vX.Y.Z 已完成四维实机验收并正式发布 Release" --unread --json` 并提示用户在 Orca 归档销毁该瞬态 Workspace；若处于待分发 / 远端失败 / 阻塞状态，则**保留 `release/vX.Y.Z` Workspace 处于发版分支且不标记 `completed`、不提示归档销毁**，执行 `<orca_bin> worktree set --worktree active --workspace-status in-review --comment "vX.Y.Z 主干回流与校验已完成，当前分发状态：<DISTRIBUTION_STATUS>（保留 Workspace 待分发或只读复验）" --unread --json` 并输出固定 Tag/SHA 交接与后续指引。
~~~~

#### 3.4 生成封账型评审宪章 `REVIEW.md`

~~~~markdown
# REVIEW.md — 独立无状态对抗代码评审宪章（Orca 舰队分层契约深审、封账滚动合入与实机发版版 v2.4）

所有代码评审与发版多模态验图必须由**独立无状态只读评审子进程**（默认 `PEER_REVIEW_MODE=self` 同端全新无状态子进程零偏见盲审，或 `PEER_REVIEW_MODE=cross` 跨模型家族异构交叉评审 `Generator != Reviewer / Judge`；严禁 `off` 关闭评审）在只读权限下执行。忽略锁文件与自动生成物，严格执行以下封账单调收敛铁律：

## 一、 P0–P3 严重度分级、Minor 台账与封账单调收敛协议（严禁多轮拉锯与移动球门）
1. **P0 / P1 唯一阻断线（严禁为 P2 / P3 / nitpick 改代码或重跑 CI）**：
   - **P0（Critical · 必拦）**：可复现崩溃/空指针/越界/数据丢失损坏、可利用鉴权绕过/注入/密钥泄露、越界修改禁改路径、**堆叠栈单层先独立合入主干会导致编译失败或现有功能损坏**。
   - **P1（Important · 必拦）**：正常路径核心状态机或业务逻辑错误、并发竞态/死锁/事务漏回滚、重构破坏外部可观测行为等价、违反脊柱契约红线、**静默删减/缩水或将已批复计划（需求指北针 `plan-state.json`）中承诺的可执行代码/脚本/CI 交付项降级为纯文档建议**、或核心逻辑变更缺失自动化测试（含删改弱化既有断言、布尔/可空开关缺失反向分支测试）。
   - **P2 / P3（Minor / Nit · 严禁阻断，统一记台账攒批清理）**：变量/函数命名偏好、函数拆分审美、注释措辞、假想未来扩展性、已被类型系统/错误出口/调用方兜底的防御性冗余、非热路径微优化、Linter 已覆盖的格式细节，以及显式标注为 `defense-in-depth` 非授权边界的边角料一律**禁止**阻断。本地评审统一输出至 `=== NON_BLOCKING_MINORS (P2/P3) ===` 由 `local-peer-review.sh` 自动加锁去重归档到 **Git 公共目录未跟踪持久台账 `<git-common-dir>/yh-workflow/minor-ledger.md`**（跨 Worktree 回收不丢失且与 `.wt-meta` 只读指纹完全隔离）；云端 PR Review（`ce-babysit-pr` / `ce-resolve-pr-feedback`）遵循本宪章覆盖规则：**对 P2/P3 与 nitpick 一律记入台账（`<git-common-dir>/yh-workflow/minor-ledger.md` 或仓库滚动 GitHub Issue `[Ledger] Minor Review Backlog`）、回复 `Deferred to minor backlog (non-blocking P2/P3)` 并直接 resolve，严禁为此提交 commit/push 触发重跑 CI**，攒满 15–20 条后单开 1 个 `chore/minor-cleanup` PR 集中清理。
2. **安全 / 正则 / 启发式规则 2 轮同构架构止损与非安全边界防泛化门槛（Anti-Whack-a-Mole）**：
   - **禁止用 ad-hoc 正则或行扫描解析可执行语言（Bash/SQL/HTML/JS/Shell 路径）来充当授权边界**；
   - **非安全边界防泛化 P1 门槛**：对于**非安全授权边界的便利工具、脚手架、热升级器或配置辅助脚本**，只要正常主流输入工作完备且对异常/未支持输入具备无损保留或 fail-closed 安全兜底，极罕见人工合成语法边角料（如显式 YAML 复杂键 `? key`、跨步锚点复用、非常规嵌套组合等真实工程极少出现的构造）**严禁标为 P0/P1 阻断或要求泛化重写**，一律降级归入 `NON_BLOCKING_MINORS (P2/P3)` 台账；
   - 同一函数/模块连续 **2 轮**出现同构绕过或正则边角料时，`R2` 必须输出 `ESCALATION_REASON: ISOMORPHIC_STOP_LOSS` 触发 `exit 42` 并点亮 Orca 未读提醒立即终止打地鼠修补，只允许二选一：① 改用闭式机制（白名单枚举 / AST 或真实解析器 / 模板 SHA-256 校验 / OS 沙箱权限隔离 / 显式人工确认）；② 若真实安全边界已由上游权限/预览确认/可逆操作兜底，在代码注释与文档显式声明 `defense-in-depth`（非授权边界），后续同构边角料强制降级为 P2/P3 记台账。
   - 所有 P0/P1 安全修复必须在本地定向单测 + 增量复审收敛后再单次 push，严禁在远端 PR 上修一行推一次反复重跑完整 CI。
3. **第 1 轮一次性封账（`R1` Sealed Ledger：常规代码上限 5 条，脊柱契约深审上限 8 条）**：
   - 初审针对本层相对于父分支的净增量（`parent..HEAD`）一次性列出不超过 5 条 `[B1]..[B5]` P0/P1 阻断项（**脊柱契约深审模式上限为 8 条**：蓝图态 `[C1]..[C8]`、代码态 `[B1]..[B8]`），写明精确文件位置、触发缺陷机制与最小修复及单测标准，并在 `VERDICT` 前一行输出 `BLOCKER_COUNT: <N>`。
4. **第 2 轮增量核销与单调收敛判别（`R2` Delta Verification & Monotonic Gate）**：
   - 次轮复审**仅允许检视 `PRE_FIX_SHA..HEAD` 的修复增量补丁与第 1 轮封账账单**：逐项标明 `- [Bi]: RESOLVED` 或 `- [Bi]: UNRESOLVED`，并在 `VERDICT` 前输出 `UNRESOLVED_COUNT`、`NEW_REGRESSIONS` 与 `ESCALATION_REASON`（`NONE`、`ARCH_CONTRACT_CONFLICT` 或 `ISOMORPHIC_STOP_LOSS`）。
   - **严禁在第 2 轮对第 1 轮未报错的未改动代码追加新挑刺！** 若账单呈单调收敛（残余数下降，或单一条目已提交实质代码仅剩局部边界/测试收口且零新增回归）且 `ESCALATION_REASON == NONE`，自动静默解锁 `R3` 收口（不点亮 Orca 未读提醒）；若发散、纯申诉驳回、触及公共契约冲突或触发 `ISOMORPHIC_STOP_LOSS`，立即触发退出码 `42` 熔断交人类通过 Orca **Annotate AI Diff** 30 秒拍板。
5. **第 3 轮封账尾项终审收口与人类裁决透传（`R3` Final Sealed Tail Verification）**：
   - **所有在 `R2` 中已判定 `RESOLVED` 的条目永久销号免追诉，严禁翻案重审！** `R3` 仅核查 `R2` 残留尾项及收口补丁本身是否闭环，严禁在终审阶段新发明超出真实工程常见输入范围的合成边角料来阻断收口；若 `R3` 仍未通过，立即触发退出码 `42` 硬熔断并点亮 Orca `--unread` 交人类拍板（人类指示继续修补或收窄/降级范围时使用 `continue-sealed --human-approved --decision "<人类裁决>"`，脚本会将该权威裁决持久写入 `human-decisions.md` 并注入后续无状态评审 Prompt，强制评审员服从人类边界且无需无意义空提交即可重审）。

## 二、 专项必查红线
1. **范围与混装检查**：严禁越出 `Declared File Bounds` 修改无关业务目录（随当前单同车新增/更新的常规 `docs/solutions/**/*.md` 疑难经验沉淀属合法伴生文档，仅核查其未泄露真实凭据且与代码修复一致，不得判为越界混装；但严禁常规业务 PR 修改根 `AGENTS.md` / `CLAUDE.md` / `REVIEW.md` 或新建根 `CONCEPTS.md`）；严禁在业务 PR 中混入大面积格式化或目录搬迁。
2. **Bug Fix（含封版自愈修复）先红后绿校验**：必须包含稳定复现原缺陷的回归单测（撤销本次业务修复代码该单测必败），且解决根因而非吞掉异常。
3. **Refactor 100% 行为等价差分审计**：空值/默认值、异常类型/错误码、事件与异步时序、事务边界及数值精度必须 100% 外部等价（发现历史老 Bug 仅保留原行为并加 `TODO` 注释）；表征测试文件必须零修改、零删除、零改名禁用；`git mv` 必须与逻辑修改拆为先后两个独立 PR。
4. **测试驱动插件生产零污染红线**：桌面端/服务端实机自动化测试钩子（如 `tauri-plugin-wdio-webdriver`、`TAURI_WEBDRIVER_PORT` 或 Mock Auth）必须严格置于 `optional = true` 与非默认 Feature（如 `#[cfg(feature = "isolated-test")]`）条件编译隔离之下，严禁混入 `default` features 或正式发布包。
5. **`contract-spine` 与 `Wave 0 / Wave 1` 脊柱契约六维深审红线（严禁空壳接口免测放水）**：
   凡评审跨模块契约蓝图（`contract-spec`）或共享契约/Schema/Migration/IPC 代码 PR（`contract-r1` 或命中契约路径自动升档），**严禁因“仅含接口定义 / `TODO(stub)` 无运行时崩溃”而轻率放行**，必须逐项严审以下 6 条地基红线（任一缺失均按 P0/P1 打回）：
   - **① 多 Worktree 物理正交与防合并冲突接缝**：各并行子域实现文件与注册机制必须物理隔离，严禁让多个子域同时高频修改同一个中心巨型 `enum`、`match` 分发器或中心路由表而未预留模块化分片接缝；
   - **② 业务不变量与双态开关强类型收口（Parse, Don't Validate）**：前缀剥离、ID 格式规范化、单位/时区/精度、三态空值（未传 / `null` / 空串）及状态机跃迁必须在契约层收口为唯一强类型（Newtype）或单一受控解析入口，严禁把“裸原始类型 + 布尔配置开关”裸露给下游多处重复手写分支；
   - **③ 前后向线级兼容与 Expand-Contract 演进**：跨进程/前后端序列化命名（`camelCase` / `snake_case`）、缺省值（如 `serde(default)`）、未知枚举变体兜底必须向后兼容；DB Migration 严禁无默认值直接加 `NOT NULL` 列或执行锁表破坏性删改；
   - **④ 错误模型、幂等、取消超时与并发所有权**：显式区分可重试瞬态错误与不可重试终态错误码，写操作定义跨边界幂等键或乐观锁版本号（`revision` / CAS），明确异步取消与锁持有边界（禁跨 I/O 持锁）；
   - **⑤ 契约黄金单测硬门槛（废除“纯接口免测”）**：任何非纯文档的契约代码 PR **必须自带可运行的序列化往返黄金快照单测、旧版缺省报文反序列化兼容单测、契约强类型正反双态单测或 Migration 实跑校验**（且严禁用 `#[ignore]` / `.skip` 空壳糊弄）；
   - **⑥ 未完成能力零外泄围栏**：所有 `TODO(stub)` 桩代码与未完入口必须严密收束在默认 `false` 的 Feature Flag 围栏内，确保主干随时可安全封版。
~~~~

#### 3.5 生成 `docs/agent-playbooks/` 下的 5 份战术手册与 `docs/solutions/.gitkeep`

创建 `docs/solutions/.gitkeep` 空文件，并落盘以下 5 份按需加载手册：

1. **`docs/agent-playbooks/01-daily-feature-and-bugfix.md`**：

~~~~markdown
# 01 · Orca 舰队常规并行功能与分级 Bug 修复 SOP

## 一、 常规多 Workspace 并行 Feature（契约先行 + 一句话自动合入）
1. **Step 0 脊柱契约先行（薄契约先入干 + 六维深审 + 契约黄金单测）**：多 Orca Workspace 并行开发同一特性的不同切面时，先独立提交 1 个薄 `contract-spine` PR（50–150 行，冻结共享接口/强类型不变量/DB 表结构 + 默认关闭的 Feature Flag + **序列化往返与缺省兼容黄金单测**，并在 `.contract-paths` 登记共享契约目录），本地跑通 `scripts/local-peer-review.sh contract-r1` 六维契约深审，挂载 `--label "contract-spine"` 并走 `posture:stack-ready` 由人类终审确认后先合入主干（严禁把多层契约与大段业务实现混叠进同一条 4–5 层长栈或普通 `feat` 栈静默合入）。
2. **Step 1 Orca 新建 Workspace 与一句话启动**：点击 `New Workspace` 创建本地或远程 SSH 工作树，直接输入业务需求（或 `/ship-stack <需求>`），自动跑完 `local-peer-review.sh plan` 微审、双态单测自检 TDD 与 `r1/r2(/r3)` 零请示本地封账收敛。
3. **Step 2 小步实时推云端绿灯自动合入（单栈 ≤ 5 层，严禁攒巨栈）**：单层需求直接 `gh pr create` + `/ce-babysit-pr #<PR号> mode:pipeline` 盯绿后 `gh pr merge --squash` 立即入主干；紧耦合多层需求（`2–5` 层，推荐 `2–3` 层）每写完一小批即刻 `gh stack submit --auto --open` + `gh stack bottom` + `/ce-babysit-pr #<栈底PR> posture:stack-land mode:pipeline` 落袋后再基于新主干开下一批，在 Orca 归档 Workspace。落地门禁期间 P2/P3 一律记台账不推新 commit。

## 二、 Bug Fix 原 Workspace 续修规范与三级分流（Red-Test First）
1. **四步铁律**（Superpowers `systematic-debugging`）：定位根因 → 先写红灯复现单测 → 最小修复变绿 → 零顺手重构。
2. **已合入旧 Workspace 原地续修规范**：若前序 PR / Stack 已全部 `--squash` 合入主干后发现新 Bug 且想复用原 Workspace 目录（免重建缓存），**严禁继续在已合入的旧分支名上续写**（会触发 squash 分叉、旧 `plan-state.json` 对账串台与 `sticky.env` 粘滞），必须先执行 `gh stack unstack --local 2>/dev/null || true && git fetch origin && git checkout -b fix/<bug-slug> origin/<主干>` 切出干净新分支，再按常规单 PR 或微栈流程推进。
3. **三级通道**：P0 紧急止血（`< 30 行`，声明 `quick fix, skip brainstorming`，经验沉淀直接封账前跑 `/ce-compound mode:headless` 配防污守卫同车带入 `docs/solutions/` 或并入紧随其后的加固 PR，严禁合入后为改 `AGENTS.md` 单开文档 PR）；常规缺陷（`< 100 行`，免写 Plan 直接红灯复现 + `local-peer-review.sh r1` + 单 PR 自动合入）；跨模块缺陷（拆为人工确认契约补丁 PR + 自动合入业务修复 PR）。
~~~~

2. **`docs/agent-playbooks/02-large-module-waves.md`**：

~~~~markdown
# 02 · 几千至上万行大型新模块：四波次推进与 Orca 全自动滚动排水规范

## 一、 四波次（Wave 0–3）舰队推进流
1. **Wave 0 · 架构蓝图与脊柱契约封账深审（严禁用 30s 微审替代）**：编写 `docs/specs/<module>/design.md` 划分 2–3 个目录互斥的子域、强类型不变量、错误/幂等模型与契约测试清单，运行 **`scripts/local-peer-review.sh contract-spec docs/specs/<module>/design.md`**（自动挂载 `docs/PROJECT_CONTEXT.md` 与存量接口上下文；有待修项则修订后跑 `contract-spec-r2` 销号拿 `SPEC_APPROVED` 印章），再交人类审定。
2. **Wave 1 · 行走骨架、契约黄金单测与可编译 Stub 先行（200–400 行入主干）**：一次性提交目录骨架、跨子域强类型接口、DB Migration、关闭态 Feature Flag、带 `TODO(stub)` 标记的可编译 Stub 类及**序列化往返/缺省兼容黄金单测与 Migration 校验测试**；运行 **`scripts/local-peer-review.sh contract-r1`** 完成六维契约深审，挂 `--label "contract-spine"` 走 `posture:stack-ready` 由人类确认合入（`TODO(stub)` 未拔除前发版 `release-preflight.sh` 自动拦截防半截特性外泄）。
3. **Wave 2 · 子域并行 × 小波次实时入干（严禁本地攒出 15–45 层巨栈！推荐挂载 Orca SSH Remote Worktrees）**：每个子域新建一个 Orca Workspace，直接输入 `/ship-stack 实现 <子域名>（遵循 docs/specs/<module>/design.md）`，采用**流式小波次落袋**（每完成 1–3 层、硬上限 5 层即刻 `gh stack submit --auto --open` + `--pr <栈底PR号>` 看板挂载 + `posture:stack-land mode:pipeline` 滚入 `main` 后再开下一波；或对特性开关隔离的全新独立 Crate/子域在本地逐模块评审后按架构子域合并为 3–6 个里程碑 PR 挂 `allow-large-pr`，避免切成数十个串行重型 CI 碎片）。
4. **Wave 3 · 拔桩联调与开闸**：单开联调 Workspace 替换 `TODO(stub)`、跑通 E2E 测试，最后提独立配置微单开启 Feature Flag。

## 二、 防崩盘护栏
1. **20 行向后兼容插队契约补丁**：中途缺接口字段单提 `< 20 行` 向后兼容（带默认值/可选语义 + 序列化兼容单测）的 `contract-spine` PR，跑通 `contract-r1` 并挂 `contract-spine` 标签经人类确认先入主干，各栈 `gh stack sync` 同步。
2. **每 2 层重置编码上下文**：编码阶段每写完 2 层执行 `/clear` 清空长上下文。
~~~~

3. **`docs/agent-playbooks/03-large-refactoring.md`**：

~~~~markdown
# 03 · 几千至上万行存量模块重构：五步先扩后缩演进规范

## 一、 五阶段不断流重构流水线
1. **阶段 0 · 表征测试锁定（0 行重构）**：补齐 Characterization Tests 合入主干，固化现有全部边界输入输出。
2. **阶段 1 · 抽象接缝/适配桥**：100–200 行小 PR 植入兼容转发层，100% 流量仍走旧核。
3. **阶段 2 · 并行新核与影子双跑**：多 Orca Workspace 并行实现新核并通过 `posture:stack-land mode:pipeline` 滚动合入主干，开启异步影子双跑比对直至差异归零。
4. **阶段 3 · 调用点迁移**：80% 机械替换用 `ast-grep` / `jscodeshift` 单提 `mechanical-codemod` PR；20% 复杂语义按互斥目录派多 Workspace 并行迁移。
5. **阶段 4 · 切流与整包清理**：100% 切流稳定后提纯删除 PR 移除旧实现与兼容桥。

## 二、 重构四条铁律
1. **严禁重构与改业务/修老 Bug 同单**：外部行为必须 100% 等价，发现历史老 Bug 仅保留原行为并加 `TODO` 注释。
2. **存量测试 CI 只读锁**：`refactor-pure` / `refactor` PR 严禁修改、删除或重命名禁用既有测试文件（CI Gate 3 硬拦截）。
3. **`git mv` 与逻辑修改拆单**：纯重命名/移目录单提第 1 个 PR（含测试目录时人工核准加 `allow-test-edit` 标签），合入后再改内部代码。
4. **本地封账等价审计**：`local-peer-review.sh r1` 严格按 `REVIEW.md` 核对空值、异常、时序、事务与精度。
~~~~

4. **`docs/agent-playbooks/04-pr-governance-and-rework.md`**：

~~~~markdown
# 04 · 左移封账单调收敛、Orca 批注裁决与 `posture:stack-land` 滚动合入 SOP

## 一、 四道防线与全自动级联排水机制
1. **Gate 0 · 分层前置审查与需求指北针封存（单域自主 `plan` 封账 vs 跨模块 `contract-spec` 六维深审）**：常规单域任务先在 `<plan.md>` 写明用户需求指北针与可执行落地项，由 Agent 自主运行 `scripts/local-peer-review.sh plan <plan.md>` 交对端模型交叉评审（无需打扰人类审方案），获批后原子封存至 `plan-state.json` 并在后续 `r1` 自动挂载执行 Plan-to-Diff P1 强制对账（`>= 30` 行非锁文件变更禁止无计划或借 `reset` 绕过）；跨 Workspace 架构蓝图（`docs/specs/<module>/design.md`）强制跑 `scripts/local-peer-review.sh contract-spec <design.md>` 拿 `SPEC_APPROVED` 印章。
2. **默认 1-PR 做完即合优先 + 微栈滚动排水**：能独立编译测试的增量默认按 **单 PR 做完即推即合**（`/ce-babysit-pr #<PR> mode:pipeline` 盯绿即 `gh pr merge <PR> --squash`），再拉最新主干开下一个 PR；仅不可拆分的强耦合依赖采用 `2–3` 层微栈（硬上限 `<= 5` 层）走 `posture:stack-land` 滚入。
2. **Gate 1 · 本地无状态封账单调收敛（常规 5 条 vs 脊柱契约六维深审 8 条，自动同步 Orca 卡片）**：常规层跑 `local-peer-review.sh r1 <父分支>`，脊柱契约层跑 `contract-r1`（或触碰契约路径自动升档并强验序列化黄金单测），需修复则独立 commit（同提交绑定回归单测）后跑 `r2`；若账单单调收敛剩局部边界或单测尾项，自动静默进入封账态 `r3` 免重置收口（不误亮未读圆点，补单测与确定性修复全程零请示；CLI 限流退出码 `3` 免扣轮次）；仅在发散死锁、纯申诉驳回、契约冲突或 `r3` 满轮未过返回码 `42` 时，Orca 侧边栏点亮未读圆点，人类直接在 Orca Diff 界面用 **Annotate AI Diff** 一句话拍板（授权续修用 `continue-sealed --human-approved`，严禁 Agent 擅自调用或 `reset`）。
3. **Gate 2 · 云端 `Gate 4b` 契约防夹带与双挡位自动排水**：严禁在 Orca `Automations` 重复开启每次 Push 的云端全量审单；契约变更由 CI `Gate 4b` 强验 `contract-spine` 标签并以 `posture:stack-ready` 停绿灯交人类拍板；常规业务变更自动排水：`>= 2` 层受管栈通过 `gh stack submit --auto --open` + `gh stack bottom` + `gh stack view --json` 核实编号并快照合并前实时远端 OID（`scripts/local-peer-review.sh post-merge-sync-check --snapshot-baseline .wt-meta/pre-merge-oids.json`）后启动 `/ce-babysit-pr #<栈底PR> posture:stack-land mode:pipeline`，每层栈底绿灯后执行显式指定目标且**不带 `#`** 的 `gh stack merge <栈底PR纯数字号> --yes --squash`（严禁无参调用或带 `#` 导致误合整栈；若与栈编号重号则用 `gh pr merge <栈底PR纯数字号> --squash`）；**合后先跑 `scripts/local-peer-review.sh post-merge-sync-check --pre-merge-baseline .wt-meta/pre-merge-oids.json --align-local`**：若服务端已自动级联更新上层（`needsRebase == false`、`local_oid == pre_merge_oid` 且 `local_tree == remote_tree`），通过原子 CAS 引用事务安全对齐非快进本地分支并**跳过 `gh stack sync`**（避免改写 SHA 重推打断刚启动的 CI），仅在 `run_stack_sync` 时执行 `gh stack sync`，逐层滚入 `main` 且末层落袋后再跑一次 `gh stack sync --prune`；单层独立 PR 由 `/ce-babysit-pr #<PR> mode:pipeline` 盯绿后执行 `gh pr merge <PR纯数字号> --squash`。
4. **Gate 3 · 防雪崩急停**：遇 CI 门禁红灯无法自愈或并行冲突时服务端物理拒止合入，挂起 `escalate:human` 标签通知人类。

## 二、 堆叠 PR 的三级 CI 分层与防雪崩规范（并非每层都要跑全量重型 CI）
1. **双工作流解耦（元数据零重测 + 三级验证分流）**：
   - **`.github/workflows/agent-pr-gate.yml`（`governance-and-verify`，秒级 Tier-0 元数据门禁）**：监听 `pull_request: [opened, synchronize, reopened, ready_for_review, edited, labeled, unlabeled]` 与 `merge_group`，执行 `Gate 0–4b` 与 `Gate 4c` 防绕过校验；Expand 过渡期临时保留 `Gate 5` 并在远端 Ruleset 回读确认双检查生效后通过 `yh-wf.py apply --contract-gate5` 剥离。修改 PR 描述或加减标签（`gh pr edit`）仅重跑秒级元数据门禁，不触发重型构建测试！
   - **`.github/workflows/agent-pr-verify.yml`（`tiered-verify`，轻重分层验证引擎）**：仅监听 `pull_request: [opened, synchronize, reopened, ready_for_review]`、`merge_group` 与 `push: [main]`（**零** `edited`/`labeled`/`unlabeled` 触发），内置 `concurrency: cancel-in-progress: true`，严格执行单源 4 档分流：`skip`（非栈底或 Draft PR 延迟构建测试，保持 Open 兼容 `ce-babysit-pr`）< `docs-skip`（纯 Markdown/许可证文档，自动排除 `CMakeLists.txt` / `requirements.txt` / `docs/*.sh`）< `light`（常规栈底 Ready PR 默认跑快速 lint/typecheck/受影响单测）< `heavy`（触碰 `Gate 4b` 契约/CI/治理路径、携带 `full-ci` / `contract-spine` / `breaking-change` / `release-train` 标签、`merge_group` 或 `push: main` 跑全量重型套件）。
2. **项目自有重型 CI（如 `.github/workflows/ci.yml` 的全量 Rust / Playwright / Vitest）标准改造三原则**：
   - **仅响应代码与就绪事件**：`on: pull_request: types: [opened, synchronize, reopened, ready_for_review]` + `merge_group:`（**严禁**监听 `edited` / `labeled` / `unlabeled`，防止修改 PR 描述或加标签反复重跑重型 CI 或用 `skipped` 覆盖红灯）；
   - **栈底门控 + 路径分流**：重型测试 job 统一加 `if: github.event_name != 'pull_request' || (github.base_ref == github.event.repository.default_branch && !github.event.pull_request.draft)`，并按改动目录拆分 `rust` / `frontend` / `contracts` 分流（纯后端改动跳过前端 E2E/Vitest/tsc，纯前端改动跳过后端全量编译单测，跨界契约全跑），末置单一 `ci-gate` 汇总 job；
   - **中间层合并取消冗余 `push: main`**：`push` 触发的重型工作流配置 `concurrency: { group: ci-push-${{ github.ref }}, cancel-in-progress: true }`，连续滚栈时自动取消中间层冗余跑测，只保留最终状态跑绿；支持 GitHub Merge Queue 的仓库优先启用批量 `merge_group` 合并。
3. **Minor 台账集中清理、2 轮止损与人类裁决透传**：PR 落地门禁期间严禁为 P2/P3 / nitpick 提交修复或重跑 CI，统一自动加锁归档至 Git 公共目录持久台账 `<git-common-dir>/yh-workflow/minor-ledger.md`（跨 Worktree 回收保留且与 `.wt-meta` 指纹隔离，查看 `scripts/local-peer-review.sh minors`）或仓库 `[Ledger] Minor Review Backlog` Issue，攒批后单开 `chore/minor-cleanup` PR 清账；同类安全/正则启发式规则连续 2 轮同构打回即触发 `ISOMORPHIC_STOP_LOSS` 硬熔断，非安全边界便利工具的极罕见人工合成语法边角料在已有安全兜底时严禁判 P1 阻断；人类通过 `continue-sealed --human-approved --decision "<裁决>"` 拍板收窄范围或降级 P2 后，裁决自动持久化并注入下一轮无状态评审 Prompt 强制生效。
~~~~

5. **`docs/agent-playbooks/05-release-and-versioning.md`**：

~~~~markdown
# 05 · Orca 舰队瞬态快照封版、四维完备性实机「一图一测」与策略解耦发布 SOP

## 一、 封版隔离原则：锁 `FREEZE_SHA` 不锁 `main`，发完即归档
1. **统一基于最新 `origin/<主干>` 拉起外部发版 Workspace**：每次发版先同步远端并确保基于最新 `origin/<主干>` 创建 `release/vX.Y.Z` 独立 Workspace（`init-matrix` 首次运行会自动拦截落后于远端主干的过期本地分支）。日常无需锁死 `main`，其他 Workspace 照常合入下一版新功能，物理隔绝未测代码窜入当前安装包（特殊重大版本可传 `--freeze-main` 临时开启 `RELEASE_FREEZE_TAG` 软门禁）。
2. **先对齐全量多清单版本号再打真包**：`scripts/release-preflight.sh sync-version vX.Y.Z` 自动原子对齐 `package.json`（及 `package-lock.json` 双根版本字段）、`Cargo.toml`（独立虚拟 Workspace 版本自动免误伤跳过）与 `Cargo.lock` 本地包版本、`src-tauri/Cargo.toml`、`tauri.conf.json` 及携带版本号的多区域变体配置 `tauri.*.conf.json`、`pyproject.toml`（纯 Go/脚本无清单仓库自动走 `tag_only` 模式），确保编译出的 `.dmg` `Info.plist` 与二进制内嵌版本号 100% 匹配目标 Tag。

## 二、 四维完备性「一图一测」硬门禁（缺一不可）
1. **SemVer 分层增量基线与零孤儿文件追溯（`refs/tags/` 全引用消歧）**：`docs/GOLDEN_JOURNEYS.md` 常驻 `S01..` 黄金主干必测；预发布版（`-alpha`/`-beta`/`-rc`）自动锚定上一任意有效标签为 `DIFF_BASE_TAG`（仅追溯净增量生产文件），跨多轮 RC 晋升正式版自动启用 `rc_promoted_delta`（实机增量锚定同序列最近 `-rc.N`、Release Notes 与 `Gate R2` 残桩扫描仍覆盖 `LAST_STABLE_TAG..HEAD` 全周期，亦支持 `--full-since-stable` 或 `--base-tag`），确保 `DIFF_BASE_TAG..HEAD` 零孤儿改动文件。
2. **纵向持久化重载与边界验证**：UI 与有状态功能除主交互截图外，必须在硬刷新页面、重启 `.app` 或回读数据库后采集独立的 `persistence_evidence`，并记录至少 1 项空值/非法输入 `boundary_check`。
3. **图像像素熵与零报错遥测**：`verify-evidence` 纯标准库校验 PNG 尺寸、压缩信息熵（拦截纯白/纯黑空壳图）、跨功能 SHA-256 去重、时间戳晚于 `record-build`，且 `console_errors / uncaught_exceptions / unexpected_5xx / process_panics` 全为 `0`。
4. **独立无状态多模态裁判终审、防漂移封账与 3 轮自愈**：`judge` 自动拉起独立无状态多模态裁判（默认 `self` 同端子进程，可选 `cross` 异构验图）按 P0/P1 QA 边界看图核验，自动桥接 `local-peer-review.sh APPROVED` 与共享 `<git-common-dir>/yh-workflow/minor-ledger.md` 并将 `NON_BLOCKING_MINORS (P2/P3)` 自动入账，第 2/3 轮锁定上一轮清单封账核销；发现 P0/P1 缺陷则在 `release/vX.Y.Z` 内补回归测试修 Bug、跑通增量 `local-peer-review.sh r1/r2(/r3)` 后重打真包复测（满 3 轮或触发 `ISOMORPHIC_STOP_LOSS` 返回码 `42` 并点亮 Orca 未读提醒，人类拍板后可通过 `continue-sealed --human-approved --decision` 持久化裁决并续审）。

## 三、 受控分支感知打标（`trunk-first` vs `adaptive`）与建单/资产发布方解耦协同
- **`TAG_POLICY=trunk-first`（配有 `verify-release-ci.*` 等受控主干/维护分支 CI 校验的仓库）**：**严禁对 `release/vX.Y.Z` 直接推 Tag**；常规与预发布一律经 `release-train` PR 先合入主干（或 `release/X.Y` 维护分支）并等待受控分支 `ci.yml` push 全绿后再打 Annotated Tag。
- **`TAG_POLICY=adaptive`（通用仓库）**：主干未漂移时先合入主干再打标；主干已进下一版新功能时直接对实机泡通的 `release/vX.Y.Z` 打标，随后自动提 `release-train` + `skip-release-notes` 回流 PR。
- **建单与资产发布方严格解耦**：单枚推送 `git push origin refs/tags/vX.Y.Z` 后先运行 `scripts/release-preflight.sh publish-plan vX.Y.Z`，将 `CI_CREATES_RELEASE`（谁创建 Release）与 `ASSET_PUBLISHER`（谁签发并发布二进制资产）分开判断，**未显式配置 `local-explicit` 时一律禁止从本机上传、补传、覆盖资产或从本机转正二进制 Release**：
  - `external-deploy`：无论 `CI_CREATES_RELEASE` 为 `true` 或 `false`，业务仓只提交源码、验收、双语发布说明和 Tag（允许无附件文案或草稿，严禁上传、补传 `SHA256SUMS.txt`、覆盖、本机转正或把 QA 报告写入公开正文），远端缺包时报告待外部部署方分发；
  - `ci-workflow`：等待本仓 Tag CI 跑绿并保障预发布标记，严禁本机补传或回退上传本地未签名包；
  - `source-only`：仅发布无附件文本说明；
  - `local-explicit`：仅在项目显式授权且产物通过严格商业验签（非 `unsigned_or_adhoc_warning`）、远端无冲突资产时，使用仓库发布说明建 `--draft` 挂包并 `--draft=false` 公开，随后在 Orca 标记 `completed`。

## 四、 Tauri 2 桌面端零抢焦点、免 TCC 权限实机「一图一测」标准底座（`isolated-test` + `tauri-plugin-wdio-webdriver`）

针对 Tauri 2 桌面应用，**严禁在正式发布包中残留测试后门，也无需依赖易抢占鼠标焦点且触发 macOS「屏幕录制 / 辅助功能」TCC 授权弹窗的系统级截屏**，标准采用以下**编译期双轨隔离 + 进程内 W3C WebDriver 内存导出截图与双端 JSONL 遥测**方案：

1. **编译期物理隔离（生产 `.dmg` 0 字节污染，`verify-dmg` `Gate R6` 二进制自动验毒）**：
   在 `src-tauri/Cargo.toml` 中将 `tauri-plugin-wdio-webdriver` 声明为 `optional = true`（该插件 `permissions/default.toml` 为空，不授予前端任何额外 Tauri IPC 权限，亦无需开启 `withGlobalTauri`），仅挂入非默认的 `isolated-test` feature：
   ```toml
   [dependencies]
   tauri = { version = "2", features = ["image-png"] }
   tauri-plugin-single-instance = "2"
   tauri-plugin-wdio-webdriver = { version = "1.5.1", optional = true }

   [features]
   default = []
   isolated-test = ["dep:tauri-plugin-wdio-webdriver"]
   ```
   - **生产真包轨道**：`RELEASE_BUILD_CMD`（如 `pnpm tauri build --bundles dmg`）**绝不启用** `isolated-test`，`verify-dmg` 会自动扫描 `Contents/MacOS/*` 二进制，一旦检出 `TAURI_WEBDRIVER_PORT` 或 `tauri_plugin_wdio_webdriver` 符号即触发 `Gate R6` 硬阻断。
   - **实机验图轨道（严格后置，防覆盖裸二进制）**：**必须先完成纯净生产打包与 `verify-dmg` 哈希封存**，随后再针对同一 `HEAD` SHA 执行 `pnpm tauri build --no-bundle --features isolated-test --config '{"identifier":"<prod.id>.verify.<tag_slug>"}'` 编译挂载生产前端静态产物的受测二进制（严禁用 `dev` 模式 HMR 顶替，且严禁将后编译的 `target/release/<bin>` 裸二进制当作生产发布物上传），完成全套交互与截图取证。

2. **Rust 侧显式动态端口注入与 Fail-Closed 门禁（禁用默认固定 `4445` 端口防多 Worktree 串线）**：
   在 `src-tauri/src/verify_webdriver.rs`（仅 `#[cfg(feature = "isolated-test")]` 编译）中强制从环境变量 `TAURI_WEBDRIVER_PORT` 解析 `1..=65535` 端口并调用 `init_with_port(port)`，缺失或非法时直接报错退出，**绝不回退**插件默认 `4445` 端口：
   ```rust
   #[cfg(feature = "isolated-test")]
   pub fn register<R: tauri::Runtime>(app: &mut tauri::App<R>) -> Result<(), Box<dyn std::error::Error>> {
       let raw = std::env::var(tauri_plugin_wdio_webdriver::PORT_ENV_VAR)
           .map_err(|_| "isolated-test requires explicit TAURI_WEBDRIVER_PORT")?;
       let port: u16 = raw.trim().parse()
           .map_err(|_| format!("invalid TAURI_WEBDRIVER_PORT: {raw}"))?;
       if port == 0 {
           return Err("TAURI_WEBDRIVER_PORT must be in 1..=65535".into());
       }
       app.plugin(tauri_plugin_wdio_webdriver::init_with_port(port))?;
       Ok(())
   }
   ```

3. **运行时三隔离启动协议（防 `single-instance` 秒退与宿主机真实数据污染）**：
   - **动态回环端口预留与 `/status` 探活**：启动前先在 `127.0.0.1:0` 绑定临时端口获取空闲端口号传入 `TAURI_WEBDRIVER_PORT`，拉起受测进程后轮询 `GET http://127.0.0.1:<port>/status` 直至返回 JSON `value.ready === true`。
   - **编译期动态覆写 `identifier` 破解单实例锁**：Tauri 2 的 `tauri::generate_context!()` 在**编译期**将 `identifier` 静态烘焙进二进制（已编译产物运行时不解析 `--config` 参数），且 `tauri-plugin-single-instance` 在 macOS 上通过 `/tmp/{identifier}_si.sock` 判重——若宿主机正开着正式版 App，同 ID 受测进程会静默退出 `0`；因此编译受测二进制时必须通过 Tauri CLI `--config '{"identifier":"<prod.id>.verify.<tag_slug>"}'`（或编译环境变量 `TAURI_CONFIG`）注入独立 Bundle ID。
   - **沙箱 `HOME` 与测试钥匙串隔离**：将受测进程 `HOME` 指向 `.wt-meta/release-qa/vX.Y.Z/isolated-home`（隔离本地 SQLite/配置目录），系统 Keychain 访问在 `isolated-test` 下自动切换独立测试 service 前缀。

4. **进程内免权限截图、硬刷新持久化、双端 JSONL 遥测与可选鉴权 MCP 封装**：
   - **零抢焦点截图与持久化取证**：通过 W3C WebDriver 标准端点驱动真实 DOM 点击与输入，调用 `POST /session/:id/refresh`（或重启受测进程重连同一 `isolated-home`）验证状态持久化，并调用 `GET /session/:id/screenshot`（或 `/session/:id/element/:eid/screenshot`）直接从进程内 `WKWebView` 渲染缓冲区导出 PNG 落盘至 `.wt-meta/release-qa/vX.Y.Z/evidence/*.png`——**后台静默执行、不移动物理鼠标、不弹窗索要 macOS 录屏权限**。
   - **前后端双端遥测归零**：通过 `/session/:id/execute/sync` 读取前端注入的 `console.error` / `uncaught_exceptions` 计数器，同时解析受测实例写入 `isolated-home` 的 Rust 结构化 JSONL `app_log`（统计 `ERROR` 条数）与进程 `stderr` `panic` 计数，如实填入 `matrix.json` 的 `telemetry`。
   - **可选本地鉴权 Trace Proxy + 双 MCP 进阶封装**：大型 Tauri 项目可在随机 `127.0.0.1:0` 端口前置一层白名单 W3C Trace Proxy（校验 `0600` 连接文件中的随机 Token + `timingSafeEqual`，自动记录 `trace.jsonl`），向上挂载受控版 `mcp-tauri-automation`（禁用不受控 `launch_app` 与 `execute_tauri_command`，锁定 `screenshotDir`）与只读日志证据 MCP（`read_backend_log` / `get_trace` / `get_scenario_evidence`），供编码与验图 Agent 直接以结构化 MCP 工具走查取证。

5. **远端独立商业签名与部署仓协同（`ASSET_PUBLISHER=external-deploy`，Apple `.p12` 私钥零本地落地）**：
   若团队将 Apple Developer `.p12` 证书、Apple 公证凭据、系统扩展打包或 Universal 双架构构建隔离在独立部署仓流水线中：
   - **业务仓边界**：配置 `DEFAULT_RELEASE_ASSET_PUBLISHER="external-deploy"`（升级时由 `yh-wf.py apply` 自动保留不回退）；本地第 3 步先用无私钥本地构建 + `isolated-test` 完成全套四维实机验收（`verify-dmg` 默认以本地 QA 角色记录到 `LOCAL_QA_SHA256SUMS.txt`，不生成可对外分发的 `SHA256SUMS.txt`）；第 6 步仅提交源码/版本变更、双语发布说明并推送固定版本 Annotated Tag（保留现有实机门禁、预发布标识校验与路径 B 回流流程），对 GitHub Release 附件的写操作严格为 0（禁止上传、补传、覆盖、从本机 `--draft=false` 转正或把 `RELEASE_VERIFICATION.md` 贴入公开正文）。
   - **独立部署仓边界**：由部署方按业务仓交接的固定版本 Tag 与完整提交 SHA 执行正式签名、Apple 公证与校验清单生成，并将同一份正式安装包与校验文件发布至官网与 GitHub Release。若远端正式资产尚未到位或构建失败，业务仓仅报告待外部分发；正式资产发布后，业务仓可按需下载到本地临时目录执行只读复验 `scripts/release-preflight.sh verify-dmg vX.Y.Z <signed.dmg> --remote-official`（强制严格证书验签 + `Gate R6` 二进制验毒，仅记入本地审计文件 `REMOTE_VERIFIED_SHA256SUMS.txt`，绝不回传覆盖远端 Release 资产）。
~~~~

### 阶段 4：由 Initializer Agent 全自动装配 CI 门禁、Release 配置、创建标签、提基建 PR 与双 Ruleset 锁仓

#### 4.1 生成 `.github/PULL_REQUEST_TEMPLATE.md`、`.github/release.yml` 与 `.github/CODEOWNERS`

生成 `.github/PULL_REQUEST_TEMPLATE.md`：

~~~~markdown
## 变更摘要（首行使用祈使句简述核心目的）


## 变更分类与左移评审凭证
- 关联 Issue / Spec 路径：Closes #
- 变更类型（保留唯一适用项）：`feat`
  <!-- 可选值: feat | bugfix | refactor-pure | contract-spine | mechanical-codemod | hotfix | release -->
- 编码模型与本地封账评审模型：`<!-- 默认 self 同端无状态盲审，或 cross 异构配对（R1/R2/R3 Approved） -->`

## 声明修改边界（Declared File Bounds）
```text
# 取消下方注释并列出本 PR 允许修改的目录或精确文件路径（每行一个）：
# src/orders/
# tests/orders/
```

## 本地左移封账与滚动合入自检清单
- [ ] 核心手写业务逻辑新增在 250 行以内（受开关隔离新子域上限 400 行），且本层单独合入主干可正常编译并通过全量测试
- [ ] 已在本地通过 `scripts/local-peer-review.sh` 本地封账评审（`APPROVED` 快照 SHA）：`________`
- [ ] 若为 `bugfix`：已包含稳定复现原缺陷的回归测试（撤销修复代码该测试必败）
- [ ] 若为 `refactor-pure`：外部可观测行为 100% 等价，且未修改、重命名或删除既有测试文件
- [ ] 若为 `contract-spine`（或触碰共享 Schema / Migration / Proto / OpenAPI / Tauri IPC 权限）：已通过 `contract-r1` 六维契约深审、补齐序列化往返与缺省兼容黄金单测，并挂载 `contract-spine` 标签走 `posture:stack-ready` 交人类拍板
~~~~

生成 `.github/release.yml`（自动过滤治理、回流同步与机器人 PR，按破坏性变更 / 新特性 / 修复结构化生成 Release Notes）：

```yaml
# .github/release.yml — GitHub 官方自动生成 Release Notes 分组与去噪配置
changelog:
  exclude:
    labels:
      - allow-governance-edit
      - skip-release-notes
      - mechanical-codemod
    authors:
      - dependabot
      - dependabot[bot]
  categories:
    - title: "Breaking Changes"
      labels:
        - breaking-change
        - contract-spine
    - title: "New Features"
      labels:
        - feat
        - enhancement
    - title: "Bug Fixes"
      labels:
        - bugfix
        - fix
        - hotfix
        - release-train
    - title: "Other Improvements"
      labels:
        - "*"
```

若尚无 `.github/CODEOWNERS`（或幂等追加治理与发版保护项），填入仓库所有者 GitHub 用户名：

```text
/.github/                         @<填入仓库所有者GitHub用户名>
/orca.yaml                        @<填入仓库所有者GitHub用户名>
/.worktreeinclude                 @<填入仓库所有者GitHub用户名>
/.contract-paths                  @<填入仓库所有者GitHub用户名>
/.agents/skills/ship-stack/       @<填入仓库所有者GitHub用户名>
/.agents/skills/ship-release/     @<填入仓库所有者GitHub用户名>
/.claude/commands/ship-stack.md   @<填入仓库所有者GitHub用户名>
/.claude/commands/ship-release.md @<填入仓库所有者GitHub用户名>
/AGENTS.md                        @<填入仓库所有者GitHub用户名>
/CLAUDE.md                        @<填入仓库所有者GitHub用户名>
/REVIEW.md                        @<填入仓库所有者GitHub用户名>
/CONCEPTS.md                      @<填入仓库所有者GitHub用户名>
/scripts/local-peer-review.sh     @<填入仓库所有者GitHub用户名>
/scripts/release-preflight.sh     @<填入仓库所有者GitHub用户名>
```

#### 4.2 生成 `.github/workflows/agent-pr-gate.yml`（老项目与原 CI 并存，不删改原 CI）

```yaml
name: Agent PR Governance Gate

on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review, edited, labeled, unlabeled]
  merge_group:

concurrency:
  group: agent-pr-gate-${{ github.event_name }}-${{ github.event.pull_request.number || github.ref }}
  cancel-in-progress: true

permissions:
  contents: read
  pull-requests: read
  actions: read

jobs:
  governance-and-verify:
    name: governance-and-verify
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository with full history for merge-base diffing
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Resolve True Merge-Base and Head SHAs
        id: shas
        env:
          EVENT_NAME: ${{ github.event_name }}
          BASE_REF: ${{ github.base_ref }}
          DEFAULT_BRANCH: ${{ github.event.repository.default_branch }}
          PR_DRAFT: ${{ github.event.pull_request.draft }}
          PR_BASE: ${{ github.event.pull_request.base.sha }}
          PR_HEAD: ${{ github.event.pull_request.head.sha }}
          MG_BASE: ${{ github.event.merge_group.base_sha }}
          MG_HEAD: ${{ github.event.merge_group.head_sha }}
        run: |
          if [[ "$EVENT_NAME" == "pull_request" ]]; then
            if ! git cat-file -e "${PR_BASE}^{commit}" 2>/dev/null; then
              git fetch origin "$PR_BASE" --quiet 2>/dev/null || git fetch origin "$BASE_REF" --quiet || true
            fi
            if ! git cat-file -e "${PR_HEAD}^{commit}" 2>/dev/null; then
              git fetch origin "$PR_HEAD" --quiet 2>/dev/null || true
            fi
            if git cat-file -e "${PR_BASE}^{commit}" 2>/dev/null; then
              BASE_CANDIDATE="$PR_BASE"
            else
              git fetch origin "$BASE_REF" --quiet || true
              BASE_CANDIDATE="origin/${BASE_REF}"
            fi
            MBASE="$(git merge-base "$BASE_CANDIDATE" "$PR_HEAD" 2>/dev/null || git rev-parse "$BASE_CANDIDATE")"
            echo "base=${MBASE}" >> "$GITHUB_OUTPUT"
            echo "head=${PR_HEAD}" >> "$GITHUB_OUTPUT"
            if [[ "$BASE_REF" == "$DEFAULT_BRANCH" && "$PR_DRAFT" != "true" ]]; then
              echo "run_gate5=true" >> "$GITHUB_OUTPUT"
            else
              echo "run_gate5=false" >> "$GITHUB_OUTPUT"
              echo "::notice::Stack/Draft CI 分层放行：非栈底 PR (base=${BASE_REF} != ${DEFAULT_BRANCH}) 或 Draft PR (draft=${PR_DRAFT}) 仅执行秒级 Gate 0-4b 元数据门禁，跳过 Gate 5 构建测试直至成为栈底 Ready PR。"
            fi
          else
            if ! git cat-file -e "${MG_BASE}^{commit}" 2>/dev/null; then
              git fetch origin "$MG_BASE" --quiet 2>/dev/null || true
            fi
            if ! git cat-file -e "${MG_HEAD}^{commit}" 2>/dev/null; then
              git fetch origin "$MG_HEAD" --quiet 2>/dev/null || true
            fi
            echo "base=${MG_BASE}" >> "$GITHUB_OUTPUT"
            echo "head=${MG_HEAD}" >> "$GITHUB_OUTPUT"
            echo "run_gate5=true" >> "$GITHUB_OUTPUT"
          fi

      - name: Gate 0 — Optional Release Freeze Soft Lock (Active Only When RELEASE_FREEZE_TAG Is Set)
        if: github.event_name == 'pull_request'
        env:
          FREEZE_TAG: ${{ vars.RELEASE_FREEZE_TAG }}
          BASE_REF: ${{ github.base_ref }}
          DEFAULT_BRANCH: ${{ github.event.repository.default_branch }}
          PR_LABELS: ${{ toJson(github.event.pull_request.labels.*.name) }}
        run: |
          if [[ -n "$FREEZE_TAG" ]] && [[ "$BASE_REF" == "$DEFAULT_BRANCH" ]]; then
            if ! grep -Eq '"(release-train|allow-governance-edit)"' <<< "$PR_LABELS"; then
              echo "::error::主干当前处于显式封版软锁定期 (${FREEZE_TAG})，仅放行携带 release-train 或 allow-governance-edit 标签的发版修复/回流 PR！封版完成后将自动解锁。"
              exit 1
            fi
          fi

      - name: Gate 1 — Protected Governance, Orca Config, Built-in Skills and CI Guard
        if: github.event_name == 'pull_request'
        env:
          PR_LABELS: ${{ toJson(github.event.pull_request.labels.*.name) }}
          BASE_SHA: ${{ steps.shas.outputs.base }}
          HEAD_SHA: ${{ steps.shas.outputs.head }}
        run: |
          HIT_PROTECTED="$(git -c core.quotepath=false diff --no-renames --name-only "$BASE_SHA" "$HEAD_SHA" | awk '
            index($0, ".github/") == 1 { hit=1 }
            index($0, ".agents/skills/ship-stack/") == 1 { hit=1 }
            index($0, ".agents/skills/ship-release/") == 1 { hit=1 }
            $0 == ".claude/commands/ship-stack.md" { hit=1 }
            $0 == ".claude/commands/ship-release.md" { hit=1 }
            $0 == "scripts/local-peer-review.sh" { hit=1 }
            $0 == "scripts/release-preflight.sh" { hit=1 }
            $0 == "orca.yaml" { hit=1 }
            $0 == ".worktreeinclude" { hit=1 }
            $0 == ".contract-paths" { hit=1 }
            $0 == "REVIEW.md" { hit=1 }
            $0 == "AGENTS.md" { hit=1 }
            $0 == "CLAUDE.md" { hit=1 }
            $0 == "CONCEPTS.md" { hit=1 }
            END { print hit + 0 }
          ')"
          if (( HIT_PROTECTED == 1 )); then
            if ! grep -Fq '"allow-governance-edit"' <<< "$PR_LABELS"; then
              echo "::error::禁止常规 Agent PR 修改治理宪章（含 AGENTS.md / CLAUDE.md / REVIEW.md / CONCEPTS.md）、orca.yaml、内置 /ship-stack 与 /ship-release 技能、评审/发版预检脚本或 CI 工作流！确属基建维护请添加 allow-governance-edit 标签。"
              exit 1
            fi
          fi

      - name: Gate 2 — Declared File Bounds Strict Boundary Check
        if: github.event_name == 'pull_request'
        env:
          PR_LABELS: ${{ toJson(github.event.pull_request.labels.*.name) }}
          PR_BODY: ${{ github.event.pull_request.body }}
          BASE_SHA: ${{ steps.shas.outputs.base }}
          HEAD_SHA: ${{ steps.shas.outputs.head }}
        run: |
          if grep -Eq '"(allow-scope-expansion|mechanical-codemod|allow-governance-edit)"' <<< "$PR_LABELS"; then
            exit 0
          fi
          BOUNDS="$(awk '
            { gsub(/\r$/, "") }
            /Declared File Bounds/ { in_sec=1; next }
            in_sec && /^\140\140\140/ { if (in_code) exit; in_code=1; next }
            in_code && !/^[ \t]*(#|$)/ {
              sub(/[ \t]+#.*$/, "")
              gsub(/^[ \t]+|[ \t]+$/, "")
              sub(/^[-*][ \t]+/, "")
              gsub(/^\140|\140$/, "")
              gsub(/^[ \t]+|[ \t]+$/, "")
              gsub(/\\/, "/")
              sub(/^\.\//, "")
              sub(/^\//, "")
              sub(/\/\*\*?$/, "/")
              if ($0 == "") $0 = "."
              print
            }
          ' <<< "$PR_BODY")"
          if [[ -z "$BOUNDS" ]]; then
            echo "::warning::PR 描述未填写 Declared File Bounds，建议明确列出授权修改目录或文件。"
            exit 0
          fi
          while IFS= read -r bcheck; do
            if [[ "$bcheck" == "." ]] || [[ "$bcheck" =~ ^\*+/?$ ]]; then
              echo "::error::Declared File Bounds 严禁填写全局通配符 ('$bcheck')，请列出具体目录或文件路径！"
              exit 1
            fi
          done <<< "$BOUNDS"
          OUT_OF_BOUNDS=0
          while IFS= read -r file; do
            [[ -z "$file" ]] && continue
            MATCHED=0
            # 允许随业务 PR 同车新增/更新常规非符号链接的 docs/solutions/**/*.md 经验沉淀文档（兼容 UTF-8 文件名；删除、可执行文件、隐藏/横杠前缀或符号链接仍须显式授权）
            if [[ "$file" == "docs/solutions/.gitkeep" ]] || { [[ "$file" == docs/solutions/*.md ]] && [[ "$file" != *//* ]] && [[ "$file" != *\\* ]] && [[ ! "$file" =~ (^|/)[.-] ]] && [[ ! "$file" =~ [[:cntrl:]] ]]; }; then
              SOL_OK="$(git --literal-pathspecs -c core.quotepath=false ls-tree "$HEAD_SHA" -- "$file" | SOL_FILE="$file" awk -F '\t' '$2 == ENVIRON["SOL_FILE"] { split($1, a, " "); if (a[1] == "100644" && a[2] == "blob") print "1"; exit }')"
              if [[ "$SOL_OK" == "1" ]]; then
                MATCHED=1
              fi
            fi
            if (( MATCHED == 0 )); then
              while IFS= read -r bound; do
                [[ -z "$bound" ]] && continue
                NORM_DIR="${bound%/}/"
                if [[ "$file" == "$bound" ]] || [[ "$file" == "$NORM_DIR"* ]]; then
                  MATCHED=1
                  break
                fi
              done <<< "$BOUNDS"
            fi
            if (( MATCHED == 0 )); then
              echo "::error::文件越界修改: '$file' 不在 Declared File Bounds 授权范围内！"
              OUT_OF_BOUNDS=1
            fi
          done < <(git -c core.quotepath=false diff --no-renames --name-only "$BASE_SHA" "$HEAD_SHA")
          exit "$OUT_OF_BOUNDS"

      - name: Gate 3 — Refactor Test Immutability Lock (Audits Old and New Paths)
        if: github.event_name == 'pull_request'
        env:
          PR_LABELS: ${{ toJson(github.event.pull_request.labels.*.name) }}
          PR_BODY: ${{ github.event.pull_request.body }}
          BASE_SHA: ${{ steps.shas.outputs.base }}
          HEAD_SHA: ${{ steps.shas.outputs.head }}
        run: |
          IS_REFACTOR=false
          CLEAN_BODY="$(perl -0777 -pe 's/<!--.*?-->//gs' <<< "$PR_BODY")"
          if grep -qi 'refactor' <<< "$PR_LABELS"; then IS_REFACTOR=true; fi
          if grep -Eiq '(变更类型|Change[ \t]+Type|PR[ \t]+Type)[^`\n]*`?refactor(-pure)?`?' <<< "$CLEAN_BODY"; then IS_REFACTOR=true; fi
          if [[ "$IS_REFACTOR" == "true" ]] && ! grep -Fq '"allow-test-edit"' <<< "$PR_LABELS"; then
            MOD_TESTS="$(git -c core.quotepath=false diff -M --diff-filter=MDRT --name-status "$BASE_SHA" "$HEAD_SHA" | awk -F '\t' '
              function is_test(p) {
                if (p ~ /(^|\/)docs\// || p ~ /\.md$/) return 0
                return (p ~ /(^|\/)(tests?|__tests__|e2e)\// ||
                        p ~ /(^|\/)test_[^\/]+\.py$/ ||
                        p ~ /_test\.(go|py|rs)$/ ||
                        p ~ /\.(test|spec)\.[A-Za-z0-9]+$/ ||
                        p ~ /Tests?\.(java|kt|cs)$/)
              }
              is_test($2) || ($3 != "" && is_test($3)) {
                print $1 "\t" $2 ($3 != "" ? " -> " $3 : "")
              }
            ')"
            if [[ -n "$MOD_TESTS" ]]; then
              echo "::error::重构类 PR 触发【测试只读锁】！严禁修改、删除或改名禁用既有测试文件。确需调整请人工审核后添加 allow-test-edit 标签。"
              echo "$MOD_TESTS"
              exit 1
            fi
          fi

      - name: Gate 4 — Net Core Logic LOC Budget Audit (Target <=250, Cap <=400)
        if: github.event_name == 'pull_request'
        env:
          PR_LABELS: ${{ toJson(github.event.pull_request.labels.*.name) }}
          BASE_SHA: ${{ steps.shas.outputs.base }}
          HEAD_SHA: ${{ steps.shas.outputs.head }}
        run: |
          if grep -Eq '"(allow-large-pr|mechanical-codemod|allow-governance-edit|release-train)"' <<< "$PR_LABELS"; then
            exit 0
          fi
          NET_LOGIC_ADDED="$(git -c core.quotepath=false diff -M --numstat --diff-filter=ACMRT "$BASE_SHA" "$HEAD_SHA" | awk -F '\t' '
            $1 == "-" { next }
            {
              p = $3
              if (p ~ / => /) {
                if (match(p, /\{[^}]* => [^}]*\}/)) {
                  pre = substr(p, 1, RSTART - 1)
                  mid = substr(p, RSTART + 1, RLENGTH - 2)
                  suf = substr(p, RSTART + RLENGTH)
                  sub(/^.* => /, "", mid)
                  p = pre mid suf
                } else {
                  sub(/^.* => /, "", p)
                }
              }
            }
            p ~ /(\.lockb?$|(^|\/)(package-lock\.json|npm-shrinkwrap\.json|pnpm-lock\.yaml|shrinkwrap\.yaml|go\.sum|Package\.resolved)$|\.snap$|\.generated\.|_pb2(_grpc)?\.pyi?$|\.pb\.go$|(^|\/)docs\/|\.md$)/ { next }
            p ~ /(^|\/)(tests?|__tests__|e2e|testdata)\// { next }
            p ~ /(^|\/)test_[^\/]+\.py$/ { next }
            p ~ /_test\.(go|py|rs)$/ { next }
            p ~ /\.(test|spec)\.[A-Za-z0-9]+$/ { next }
            p ~ /Tests?\.(java|kt|cs)$/ { next }
            { sum += $1 }
            END { print sum + 0 }
          ')"
          echo "核算核心手写业务逻辑新增行数: ${NET_LOGIC_ADDED} 行"
          if (( NET_LOGIC_ADDED > 400 )); then
            echo "::error::核心业务逻辑新增达 ${NET_LOGIC_ADDED} 行（超 400 行硬上限）！请用 gh stack add 拆层或由管理员添加 allow-large-pr 标签。"
            exit 1
          elif (( NET_LOGIC_ADDED > 250 )); then
            echo "::warning::核心业务逻辑新增 ${NET_LOGIC_ADDED} 行（超 250 行黄金区间），仅建议在特性开关隔离的全新子域放行。"
          fi

      - name: Gate 4b — Shared Contract, Schema and IPC Modification Guard
        if: github.event_name == 'pull_request'
        env:
          PR_LABELS: ${{ toJson(github.event.pull_request.labels.*.name) }}
          BASE_SHA: ${{ steps.shas.outputs.base }}
          HEAD_SHA: ${{ steps.shas.outputs.head }}
        run: |
          CUSTOM_CONTRACT_BOUNDS=""
          if [[ -f ".contract-paths" ]] && [[ ! -L ".contract-paths" ]]; then
            CUSTOM_CONTRACT_BOUNDS="$(awk '
              {
                gsub(/\r$/, "")
                sub(/[ \t]*#.*$/, "")
                gsub(/^[ \t]+|[ \t]+$/, "")
                sub(/^[-*][ \t]+/, "")
                gsub(/^\140|\140$/, "")
                gsub(/^[ \t]+|[ \t]+$/, "")
                gsub(/\\/, "/")
                sub(/^\.\//, "")
                sub(/^\//, "")
                sub(/\/\*\*?$/, "/")
              }
              $0 != "" && $0 != "." && $0 !~ /^\*+\/?$/ { print }
            ' .contract-paths)"
          fi
          HIT_CONTRACTS=""
          while IFS= read -r cfile; do
            [[ -z "$cfile" ]] && continue
            if awk -v p="$cfile" 'BEGIN {
              if (p ~ /(^|\/)docs\// || p ~ /\.md$/) exit 1
              if (p ~ /(^|\/)(tests?|__tests__|e2e|testdata)\// ||
                  p ~ /(^|\/)test_[^\/]+\.py$/ ||
                  p ~ /_test\.(go|py|rs)$/ ||
                  p ~ /\.(test|spec)\.[A-Za-z0-9]+$/ ||
                  p ~ /Tests?\.(java|kt|cs)$/) exit 1
              if (p ~ /(^|\/)migrations\// ||
                  p ~ /(^|\/)alembic\/versions\// ||
                  p ~ /(^|\/)schema\.prisma$/ ||
                  p ~ /(^|\/)schema\.sql$/ ||
                  p ~ /(^|\/)drizzle\/.*schema\.(ts|js)$/ ||
                  p ~ /(^|\/)(db|database|sql)\/schema\.(sql|rb|ts|go|rs)$/ ||
                  p ~ /\.proto$/ || p ~ /(^|\/)proto\// ||
                  p ~ /\.(graphql|gql)$/ ||
                  p ~ /(^|\/)(openapi|swagger)\.(ya?ml|json)$/ || p ~ /(^|\/)openapi\// ||
                  p ~ /(^|\/)(contracts|api-contracts|shared-types|ipc-contracts)\// ||
                  p ~ /(^|\/)src-tauri\/(capabilities|permissions)\//) exit 0
              exit 1
            }'; then
              HIT_CONTRACTS="${HIT_CONTRACTS}${cfile}"$'\n'
              continue
            fi
            if [[ -n "$CUSTOM_CONTRACT_BOUNDS" ]]; then
              if awk -v p="$cfile" 'BEGIN {
                if (p ~ /(^|\/)docs\// || p ~ /\.md$/) exit 1
                if (p ~ /(^|\/)(tests?|__tests__|e2e|testdata)\// ||
                    p ~ /(^|\/)test_[^\/]+\.py$/ ||
                    p ~ /_test\.(go|py|rs)$/ ||
                    p ~ /\.(test|spec)\.[A-Za-z0-9]+$/ ||
                    p ~ /Tests?\.(java|kt|cs)$/) exit 1
                exit 0
              }'; then
                while IFS= read -r cb; do
                  [[ -z "$cb" ]] && continue
                  NORM_CB="${cb%/}/"
                  if [[ "$cfile" == "$cb" ]] || [[ "$cfile" == "$NORM_CB"* ]]; then
                    HIT_CONTRACTS="${HIT_CONTRACTS}${cfile}"$'\n'
                    break
                  fi
                done <<< "$CUSTOM_CONTRACT_BOUNDS"
              fi
            fi
          done < <(git -c core.quotepath=false diff --no-renames --name-only "$BASE_SHA" "$HEAD_SHA")
          if [[ -n "$HIT_CONTRACTS" ]]; then
            if ! grep -Eq '"(contract-spine|breaking-change|release-train|allow-governance-edit)"' <<< "$PR_LABELS"; then
              echo "::error::检测到共享契约 / 数据库迁移 / IDL Schema / Tauri IPC 权限边界变更，严禁混入常规业务 PR 静默自动合入！请完成本地 contract-r1 六维契约深审并补齐序列化/Schema 黄金单测，为本 PR 添加 contract-spine（或 breaking-change）标签后使用 posture:stack-ready 交人类开发者终审拍板。"
              printf '%s' "$HIT_CONTRACTS"
              exit 1
            fi
            echo "::notice::已验证脊柱契约变更标签放行（请人类终审核对六维契约兼容性与黄金单测）："
            printf '%s' "$HIT_CONTRACTS"
          fi

      - name: Gate 4c — Tiered Verify Freshness and Escalation Anti-Bypass Guard
        if: github.event_name == 'pull_request'
        env:
          GITHUB_TOKEN: ${{ github.token }}
          GITHUB_API_URL: ${{ github.api_url }}
          GITHUB_REPOSITORY: ${{ github.repository }}
          EVENT_ACTION: ${{ github.event.action }}
          PR_NUMBER: ${{ github.event.pull_request.number }}
          EVENT_HEAD_SHA: ${{ github.event.pull_request.head.sha }}
          DEFAULT_BRANCH: ${{ github.event.repository.default_branch }}
          GATE_RUN_ID: ${{ github.run_id }}
          HEAVY_PATH_REGEX: ""
          DOCS_SKIP_EXCLUDE_REGEX: ""
        run: |
          python3 - <<'PY'
          # === YH_TIERED_CI_SHARED_CORE_START ===
          import http.client
          import json
          import os
          import re
          import signal
          import socket
          import subprocess
          import sys
          import time
          import urllib.error
          import urllib.request

          TIER_RANKS = {"skip": 0, "docs-skip": 1, "light": 2, "heavy": 3}
          TIER_STEP_NAMES = {
              "skip": "Tier: skip — Non-bottom Stack or Draft PR (Deferred)",
              "docs-skip": "Tier: docs-skip — Pure Documentation Change",
              "light": "Tier: light — Fast Lint, Typecheck and Affected Unit Tests",
              "heavy": "Tier: heavy — Full Build, Integration and E2E Suite",
          }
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

          def install_cancellation_handlers():
              signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
              signal.signal(signal.SIGINT, lambda *_: sys.exit(130))

          def tier_rank(tier):
              if not isinstance(tier, str) or tier not in TIER_RANKS:
                  raise ValueError(f"Unknown verification tier: {tier!r}")
              return TIER_RANKS[tier]

          def _compile_optional_tier_regex(pattern, env_name):
              if not pattern:
                  return None
              if any(c in pattern for c in ("\x00", "\r", "\n")):
                  raise ValueError(f"Control character not allowed in {env_name}")
              try:
                  return re.compile(pattern)
              except re.error as exc:
                  raise ValueError(f"Invalid regex for {env_name}: {exc}") from exc

          def normalize_contract_bounds(raw_bounds):
              out = []
              for raw in raw_bounds:
                  s = re.sub(r"^[-*][ \t]+", "", re.sub(r"[ \t]*#.*$", "", str(raw).rstrip("\r\n")).strip()).strip("`").strip().replace("\\", "/")
                  s = re.sub(r"/\*\*?$", "/", re.sub(r"^(?:\./|/)+", "", s))
                  if s and s != "." and not re.fullmatch(r"\*+/?", s):
                      out.append(s)
              return out

          def read_custom_contract_bounds():
              if os.path.isfile(".contract-paths") and not os.path.islink(".contract-paths"):
                  with open(".contract-paths", "r", encoding="utf-8", errors="replace") as fh:
                      return normalize_contract_bounds(fh.read().splitlines())
              return []

          def classify_pr_tier(event_name, default_branch, base_ref, draft, labels, changed_files, custom_contract_bounds=(), heavy_path_regex="", docs_skip_exclude_regex=""):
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

          def github_api_get_json(url, token, max_attempts=3, total_budget=35.0, connect_timeout=5.0, per_req_timeout=10.0, deadline=None):
              if not isinstance(token, str) or not token.strip():
                  return "AUTH_FORBIDDEN", None, {"status": 0, "reason": "missing_token"}
              op_deadline = deadline if deadline is not None else (time.monotonic() + total_budget)
              last_code, last_meta = "TRANSIENT_ERROR", {"status": 0}
              for attempt in range(1, max_attempts + 1):
                  req_t0 = time.monotonic()
                  if op_deadline - req_t0 <= 0:
                      return last_code, None, last_meta
                  req_deadline = min(req_t0 + per_req_timeout, op_deadline)
                  req = urllib.request.Request(url, headers={
                      "Authorization": f"Bearer {token.strip()}",
                      "Accept": "application/vnd.github+json",
                      "X-GitHub-Api-Version": "2022-11-28",
                      "User-Agent": "yh-project-workflow",
                  })
                  try:
                      with urllib.request.urlopen(req, timeout=min(connect_timeout, req_deadline - req_t0)) as resp:
                          chunks = []
                          while True:
                              rem_req = min(req_deadline, op_deadline) - time.monotonic()
                              if rem_req <= 0:
                                  raise TimeoutError("request or operation deadline exceeded")
                              sock_obj = getattr(getattr(getattr(resp, "fp", None), "raw", None), "_sock", None)
                              if sock_obj is not None and hasattr(sock_obj, "settimeout"):
                                  sock_obj.settimeout(min(connect_timeout, rem_req))
                              chunk = resp.read(16384)
                              if time.monotonic() > req_deadline or time.monotonic() > op_deadline:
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
                  if attempt >= max_attempts or wait_s < 0 or wait_s >= (op_deadline - time.monotonic()):
                      return last_code, None, last_meta
                  if wait_s > 0:
                      time.sleep(wait_s)
              return last_code, None, last_meta

          def resolve_live_pr_metadata(api_base, repo, pr_number, expected_head_sha, token):
              code, data, _ = github_api_get_json(f"{api_base.rstrip('/')}/repos/{repo}/pulls/{pr_number}", token)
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

          def verify_tested_tree_identity(tested_sha, mode, p1, p2, live_base_sha, live_head_sha, git_parents_fn, git_is_ancestor_fn):
              if mode == "merge":
                  return p1 == live_base_sha and p2 == live_head_sha and git_parents_fn(tested_sha) == (live_base_sha, live_head_sha)
              return mode == "head" and tested_sha == live_head_sha and p1 == "none" and p2 == "none" and git_is_ancestor_fn(live_base_sha, live_head_sha)

          def git_run(*args):
              r = subprocess.run(["git", *args], text=True, capture_output=True, check=False)
              return r.returncode, r.stdout.strip()

          def ensure_commit_present(sha, fallback_ref=""):
              if sha and git_run("cat-file", "-e", f"{sha}^{{commit}}")[0] != 0:
                  rc_f, _ = git_run("fetch", "origin", sha, "--quiet")
                  if rc_f != 0 and fallback_ref:
                      git_run("fetch", "origin", fallback_ref, "--quiet")
          # === YH_TIERED_CI_SHARED_CORE_END ===

          def parse_verify_attestation_step(step_name):
              m = re.fullmatch(r"Verify Attestation \[([^\]]+)\]", str(step_name).strip())
              if not m:
                  return None
              kv = {}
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

          def fetch_paginated_github_items(url_base, item_key, token, deadline=None):
              op_deadline = deadline if deadline is not None else (time.monotonic() + 35.0)
              items = []
              truncated = False
              for page in range(1, 4):
                  sep = "&" if "?" in url_base else "?"
                  code, data, _ = github_api_get_json(f"{url_base}{sep}per_page=100&page={page}", token, deadline=op_deadline)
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

          def evaluate_gate4c_runs(api_base, repo, pr_number, live_meta, required_tier, token, git_parents_fn, git_is_ancestor_fn, deadline=None):
              req_rank = tier_rank(required_tier)
              if required_tier == "skip":
                  return "Satisfied", "skip", None
              expected_wf = ".github/workflows/agent-pr-verify.yml"
              base_url = api_base.rstrip("/")
              now_r = time.monotonic()
              runs_deadline = min(deadline, now_r + 35.0) if deadline is not None else (now_r + 35.0)
              r_code, raw_runs, runs_trunc = fetch_paginated_github_items(
                  f"{base_url}/repos/{repo}/actions/runs?head_sha={live_meta['head_sha']}&event=pull_request", "workflow_runs", token, deadline=runs_deadline
              )
              if r_code != "OK_DATA":
                  return ("TRANSIENT_ERROR" if r_code == "NOT_FOUND" else r_code), "runs_api_error", None
              cands = []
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
                  now_j = time.monotonic()
                  jobs_deadline = min(deadline, now_j + 35.0) if deadline is not None else (now_j + 35.0)
                  j_code, jobs, j_trunc = fetch_paginated_github_items(j_url, "jobs", token, deadline=jobs_deadline)
                  if j_code == "NOT_FOUND" and r["status"] != "completed":
                      if jobs_deadline - time.monotonic() > 2.0:
                          time.sleep(2.0)
                          j_code, jobs, j_trunc = fetch_paginated_github_items(j_url, "jobs", token, deadline=jobs_deadline)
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

          def main():
              install_cancellation_handlers()
              token = os.environ.get("GITHUB_TOKEN", "")
              api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com")
              repo = os.environ.get("GITHUB_REPOSITORY", "")
              action = os.environ.get("EVENT_ACTION", "")
              pr_raw = os.environ.get("PR_NUMBER", "")
              expected_head = os.environ.get("EVENT_HEAD_SHA", "")
              default_branch = os.environ.get("DEFAULT_BRANCH", "main")
              gate_run_id = os.environ.get("GATE_RUN_ID", "")
              heavy_re = os.environ.get("HEAVY_PATH_REGEX", "")
              docs_excl_re = os.environ.get("DOCS_SKIP_EXCLUDE_REGEX", "")
              if not pr_raw.isdigit():
                  print(f"::error::Gate 4c invalid PR_NUMBER={pr_raw!r}", file=sys.stderr)
                  sys.exit(1)
              pr_num = int(pr_raw)
              code, meta = resolve_live_pr_metadata(api_url, repo, pr_num, expected_head, token)
              if code != "OK_LIVE" or meta is None:
                  print(f"::error::Gate 4c failed live PR metadata resolution (code={code}); refusing stale webhook fallback.", file=sys.stderr)
                  sys.exit(1)
              ensure_commit_present(meta["base_sha"], meta["base_ref"])
              ensure_commit_present(meta["head_sha"])
              rc_mb, mbase = git_run("merge-base", meta["base_sha"], meta["head_sha"])
              base_for_diff = mbase if (rc_mb == 0 and mbase) else meta["base_sha"]
              _, diff_out = git_run("-c", "core.quotepath=false", "diff", "--no-renames", "--name-only", base_for_diff, meta["head_sha"])
              changed = [ln for ln in diff_out.splitlines() if ln.strip()]
              req_tier = classify_pr_tier(
                  "pull_request", default_branch, meta["base_ref"], meta["draft"], meta["labels"], changed,
                  custom_contract_bounds=read_custom_contract_bounds(),
                  heavy_path_regex=heavy_re,
                  docs_skip_exclude_regex=docs_excl_re,
              )
              if req_tier == "skip":
                  print("::notice::Gate 4c Satisfied (tier=skip — Draft 或非栈底 Stack PR).")
                  sys.exit(0)
              fetched_pr_merge = {"done": False}
              def git_parents_fn(sha):
                  if git_run("cat-file", "-e", f"{sha}^{{commit}}")[0] != 0 and not fetched_pr_merge["done"]:
                      fetched_pr_merge["done"] = True
                      git_run("fetch", "origin", f"+refs/pull/{pr_num}/merge:refs/remotes/origin/pr-merge", "--quiet")
                  rc_p, out_p = git_run("rev-list", "--parents", "-n", "1", sha)
                  if rc_p != 0 or not out_p:
                      return None
                  parts = out_p.split()
                  return tuple(parts[1:]) if len(parts) >= 2 else ()
              def git_is_ancestor_fn(a, b):
                  return git_run("merge-base", "--is-ancestor", a, b)[0] == 0
              is_verify_trigger = action in ("opened", "synchronize", "reopened", "ready_for_review")
              t0 = time.monotonic()
              poll_budget = 90.0 if is_verify_trigger else 30.0
              poll_deadline = t0 + poll_budget
              while True:
                  state, detail, run_obj = evaluate_gate4c_runs(api_url, repo, pr_num, meta, req_tier, token, git_parents_fn, git_is_ancestor_fn, deadline=poll_deadline)
                  run_id = str(run_obj["id"]) if isinstance(run_obj, dict) and "id" in run_obj else ""
                  if state == "Satisfied":
                      print(f"::notice::Gate 4c Satisfied ({detail}, required={req_tier}, verify_run={run_id or 'n/a'}).")
                      sys.exit(0)
                  if state == "Pending":
                      if is_verify_trigger:
                          eff_deadline = t0 + 90.0
                      elif detail == "attested_setup_in_progress" or detail.startswith("awaiting_job_completion:"):
                          eff_deadline = t0 + 30.0
                      else:
                          eff_deadline = t0
                      rem = eff_deadline - time.monotonic()
                      if rem > 0.0:
                          wait_step = min(5.0, rem)
                          print(f"Gate 4c Pending ({detail}, remaining={int(rem)}s/{int(eff_deadline - t0)}s); polling again in {wait_step:.1f}s...")
                          time.sleep(wait_step)
                          if time.monotonic() < eff_deadline:
                              continue
                      print(f"::error::Gate 4c failed closed on Pending state (detail={detail}, action={action}, required={req_tier}). Re-sync PR via 'gh pr update-branch' or rerun verify workflow.", file=sys.stderr)
                      sys.exit(1)
                  if state == "Insufficient":
                      rerun_hint = f" Or (only if base SHA unchanged): gh run rerun {run_id} && gh run rerun {gate_run_id}" if (run_id and gate_run_id) else ""
                      print(f"::error::Gate 4c Insufficient verification ({detail}, required={req_tier}). Run 'gh pr update-branch' (or push an empty commit) to trigger fresh tiered-verify.{rerun_hint}", file=sys.stderr)
                      sys.exit(1)
                  print(f"::error::Gate 4c failed closed (state={state}, detail={detail}, verify_run={run_id or 'n/a'}).", file=sys.stderr)
                  sys.exit(1)

          main()
          PY

      - name: Gate 5 — Project Build, Lint and Automated Tests
        if: steps.shas.outputs.run_gate5 == 'true'
        env:
          BASE_SHA: ${{ steps.shas.outputs.base }}
          HEAD_SHA: ${{ steps.shas.outputs.head }}
        run: |
          echo "<Initializer Agent 替换为阶段 1 实测通过的构建、检查与测试脚本；存量老项目对增量文件执行棘轮检查>"
```

#### 4.2b 生成 `.github/workflows/agent-pr-verify.yml`（分层验证引擎：轻重分流、零元数据编辑重跑、自动取消旧运行）

```yaml
name: Agent PR Tiered Verify

on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review]
  merge_group:
  push:
    branches: [main]

concurrency:
  group: agent-pr-verify-${{ github.event_name }}-${{ github.event.pull_request.number || github.ref }}
  cancel-in-progress: true

permissions:
  contents: read
  pull-requests: read

jobs:
  tiered-verify:
    name: tiered-verify
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository with full history for merge-base diffing
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Resolve Verification Tier
        id: tier
        env:
          GITHUB_TOKEN: ${{ github.token }}
          GITHUB_API_URL: ${{ github.api_url }}
          GITHUB_REPOSITORY: ${{ github.repository }}
          EVENT_NAME: ${{ github.event_name }}
          PR_NUMBER: ${{ github.event.pull_request.number }}
          EVENT_HEAD_SHA: ${{ github.event.pull_request.head.sha }}
          DEFAULT_BRANCH: ${{ github.event.repository.default_branch }}
          MG_BASE: ${{ github.event.merge_group.base_sha }}
          MG_HEAD: ${{ github.event.merge_group.head_sha }}
          PUSH_BEFORE: ${{ github.event.before }}
          PUSH_HEAD: ${{ github.sha }}
          HEAVY_PATH_REGEX: ""
          DOCS_SKIP_EXCLUDE_REGEX: ""
        run: |
          python3 - <<'PY'
          # === YH_TIERED_CI_SHARED_CORE_START ===
          import http.client
          import json
          import os
          import re
          import signal
          import socket
          import subprocess
          import sys
          import time
          import urllib.error
          import urllib.request

          TIER_RANKS = {"skip": 0, "docs-skip": 1, "light": 2, "heavy": 3}
          TIER_STEP_NAMES = {
              "skip": "Tier: skip — Non-bottom Stack or Draft PR (Deferred)",
              "docs-skip": "Tier: docs-skip — Pure Documentation Change",
              "light": "Tier: light — Fast Lint, Typecheck and Affected Unit Tests",
              "heavy": "Tier: heavy — Full Build, Integration and E2E Suite",
          }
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

          def install_cancellation_handlers():
              signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
              signal.signal(signal.SIGINT, lambda *_: sys.exit(130))

          def tier_rank(tier):
              if not isinstance(tier, str) or tier not in TIER_RANKS:
                  raise ValueError(f"Unknown verification tier: {tier!r}")
              return TIER_RANKS[tier]

          def _compile_optional_tier_regex(pattern, env_name):
              if not pattern:
                  return None
              if any(c in pattern for c in ("\x00", "\r", "\n")):
                  raise ValueError(f"Control character not allowed in {env_name}")
              try:
                  return re.compile(pattern)
              except re.error as exc:
                  raise ValueError(f"Invalid regex for {env_name}: {exc}") from exc

          def normalize_contract_bounds(raw_bounds):
              out = []
              for raw in raw_bounds:
                  s = re.sub(r"^[-*][ \t]+", "", re.sub(r"[ \t]*#.*$", "", str(raw).rstrip("\r\n")).strip()).strip("`").strip().replace("\\", "/")
                  s = re.sub(r"/\*\*?$", "/", re.sub(r"^(?:\./|/)+", "", s))
                  if s and s != "." and not re.fullmatch(r"\*+/?", s):
                      out.append(s)
              return out

          def read_custom_contract_bounds():
              if os.path.isfile(".contract-paths") and not os.path.islink(".contract-paths"):
                  with open(".contract-paths", "r", encoding="utf-8", errors="replace") as fh:
                      return normalize_contract_bounds(fh.read().splitlines())
              return []

          def classify_pr_tier(event_name, default_branch, base_ref, draft, labels, changed_files, custom_contract_bounds=(), heavy_path_regex="", docs_skip_exclude_regex=""):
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

          def github_api_get_json(url, token, max_attempts=3, total_budget=35.0, connect_timeout=5.0, per_req_timeout=10.0, deadline=None):
              if not isinstance(token, str) or not token.strip():
                  return "AUTH_FORBIDDEN", None, {"status": 0, "reason": "missing_token"}
              op_deadline = deadline if deadline is not None else (time.monotonic() + total_budget)
              last_code, last_meta = "TRANSIENT_ERROR", {"status": 0}
              for attempt in range(1, max_attempts + 1):
                  req_t0 = time.monotonic()
                  if op_deadline - req_t0 <= 0:
                      return last_code, None, last_meta
                  req_deadline = min(req_t0 + per_req_timeout, op_deadline)
                  req = urllib.request.Request(url, headers={
                      "Authorization": f"Bearer {token.strip()}",
                      "Accept": "application/vnd.github+json",
                      "X-GitHub-Api-Version": "2022-11-28",
                      "User-Agent": "yh-project-workflow",
                  })
                  try:
                      with urllib.request.urlopen(req, timeout=min(connect_timeout, req_deadline - req_t0)) as resp:
                          chunks = []
                          while True:
                              rem_req = min(req_deadline, op_deadline) - time.monotonic()
                              if rem_req <= 0:
                                  raise TimeoutError("request or operation deadline exceeded")
                              sock_obj = getattr(getattr(getattr(resp, "fp", None), "raw", None), "_sock", None)
                              if sock_obj is not None and hasattr(sock_obj, "settimeout"):
                                  sock_obj.settimeout(min(connect_timeout, rem_req))
                              chunk = resp.read(16384)
                              if time.monotonic() > req_deadline or time.monotonic() > op_deadline:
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
                  if attempt >= max_attempts or wait_s < 0 or wait_s >= (op_deadline - time.monotonic()):
                      return last_code, None, last_meta
                  if wait_s > 0:
                      time.sleep(wait_s)
              return last_code, None, last_meta

          def resolve_live_pr_metadata(api_base, repo, pr_number, expected_head_sha, token):
              code, data, _ = github_api_get_json(f"{api_base.rstrip('/')}/repos/{repo}/pulls/{pr_number}", token)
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

          def verify_tested_tree_identity(tested_sha, mode, p1, p2, live_base_sha, live_head_sha, git_parents_fn, git_is_ancestor_fn):
              if mode == "merge":
                  return p1 == live_base_sha and p2 == live_head_sha and git_parents_fn(tested_sha) == (live_base_sha, live_head_sha)
              return mode == "head" and tested_sha == live_head_sha and p1 == "none" and p2 == "none" and git_is_ancestor_fn(live_base_sha, live_head_sha)

          def git_run(*args):
              r = subprocess.run(["git", *args], text=True, capture_output=True, check=False)
              return r.returncode, r.stdout.strip()

          def ensure_commit_present(sha, fallback_ref=""):
              if sha and git_run("cat-file", "-e", f"{sha}^{{commit}}")[0] != 0:
                  rc_f, _ = git_run("fetch", "origin", sha, "--quiet")
                  if rc_f != 0 and fallback_ref:
                      git_run("fetch", "origin", fallback_ref, "--quiet")
          # === YH_TIERED_CI_SHARED_CORE_END ===

          def emit_outputs(kv):
              gh_out = os.environ.get("GITHUB_OUTPUT", "")
              if not gh_out:
                  return
              with open(gh_out, "a", encoding="utf-8") as fh:
                  for k, v in kv.items():
                      s = str(v)
                      if "\n" in s or "\r" in s:
                          raise ValueError(f"Newline not allowed in GITHUB_OUTPUT value for {k}")
                      fh.write(f"{k}={s}\n")

          def main():
              install_cancellation_handlers()
              event_name = os.environ.get("EVENT_NAME", "")
              default_branch = os.environ.get("DEFAULT_BRANCH", "main")
              if event_name in ("push", "merge_group"):
                  if event_name == "merge_group":
                      base_sha = os.environ.get("MG_BASE", "")
                      head_sha = os.environ.get("MG_HEAD", "")
                      ensure_commit_present(base_sha)
                      ensure_commit_present(head_sha)
                  else:
                      head_sha = os.environ.get("PUSH_HEAD", "") or git_run("rev-parse", "HEAD")[1]
                      before_sha = os.environ.get("PUSH_BEFORE", "")
                      if before_sha and before_sha != "0" * 40:
                          ensure_commit_present(before_sha)
                          base_sha = before_sha
                      else:
                          rc_p, prev_sha = git_run("rev-parse", "HEAD~1")
                          base_sha = prev_sha if (rc_p == 0 and prev_sha) else head_sha
                  emit_outputs({
                      "base": base_sha, "head": head_sha, "tier": "heavy", "pr_number": "0",
                      "base_ref": default_branch, "base_sha": base_sha, "head_sha": head_sha,
                      "tested_sha": head_sha, "tested_mode": "head", "p1": "none", "p2": "none",
                  })
                  print(f"::notice::Tiered Verify resolved tier=heavy for event={event_name} ({base_sha[:12]}..{head_sha[:12]}).")
                  sys.exit(0)
              token = os.environ.get("GITHUB_TOKEN", "")
              api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com")
              repo = os.environ.get("GITHUB_REPOSITORY", "")
              pr_raw = os.environ.get("PR_NUMBER", "")
              expected_head = os.environ.get("EVENT_HEAD_SHA", "")
              heavy_re = os.environ.get("HEAVY_PATH_REGEX", "")
              docs_excl_re = os.environ.get("DOCS_SKIP_EXCLUDE_REGEX", "")
              if not pr_raw.isdigit():
                  print(f"::error::Resolve Verification Tier invalid PR_NUMBER={pr_raw!r}", file=sys.stderr)
                  sys.exit(1)
              pr_num = int(pr_raw)
              code, meta = resolve_live_pr_metadata(api_url, repo, pr_num, expected_head, token)
              if code != "OK_LIVE" or meta is None:
                  print(f"::error::Resolve Verification Tier failed live PR metadata resolution (code={code}); refusing stale webhook fallback.", file=sys.stderr)
                  sys.exit(1)
              live_head = meta["head_sha"]
              live_base_ref = meta["base_ref"]
              live_base_sha = meta["base_sha"]
              ensure_commit_present(live_base_sha, live_base_ref)
              ensure_commit_present(live_head)
              rc_mb, mbase = git_run("merge-base", live_base_sha, live_head)
              base_for_diff = mbase if (rc_mb == 0 and mbase) else live_base_sha
              _, diff_out = git_run("-c", "core.quotepath=false", "diff", "--no-renames", "--name-only", base_for_diff, live_head)
              changed = [ln for ln in diff_out.splitlines() if ln.strip()]
              tier = classify_pr_tier(
                  "pull_request", default_branch, live_base_ref, meta["draft"], meta["labels"], changed,
                  custom_contract_bounds=read_custom_contract_bounds(),
                  heavy_path_regex=heavy_re,
                  docs_skip_exclude_regex=docs_excl_re,
              )
              _, tested_sha = git_run("rev-parse", "HEAD")
              _, parents_line = git_run("rev-list", "--parents", "-n", "1", "HEAD")
              parents = tuple(parents_line.split()[1:]) if parents_line else ()
              if len(parents) == 2:
                  tested_mode, p1, p2 = "merge", parents[0], parents[1]
              else:
                  tested_mode, p1, p2 = "head", "none", "none"
              if tier != "skip":
                  tree_ok = verify_tested_tree_identity(
                      tested_sha, tested_mode, p1, p2, live_base_sha, live_head,
                      lambda sha: parents if sha == tested_sha else None,
                      lambda a, b: git_run("merge-base", "--is-ancestor", a, b)[0] == 0,
                  )
                  if not tree_ok:
                      print(
                          f"::error::Strict tested-tree identity mismatch (mode={tested_mode} tested={tested_sha} p1={p1} p2={p2} "
                          f"expected base={live_base_sha} head={live_head}). Sync branch via 'gh pr update-branch' or 'gh stack sync'.",
                          file=sys.stderr,
                      )
                      sys.exit(1)
              emit_outputs({
                  "base": base_for_diff, "head": live_head, "tier": tier, "pr_number": str(pr_num),
                  "base_ref": live_base_ref, "base_sha": live_base_sha, "head_sha": live_head,
                  "tested_sha": tested_sha, "tested_mode": tested_mode, "p1": p1, "p2": p2,
              })
              print(f"::notice::Tiered Verify resolved tier={tier} for PR #{pr_num} (base={live_base_ref}@{live_base_sha[:12]}, head={live_head[:12]}, mode={tested_mode}, files={len(changed)}).")

          main()
          PY

      - name: "Verify Attestation [repo=${{ github.repository }} pr=${{ steps.tier.outputs.pr_number }} head=${{ steps.tier.outputs.head_sha }} base=${{ steps.tier.outputs.base_ref }} basesha=${{ steps.tier.outputs.base_sha }} tested=${{ steps.tier.outputs.tested_sha }} mode=${{ steps.tier.outputs.tested_mode }} p1=${{ steps.tier.outputs.p1 }} p2=${{ steps.tier.outputs.p2 }} wf=.github/workflows/agent-pr-verify.yml run=${{ github.run_id }} attempt=${{ github.run_attempt }} tier=${{ steps.tier.outputs.tier }}]"
        if: github.event_name == 'pull_request' && steps.tier.outputs.tier != ''
        run: |
          echo "Attested tier=${{ steps.tier.outputs.tier }} head=${{ steps.tier.outputs.head_sha }} base=${{ steps.tier.outputs.base_ref }}@${{ steps.tier.outputs.base_sha }} mode=${{ steps.tier.outputs.tested_mode }}"

      - name: "Tier: skip — Non-bottom Stack or Draft PR (Deferred)"
        if: steps.tier.outputs.tier == 'skip'
        run: |
          echo "::notice::Tier=skip: 非栈底 PR 或 Draft PR 仅运行秒级元数据门禁，延迟构建测试直至成为栈底 Ready PR。"

      - name: "Tier: docs-skip — Pure Documentation Change"
        if: steps.tier.outputs.tier == 'docs-skip'
        run: |
          echo "::notice::Tier=docs-skip: 纯文档变更（不含可执行脚本或构建清单），跳过构建测试。"

      - name: "Tier: light — Fast Lint, Typecheck and Affected Unit Tests"
        if: steps.tier.outputs.tier == 'light'
        env:
          BASE_SHA: ${{ steps.tier.outputs.base }}
          HEAD_SHA: ${{ steps.tier.outputs.head }}
        run: |
          echo "<Initializer Agent 替换为阶段 1 实测通过的快速验证脚本（Light CI）>"

      - name: "Tier: heavy — Full Build, Integration and E2E Suite"
        if: steps.tier.outputs.tier == 'heavy'
        env:
          BASE_SHA: ${{ steps.tier.outputs.base }}
          HEAD_SHA: ${{ steps.tier.outputs.head }}
        run: |
          echo "<Initializer Agent 替换为阶段 1 实测通过的全量构建与测试脚本（Heavy CI）>"
```

#### 4.2c 方案 A 可选步骤：仅在阶段 1 获人类明确批准时改造存量项目 CI 与落盘 `.contract-paths`

仅当人类在阶段 1《确认单》中**显式批准**存量 CI 改造建议（否则严禁修改任何既有 `.github/workflows/*.yml`，保持其字节原封不动）：
1. 按 `docs/agent-playbooks/04-pr-governance-and-rework.md` 三原则改造获批的存量工作流（如 `.github/workflows/ci.yml`）：① `on.pull_request.types` 仅保留 `[opened, synchronize, reopened, ready_for_review]`；② 为重型测试 job 增加完整栈底非 Draft 门控（`if: github.event_name != 'pull_request' || (github.base_ref == github.event.repository.default_branch && !github.event.pull_request.draft)`）、前后端路径分流并与 `agent-pr-verify.yml` 去重；③ 开启主干并发取消（`cancel-in-progress: ${{ github.event_name != 'push' || !startsWith(github.ref, 'refs/tags/') }}`）；若原发版文档覆盖条件仅匹配 `v<VERSION>`，同期拓宽为兼容 `release/v<VERSION>`。
2. **保留既有必过检查名称**：不得擅自改名已被分支保护或 Ruleset 引用的 Required Status Check job 名称；修改后对每个改动的工作流执行 YAML 语法校验（`python3` / `ruby` YAML 解析及可选 `actionlint`）。
3. 将获批修改的精确工作流路径通过环境变量 `APPROVED_LEGACY_CI_FILES`（如 `APPROVED_LEGACY_CI_FILES=".github/workflows/ci.yml"`）传入下方阶段 4.3 脚本随同单提交（未获批准的存量工作流严禁列入）；若人类同时批准创建 `.contract-paths`，写入确认后的共享契约目录前缀。

#### 4.3 由 Initializer Agent 直接在终端自动执行标签初始化、精确暂存、验绿合入与分支/Tag 双 Ruleset 锁仓

**Initializer Agent 必须亲自调用 Bash 工具依次跑完以下自动化交付脚本**（仅当 `governance-and-verify` 与 `tiered-verify` 双门禁均在当前 `HEAD` 真实跑绿时才允许合入主干）：

```bash
# 1. 本地双核心引擎语法与字面量配置冒烟校验
chmod +x scripts/local-peer-review.sh scripts/release-preflight.sh
bash -n scripts/local-peer-review.sh
bash -n scripts/release-preflight.sh
scripts/local-peer-review.sh status

# 2. 先在本地精确暂存并提交生成的治理与发版文件（按实际存在或已受 Git 追踪动态构建清单，兼容 --skills-mode plugin 跳过/清理副本与热升级删文件，绝不粗暴 git add docs/ 误吞未跟踪草稿，亦不因 gh 未登录阻塞本地建制闭环）
# 先确认暂存区干净，严禁静默夹带执行前已暂存的未授权文件进入基建提交
_PRE_STAGED="$(git diff --cached --name-only)"
if [[ -n "$_PRE_STAGED" ]]; then
  echo "ERROR: Git 暂存区已有未提交变更，拒绝夹带未授权文件进入基建提交：" >&2
  printf '%s\n' "$_PRE_STAGED" >&2
  exit 1
fi
HARNESS_STAGE_FILES=()
for _p in \
  .worktreeinclude .gitignore orca.yaml \
  scripts/local-peer-review.sh scripts/release-preflight.sh \
  AGENTS.md CLAUDE.md REVIEW.md \
  .agents/skills/ship-stack/SKILL.md .claude/commands/ship-stack.md \
  .agents/skills/ship-release/SKILL.md .claude/commands/ship-release.md \
  docs/agent-playbooks/01-daily-feature-and-bugfix.md \
  docs/agent-playbooks/02-large-module-waves.md \
  docs/agent-playbooks/03-large-refactoring.md \
  docs/agent-playbooks/04-pr-governance-and-rework.md \
  docs/agent-playbooks/05-release-and-versioning.md \
  .github/PULL_REQUEST_TEMPLATE.md .github/release.yml .github/CODEOWNERS \
  .github/workflows/agent-pr-gate.yml .github/workflows/agent-pr-verify.yml \
  docs/solutions/.gitkeep; do
  if [[ -e "$_p" || -L "$_p" ]] || git ls-files --error-unmatch -- "$_p" >/dev/null 2>&1; then
    HARNESS_STAGE_FILES+=("$_p")
  fi
done
if (( ${#HARNESS_STAGE_FILES[@]} > 0 )); then
  git add -f -- "${HARNESS_STAGE_FILES[@]}"
fi
for _opt_p in docs/PROJECT_CONTEXT.md .contract-paths; do
  if git ls-files --error-unmatch -- "$_opt_p" >/dev/null 2>&1; then
    git add -- "$_opt_p"
  elif [[ -e "$_opt_p" || -L "$_opt_p" ]] && ! git check-ignore -q -- "$_opt_p" 2>/dev/null; then
    git add -- "$_opt_p"
  fi
done
# 仅暂存阶段 1 按方案 A 获人类明确批准改造的存量 CI 工作流（未传 APPROVED_LEGACY_CI_FILES 时绝不暂存任何存量 ci.yml）
if [[ -n "${APPROVED_LEGACY_CI_FILES:-}" ]]; then
  while IFS= read -r _ci_p; do
    [[ -z "$_ci_p" ]] && continue
    _ci_p="${_ci_p#./}"
    _ci_p="${_ci_p#/}"
    if [[ "$_ci_p" == .github/workflows/*.yml || "$_ci_p" == .github/workflows/*.yaml ]] && [[ "$_ci_p" != *..* ]] && [[ -f "$_ci_p" && ! -L "$_ci_p" ]]; then
      git add -- "$_ci_p"
    else
      echo "ERROR: APPROVED_LEGACY_CI_FILES 包含非法或不存在的工作流路径: ${_ci_p}" >&2
      exit 1
    fi
  done <<< "$(printf '%s\n' "$APPROVED_LEGACY_CI_FILES" | tr ',:' '\n\n')"
fi

HARNESS_BRANCH="$(git symbolic-ref --quiet --short HEAD)"
if [[ "$HARNESS_BRANCH" == "main" ]] || [[ "$HARNESS_BRANCH" == "master" ]]; then
  HARNESS_BRANCH="chore/bootstrap-agent-harness"
  git checkout -B "$HARNESS_BRANCH"
fi
git diff --cached --quiet || git commit -m "chore: bootstrap v2.4 orca fleet rolling stack and verified release harness"

# 3. 远端 GitHub 标签、基建 PR 验绿合入与双 Ruleset 锁仓（严格遵守零登录介入边界：未登录 gh 时绝不调用 gh auth login）
if ! command -v gh >/dev/null 2>&1 || ! gh auth status >/dev/null 2>&1; then
  echo "[本地建制已完成] 23 项治理与发版基建已提交至本地分支 ${HARNESS_BRANCH}。"
  echo "提示: 检测到 gh CLI 尚未登录（遵循零登录介入原则，未自动触发登录）。请您自行完成 gh auth login（并按需执行 gh extension install github/gh-stack）后，重跑本阶段脚本即可完成远端标签创建、PR 验绿合入与双 Ruleset 锁仓。"
  exit 0
fi
if ! gh stack --help >/dev/null 2>&1; then
  gh extension install github/gh-stack >/dev/null 2>&1 || true
fi

for item in \
  "allow-governance-edit|0e8a16|允许修改治理文件与CI配置" \
  "allow-scope-expansion|1d76db|允许超出声明目录边界" \
  "allow-test-edit|fbca04|允许重构PR修改既有测试" \
  "allow-large-pr|5319e7|允许超出400行核心逻辑上限" \
  "mechanical-codemod|0052cc|AST或Codemod纯机械批量替换" \
  "contract-spine|b60205|跨模块脊柱契约或共享Schema/IPC变更（强制六维深审与人工拍板）" \
  "breaking-change|e11d21|不兼容的破坏性契约或架构变更" \
  "full-ci|d93f0b|强制本PR升级执行重型CI全量验证" \
  "release-train|0e8a16|发版硬化与主干回流专用通道" \
  "skip-release-notes|cfd3d7|发版回流或基建PR免入ReleaseNotes" \
  "escalate:human|d93f0b|熔断或回流冲突需人工裁决"; do
  IFS='|' read -r LBL_NAME LBL_COLOR LBL_DESC <<< "$item"
  gh label create "$LBL_NAME" --color "$LBL_COLOR" --description "$LBL_DESC" --force >/dev/null
done

git push -u origin "$HARNESS_BRANCH"
EXPECTED_HEAD_SHA="$(git rev-parse HEAD)"
EXISTING_PR="$(gh pr list --head "$HARNESS_BRANCH" --state open --json url -q '.[0].url' 2>/dev/null || true)"
if [[ -n "$EXISTING_PR" ]]; then
  PR_URL="$EXISTING_PR"
  gh pr edit "$PR_URL" --add-label "allow-governance-edit" --add-label "skip-release-notes" >/dev/null 2>&1 || true
else
  PR_URL="$(gh pr create \
    --title "chore: bootstrap v2.4 orca fleet stack and verified release harness" \
    --body "Initialize Orca workspace isolation, lossless AGENTS.md governance, /ship-stack and /ship-release built-in skills, 4D real-env release verification, and tiered PR/Tag gates." \
    --label "allow-governance-edit" \
    --label "skip-release-notes")"
fi
echo "基建 PR 就绪: $PR_URL (HEAD=${EXPECTED_HEAD_SHA})"

# 严格绑定 EXPECTED_HEAD_SHA 定向轮询 governance-and-verify 与 tiered-verify 双必过检查
GATE_CONCL="MISSING"
POLL_INTERVAL="${GATE_POLL_INTERVAL:-5}"
sleep "${GATE_INITIAL_DELAY:-3}"
for attempt in $(seq 1 60); do
  ROLLUP_LINE="$(gh pr view "$PR_URL" --json headRefOid,statusCheckRollup -q '
    def latest($n):
      [.statusCheckRollup[]? | select(.name == $n)] as $runs
      | if ($runs | length) == 0 then "WAIT:UNREGISTERED"
        elif any($runs[]; .status != "COMPLETED") then "WAIT:IN_PROGRESS"
        else
          ($runs | sort_by(.completedAt // "", .startedAt // "") | last) as $r
          | if $r.conclusion == "CANCELLED" then "WAIT:CANCELLED_SUPERSEDED"
            else ("DONE:" + ($r.conclusion // "UNKNOWN"))
            end
        end;
    (.headRefOid // "") + "|" + latest("governance-and-verify") + "|" + latest("tiered-verify")
  ' 2>/dev/null || echo "API_RETRY|WAIT:API_RETRY|WAIT:API_RETRY")"
  IFS='|' read -r PR_HEAD_OID G_ST V_ST <<< "$ROLLUP_LINE"
  if [[ "$PR_HEAD_OID" != "API_RETRY" && "$PR_HEAD_OID" != "$EXPECTED_HEAD_SHA" ]]; then
    GATE_CONCL="HEAD_MISMATCH(${PR_HEAD_OID})"
    break
  fi
  if [[ "$G_ST" == DONE:* && "$V_ST" == DONE:* ]]; then
    if [[ "$G_ST" == "DONE:SUCCESS" && "$V_ST" == "DONE:SUCCESS" ]]; then
      GATE_CONCL="SUCCESS"
    else
      GATE_CONCL="gate=${G_ST#DONE:},verify=${V_ST#DONE:}"
    fi
    break
  fi
  printf '[%02d/60] 等待双门禁完成 (gate=%s, verify=%s)...\n' "$attempt" "$G_ST" "$V_ST"
  sleep "$POLL_INTERVAL"
done
if [[ "$GATE_CONCL" != "SUCCESS" ]]; then
  echo "ERROR: 基建 PR 的双门禁检查未通过 (状态: ${GATE_CONCL})！请先检查并修复验证命令后再合入主干。" >&2
  exit 1
fi

TRUNK="$(gh repo view --json defaultBranchRef -q .defaultBranchRef.name 2>/dev/null || echo main)"
if gh pr merge "$PR_URL" --squash --match-head-commit "$EXPECTED_HEAD_SHA"; then
  git push origin --delete "$HARNESS_BRANCH" >/dev/null 2>&1 || true
  WT_PORCELAIN="$(git worktree list --porcelain 2>/dev/null || true)"
  if ! grep -Fq "branch refs/heads/${TRUNK}" <<< "$WT_PORCELAIN"; then
    git checkout "$TRUNK" && git pull --ff-only
    git branch -D "$HARNESS_BRANCH" >/dev/null 2>&1 || true
  fi
else
  echo "提示: 当前仓库已有分支保护审批要求，请人工在浏览器批准合并基建 PR ($PR_URL) 后在主目录执行 git checkout $TRUNK && git pull --ff-only。"
fi

# 4. 自动配置 Solo 主干 Branch Ruleset（要求 governance-and-verify + tiered-verify 双检查）与正式版本 v* Tag 防篡改 Ruleset，并回读确认生效状态
REPO_NWO="$(gh repo view --json nameWithOwner -q .nameWithOwner)"
gh api -X PATCH "repos/${REPO_NWO}" -F delete_branch_on_merge=true >/dev/null || true

RULESET_NAME="main-solo-orca-rolling-stack-protection"
EXISTING_ID="$(gh api "repos/${REPO_NWO}/rulesets" --jq ".[] | select(.name==\"${RULESET_NAME}\") | .id" 2>/dev/null | head -n1 || true)"
if [[ -n "$EXISTING_ID" ]]; then API_METHOD="PUT"; API_PATH="repos/${REPO_NWO}/rulesets/${EXISTING_ID}"; else API_METHOD="POST"; API_PATH="repos/${REPO_NWO}/rulesets"; fi

gh api -X "$API_METHOD" "$API_PATH" --input - <<'JSON' || echo "提示: GitHub Free 私有仓不支持远端 Rulesets (HTTP 403)，仓库将继续保持 Expanded 模式（agent-pr-gate.yml 保留 Gate 5）以确保零降级。"
{
  "name": "main-solo-orca-rolling-stack-protection",
  "target": "branch",
  "enforcement": "active",
  "conditions": { "ref_name": { "include": ["~DEFAULT_BRANCH"], "exclude": [] } },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    {
      "type": "pull_request",
      "parameters": {
        "required_approving_review_count": 0,
        "dismiss_stale_reviews_on_push": true,
        "require_code_owner_review": false,
        "require_last_push_approval": false,
        "required_review_thread_resolution": true
      }
    },
    {
      "type": "required_status_checks",
      "parameters": {
        "strict_required_status_checks_policy": true,
        "required_status_checks": [
          { "context": "governance-and-verify" },
          { "context": "tiered-verify" }
        ]
      }
    }
  ]
}
JSON

# 回读验证远端双检查 Ruleset 是否已真实处于 active 状态（决定是否可安全执行 --contract-gate5 剥离旧 Gate 5）
VERIFIED_ID="$(gh api "repos/${REPO_NWO}/rulesets" --jq ".[] | select(.name==\"${RULESET_NAME}\" and .enforcement==\"active\") | .id" 2>/dev/null | head -n1 || true)"
if [[ -n "$VERIFIED_ID" ]]; then
  ENFORCED_CTXS="$(gh api "repos/${REPO_NWO}/rulesets/${VERIFIED_ID}" --jq '[.rules[]? | select(.type=="required_status_checks") | .parameters.required_status_checks[]?.context] | sort | join(",")' 2>/dev/null || true)"
  if [[ "$ENFORCED_CTXS" == *"governance-and-verify"* && "$ENFORCED_CTXS" == *"tiered-verify"* ]]; then
    echo "[DualEnforced 已回读确认] Ruleset #${VERIFIED_ID} 已强制要求 governance-and-verify + tiered-verify；现可安全运行 yh-wf.py apply --contract-gate5 剥离旧 Gate 5。"
  else
    echo "提示: 回读 Ruleset #${VERIFIED_ID} 未确认双检查 (${ENFORCED_CTXS})，保持 Expanded 模式。"
  fi
fi

TAG_RULESET_NAME="v-semver-release-tag-protection"
EXISTING_TAG_ID="$(gh api "repos/${REPO_NWO}/rulesets" --jq ".[] | select(.name==\"${TAG_RULESET_NAME}\") | .id" 2>/dev/null | head -n1 || true)"
if [[ -n "$EXISTING_TAG_ID" ]]; then TAG_API_METHOD="PUT"; TAG_API_PATH="repos/${REPO_NWO}/rulesets/${EXISTING_TAG_ID}"; else TAG_API_METHOD="POST"; TAG_API_PATH="repos/${REPO_NWO}/rulesets"; fi

gh api -X "$TAG_API_METHOD" "$TAG_API_PATH" --input - <<'JSON' || echo "提示: GitHub Free 私有仓跳过远端 Tag Ruleset 配置，由 release-preflight.sh 本地同名 Tag 硬阻断与 --verify-tag 保护。"
{
  "name": "v-semver-release-tag-protection",
  "target": "tag",
  "enforcement": "active",
  "conditions": {
    "ref_name": {
      "include": ["refs/tags/v*"],
      "exclude": ["refs/tags/*-rc.*", "refs/tags/*-alpha.*", "refs/tags/*-beta.*"]
    }
  },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    { "type": "update" }
  ]
}
JSON
```

## 三、 人类开发者极简操作指南（建制 1 句话，日常开发与封版发版均零粘贴）

### 1. 接入任意新/老项目（一次性，全程只需发 1 句话 + 回 1 个“确认”）
安装 `yh-project-workflow` 插件/技能后，在目标项目根目录打开 Agent 直接发送 `/yh-workflow-bootstrap`（或未装插件时指定本地克隆路径）：
> `/yh-workflow-bootstrap --flavor orca 初始化当前项目`
> （或：`读取 <yh-project-workflow路径>/ORCA_FLEET_GOVERNANCE_PLAYBOOK.md 初始化当前项目`）

看一眼 15 行体检单（含原项目 `AGENTS.md`/`CLAUDE.md` 无损抽离方案及发版打包命令识别），回复 **`确认`**，Agent 即自动办妥双核心引擎、`/ship-stack` 与 `/ship-release` 双技能、11 个标签、基建 PR 验绿合入主干及分支/Tag 双 Ruleset 全套动作。

### 2. 日常并行功能开发（一句话 `/ship-stack`）
1. 在 Orca 左上角点击 **`New Workspace`**（长耗时多栈任务可勾选 **SSH Remote Host** 跑在远程 Linux 开发机，合上笔记本后台照常运行）。
2. 直接在 Agent 窗口说一句业务需求：
   > `/ship-stack 给支付网关增加幂等对账与超时补偿机制`

Agent 自动评估体量、完成本地无状态封账单调收敛（补测试与确定性修复全程静默闭环不打扰）、挂载 Orca PR 看板并绿灯级联合入主干；看到卡片变 `Completed` 后点击归档即可（仅当发生真死锁或契约冲突导致侧边栏亮起未读圆点熔断时，打开 **Annotate AI Diff** 写一句话批注即可解锁）。

### 3. 全自动封版、实机「一图一测」与发 Release（一句话 `/ship-release`，不阻塞其他并行 Workspace）
当多个功能合入 `main` 准备发版（如 `v0.1.2`）时，**无需叫停其他正在开发下一版特性的 Orca Workspace**：
1. 先在主仓库同步最新远端（`git fetch origin && git pull --ff-only`），再在 Orca 点击 **`New Workspace`** 基于最新 `origin/<主干>` 创建分支 **`release/v0.1.2`**（锁定最新远端主干 `FREEZE_SHA`，`init-matrix` 亦会自动拦截过期基线）。
2. 直接发送一句话：
   > `/ship-release v0.1.2`

Agent 全自动无人值守跑完全程：同步多清单版本号（纯 Go/脚本仓自动跳过）→ 编译并静默挂载真实 `.dmg` / 生产包 → 对 `last_tag..FREEZE_SHA` 100% 生产改动文件 + 常驻黄金主干逐项执行真实环境交互、硬刷新持久化核验、PNG 像素熵防白屏与遥测零报错检查 → 唤起独立无状态多模态裁判独立验图（发现缺陷最多 3 轮自动补回归单测修 Bug 并跑独立封账代码评审重打真包）→ 按 `main` 是否已有新功能插队自适应选择**合入主干打标**或**快照直接打标 + 自动回流 PR** → 运行 `publish-plan` 严格区分 Release 创建方与资产发布方完成策略协同发布（独立部署仓/CI 模式下零本机附件写操作，仅在项目显式授权 `local-explicit` 且资产通过严格验签时才由本机 `--draft` 挂包转正）；当正式分发已完成时自动将 Orca 卡片标为 `Completed` 提示归档销毁，若处于待外部部署仓或远端 CI 异步分发状态（`pending_*` / `failed` / `blocked_*`）则完成主干回流后保持卡片为 `in-review` 并保留 `release/v0.1.2` Workspace 供后续只读复验或重试。

### 4. 已用上旧版（v1.x / v2.0 / v2.1 / v2.2 / v2.3）且有任务在途的项目：一句话零中断热升级到最新 v2.4
即使当前有多个 Orca Workspace 正在并行写代码，也可直接在主目录（`main` / `master`）打开 Agent 发送：
> `/yh-workflow-bootstrap --flavor orca 将当前项目治理基建无损热升级到最新 v2.4`
> （或：`读取 <yh-project-workflow路径>/ORCA_FLEET_GOVERNANCE_PLAYBOOK.md 将当前项目治理基建无损热升级到最新 v2.4`）

回复 **`确认`** 后，Agent 会 100% 保留已实测填妥的测试/打包命令、`orca.yaml` 依赖脚本、`Gate 5` 棘轮脚本、`docs/PROJECT_CONTEXT.md` 与 `CODEOWNERS`，无损增量升级支持分层脊柱契约六维深审（`contract-spec` / `contract-r1` / `Gate 4b`）与 `R1-R2-R3` 单调收敛的 `scripts/local-peer-review.sh`、`scripts/release-preflight.sh`、零请示版 `/ship-stack` 与 `/ship-release` 双技能、`01..05` 全套战术手册、`.github/release.yml` 及分支/`v*` Tag 双 Ruleset，通过 `allow-governance-edit` PR 验绿合入主干，对在途 Workspace 零干扰。
