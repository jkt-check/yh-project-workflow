# PROJECT_CONTEXT — yh-project-workflow 源码仓架构与维护铁律

## 1. 仓库定位与单一事实源（Single Source of Truth）
- 本仓是跨客户端多 Agent 研发与发版治理套件 `yh-project-workflow` 的源码仓与插件分发仓（零第三方 Python 依赖、零 MCP 运行时开销，兼容 Python 3.9+ 与 macOS/Linux POSIX Bash 3.2+）。
- 两份根母版为全仓唯一事实源：
  - `MULTI_AGENT_BOOTSTRAP_PLAYBOOK.md`（Pure-CLI Worktrunk 路线）
  - `ORCA_FLEET_GOVERNANCE_PLAYBOOK.md`（Orca Fleet 路线）
- 确定性编译器 `scripts/yh-wf.py` 直接从母版解析并编译目标仓的治理脚本、工作流与手册；`skills/yh-workflow-bootstrap/` 内保存用于独立离线技能安装的同步副本（`references/*.md` 与 `scripts/yh-wf.py`）。

## 2. 本仓自身 Dogfooding 机制与日常开发流
- `scripts/yh-wf.py inspect` 会上报 `is_source_repository: true`。
- 为防止误把本仓当普通业务仓覆盖，裸运行 `yh-wf.py apply --target <本仓>` 默认拒止；维护者在本仓显式传入 `--allow-self-dogfood` 即可部署与热升级本仓自身的治理引擎（自动跳过与根目录 `skills/` 重复冲突的 `.agents/skills/` 和 `.claude/commands/`）。
- **插件仓根文件洁净约束**：由于本仓同时发布 Claude Code 插件（`.claude-plugin/plugin.json`）与 Antigravity 插件（`plugin.json`），根目录放置 `CLAUDE.md` 会触发 `claude plugin validate` 警告、放置 `AGENTS.md` 会触发 `agy plugin validate --strict` 警告（且绝不可移入 `rules/` 以免污染下游用户全局会话）；因此本仓维护规范统一落在 `docs/PROJECT_CONTEXT.md`、`REVIEW.md` 与 `docs/agent-playbooks/*`。
- **本仓日常开发与校验命令**：
  - 本地快速确定性校验（`DEFAULT_VERIFY_CMD` / ~15 秒）：`python3 scripts/verify-playbooks.py --fast`
  - 同步技能离线包与本仓自举产物 + 快速校验：`python3 scripts/verify-playbooks.py --sync-bundle --fast`
  - 合入前全量测试与 E2E（CI `verify.yml` & `Gate 5` & `RELEASE_BUILD_CMD`）：`python3 scripts/verify-playbooks.py --sync-bundle`
  - 本地无状态封账评审（修改治理/母版路径时传 `ALLOW_GOVERNANCE_EDIT=1`）：`ALLOW_GOVERNANCE_EDIT=1 scripts/local-peer-review.sh r1`（查看非阻断 P2/P3 台账：`scripts/local-peer-review.sh minors`）
  - 本仓发版策略：`DEFAULT_RELEASE_ASSET_PUBLISHER="source-only"`，通过 `scripts/release-preflight.sh` 闭环。
- `--sync-bundle` 会同步更新 `skills/yh-workflow-bootstrap/` 离线副本与本仓自举产物（`scripts/local-peer-review.sh`、`scripts/release-preflight.sh`、`REVIEW.md`、`docs/agent-playbooks/01..05`、`.github/workflows/agent-pr-gate.yml`），且 `verify-playbooks.py` 会通过 `--dry-run` 强校验零漂移。

## 3. 强约束与雷区
- **双母版同构约束**：两份母版中内嵌的 15 段 Python heredoc（`python3 - <<'PY'`）及 CI `Gate 2`–`Gate 4b` 脚本必须 100% 一致；`ORCA_FLEET_GOVERNANCE_PLAYBOOK.md` 不得误写 CLI 路线版本号。
- **Shell 可移植性**：母版脚本必须在 macOS BSD 工具链 + `/bin/bash 3.2` 与 GNU Linux 上同时通过；严禁在 `sed -E` 字符类中使用 `\t`（macOS BSD `sed` 会把 `\t` 匹配为字母 `t`！统一使用 POSIX `awk` 与 `[[:blank:]]`）。
- **插件包洁净度**：严禁引入 `.mcp.json`、`mcp_config.json`、个人本机绝对家目录路径、UTF-8 BOM、CRLF 或缺少末尾换行符的文件；`skills/*/SKILL.md` 禁用 em-dash/en-dash，列表前须留空行，且须通过 `claude plugin validate` 与 `agy plugin validate --strict`。
- **隐私与零登录介入**：禁止任何脚本主动调用 `gh auth login`；严禁引入已退役旧版 CLI 名称。
