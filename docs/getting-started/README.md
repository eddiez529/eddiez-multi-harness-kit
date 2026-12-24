# 安装、核对与撤回

## 从哪里取得文件

[版本说明](../../release/README.md)列出套件和历史单包的下载、校验与恢复入口。选定版本后，检查 ZIP 摘要或核对 Git 提交。整套预设解压后从包含 `publish_skills.py` 的目录执行下列命令。需要复验历史标签或重新构建发行包时使用包含标签的 Git 克隆。

## 选择范围

[宿主清单](../../profiles/hosts.toml)分别声明入口、目录布局、旧配置默认范围和是否支持工作台演练。现行规则扫描只覆盖五个 T3 档案，MCP 仍限原有适配器。仅公开包的实例可通过维护者的安装回执核对升级，不加载本机附加规则、外部包或旧的私人清单。管理端显式指定私有根时，receipts 指针必须匹配目标目录和实例。配置根未知时先核实。

本机选型变更、跨项目审计及回退见[策略维护手册](../../references/shared/routing-operations.md)。

安装前先确认谁会运行这个工具。开发机上的 Python 通常可以共用。应用运行时需要的 Uvicorn 等依赖，由项目声明版本并在对应环境中验证。自包含发行还要在没有预装这些工具的目标环境里验收。详见[安装范围与存量治理](../../references/shared/environment-setup.md)。

Check which account and environment will run the tool. Projects can usually share the development machine’s Python interpreter. Declare runtime dependencies such as Uvicorn in the project and verify them in its own environment. Test self-contained releases on a target without those tools preinstalled. See [installation scope and inventory](../../references/shared/environment-setup.md).

整套预设需要 Python 3.12、稳定的本地源目录和目标宿主已确认的配置根。以下命令均在仓库根运行。工作台使用 Windows 和 Tk，命令行分发还支持通过原生卷检查的 Linux 文件系统。

- `t3-codex` 和 `t3-agy` 使用 T3 Charter，可接收获准的私有补充。
- `t3-opencode` 默认只投放公开自有包与 T3 适配。按 T3 实际独立 XDG_CONFIG_HOME 核对其 opencode 子目录下的 AGENTS.md 与 skills。先查宿主可能继承的全局和项目规则、兼容入口与工具，不把账户登录当成授权。隔离演练与真实加载分开核实，按[能力登记](../../references/shared/resource-routing.md)逐项启用。
- `t3-claude` 默认只投放公开自有包。先核对 T3 的 `claudeAgent` 独立 `homePath` 与进程 `CLAUDE_CONFIG_DIR`，分别向该目录的 `CLAUDE.md` 和 `skills/` 预览及应用。不要回退到独立 Claude 的配置目录。保留登录、模型映射、授权助手和 Console Hooks。检查工作目录及祖先规则、项目 MCP 和工具权限，在新会话核对注入内容。项目约定未自动加载时，按授权读取项目 AGENTS.md。
- `t3-dsh` 适用于本地 ACP Provider `dsh`。在 T3 的 userdata 目录下为它单独设置 `DSH_HOME` 为 `dsh-homes/t3-dsh` 的绝对路径，`DSH_AGENTS_HOME` 为该目录下的独立 `agents` 绝对路径，避免继承共享的用户规则与 Skill。核对专属 Node 和 DSH 的实际版本、启动参数、ACP 选中的提供方与费用来源。保留 Console 插件、账号及已有 profile 补丁。按实例分别预览并分发 `AGENTS.md` 和 `skills/`。默认只部署公开自有包。项目目录内的 AGENTS、CLAUDE 及本地补充、项目 Skill 仍可能生效，派单前核对。按[角色验证](../../references/shared/resource-routing.md)分别检查工具、MCP、压缩恢复及模型实际受理情况。本地接入的升级方式按宿主实际能力和用户授权处理。
- `desktop-codex` 和 `native-agy` 已冻结。原有安装按其版本核对和恢复，当前分发不会卸载它们。
- [共同清单](../../profiles/common.toml)列出自有包、可能挂接的本机包、外部依赖及旧名。按 [外部目录](../../external/README.md) 处理缺项。
- 默认不加载私有层。使用者可以显式指定仓库外的绝对路径 `--private-root` 或环境变量 `MULTI_HARNESS_PRIVATE`。其中的 `local.json` 可从空对象起步。要加载本机包，在 `private` 下按档案名列出允许的包名数组，文件放在该根下的 `skills/<name>/`。允许本机补充的实例在 `instances/` 下按顺序加载可选的 `shared.md`、仅 T3 的 `t3.md`、本端系列（`codex.md` 或 `agy.md`）和 `<profile>.md`。使用旧配置时，默认公开专用的三个实例跳过这一层。只信任自己核准的来源。
- 主源与安装目标不得重叠。公共内容不包含账户、私有回执或替使用者作出的授权。

