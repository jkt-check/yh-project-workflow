# 04 · 左移封账单调收敛、`posture:stack-land` 自动级联合入与防雪崩熔断 SOP

## 一、 四道自动化防线与状态机流转
1. **Gate 0 · 分层前置审查（单域 30s 微审 vs 跨模块 `contract-spec` 六维封账深审）**：常规单域任务跑 `scripts/local-peer-review.sh plan <plan.md>`；跨 Worktree 架构蓝图（`docs/specs/<module>/design.md`）强制跑 `scripts/local-peer-review.sh contract-spec <design.md>`（及 `contract-spec-r2`）挂载仓库上下文拿 `SPEC_APPROVED` 印章，未拿章前代码 `r1` 硬拒收。
2. **Gate 1 · 本地无状态封账单调收敛（常规 5 条 vs 脊柱契约六维深审 8 条）**：常规层跑 `local-peer-review.sh r1 <父分支>`，脊柱契约层跑 `contract-r1`（或触碰契约/Schema/IPC 路径自动升档，强制校验序列化黄金单测）；需修补则独立 commit（同提交绑定回归单测）后跑 `r2` 仅审增量补丁；若账单单调收敛剩局部边界或单测尾项，自动静默进入封账态 `r3` 免重置收口（补单测与确定性修复全程零请示；CLI 限流退出码 `3` 免扣轮次）；仅在发散死锁、纯申诉驳回、契约冲突或 `r3` 满轮未过时返回退出码 `42` 交人类 30 秒拍板（人工放行续修用 `continue-sealed --human-approved`，严禁 Agent 擅自调用或 `reset`）。
3. **Gate 2 · 云端 `Gate 4b` 契约防夹带与双挡位自动排水**：触碰共享契约/Schema/IPC 路径的 PR 由 CI `Gate 4b` 强校验 `contract-spine` 标签并走 `posture:stack-ready` 停绿灯等人类拍板；常规业务变更自动排水：
   - **`>= 2` 层受管栈**：`gh stack submit --auto --open` 创建正式 Open PR 栈，补充各层 `Declared File Bounds`，执行 `gh stack bottom` 回到栈底分支并通过 `gh stack view --json` 确认栈底纯数字号 `<PR_1>` 后启动 `/ce-babysit-pr #<栈底PR_1> posture:stack-land mode:pipeline`——栈底绿灯即自动执行**不带 `#`** 的 `gh stack merge <PR_1> --yes --squash`（严禁在 Shell 中传 `#<PR_1>` 以免 `#` 后参数被当作注释丢弃而误合整栈；若 `<PR_1>` 与栈编号冲突则改用 `gh pr merge <PR_1> --squash`）+ `gh stack sync --prune` 级联 Rebase 上层并重推，逐层循环直至全栈落入 `main`。
   - **单层独立 PR**：`/ce-babysit-pr #<PR> mode:pipeline` 盯修至 CI 绿灯稳态后执行 `gh pr merge <PR> --squash`。
4. **Gate 3 · 防雪崩急停保险丝**：若触发 CI 门禁红灯无法自愈或 `gh stack sync` 撞上并行冲突，服务端 Ruleset 物理拒止合入并挂起 `escalate:human` 标签，绝不污染 `main`。整栈合入后运行 `gh stack sync --prune`，并在主仓库 `git pull --ff-only` 与 `wt remove <起始分支>` 回收槽位。

## 二、 堆叠 PR 的三级 CI 分层与防雪崩规范（并非每层都要跑全量重型 CI）
1. **非栈底 PR 零重型 CI（无需手动切 Draft 即可兼容 `ce-babysit-pr`）**：`agent-pr-gate.yml` 已内置 `steps.shas.outputs.run_gate5` 判断——当 PR 为非栈底（`base_ref != default_branch`）或 Draft 时，仅运行秒级 `Gate 0–4b` 元数据/边界/行数门禁，自动跳过 `Gate 5` 构建测试；待底层合入后该 PR 自动成为栈底（`base_ref == default_branch`）再跑完整构建测试。因此上层保持 **Open** 状态既不会引发整栈重型 CI 雪崩，也不会触发 `ce-babysit-pr` 遇 Draft 自动停机。
2. **项目自有重型 CI（如 `.github/workflows/ci.yml` 的全量 Rust / Playwright / Vitest）标准改造三原则**：
   - **仅响应代码与就绪事件**：`on: pull_request: types: [opened, synchronize, reopened, ready_for_review]` + `merge_group:`（**严禁**监听 `edited` / `labeled` / `unlabeled`，防止修改 PR 描述或加标签反复重跑重型 CI 或用 `skipped` 覆盖红灯）；
   - **栈底门控 + 路径分流**：重型测试 job 统一加 `if: github.event_name != 'pull_request' || (github.base_ref == github.event.repository.default_branch && !github.event.pull_request.draft)`，并按改动目录拆分 `rust` / `frontend` / `contracts` 分流（纯后端改动跳过前端 E2E/Vitest/tsc，纯前端改动跳过后端全量编译单测，跨界契约全跑），末置单一 `ci-gate` 汇总 job；
   - **中间层合并取消冗余 `push: main`**：`push` 触发的重型工作流配置 `concurrency: { group: ci-push-${{ github.ref }}, cancel-in-progress: true }`，连续滚栈时自动取消中间层冗余跑测，只保留最终状态跑绿；支持 GitHub Merge Queue 的仓库优先启用批量 `merge_group` 合并。
3. **Minor 台账集中清理、2 轮止损与人类裁决透传**：PR 落地门禁期间严禁为 P2/P3 / nitpick 提交修复或重跑 CI，统一自动加锁归档至 Git 公共目录持久台账 `<git-common-dir>/yh-workflow/minor-ledger.md`（跨 Worktree 回收保留且与 `.wt-meta` 指纹隔离，查看 `scripts/local-peer-review.sh minors`）或仓库 `[Ledger] Minor Review Backlog` Issue，攒批后单开 `chore/minor-cleanup` PR 清账；同类安全/正则启发式规则连续 2 轮同构打回即触发 `ISOMORPHIC_STOP_LOSS` 硬熔断，非安全边界便利工具的极罕见人工合成语法边角料在已有安全兜底时严禁判 P1 阻断；人类通过 `continue-sealed --human-approved --decision "<裁决>"` 拍板收窄范围或降级 P2 后，裁决自动持久化并注入下一轮无状态评审 Prompt 强制生效。
