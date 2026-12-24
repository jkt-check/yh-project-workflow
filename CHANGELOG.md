# Changelog

本文件记录 `yh-project-workflow` 套件（含跨客户端 `skills/`、`scripts/yh-wf.py` 确定性编译器以及 `Pure-CLI` / `Orca Fleet` 双同构自举母版）的所有重要变更。版本号遵循 [Semantic Versioning 2.0.0](https://semver.org/lang/zh-CN/)。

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