<a id="shared-selection"></a>
## 多端共用本机补充 / Shared local selection

在仓外 `local.json` 增加以下对象。示例用一个手册和两个实例演示，替换示例摘要后使用。旧配置没有 `shared_private` 时保留原行为。迁移时先比较预览，去掉已迁移端重复的 `private` 设置，保留其他配置和回执。

```json
{
  "shared_private": {
    "profiles": ["t3-codex", "t3-claude"],
    "skills": {
      "handbook": {
        "files": {"SKILL.md": "<SHA-256 of the approved file>"},
        "defer": ["t3-claude"]
      }
    },
    "external_profiles": []
  }
}
```

两端都须有 `instances/shared.md` 和 `instances/t3.md`。限定授权放在获准实例的补充里。手册源为 `skills/handbook/`，列出每个核准文件的相对路径和原始字节 SHA-256。先检查发布目录，排除业务材料、日志和凭据。示例暂缓向 Claude Code 投放手册。另在 `external_profiles` 中列出允许沿用外部包目录及必需项的端；空数组不选外部包。

先核对下文两份预览，保留上一版本和每步回执。来源暂缺先恢复来源。需要撤回时，明确从清单移除该包或目标，保留有效清单。给 Skill 预览与应用命令均加 `--withdraw-private`，非 Codex 端核实后逐项加 `--confirmed-retirement handbook`。退出本机指令层时也给指令预览和应用加 `--withdraw-private`。核对所有待移除项和其他差异。新选择的最新 Skill 回执由目标目录上级的 `.multi-harness-current.json` 指向，保留对应事务目录。恢复时先核实已成功的步骤，按逆序用各自最新回执还原，并同步还原源选择。不要用早期回执跨过后续升级。

Add the object above to the external `local.json`. Both profiles load the required shared and T3 instructions. Only Codex receives the handbook until you remove the deferral. List every approved package file and its SHA-256 digest. Reserve host-specific grants for their intended recipients. Choose third-party sources independently with `external_profiles`. Without the new object, the previous defaults still apply.

Keep both previews and receipts. Restore missing sources before updating. For intentional removal, update the selection and use `--withdraw-private` on preview and apply for each affected publisher. Check disabled packages and confirm each non-Codex retirement. Keep the latest Skill receipt pointer and its transaction directory. Undo completed steps in reverse order and restore the matching selection.

## 选装输入框速查

如果想在 T3 Code 里边写消息边查口令，可以单独安装 `mh-help`。只查口令不需要先安装四个核心 Skill，也不用修改项目文件。默认分发命令不会替你安装或更新这个组件。

1. **找到目标目录。** 确认当前 T3 环境和所选 Provider 实例实际使用的 Skill 目录。例如，T3 Codex 和独立 Codex 可能各用一个目录。
2. **复制整个文件夹。** 将同版套件中的 `optional/skills/mh-help/` 整个复制到目标 Skill 目录。复制后应当能看到 [`mh-help/SKILL.md`](../../optional/skills/mh-help/SKILL.md)。已有同名目录时先核对来源并保留本地修改。
3. **确认能展开。** 在目标实例打开空白草稿，输入半角 `:mh`，选中 `mh-help`。开头应出现「Multi-Harness · 口令速查」，末尾应有「速查结束」。无需发送。看完后撤销展开或删除速查文字，保留自己的草稿。

