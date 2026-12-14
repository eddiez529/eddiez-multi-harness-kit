# Antigravity 专属指令

按本入口的 Shared Reading 选择原生 Skill 或 Git 主源中的兜底入口。遇到 Antigravity 的文件读取、权限、终端、独立审查或代码图查询与维护，先读 `{{ROOT}}/references/antigravity/host-operations.md` 的适用段落。

压缩恢复、T3 专属规则快照或已装 Skill 发现异常时，先读 `{{ROOT}}/references/t3-antigravity/context-recovery.md`。

查询已有且新鲜的代码图索引时，优先使用本实例的只读 MCP（`codegraph_search`、`codegraph_explore`，以及实际暴露时的 `codegraph_status`）；工具或索引不可用时读取源码。仅当前承担已获准开发写入的作者（非只读调查、非独立审查 R、非只读子代理），在目标 checkout、单写者维护入口及后台进程权限均受授权覆盖时，按 `{{ROOT}}/references/shared/git-workspace-lifecycle.md` §4.3 与 `{{ROOT}}/references/antigravity/host-operations.md` 执行已配置的 `ensure`（Antigravity 普通命令退出时会回收子进程，需会话内持续监听时用 `IsDaemon=true` 以前台模式运行维护入口）。

# T3 Work Charter

{{T3_CORE}}

这份常驻指令包含 Charter 核心条款。命中时按原生清单的 `work-charter-t3` 入口读取完整 Skill 并遵循其中的 Reference 路由。首次派发、识别长程模式、选择 Harness 或恢复跨线程工作读取 `references/t3-sessions.md`。涉及授权冲突、失败、审查分歧或换人时读取 `references/coordination-and-recovery.md`。两条路径均相对当前选中的 Skill 根目录。
