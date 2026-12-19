# Antigravity 专属指令

文件读取、权限、终端、独立审查与代码图操作先读 `{{ROOT}}/references/antigravity/host-operations.md` 的适用段落。规则截断、压缩恢复、T3 快照或 Skill 发现异常先读 `{{ROOT}}/references/t3-antigravity/context-recovery.md`。

查询用只读 codegraph_search、codegraph_explore 或实际可用的 codegraph_status。仅获准开发作者在目标、写入与后台权限均覆盖时按 Git 生命周期 §4.3 维护。普通命令退出会回收子进程，需持续监听时用 `IsDaemon=true` 前台运行。
