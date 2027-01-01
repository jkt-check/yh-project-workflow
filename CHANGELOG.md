# Changelog

本文件记录 `yh-project-workflow` 套件（含跨客户端 `skills/`、`scripts/yh-wf.py` 确定性编译器以及 `Pure-CLI` / `Orca Fleet` 双同构自举母版）的所有重要变更。版本号遵循 [Semantic Versioning 2.0.0](https://semver.org/lang/zh-CN/)。

## [3.4.2] - 2027-01-01

对应母版版本：`MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md` **`v3.4`** / `ORCA_FLEET_GOVERNANCE_PLAYBOOK.md` **`v2.4`**（100% 向后兼容 `v3.4.1`，支持一键无损热升级）。

### Added

- **发版终审防发散四层铁律、共享 P2/P3 台账桥接与 `release-preflight.sh continue-sealed`（PR #11）**：
  - 在 `scripts/release-preflight.sh`（及两份同构母版与 `skills/ship-release/SKILL.md` / `docs/agent-playbooks/05-release-and-versioning.md`）中为 `judge` 建立四层防发散护栏：① P0/P1 QA-only 与非安全边界防泛化 P1 门槛；② 自动桥接 `local-peer-review.sh APPROVED` 状态（`CODE_REVIEW_STATUS=...`）与 Git 公共目录共享 `<git-common-dir>/yh-workflow/minor-ledger.md` 台账；③ 独立持久化有效终审清单（`last-judge-verdict.md` + `judge-verdict.tmp` 原子替换 + 跨 `verify-evidence` 失败隔离）并在第 2/3 轮封账核销时字面注入防移动球门，遇 `ESCALATION_REASON: ISOMORPHIC_STOP_LOSS` / `ARCH_CONTRACT_CONFLICT` 立即 `exit 42` 熔断；④ 在 `flock` + `O_NOFOLLOW` 保护下自动归档 `NON_BLOCKING_MINORS (P2/P3)` 至共享台账。
  - 新增 `scripts/release-preflight.sh continue-sealed <vX.Y.Z> --human-approved [--decision "<text>" | --decision-file <path>]`，支持统一 64 KiB 字节上限、禁止态非零拒绝、SHA-256 防私改与软链接拒绝、环境变量隔离（`qa_reset_state_vars`）、5 轮物理上限以及人类拍板后同 `HEAD` 直接复核。
  - 新增自动化 E2E 回归套件 `tests/test_anti_drift_gates.py` 并纳入 `scripts/verify-playbooks.py`（快速与全量模式双覆盖）。
- **存量 CI 深度体检与 Option A 显式授权同单代改（PR #10）**：
  - 升级 `scripts/yh-wf.py` `audit_legacy_ci_workflows`（PyYAML 与 Ruby YAML AST 双后端同构实现，含 `<<` 锚点列表急切求值与静态矩阵 `runs-on` 解析），内置闭式栈底非 Draft 门控白名单与闭式主干 `cancel-in-progress` 白名单，精准检出存量 `ci.yml` 的五类高频隐患并输出可执行整改建议。
  - 新增 `detect_contract_path_candidates`（`inspect` 上报 `suggested_contract_paths`），主动识别架构契约核心路径并建议写入 `.contract-paths`，减少 `contract-spine` PR 先跑 `light` 后再重跑 `heavy` 的等待开销。
  - 贯穿 `skills/yh-workflow-bootstrap/SKILL.md` 与两份同构母版 Stage 1 体检确认单及 Stage 4.2c / 4.3 流程（含暂存区洁净前检 `_PRE_STAGED` 守卫）：默认严禁静默改写存量 `ci.yml`，在用户明确勾选 Option A 授权后通过 `APPROVED_LEGACY_CI_FILES` 精确暂存并随同单治理 PR 一并落地。
- **闭式合后栈同步守卫 `post-merge-sync-check`（PR #10）**：
  - 在 `scripts/local-peer-review.sh` 与独立 `scripts/yh-wf.py` 中同步新增 `post-merge-sync-check` 子命令：在 `gh stack merge` 前实时通过 `git ls-remote` 采集远端 OID 基线，合后闭式核验工作区干净、`needsRebase == false`、精确 `refname` 匹配（`for-each-ref`）、`merge-base --is-ancestor` 退出码三态分离（`0`/`1`/`>1`）、`local_oid == pre_merge_oid` 与不可变 OID `local_tree == remote_tree`。
  - 满足全部等价条件时通过原子 CAS `git update-ref --stdin` 安全对齐非 FF 本地引用（零 `reset --hard`，彻底避免冗余 `gh stack sync` 强推取消刚启动的 GitHub CI）；遇到并发修改、缺失基线或读取异常立即 Fail-Closed 拦截。

### Changed

- **已获批后增量复审锚定（PR #11）**：
  - `scripts/local-peer-review.sh r1` 在已有有效 `APPROVED` 与匹配 `state.env`、父基线未回退、计划未换版且未从 `standard` 升级为 `contract` 时，自动将复审 Diff 锚定到 `OLD_APPROVED_SHA..HEAD`（含锁文件快速放行路径 `state.env` 持久化与已登记 `human-decisions.md` 校验继承），彻底避免发版/热修追加提交反复重审已放行历史代码；历史改写/父基线回退/计划换版/升级契约深审时自动 Fail-Closed 回退全量 `MERGE_BASE..HEAD`。
- **合后复用同 Worktree 排障 SOP 与薄 `contract-spine` 分层规范（PR #10）**：
  - 在 `skills/ship-stack/SKILL.md`、`docs/agent-playbooks/01-daily-feature-and-bugfix.md`、`docs/agent-playbooks/04-pr-governance-and-rework.md` 及两份母版中补充合后同 Worktree 切分支安全步骤（`gh stack unstack --local && git fetch origin && git checkout -b fix/<slug> origin/<trunk>`），并强化先合 1 个薄 `contract-spine` PR 再展开大实现的微栈实践。
- 同步更新全套内置离线包与回归测试（`tests/test_tiered_ci.py` + `tests/test_anti_drift_gates.py`）。

## [3.4.1] - 2026-12-30

对应母版版本：`MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md` **`v3.4`** / `ORCA_FLEET_GOVERNANCE_PLAYBOOK.md` **`v2.4`**（100% 向后兼容 `v3.4.0`，支持一键无损热升级）。

### Added

- **双工作流三级分层 CI 与零停机 Expand-Contract 演进（PR #5、#6、#7）**：
  - 将秒级元数据门禁 `.github/workflows/agent-pr-gate.yml`（`governance-and-verify` + `Gate 4c` 防绕过鲜度校验）与独立分级验证工作流 `.github/workflows/agent-pr-verify.yml`（`tiered-verify`，零 `edited`/`labeled`/`unlabeled` 触发、`cancel-in-progress: true`）彻底解耦——`gh pr edit` 修改 PR 描述零重测（~7s），非栈底与 Draft PR 走 `skip`，纯文档走 `docs-skip`，普通栈底小 PR 走快速 `light`（`--fast` ~1min），触碰契约/治理路径、`full-ci` 标签、`merge_group` 或 `push: main` 走全量 `heavy`。
  - 新增 `yh-wf.py apply` 分级配置与生命周期栅栏参数（`--light-verify-cmd`、`--heavy-verify-cmd`、`--docs-skip-exclude`、`--heavy-path-regex`、`--allow-unconfigured-verify`、`--contract-gate5`），在确认远端 `rules/branches/{trunk}` 双检查 Ruleset 与 `agent-pr-verify.yml` 生效后方可安全剥离旧 `Gate 5`；`yh-wf.py inspect` 同步新增存量未过滤 PR CI 审计 `legacy_ci_audit`。
  - 本仓 `.github/workflows/verify.yml` 接入同源共享分层核心，实现普通小 PR 走 `verify-light`（单 Python 3.12 `--fast`）跳过重型双版本矩阵、`push: main` / `tags: v*` / `heavy` 走全量 `verify-heavy`（Python 3.9 + 3.12）。
- **按客户端分面安全去重（`--skills-mode repo|plugin`）（PR #7）**：
  - 彻底解决安装全局 `yh-project-workflow` 插件后在 Antigravity `/` 菜单出现重复 `/ship-stack` 与 `/ship-release` 的问题。
  - `yh-wf.py inspect` 分客户端上报 `yh_project_workflow_agents` 与严格核验 `installed_plugins.json` + `settings.json` 的 `yh_project_workflow_claude`，只读输出 `duplicate_skills_detected`、`duplicate_skill_surfaces` 与 `recommended_skills_mode`。
  - 显式传入 `--skills-mode plugin` 时仅对已验证存在全局插件替代的客户端面跳过或原子清理冗余副本（例如仅装 Antigravity 插件时去重 `.agents/skills/ship-{stack,release}` 同时原样保留 `.claude/commands/` 自定义命令），严格拒绝仓库内外软链父目录删错并支持事务失败回滚；两份母版 Stage 4.3 `git add` 同步升级为动态感知已存在与已追踪删除路径（保持可选文件非强制暂存语义）。
- **需求指北针 Plan-to-Diff 强制对账、小步流式合入与防评审泛化治理（PR #2、#3、#4）**：
  - `/ship-stack` 确立默认 **1-PR 做完即合主干** 节奏与 `<= 5` 层微栈上限；新增自主 `plan` 跨模型评审封存（`plan-state.json`）并在 `r1` 强制做 Plan-to-Diff P1 对账，防止计划承诺静默缩水。
  - 固化 **P0/P1 唯一阻断 + `<git-common-dir>/yh-workflow/minor-ledger.md` 持久 P2/P3 台账（`local-peer-review.sh minors`）**、**2 轮同构打回 `ISOMORPHIC_STOP_LOSS`（`exit 42`）止损**、**非安全边界防泛化 P1 门槛**，以及人类拍板裁决透传参数 `continue-sealed --human-approved --decision`（`human-decisions.md`）。
- **发版建单与二进制资产发布解耦策略（PR #1）**：
  - 新增 `DEFAULT_RELEASE_ASSET_PUBLISHER` 四态策略（`external-deploy`、`ci-workflow`、`source-only`、`local-explicit`，默认 Fail-Closed 禁止本地误传资产）、`scripts/release-preflight.sh publish-plan` 与 `verify-artifacts` 子命令。
  - 支持源码仓自身显式 `--allow-self-dogfood` 闭环自举验真。

### Changed

- 更新 `README.md` 增补各客户端插件与存量业务仓一键更新指南，完善 `tests/test_tiered_ci.py` 20 项分级 CI、生命周期栅栏、分面去重及变异守护回归测试（全量 E2E 检查达 `92,055` 项）。

## [3.4.0] - 2026-12-24

对应母版版本：`MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md` **`v3.4`** / `ORCA_FLEET_GOVERNANCE_PLAYBOOK.md` **`v2.4`**。

### Added

- **裸机依赖幂等自动补装（Stage 2.0 `render-stage2-script`）与严格零登录介入边界**：
  - 在用户确认阶段 1 体检单后，按需幂等安装缺失的 `wt`（Worktrunk）、`gh`（GitHub CLI）、`gh-stack`（仅在检测到 `gh auth status` 已登录时安装）以及 `Superpowers`（`obra/superpowers`）与 `Compound Engineering`（`EveryInc/compound-engineering-plugin`）。
  - 为尚未登录客户端插件市场或使用 `OpenCode` / `Cursor` 的环境提供免认证公开 HTTPS `git clone` 兜底同步至 `~/.agents/skills/`（支持多层嵌套 `SKILL.md` 扫描）。
  - **严格零登录介入**：全流程（Stage 2.0 与 Stage 4.3）绝不代跑 `gh auth login` 或客户端交互式 OAuth 授权；未登录 `gh` 时先 100% 完成本地治理文件确定性落盘与分支提交，再输出单行登录后收尾命令交由用户自主执行。
- **评审器四层配置管理 CLI（`yh-wf.py configure-reviewer`）与三档推理强度（Thinking Effort）自动路由**：
  - 支持 `FAST`（默认 `medium`：`plan`、`r3`、`contract-spec-r3`）、`STANDARD`（默认 `high`：`r1`、`r2`、`release-preflight.sh judge`）与 `DEEP`（默认 `xhigh`：`contract-spec`、`contract-spec-r2`、`contract-r1` 及自动升档为 `contract` 模式的 `r1`/`r2`）三档推理强度与按档位/按 CLI 独立指定模型（`--<cli>-model`、`--<cli>-fast-model`、`--<cli>-deep-model`）。
  - 对不支持高阶推理参数（如 `xhigh`）的模型，在 `agy`、`claude`、`codex` 运行时自动降级重试（`xhigh -> high -> 模型默认`），在 `opencode` 仅当显式指定 `provider/model` 时附加 `#variant`。
  - **四层零污染实时优先级**：`进程环境变量` > `当前工作树 .wt-meta/reviewer.env` > `主工作树 .wt-meta/reviewer.env（linked Worktree 实时继承）` > `用户全局 ${XDG_CONFIG_HOME:-~/.config}/yh-workflow/reviewer.env`。同层内宿主/档位专属键优先于通用键，空值（`KEY=""`）视为未设置以支持向下透传，且 `.worktreeinclude` 不静态拷贝 `.wt-meta/reviewer.env` 以防冻结快照覆盖主工作树实时配置。

### Changed

- **统一四大现代编码客户端 CLI（`agy`、`claude`、`codex`、`opencode`）并退役旧版独立 CLI**：
  - 全面统一至 `agy`（Google Antigravity）、`claude`（Claude Code）、`codex`（OpenAI Codex CLI）与 `opencode`，保留 `.gemini/config/plugins/`、`.gemini/worktrees/` 目录兼容与 `gemini-4-neon` 等模型 ID，同时在运行时显式拦截已退役旧版 CLI 调用（退出码 `1`）。
  - `yh-wf.py apply` 无损热升级时自动识别并清空旧版写死在脚本中的内置或已退役 `DEFAULT_PEER_CMD`，同时保留用户自定义外部评审包装脚本与自定义 `Gate 5`。
- **双模式评审策略（默认 `self` 开箱闭环 + 可选 `cross` 双重异构评审，严禁 `off`）**：
  - 默认 `PEER_REVIEW_MODE="self"`：单客户端订阅开箱即通过全新、无状态、只读沙箱子进程完成 `plan/contract-spec -> r1..r3 -> judge` 全链路独立盲审闭环。
  - 可选 `PEER_REVIEW_MODE="cross"`：同时强制校验 **CLI 客户端身份异构** 与 **底层模型厂商家族异构（`anthropic` / `openai` / `google`）**，支持在 `agy`、`opencode` 等多厂商宿主中通过 `GENERATOR_MODEL` 精确消歧，不满足异构条件时返回退出码 `2` 阻断盲选。
  - 全面禁用 `off`（传入 `off` / `none` / `disabled` / `false` / `0` 立即返回退出码 `1`）。

### Security

- **零代码执行配置解析与全路径软链逃逸防护**：Bash（`awk` + `printf -v`）与 `yh-wf.py` 均采用严格键名白名单与安全字符白名单解析 `reviewer.env`，彻底杜绝 `source` / `eval` 命令注入；全面拒绝读取、写入或清理软链指向的 `reviewer.env`、父配置目录、`.wt-meta/env.sh` 以及 `.wt-meta/{peer-review,release-qa}` 状态与审批印章路径。
- **双层只读评审隔离与 `exit 42` 机械防篡改硬熔断**：
  - 第一层启用各 CLI 原生只读沙箱与变长参数 `--` 边界隔离（`agy --sandbox --disable-slash-commands`、`claude --permission-mode plan --tools "Read,Glob,Grep" --disallowedTools ... --`、`codex exec --sandbox read-only ... -- -`、`opencode run --agent plan`）。
  - 第二层通过 `snapshot_worktree_fingerprint` 对工作区跟踪/未跟踪文件、被忽略的 `.env*` 与 `.worktreeinclude` 文件、`.wt-meta`（豁免发版实机运行态 `release-qa/*/{isolated-home,staged-app}`）、`config.worktree`、默认 `.git/hooks` 与自定义 `core.hooksPath`（含可执行权限位）以及保序共享 `.git/config`（豁免兄弟工作树并发 `branch.*`、`remote.*.gh-resolved`、`worktrunk.*` 状态更新）做前后一致性校验；任何越权写盘立即触发不可自动重试的退出码 `42` 硬熔断（Orca 模式同步点亮 `--unread` 告警）。

## [3.3.0] - 2026-12-24

对应母版版本：`MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md` **`v3.3`** / `ORCA_FLEET_GOVERNANCE_PLAYBOOK.md` **`v2.3`**。

### Added

- 首发跨客户端开源插件与三大核心技能套件（`/yh-workflow-bootstrap`、`/ship-stack`、`/ship-release`），原生适配 Claude Code、Google Antigravity（`agy`）、OpenAI Codex CLI、Vercel `skills` CLI 与离线 `install-skills` 安装。
- 首发 Python 3.9+ 纯标准库零依赖确定性编译 CLI `scripts/yh-wf.py`（支持 `inspect`、`apply`、`render-agents-template`、`render-stage4-script`、`install-skills` 及保留自定义 `Gate 5` 与 `CODEOWNERS` 的无损热升级）。
- 内置分层前置审查与 `contract-spine` 六维脊柱契约深审、封账前 `/ce-compound mode:headless` 经验同车沉淀与受保护根文件防污守卫、瞬态 `release/vX.Y.Z` 快照隔离与四维实机「一图一测」多模态发版门禁（`scripts/release-preflight.sh`）。
- 建立 `scripts/verify-playbooks.py` 全量 AST、Bash 语法、双母版同构性、隐私路径扫描、官方插件 Schema 与沙箱 E2E 自检矩阵（GitHub Actions 覆盖 Python 3.9 与 Python 3.12）。