如果没有候选，先核对当前环境、实例、安装位置和启用状态。等当前工作告一段落后，可在 T3 命令面板选择 `Restart agent session`，再试一次。按 [T3 输入框说明](https://t3.codes/docs/composer#commands-and-skills)，冒号展开需要可读取的本地 Skill。仅能远程调用的 Skill 可能只支持 `$` 提及。此时可以直接打开[口令速查页](../commands.md)。

**更新与撤回。** 升级套件后，核对速查表首行的目录版本和同版[口令速查页](../commands.md)。需要更新时，备份已安装的文件夹，再用新版完整目录替换。要撤回时，只移走本次安装的 `mh-help` 目录。原来有同名副本的，按备份恢复。

## Optional composer guide

To look up commands while drafting a message, install `mh-help` on its own. It contains a Chinese quick reference. You can use it without the four core Skills or any changes to your project. The default installer leaves it alone, including during upgrades.

1. **Find the destination.** Check the Skill directory for the selected provider instance in the current T3 environment. For example, T3 Codex and standalone Codex can use different directories.
2. **Copy the folder.** Copy the entire `optional/skills/mh-help/` folder from the suite into that directory. You should now have [`mh-help/SKILL.md`](../../optional/skills/mh-help/SKILL.md) under the Skill directory. If a folder with that name already exists, check its origin and preserve any local changes first.
3. **Check the expansion.** In a blank draft on that instance, type `:mh` and choose `mh-help`. Look for “Multi-Harness · 口令速查” at the start and “速查结束” at the end. You can do this without sending a message. Undo the expansion or remove just the guide when you finish reading.

If the suggestion is missing, check the environment, provider instance, folder and enabled state. After any active work finishes, try `Restart agent session` from the T3 command palette. The [T3 composer guide](https://t3.codes/docs/composer#commands-and-skills) explains that colon expansion needs a readable local Skill. Remote-only Skills may only support `$` mentions. You can always open the [command guide](../commands.md).

**Update or remove.** After an upgrade, compare the catalog revision on the first line of the expanded guide with the [command guide](../commands.md) from that release. To update, back up the installed folder and replace it with the complete new copy. To remove it, move only the `mh-help` folder you installed out of the Skill directory. Restore any earlier copy from your backup.

## 先预览

下面用 PowerShell 环境变量表示已核实的绝对位置。MHSKILLS 指向该实例的 Skill 根。MHENTRY 指向同一实例的 AGENTS.md、GEMINI.md 或 CLAUDE.md。使用实际目标值。不要把示例当作已检测的安装位置。

```powershell
python -B publish_skills.py t3-codex "$env:MHSKILLS"
python -B publish_instructions.py t3-codex "$env:MHENTRY"
```

核对档案、实际配置根、安装摘要和来源。指令由共享段、实例段和可选的本机补充组成。只替换一个完整的托管块，保留块外文字。有历史托管工具时先确认写权已移交。未配置该块时会追加，需检查原文是否有冲突。指令引用本仓真实位置，移动主源后需重新预览。

指令预览的 `metrics` 记录实际换行和块外文字在内的 UTF-8 字节数、字符数及关键段落的字节位置。16,000 字节是精简提示。T3 Antigravity 当前以实测可见前缀作为截断回归样本，超出时仍可预览，不能直接应用。已验证回执的原样回退不受新预算限制。[分层说明](../architecture/layers.md)列出如何核对当前宿主。

升级先核对安装回执中的真实变更。仅旧格式基线已列管、该次未变且摘要相同的项可用 `--ownership-receipt` 补充真实安装回执。显式接管需要获准的文件摘要清单 `managed.<profile>.<name>`。本地自改、双包冲突、旧名被禁用而接收包仍启用时，先核实处置。非 Codex 实例逐个核对旧项启用状态后，可对每个已核实的名称传入 `--confirmed-retirement <name>`。新格式以最近一次回执为准，旧证据不能恢复已撤销的归属。改名同样检查。恢复时重新核对已变更包的禁用状态。非 Codex 实例或没有自动记录的旧迁出项，逐项复核后再次传入同一参数。私有层另行准备合并后的包和选择清单。

只协调共用这套入口、包或方法路径的工作。先确认运行中的任务仍能读取完整旧版，或等待受影响任务到可接续点，再切换。原生端若仍引用开发目录，先将入口和它依赖的包、共享方法与配置固定到相符的旧版快照，核对所有引用后再撤旧路径。不要从新树补齐旧版内容。

## 应用与验证

按单个实例核对变更并取得所需授权。两条预览的摘要各自独立。

```powershell
python -B publish_skills.py t3-codex "$env:MHSKILLS" --apply-plan "$env:MHSKILLHASH"
python -B publish_instructions.py t3-codex "$env:MHENTRY" --apply-plan "$env:MHENTRYHASH"
```

发布器在锁内重算输入。保存返回的事务目录和指令回执。以后更新用 `--baseline` 指定最近成功事务目录中的 plan.json，也可在本机 `receipts.<profile>` 保存该文件的绝对路径。重新预览应无 Skill 差异，入口前后摘要应相同。核实目标会话能实际发现和读取正文，并用[行为情境](../../evals/multi-harness/README.md)核对关键选择。运行中的旧会话需要显式重读，保持已绑定身份、授权、停止项和已消耗次数。

## 单实例恢复

先停止重复写入，核查事务状态。未完成的事务保留备份和现场，先对照每个变更的旧、新摘要。成功应用后可用同目标的回执生成逆向预览。核对后给相同命令追加 `--apply-plan` 和各自的新摘要，按相反顺序恢复，并把本机基线指回适用回执。安装后有其他写入时先解决分歧。

```powershell
python -B publish_instructions.py t3-codex "$env:MHENTRY" --restore "$env:MHENTRYRECEIPT"
python -B publish_skills.py t3-codex "$env:MHSKILLS" --restore "$env:MHSKILLRECEIPT"
```

[工作台](../../workbench/README.md)提供现役 Skill 只读计划与独立演练区。[模型策略说明](../../references/shared/task-routing.md)解释额度池和审查选择。上述命令不改 MCP、模型账号、原有排程或现役业务数据。
