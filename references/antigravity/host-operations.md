# Antigravity 操作

## 文件、权限和终端

按 [共用授权与保护](../../instructions/shared.md#authority-and-protected-effects) 核对动作和读写面。优先使用原生文件工具读取具体路径。工作区外的文件按当前实例的沙箱和审批读取。若目标不可读，报告具体路径和受阻环节。Windows 的 `run_command` 每次使用独立的 PowerShell 会话。只有动作确需沙箱外能力时才申请对应许可。

## 独立审查

普通可逆改动由作者自查。需要独立审查时先确认宿主。T3 托管会话走本实例的 Work Charter T3，由 Direct 的 D 或 Team 的 O 对接已获准的独立 R。独立运行 Antigravity 时使用未参与编写的只读审查代理（例如原生 `invoke_subagent` 的 `research`）或用户指定的工具。宿主未确认时，继续不依赖 Charter 选择的获准工作。

独立 Antigravity 命中共用路由里的 Work Charter 方法页时，只读取指定章节。T3 托管会话的常驻条款随本实例入口发布。

## 代码图查询与维护

- **只读查询**：索引存在且新鲜时，优先通过配置的只读 MCP（`codegraph_search`、`codegraph_explore`，以及实际暴露时的 `codegraph_status`；较小项目上游可能不暴露 `codegraph_status`）查询。查询适配器只读且拒绝建库、迁移、补写 `.gitignore` 或跨 checkout 复用父仓索引；工具或索引不可用时直接读源码。
- **获权开发维护**：仅当前承担已获准开发写入的作者，在目标 checkout、已配置的本机单写者维护入口及其实际写入和后台进程权限均受授权覆盖时，按[共享 Git §4.3](../shared/git-workspace-lifecycle.md#43-codegraph-索引单写者维护与生成产物)调用统一 `ensure`（含新建空仓与首次写入受支持源码后的补触发）。Antigravity 普通 `run_command`（`IsDaemon=false`）退出时会回收该命令的子进程树；因此获权 Antigravity 开发会话需持续监听时，使用 `run_command(..., IsDaemon=true)` 以前台守护模式运行维护入口（例如 `ensure --foreground --repo '<root>'`）：若已有兼容的活维护者则刷新成功后立即返回 `0`，否则在当前会话期间持锁前台监听并持续核验，且仍支持常规 `stop` 停机。该 `IsDaemon=true` 任务由当前 Antigravity 会话的宿主任务生命周期托管，预期仅服务于当前会话，不假定跨会话或开机常驻；需要提前干净收尾时可直接调用常规 `stop` 停机。不得向只读 MCP 增加写工具，也不得直接绕过维护入口手工改库。
- **只读边界与实例差异**：只读调查、独立审查 R 与原生 `research` 只读子代理不得调用维护入口，也不继承父线程开发写权。T3 Antigravity 与独立 Antigravity 的实际终端沙箱和工作区外路径权限不同（例如独立实例开启终端沙箱或工作区外 `ASK` 限制）；权限不足、未配置维护入口或未配只读 MCP 时，直接读源码并报告具体受阻环节。建库工具本身的安装、升级与跨版本迁移另按实际授权处理。
