# 交付、文档与套件发行 · Integrated delivery and distribution

[上一个套件](../../release/series/suite-v0.8.0.toml)保留独立端和历史单包的原版本。当前分发只面向五个 T3 档案。按原版维护冻结安装，禁止在旧入口仍指向主仓时撤下其依赖。

跨模块变更容易遗漏计划、工作包和交接记录。由同一负责人在交付时维护[现行方案和历史](../../skills/work-charter-t3/references/plan-and-allocation.md)，按需进入重评、复盘和规则审议。各项目沿用现有的有效主源。小改动无需新建整套文档。

曾考虑保留重评与复盘两个独立包。选择四个公开入口，让两种方法和项目文档都可在工作章程中直接找到。保留宿主运维、PowerShell 和飞书的独立入口，以便在章程不可用时排障或单独使用工具。已签约束和未决责任按[迁移方法](../../skills/work-charter-t3/references/migration.md)核实。

[公开目录](../../catalog/commands.toml)供终端查询，并生成[速查页](../commands.md)、Agent 方法导航和可选的[输入框速查](../getting-started/README.md#选装输入框速查)。输入框只展开查阅用的文本，工作方法仍由四个核心 Skill 和对应的参考页维护。目录只说明该版功能，实例加载、授权、实际效果和真实压缩恢复分别验证。新批次按[发行指南](../../release/README.md)只发套件，保留历史标签与单包承诺。若某一宿主的启动或接续无法可靠找到方法，沿实际读取路径重查。

## Summary

One delivery owner maintains the current plan, dependencies and decision history. Work Charter T3 also exposes reassessment, retrospectives and rule review as individual requests. Harness Ops, PowerShell and Feishu retain separate entry points. All four ship as one suite. The [public catalog](../../catalog/commands.toml) supplies the terminal lookup and generates the [command guide](../commands.md), the agent method index and the [optional T3 composer guide](../getting-started/README.md#optional-composer-guide). The composer expands plain text for reference. The four core Skills and their references own the methods. Use the original snapshot for frozen hosts and check historical releases against their original commitments.
