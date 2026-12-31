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

### 核对必读章节

按[项目入口](../assets/templates/continuity-anchor.md)明确选择本次获准全文读取的文件。例如已有单页同时承载工作约定和历史，可在一次调用中定位几处章节。

```sh
python -B scripts/project_health.py project --root PROJECT --file README.md --section README.md "工作约定" --anchor README.md current
```

主方案有 `#north-star` 和 `#chassis` 两个显式锚点且获准读全文时，可同时定位终态与底盘。将 `PROJECT` 换成实际项目根的绝对路径。
```sh
python -B scripts/project_health.py project --root PROJECT --file PROJECT-PLAN.md --anchor PROJECT-PLAN.md north-star --anchor PROJECT-PLAN.md chassis
```
- `--section` 按源文件中以 `#` 引出的完整标题精确匹配，不填标题层级记号。`--anchor` 按标题前单独一行的 `<a id="current"></a>` 查找，填写 ID。选项可重复。只解析明确列入 `--file` 的同名全文，不跟读普通链接。
- `structure` 的 `bytes` 是整文件原始字节数，含 UTF-8 BOM（若有）。`lines` 按 Markdown 行计数，含空行，只把 CRLF、CR 或 LF 视为换行。末尾换行不另增一行，空文件和仅含 BOM 的文件均为 0 行。摘要的 `nonempty_lines` 统计所选范围内的非空白逻辑行，仍将 U+2028、U+2029、U+0085 等分隔符视为换行，沿用 6 行上限。
- `located` 返回同次全文的 SHA-256。行号 `start_line`、`end_line` 从 1 起算，含两端，从标题行到下一同级或更高标题前一行或文件末尾。`lines` 为 `end_line - start_line + 1`。
- `start_byte`、`end_byte` 与 `--summary` 使用同一套原始文件字节坐标，从 0 起算，右端不含。起点是标题行首，排除上方锚点和空行，首行标题有 UTF-8 BOM 时从字节 3 开始。终点是下一同级或更高标题行首或文件末尾。`bytes` 为 `end_byte - start_byte`。父节包含子节，嵌套区间不可相加。
- 标题或锚点重复、无法确认、未选全文或仅查元数据时报告 `unverified`，退出码 2。代码示例不充当导航。仅支持上述简单形式，其他写法由维护者核实。
- 结构范围不自动授予读取或披露权限。行号和字节范围只适用于该版。文件改动后重新定位，按[恢复方法](maintain-and-recover.md#recover)实读。只允许读某节时，使用同版可信范围或授权方提供的节选，不能为找标题或算摘要扩读。`--summary` 仍只核开头摘要。
