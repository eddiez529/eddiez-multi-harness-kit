# Antigravity 操作

## 文件、权限和终端

按 [共用授权与保护](../../instructions/shared.md#authority-and-protected-effects) 核对动作和读写面。优先使用原生文件工具读取具体路径。工作区外的文件按当前实例的沙箱和审批读取。若目标不可读，报告具体路径和受阻环节。Windows 的 `run_command` 每次使用独立的 PowerShell 会话。只有动作确需沙箱外能力时才申请对应许可。

## 独立审查

普通可逆改动由作者自查。需要独立审查时先确认宿主。T3 托管会话走本实例的 Work Charter T3，由 Direct 的 D 或 Team 的 O 对接已获准的独立 R。独立运行 Antigravity 时使用未参与编写的只读审查代理（例如原生 `invoke_subagent` 的 `research`）或用户指定的工具。宿主未确认时，继续不依赖 Charter 选择的获准工作。

独立 Antigravity 命中共用路由里的 Work Charter 方法页时，只读取指定章节。T3 托管会话的常驻条款随本实例入口发布。

## 只读代码图

Codex 写入和维护索引。Antigravity 在索引存在、足够新且有只读入口时查询。T3 Antigravity 优先使用配置中的 `codegraph_status`、`codegraph_search` 和 `codegraph_explore`。查询或索引不可用时读取源码。建库、升级、迁移和 watcher 由获权 Codex 维护者处理。
