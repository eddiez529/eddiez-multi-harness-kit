# 本地环境与资产对账

[English](inventory.en.md) · **简体中文**

使用 Python 3.12 从套件根目录运行。以下命令仅查看授权范围，首轮可直接输出到终端。把示例路径换成本机已核准的绝对路径，范围文件和状态放在仓库与被检查目录之外。结果含本地路径，留在本机。

```sh
python -B -X utf8 -m workbench.inventory scan --scope /private/inputs.json
python -B -X utf8 -m workbench.inventory inspect --scope /private/inputs.json --source tool --source launcher
python -B -X utf8 -m workbench.inventory scan --scope /private/inputs.json --state /private/history --full
```

```json
{
  "schema": 1, "scope": "workspace", "identity": "machine-account",
  "sources": {
    "projects": {"kind":"directory","path":"/work","exclude":["private"],"declared":["app"]},
    "app": {"kind":"project","path":"/work/app","owner":"delivery"},
    "tool": {"kind":"package","path":"/tools/example/package.json"},
    "launcher": {"kind":"references","path":"/work/app/start.sh","terms":{"tool":"/tools/example"}},
    "deps": {"kind":"python","path":"/work/app/pyproject.toml"}
  }
}
```

- 先核对范围文件里的每项来源和执行身份。不要把未经核实的配置当作访问授权。仅列可披露的名称和非敏感的匹配词。目录只看直接子项，下一层逐个指定。链接、离线占位、访问失败和超限均会影响覆盖。仅核实一项时用 `item` 读取元数据。
- `project` 核对常见根标记和入口文件大小。16,000 字节只是提醒，实际截断需核对启动现场。`package` 读取包名和版本，`python` 只取静态直接依赖。`references` 对指定文件查字面提及，仅输出标签和摘要。它不能证明调用或排除动态、远端或低频引用。
- 确认 Git 及关联检出元数据在范围内时，可给特定项目设置 `"include_git": true`。用当前环境 Git 读取公共目录、实际检出与注册工作树的路径摘要，不变更信任。注册仍可能失效，未核实改动、保留条件和实际使用前不能视作可清理。
- `receipts` 的路径为套件发布事务父目录。可提供 `baselines` 数组列出登记的事务目录名。按组件的新旧摘要反查可能的前序记录，结果可能存在分支，需通过原发布器和约定恢复目标核实。不能据此清理备份。
- `inspect` 只查列出的来源，不使用扫描状态。`scan` 在首轮即报告目录声明差异和待核实项。显式 `--state` 启用独立私有目录中的单写者快照、差异和导出回执。相同事实不重复存档。范围或身份变化建立新的比较依据。导出可附带带时区的 `observed_at`。陈旧、失败或部分覆盖时保留上次成功证据。
- 每个范围使用实际机器和账号对应的 `identity`。用被引用来源的 ID 作为 `terms` 标签。新发现的引用方须纳入保留决定的证据。工具按操作者声明的范围、身份和已登记引用核对，不能证明身份或发现未列出的启动器。回执反查包括当前清单未在本批变更的组件，缺登记基线或前序匹配时按缺口处理。
- 仅有保留决定时可在顶层加入 `"retain":{"tool":{"decision":"decision-7","versions":{"tool":"…","launcher":"…"}}}`，填入报告中各来源的 `version`。依据未变时保留。指向的来源缺失、变更、有 `reopen: true` 或全面检查时重验。保留决定不授权执行。
- 默认最多保存 32 份有变化的观察，可配置 `history_limit`。达到预算只报告，不清理。若出现未完成的 `operation-*.json` 或写锁，先核对是否仍有写者、快照与实际输出。中断回执不能证明最终归属。退出码 0 表示本次读取完成，2 表示覆盖不全或未能追加历史，1 表示输入或状态不可用。没有自动移动、卸载或删除操作。处置沿[治理方法](../references/shared/environment-setup.md)。
