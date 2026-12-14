# Codex Git 工作区与代码图

通用决策、授权和审查条件见[Git 工作区生命周期](../shared/git-workspace-lifecycle.md)。以下保留原章节编号，供 Codex 操作路由。

### 3.4 新角色 Session 的 workspace 路由

按当前 callable schema 在以下路线中选定实际可寻址目标：

| 路线 | 要核对的事实 |
|---|---|
| 既有 local checkout | 工具返回的准确 projectId/host/path；分支变化沿原checkout |
| 新 managed worktree | 已批准 parent、host、starting state和平台provenance；由平台分配新目录 |
| 既有或长期共享 worktree | exact path 的 saved-project/local 路由；需要手工注册时预先说明该步骤 |

原生工具要求 returned projectId 时使用实际返回值；枚举漂移按 usage §1 诊断。
一个 managed chat 的能力按工具契约使用；多会话共享另核其准确长期路由。
携带 dirty 的 working-tree starting state 需覆盖其所有权和重复副本风险。
来源writer交接后才由接收方继续。

调用前核对当前路线；host/path/starting state 或必需模型等材料变化按其决定权处理。
STALE_CWD 停止写入型派发。现有task可读其他路径，不把它变成另一个checkout的writer；
接续者使用该checkout的准确cwd。创建与双向消息权限沿 Phase §7.7。

### 3.5 Worktree relocation

移动使用已批准的准确 source/destination、writer、任务处置和回退安排。
先记录 HEAD/common-dir、dirty所有权、worktree注册及受影响的task/runtime引用。
原writer交接，旧cwd会话和占用进程释放目录后执行。

手工worktree从其外部用 Git-native move；平台拥有的目录使用平台路线。
权限/句柄失败时保留两端现场并核对注册，停止依赖写入。成功需核对新路径、
HEAD/index/dirty边界、旧路径消失及注册唯一性。部分状态沿批准的反向Git移动回退。

旧cwd任务标记 STALE_CWD；新路径完成当前工具需要的注册/可寻址核验后接续。
只更新路径、owner及恢复入口；其他Git或业务效果用其覆盖授权。

### 4.3 CodeGraph / CRG 分工、索引与生成产物

按问题选择工具，并复用身份、覆盖和新鲜度仍有效的结果。

| 工具 | 使用时机 | 用途 |
|---|---|---|
| CodeGraph | 已有可用索引时，定位实现、符号、调用和依赖 | 用 codegraph_explore 取得源码和调用路径；配置、文档及未覆盖内容读源文件 |
| CRG | 稳定变更需要结构影响、affected flows 或测试缺口上下文 | 缩小作者或 R 的检查范围；已回答的问题复用结果 |

实际判断使用源码、必要验证和适用审查。图缺失、陈旧、失败或范围不符时，
记录限制并读源码；项目明确要求图证据时先满足该项合同。

只有配置且获准使用本机索引维护工具时，才在开发会话开始、恢复或切换 checkout 后针对实际根目录执行该工具的 ensure。入口由用户配置提供。没有该能力时读取源码，其他 Harness 仅读取已有的可靠索引。下文说明一种可选的双索引实现。

该入口按 root 复用维护进程，首次依次建 CodeGraph、CRG，补扫 tracked 和
未被 ignore 的 untracked 支持源码，包括无 HEAD 的仓库。CodeGraph 复用
原生文件选择器、daemon 和跨进程写锁；CRG 使用原生增量/后处理 API，
文件事件及每 60 秒补查维持更新。返回 ready 后记录本次初始化/补扫完成。
空仓库在出现支持源码时再运行。

状态归 ~/.codex/scripts/code_graphs.py 和
~/.codex/state/code-graphs/<root-key>/。检查使用 status --repo；
停止维护使用 stop --repo。应用重启后可复用仍运行的进程，系统重启或
进程退出后由下一次获准开发的 ensure 恢复。项目暂停时维持已有图维护，
用户明确要求停止维护时执行 stop。

当用户已有相应维护授权时，沿用该授权执行本地索引初始化与后续维护。
只读调查及独立 R 使用已有索引，无索引时读源码。
获权 Codex 作者通过 ensure 执行初始化和维护。同一 root 的 CRG 统一经此入口
写入；发现另一活动 watcher、版本/数据库不兼容或维护失败时，保留状态、
读源码并报告具体缺口。安装、升级、迁移或新共享索引按其实际授权处理。
Claude 的具体查询和启停分工见 multi-harness-coordination.md §3.6。

