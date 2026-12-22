# 手动体检

从明确的实际检出和获准的相对路径开始。没有统一文件名要求。按需使用套件根目录的 `scripts/project_health.py`。只报告证据、未覆盖项及建议。提问、条件讨论和粘贴样例不触发程序。体检不授权写回或外发。

## 指令体检

只选实际入口。确认宿主、完整文件还是受管部分、前后标记、大小、异常长行及可读导航。例子如下。

```sh
python -B scripts/project_health.py instructions --root PROJECT --file AGENTS.md
```

超过 16,000 字节提示检查，并不证明发生截断。核对真实启动看见的首尾、是否补读、压缩后首次动作。不可用的输入列为未核实。独立引用的规则文件也须获准后显式选择。

## 项目体检

按项目导航选现行约定、计划、工作包、状态和实际使用的契约。没有 AGENTS.md 时可直接指定 WORK-CHARTER.md 或其他文件。摘要只在确认边界后检查，不把整篇 README 当摘要。例子如下。

```sh
python -B scripts/project_health.py project --root PROJECT --file WORK-CHARTER.md --file PROJECT-PLAN.md
python -B scripts/project_health.py project --root PROJECT --file README.md --metadata-only
```

用 `--summary PATH START END` 检查已确认起止字节的摘要，范围从零起、右端不含。只授权一节且无法取得可靠范围时，先报告该缺口。不要为找一节读完整文件。不跟随链接读取额外正文。只在同批已选完整文件间判断可识别的 Markdown 引用，其他位置标为未覆盖。

核对哪些目标仍然有效、哪些变更未落地、依赖是否成环、历史原稿是否能从当前入口找回。在已授权材料中用现有项目工具核实业务契约。结构检查通过不能证明文档一致、加载完整、实际交付或用户验收。
