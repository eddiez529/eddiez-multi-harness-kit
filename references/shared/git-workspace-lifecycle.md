# Git Branch, Worktree, And Integration Lifecycle

## 1. 适用范围

本文管理准确 checkout、Git 操作、审查提交、集成和清理。
效果与共享保护引用 [AGENTS](../../instructions/shared.md#authority-and-protected-effects)；
职责沿实际 Charter，原生派发沿 Phase §7.7。

## 2. 核心模型

复用适当的现有 branch/checkout。工作线按成果定义；并行隔离按共享状态和实际
写面判断。集成由现有负责人完成，验证受影响的组合结果。
旧合同的分支/阶段映射沿其约定；普通 Direct 按当前交付范围选择分支。

## 3. Workspace 决策

### 3.0 目录与产物落点

开发、测试、下载和导出使用已授权工作区及现有目录约定。
命令运行前核实 cwd、实际输出和收尾责任。正式成果放交付位置。临时验证优先使用宿主任务目录或获准的任务子目录，按需为子进程指定输出，不修改整机默认或随意散写盘根。系统临时区、正常工具缓存、平台托管 worktree 和已批准
外部目录按原用途使用。其他外部落点先说明准确路径、用途、保留/清理方式并取得授权。

收尾仅处理本任务拥有、已可丢弃且清理权限覆盖的产物；保留仍在使用、归属不明、
承载恢复证据或未交付成果的目录。临时输出及图缓存按项目 ignore 约定排除提交。

### 3.1 创建前检查

核实 root/git-common-dir、branch/HEAD、准确 base、worktree provenance、
staged/unstaged/untracked 所有权及现有使用者。detached HEAD 或所有权未明确时，
先解决切换条件；base 使用实际分支。新会话的精确路由在创建前一并确定。

### 3.2 Branch 决策

需要 PR、独立回退、保护现有工作或并行时使用适当分支；低影响原地工作复用获准分支。
沿项目命名，通常使用 codex/ 前缀。已批准的 branch policy 允许责任 owner 完成
create/switch/verify 及交接；内部 slices 复用分支。

### 3.3 Worktree 决策

为无关 dirty、仍在使用的 checkout、并行或明确隔离要求使用 worktree。
识别 linked worktree 与 submodule，先用可用原生工具；能力不足时按已授权
Git 原生路线处理。复用目录约定，项目内目录先确认 ignore，记录 path/branch/owner。
在正确专用 worktree 内直接工作，避免嵌套 checkout。
依项目授权做 setup 和相关 baseline 检查；记录既有失败并判断是否影响当前工作。

### 3.4 新角色 Session 的 workspace 路由

应用本文的共用约定，并按需读[Codex 专属操作](../codex/git-workspace-codex.md)。

### 3.5 Worktree relocation

应用本文的共用约定，并按需读[Codex 专属操作](../codex/git-workspace-codex.md)。

## 4. Phase、独立 Review 与 Commit Gate

共享保护沿全局 AGENTS 的 Authority And Protected Effects 执行。

### 4.1 触发、角色与权限

普通可逆工作由作者自查后按已有授权提交。以下变化触发独立 R：安全、
权限、数据损失防护、生产效果、核心行为，或适用项目审查门、用户明确要求。
提交、amend、squash、merge-commit 本身不触发独立 R；按最终内容和效果判断。

| 影响 | 触发 R 的例子 | 自查的例子 |
|---|---|---|
| 安全与权限 | 改认证、角色权限、凭据读取或外传路径 | 修复同一说明的错字、链接 |
| 数据损失 | 删除数据、覆盖持久状态、修改迁移和回滚逻辑 | 读取日志，修改临时展示排序 |
| 生产效果 | 部署、重发生产请求、改变运行调度或写入目标 | 离线样本检查、记录已有回执 |
| 核心行为 | 改金额、交易阈值、状态转换、公共接口兼容行为。规则扫描即使只读现役配置，改变纳入范围、待办去重或结项回填也属于核心行为变更 | 有针对性验证的等价内部整理、局部样式。例如只改待办页文案或布局，扫描、去重和回填行为保持一致 |

作者负责实现、验证和修复；R 只读检查稳定输入及必要的未改消费者。
已审流程的同范围执行复用有效审查；动作依据、输入或影响变化时复审受影响部分。
Git 提交、集成、发布分别按其实际授权执行。

### 4.2 稳定目标与文档影响

需要独立 R 时，提供目标与基线、实际差异（含有关 untracked 文件）、
必要消费者、验证结果和缺口。恢复类动作另给失败假设及其证据。
R 分开报告“动作依据是否成立”和“实现是否正确”；依据不足或已被证伪的
动作回作者修正。保持审查窗口的单 writer 和稳定输入，漂移后检查受影响部分。

每个改变的长期事实更新其既有文档 owner 和实际消费者。普通自查提交在
正常交付中说明改动和验证；完整审查输入仅用于实际需要 R 的工作。

### 4.3 CodeGraph 索引、单写者维护与生成产物

查询已有且新鲜的本地代码图索引时，优先通过可信的只读入口定位实现、符号、调用与依赖；配置、文档及未覆盖内容直接读源文件。实际判断始终以源码、必要验证和适用审查为准。图缺失、陈旧、降级、失败、范围不符或无可信只读入口时，记录限制并直接读源码；项目合同明确要求图证据时先满足该项合同。

**单写者维护触发条件。** 仅当前承担已获准开发写入的作者（不限 Harness），在目标 checkout、已配置的本机单写者维护入口及其实际写入与后台进程权限均受授权覆盖时，执行该入口的 `ensure`：

1. 开发会话开始、恢复或切换到新的本地 Git checkout；
2. 当前获准的开发任务新创建本地 Git checkout 后；
3. 首次检查因空仓或暂无受支持源码返回延后状态后，同一任务首次写入受支持源码时再次执行一次。

**只读边界与角色隔离。** 只读调查、独立审查 R、只读子代理（如 `research`）以及未获写权或未配置维护入口的会话，严禁调用维护入口，也不得继承父线程的开发写权去建库；查询仅走可信只读入口（不自动建库、不迁移 schema、不补写 `.gitignore`、不跨出当前 Git checkout 误用父仓索引），不可用时直接读源码并报告缺口。

**单写者、新鲜度与生命周期。** 同一 checkout root 仅由单一维护入口按根租约维护 `.codegraph/codegraph.db`，避免多端争锁；遇到旧协议或不兼容维护者时拒绝静默复用，须先经原入口停止并确认租约释放后再切换。新鲜度对齐上游文件选择与内容哈希语义；若常规同步无法消除真实内容漂移、锁超时或解析错误，明确标记降级并回退读源码，不得静默返回就绪或越权强制重建。维护进程租约与 CodeGraph 共享后台 daemon 的闲置驻留周期分开核对，不把维护进程退出等同于所有后台读取/闲置 daemon 已关闭。

tracked 生成物、lockfiles、migrations 和 snapshots 按项目合同维护。代码图数据库、缓存、历史遗留图目录和临时探针留在获准的非提交区域，防止泄漏进提交或发布包。Codex 与 Antigravity 宿主细节分见[Codex 专属操作](../codex/git-workspace-codex.md#43-codegraph-宿主补充)与[Antigravity 操作](../antigravity/host-operations.md#代码图查询与维护)。

### 4.4 完整结果、覆盖与 UNKNOWN

应用本文的共用约定，并按需读[Codex 专属操作](../codex/git-workspace-codex.md)。

### 4.5 Finding 处置、收敛与累计 Commit Attempt

应用本文的共用约定，并按需读[Codex 专属操作](../codex/git-workspace-codex.md)。

### 4.7 验证时机与大 Diff

应用本文的共用约定，并按需读[Codex 专属操作](../codex/git-workspace-codex.md)。

### 4.8 提交与 Closeout Report

应用本文的共用约定，并按需读[Codex 专属操作](../codex/git-workspace-codex.md)。

### 4.9 Phase Workspace 与提交衔接

应用本文的共用约定，并按需读[Codex 专属操作](../codex/git-workspace-codex.md)。

## 5. Integration Gate

按已批准的 closeout policy 执行其覆盖的 push、PR、合并、保留或清理。
条件满足就连续完成；缺少的效果授权一次提出具体差额。核对dirty、独有提交、
保护分支、冲突、PR/CI和依赖分支，超出原policy的动作先交其决定者。

### 5.1 Local fast-forward

确认 base、目标commit和工作树状态；在批准范围优先 fast-forward。
无法快进时，按已批准策略或具体用户决定选择rebase/merge/PR。
核验最终HEAD、祖先关系、差异和工作树；按 §4.1 对受影响行为补检查/审查，
复用未变覆盖。远端同步使用对应授权。

### 5.2 Push and PR

推送和创建PR使用其明确授权；内容先完成 §4 的必要检查。
PR期间保留需要处理反馈的分支/worktree，合并和交付完成后再按清理策略处理。

### 5.3 Keep or discard

保留工作时记录位置、commit、owner、原因和下一动作。
丢弃独有提交或dirty工作需用户明确确认准确范围；安全清理已合并工作可复用
预先覆盖它的closeout策略。

### 5.4 Phase 完成状态

应用本文的共用约定，并按需读[Codex 专属操作](../codex/git-workspace-codex.md)。

### 5.5 Stacked Phase reconciliation

应用本文的共用约定，并按需读[Codex 专属操作](../codex/git-workspace-codex.md)。

## 6. Cleanup

先区分旧件保留、是否迁移和未来写入。按[存量治理](environment-setup.md)核实生成方、低频消费者、在途工作和约定恢复路径。移走、隔离、删除分别按权限办理。改名、父任务结束或空目录均不足以证明可丢弃。

在已确认集成或明确丢弃授权内，先核对未保存/未交付工作和实际provenance。
平台worktree使用平台工具；手工worktree从其外部用Git remove，再安全删branch并核对注册。
强制删除需覆盖丢弃范围的决定。PR反馈、pending集成或后继基线仍需要的工作继续保留。
Windows递归移动/删除沿PowerShell Skill的绝对路径及包含关系检查。

## 7. 最小状态记录

在既有当前owner记base、branch/worktree/writer、必要路由、commit、集成和清理状态，
并链接检查/审查证据。暂停、继任或入口变化时更新即时下一动作。
提交报告沿§4.8，完整历史保存在已有回执。
