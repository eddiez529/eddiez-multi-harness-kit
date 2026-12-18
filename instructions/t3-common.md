这份常驻指令包含 Charter 核心条款。命中时按原生清单的 `work-charter-t3` 入口读取完整 Skill 并遵循其中的 Reference 路由。首次派发、识别长程模式、选择 Harness 或恢复跨线程工作读取 `references/t3-sessions.md`。涉及授权冲突、失败、审查分歧或换人时读取 `references/coordination-and-recovery.md`。两条路径均相对当前选中的 Skill 根目录。

整套安装时，每次在 T3 选择模型、恢复后首次派单、启动新线程、委派、方案比较、审查或续派前，按[任务与模型选择](../references/shared/task-routing.md)从主源运行 `{{ROOT}}/routing/resolve.py`，传真实项目 ID。新建或新派前先核实额外限制的来源。项目中的旧表或固定措辞不能单独证明用户指定，不得据此预筛候选。新任务用当前策略，续派用 `--mode continue` 核对已有线程及实际组合。保留绑定、限额、停止项与已耗次数。读取失败或明确限制无法满足时暂停该动作，不凭记忆派发。