**项目绑定与查询。** 核对准确 root 和数据库：默认
.codegraph/codegraph.db、.code-review-graph/graph.db；已配置外置路径按
实际解析结果核对。先检查数据库存在，缺失时跳过可能建库或迁移的
status/stats 探测。维护需求交获权作者执行 ensure。

新鲜度关联文件变化/哈希、同步结果或 stale/coverage 信号。用代表性源码
查询检查所需覆盖。首次启用或修复更新故障时，优先复用真实变更的增量
证据；仍需探针时，由获权作者在任务临时面制作、核验、移除并同步。
记录未解析、排除、动态调用和 untracked 覆盖缺口。

CRG 的现有查询入口为 get_minimal_context_tool、list_graph_stats_tool、
detect_changes_tool，以及针对具体问题的 get_impact_radius_tool、
get_affected_flows_tool 和 bounded query_graph_tool。确认当前版本的读取
副作用后，传准确 root、base 和 changed-file list；未提交检查使用相应
HEAD baseline 并核相关 untracked。目标与 checkout 不匹配时报告范围差额。
本条查询范围为本地索引读取；其他写工具或 cloud embedding 另按实际授权。

**CRG 2.3.9 的已验证限制（2026-10-26）。** 普通 build 只枚举 tracked，
update --base HEAD 的 diff 遗漏新 untracked。涉及这些文件时核对路径并集。
既有 ensure 使用原生 incremental_update(..., base="HEAD", changed_files=...)
传入 tracked diff 与 git status --porcelain=v1 -z --untracked-files=all 的
相对路径并集，再调用 run_postprocess(repo_root=...)。检查 errors/status、
warnings、postprocess_failed/postprocess_contended、所需符号和文件哈希，
按实际所需覆盖处置警告。ignore 和语言覆盖继续适用；版本变化后核实际行为。

tracked 生成物、lockfiles、migrations 和 snapshots 按项目合同维护。
代码图数据库、缓存和临时探针留在获准的非提交区域。共享输出和 ignore
由项目 owner 维护，个人 global ignore 按宿主配置权限处理。native selector
误纳排除材料时，修复相应 producer/ignore 或报告覆盖缺口。

### 4.4 完整结果、覆盖与 UNKNOWN

保留 findings、相关输入及覆盖缺口。作者修复本次结果所需缺陷并核验，
由同一有效 R 复审受影响部分；未受影响的覆盖复用。非阻断改进进入已有
待办或交付说明。必要覆盖缺失时，先补证或调整动作，再作通过结论。

### 4.5 Finding 处置、收敛与累计 Commit Attempt

在既有任务或项目记录中保留原始失败、累计 findings、修复和当前结论；
后续交接引用记录及本次差额。换任务、工具或版本时继续沿用同一工作对象。
按改变的行为安排必要检查，生产者检查先于消费者。

### 4.7 验证时机与大 Diff

按行为影响安排检查；需要独立 R 时，在结果可独立验证后送审。

### 4.8 提交与 Closeout Report

验证和适用审查完成、提交权限已覆盖后提交。成功后在正常交付中给出：
短提交标识、改动用途、验证结果、需要 R 时的结论及记录链接、剩余事项。
完整提交标识和审查记录放既有回执。失败或结果不明时，报告已知状态、
缺口及下一动作。

### 4.9 Phase Workspace 与提交衔接

已批准的 Team/Phase 合同沿原有接受与 writer 交接路线运行，提交触发仍按
§4.1 判断。集成、推送、PR 和清理按 §§5–6 的授权执行。

---

### 5.4 Phase 完成状态

集成、保留、待办和获准丢弃在已有当前状态中分别记录。阶段完成沿实际验收合同：
已完成集成/收尾，或用户接受明确的pending/retained处置并登记下一owner。
后续工作默认从已集成base开始；从未集成parent开始的stacked工作需覆盖该依赖的授权。

### 5.5 Stacked Phase reconciliation

记录parent/child的准确baseline、owner、目标base、集成状态和retarget策略。
parent仍是child基线时保留它。原parent无变化快进后核验祖先关系再更新记录；
squash/rebase/merge或冲突产生不同结果时按批准retarget策略或用户决定处理。
验证最终差异并按§4触发相应审查，再完成parent清理。
