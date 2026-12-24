# 跨 Harness 工作台

Windows 上使用 Python 3.12、Python Launcher 和 Tk，双击 start.cmd。启动前可显式设置 MULTI_HARNESS_PRIVATE 和 MULTI_HARNESS_EXTERNAL。历史回执来自可选的私有层。两个独立端冻结，按旧快照核对。

“现役计划（只读）”与 [CLI](../publish_skills.py) 读取同一个档案、安装基线和来源。核对摘要、版本、缺项、旧名和最近一次有记录的验证。预览不证明实际加载。应用和恢复现役请按[安装说明](../docs/getting-started/README.md)复核 CLI 摘要。“全部演练分发项”仅供模拟勾选，旧演练项可以取消。

演练实例页列出 T3 Codex 和 T3 Antigravity。「指令 → 入口正文」从仓库读取共用和专属指令，可切换实例并查看该实例实际入口全文。只缓存公开共用指令草稿，预览时按实例重新加入 T3 方法、常驻职责短文及适用的本机补充，并显示入口体积。MCP 服务草稿也可保留到下一实例。「指令 → Reference」按需打开共用或当前实例专有资料，显示仓库源路径。可从总索引查看全部 Reference。

Skills 的「通用」按至少两个纳管实例启用划分。「专有」按所选实例查看，显式停用的本地项保留标记。状态取自本地 Skill 文件和 Codex 的禁用配置，实际会话发现另行验证。Skills 分发勾选按各自档案和来源解析，演练预览按实例汇总。MCP 清单汇总两个实例的现役原生配置及 [工作台本机目录](../mcp/catalog.json)，列出开放状态和接入方式。目录中的未接入项显示待评估。点「演练配置」进入编辑。

T3 Antigravity 实例页还可查看 CodeGraph 的历史会话验收回执，并比对当前服务配置与验收基线。现役条目缺失、不可读或有变化时，保留历史回执并显示当前核验状态。

界面「应用预览」写入 %LOCALAPPDATA%/MultiHarnessWorkbench/rehearsal。初始演练基线来自现役入口、已发布的白名单 Skill 和符合条件的 CodeGraph 命令配置。指令演练将当前 Git 候选或界面草稿与该实例演练基线比较。其他 MCP 服务和凭据留在现役配置。

应用 Skill 演练计划时，工作台会记录暂存、备份、安装和回退目录。若最终回执没有写完，先核对演练目录和已安装清单，确认哪些改动已经生效。

When you apply a Skill rehearsal plan, the workbench records staging, backup, installation, and the rollback directory. If the final receipt is incomplete, compare the rehearsal directory with the managed inventory before deciding which changes took effect.

「引入审查」页集中处理新 Skill 和 MCP，可从各自的页面进入。接受本地目录、入口文件或 HTTPS 来源。可以复制审查任务给 T3 或其他 Harness，再导入 JSON 对象或手工保存结果。候选 Skill 整理到 Git 主源后，才会出现在发布勾选列表。详细源码及引用的审查在目标 Harness 中继续完成。

「规则审查」页按[宿主清单](../profiles/hosts.toml)扫描五个 T3 实例的指令、方法页、路由实现和 Skill，区分已扫描和未扫描的实例、查看和复制待办。共用源的同一发现合并显示受影响实例。复制待办附只读核查边界及带版本的回填命令。工作台打开后检查是否需要复扫，以上次成功扫描起计默认一天，不开窗口时可从命令行扫描。清单位于 `%LOCALAPPDATA%/MultiHarnessWorkbench/rule-review.json`，含最近成功扫描时间、失败状态与诊断、覆盖清单和未结项。

要查工作区和依赖变化，可按需运行[环境对账命令](inventory.md)。启用本地历史后，工具会为新快照导出留下回执。两次扫描之间创建又删除的文件，可能一次都看不到。

Use the [inventory CLI](inventory.en.md) to check workspace and dependency changes on demand. With local history enabled, new snapshot exports leave receipts. Files created and removed between scans may never appear.

扫描比较配置、文件和引用，也检查共享指令锚点、段落顺序和已知截断风险。已安装本机补充时请用相同的 MULTI_HARNESS_PRIVATE 启动扫描。未指定时会提示无法比较本机层。空清单不能证明业务项目规则正确或授权有效。

从仓库根目录运行 `python -B workbench/rule_review.py list` 只读查询待办，`scan` 主动复扫。Agent 经用户指定事项后，使用 `record <id> --version <version> --conclusion <结论> --evidence <证据>` 回填，已确认结项时加 `--close`。扫描器只读现役配置，MCP 工具发现依据本机可用的宿主缓存，模型语义判断和真实会话验证由现有 Harness 接续。[实施设计](rule-review-design.md)

仅原有两个演练实例扫描 MCP。两个演练实例均发布并扫描 `harness-ops`。MCP 扫描覆盖仓库目录与适配器、现役已启用服务的启动命令和参数，以及可见的工具缓存。参数值以本机密钥生成指纹，待办保存路径、服务名和指纹。MCP 配置是否已被真实会话加载仍依据宿主证据。

在 Skills 页分别使用 OpenCode、Claude Code 和 DSH 只读预览核对独立配置根的入口和实际选中的包。启用本机共享清单时，另核对私人包、第三方选择和安装归属。三个实例均不接入其他端的私有演练矩阵或 MCP 编辑器。

## 设施交接检查 · Shared infrastructure

[设施交接检查](facility.md)核对项目变化线索、登记差额和未验证的使用方。查询不会投递通知。

[Check shared infrastructure](facility.en.md) for project change hints, mismatches and consumers that still need verification. Queries do not send notifications.
