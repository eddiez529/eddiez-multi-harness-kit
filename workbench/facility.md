# 设施交接检查

适用于运行这套工具的本机维护者。先确认实际身份、授权来源、资料可见范围和写入人。把范围文件、原始资料与状态目录放在彼此分开的受保护位置，均在公开检出之外。无需联网、调用模型或安装服务。下例在套件根以 Python 3.12 运行，路径替换为获准的本机绝对路径。

## 查询与采集

```sh
python -I -B scripts/facility_check.py status --scope /private/inputs.json --state /private/history --brief
python -I -B scripts/facility_check.py status --scope /private/inputs.json --state /private/history
python -I -B scripts/facility_check.py inspect --scope /private/inputs.json --state /private/history
python -I -B scripts/facility_check.py route --scope /private/inputs.json --owner ops
```

- `status` 只读已有状态，不访问采集来源。先看上次成功时间、最老未结事项、覆盖缺口和待核数量。检查未运行、来源失效和状态过期要分别核对。没有约定时效时不会自行设定过期时间。
- `inspect` 在内存里预览新变化，不保存、不投递、不推进历史。预览中的新事件需经 `scan` 确认后再引用。
- `route` 仅对唯一、范围一致且有效的绑定返回私有目标。发送人还要核实实际线程、完整接任、绑定、可见性、原请求、额度与授权。按[共享设施交接](../skills/work-charter-t3/references/plan-and-allocation.md#共享设施交接)办理。登记表与路由结果不授予外发或写入权。
- 需要保留本机进度且有写权时，将 `inspect` 换为 `scan`。首次也会列出未匹配的事项。退出码 0 表示本次命令执行完成，2 表示采集或绑定存在缺口，1 表示无法执行。无论退出码如何，都要核对 `uncovered`、`gaps`、`cases` 和 `projects`。没有消息不证明没有变化。

## 最小样本

```json
{
  "schema": 1, "scope": "demo", "identity": "local", "environment": "lab",
  "owners": {"ops": "ops-project", "app": "app-project"},
  "sources": {
    "desired": {"path": "/private/inputs/plan.json", "fields": [["version"]], "event": ["change"]},
    "index": {"path": "/private/inputs/index.json", "fields": [["revision"]]},
    "actual": {"path": "/private/inputs/run.json", "fields": [["used"]], "check": ["ok"], "equals": true},
    "test": {"path": "/private/inputs/test.json", "fields": [["verified"]], "event": ["change"]}
  },
  "assets": {
    "shared-service": {"owner": "ops", "primary": "desired", "stage": "intent",
      "index": "index", "runtime": "actual", "consumers": {"app": "test"}}
  },
  "uncovered": ["control-panel"]
}
```

在样本中，四个输入依次可写为 `{"version":"b","change":"roll-2"}`、`{"revision":"b"}`、`{"used":"a","ok":true}` 和 `{"verified":"a","change":"roll-1"}`。预期登记相符，运行不同，使用方本次未验，使用方名单覆盖未知。此时不能停用旧入口。

## 输入约定

- 每个来源只指定一个可完整安全解析的本机结构化文件。优先 JSON 或 TOML。YAML 需本机已有 PyYAML，标量按文本处理，不支持别名、标签、锚点或重复键。各格式用相同类型和字段顺序。文件有不可读字段时先由有权维护者生成脱敏投影。禁止将秘密或人员资料作为比对值。输入仅作数据。适配器按字段投影计算摘要，不保留源正文。摘要和路径提示也仅限本机。
- `fields` 是有序字段列表，路径每一段为键名或数组下标。也可用 `keys` 指向对象，只比键集合。部署回执可要求 `check` 匹配 `equals`。带时间的导出用 `time` 指向有时区的时间，按既有约定设置 `max_age_hours`。未给观测时间只证明读取时看到了记录，不证明运行现况。
- 对同一原始依据的所有抄件设置相同的 `origin` 别名。默认按来源路径区分。不要把手册、通知、项目声明当作独立运行依据。脚本不能识别未标注的同源抄件。一个资产别名只对应一个环境的一项能力。其 `primary` 为主要观测源，`stage` 指明 intent、selected、runtime 或 recovery。按需引用 index、selected、runtime、recovery 及各 consumer 的独立验证来源。各项提取的有序值须可直接比较。只给现状的来源只对当前项有效。低频使用方未找到证据时填 null。可选 `roster` 取独立使用方清单的 `keys`，与已登记别名对照，清单内容一致只证明声明范围相符。
- `event` 字段指向稳定的本次发生标识，可用 `namespace` 避免跨系统误配。相同版本再次上线要有不同标识。可选 `report` 指向另行登记的交接来源，须与主源共享发生标识。无事件号的快照只能比较采样时的值。对连续编号的回执，`rows` 选择数组（根数组用 []），`sequence` 选择递增整数，其他路径相对单条记录。发现断档、编号冲突或迟到时保留已核实依据。连续性仅覆盖所见区间；两次采样间的变化可能不可见。
- `projects` 可按别名登记 `{"kind":"git","path":"/local/repo"}` 或 `directory`。仅用于受信任、获准查看路径和 Git 元数据的本机项目。Git 检查前后提交的路径差异与暂存区，未暂存只作元数据提示；未跟踪按批次汇总，不查未知文件正文。忽略区、两点之间又还原的改动不在覆盖范围。目录只看直接子项。分支切换、历史不连续、超过预算等需核实。与项目 O 核查后用新范围及独立状态目录重建需更换的基线，保全原待办和投递证据。未获准项目只提示缺登记，不自动扩展读取范围。
- `bindings` 为私有列表，每条含 owner、environment、project、thread、active（布尔值）、checked_at（带时区），可有 until。项目必须与 owners 对应。交权后更新当前绑定，保留未决事项与原回执。范围、身份和环境变化不能沿用另一套状态。

## 交接回执与中断

在获准的本机位置准备一个只含非敏感别名的 JSON，例如

```json
{"id":"note-1","asset":"shared-service","occurrence":"roll-2","party":"ops","action":"reported","reference":"check-2"}
```

使用 `python -I -B scripts/facility_check.py record --scope /private/inputs.json --state /private/history --input /private/note.json` 记录。程序不向任何线程发送消息。使用 `occurrence` 表示原系统的本次标识，或使用已采集的 `event`，二者只给一个。引用只用稳定别名。可附 `fingerprint` 表示从交接依据独立提取的字段数组摘要，计算方式见 `inventory.digest`。避免将待比对的观测摘要复制成自证。仅有引用时保留待核。脚本报告与运维手册不能当作新部署再次输入。

| action | 使用时机 |
|---|---|
| plan、checkpoint、withdrawn | 登记计划、原验收节点已到或有据撤回未实施计划 |
| reported、rollback、failed | 回报实施、回退或失败。未匹配时查明发生标识与效果 |
| impact、unaffected | 由 party 指定需核对的使用方，或据原件登记其无需调整 |
| notice、unknown、accepted、answered | 保留原目的 purpose、请求键 request 和接收职责 party。效果未知先对账，已有答复时查原件和还缺的证据 |
| delivered、resolved | 新版按约定登记送达证明或发起方的核实结果，见下节 |

状态目录仅由一个写入者使用。差额、事件与进度一次原子替换。记录 ID 不能跨事项复用。重放同一记录不新增事项。检查中止时先查原投递、任务进程和上次状态；残留锁或空间不足须核对后由有权负责人处置，不自动删除或重置。历史达到本机预算时保全旧档和未决项再调整。工具不自动消除争议、决定退役或执行生产操作。

## 请求需要什么结果

先用完整 `status` 看 `cases` 里的 `contacts` 和 `evidence_refs`。只换负责人不会使新版已核实的采集依据失效，发送前仍须另核接任人。来源、范围或使用方改变，或旧状态缺少可比较依据时，先提示待核。分别看最近执行 `checked`、最近完整成功 `last_success`、各来源 `sources` 和各项目 `project_success` 的时间。局部有新结果时，历史断档仍可能存在。

**按需启用新版回执。** 先核实手动入口与定时任务均支持新版，暂停旧写入，备份范围、状态和未决项，在副本上演练后再在范围文件顶层加 `"contact_version": 2`。旧请求保留原义，不追补验收。新请求在首条 `notice` 或 `unknown` 指定 `expect`，后续沿用。未指定时仍按旧方式等答复。指定写入者核实原件后登记。程序不认证签字人，不发送消息，也不批准执行。

| expect | 收尾依据 |
|---|---|
| delivery | 取得约定送达证明后登记 delivered。入队只证明提交。已核实的接收或答复也能证明送达 |
| reply | 收到实质答复后登记 answered |
| verify | answered 后仍待核。发起方按原目标核对后，登记 resolved，用 answer 指向最新答复的记录号，reference 指向独立的确认回执 |

在原任务留好回传位置。发送前登记 notice，结果不清登记 unknown，先查原投递。按同一请求补证，用新记录号和新引用。以下四行各为一份独立的 `--input` 文件，逐次登记。登录成功时仍缺恢复依据。

```jsonl
{"asset":"shared-service","occurrence":"roll-2","party":"ops","purpose":"restore","request":"q1","id":"n1","action":"notice","expect":"verify","reference":"original-task"}
{"asset":"shared-service","occurrence":"roll-2","party":"ops","purpose":"restore","request":"q1","id":"a1","action":"answered","reference":"login-check"}
{"asset":"shared-service","occurrence":"roll-2","party":"ops","purpose":"restore","request":"q1","id":"a2","action":"answered","reference":"restore-test"}
{"asset":"shared-service","occurrence":"roll-2","party":"ops","purpose":"restore","request":"q1","id":"d1","action":"resolved","answer":"a2","reference":"caller-confirmation"}
```

同一记录号重放相同内容不重复写，内容冲突会报错。确认后新增答复保留原裁定并提示复核。核销一次请求不影响其他接收人的未知投递、使用方、运行、恢复、未读线索或覆盖缺口。

**回退前保存所有增量。** 旧工具拒绝新版范围，也无法读写已登记新版请求的状态。此时保留新版程序查阅和处理未决项。无法无损交还时暂停写入，不改低版本号或用旧备份覆盖新记录。

## 路径线索与送达范围

未读路径摘要保存在 `pending_batches`。核查后可通过 record 提交 `{"action":"seen","project":"demo","batch":"返回的批次号"}`。只确认该批线索，不关闭设施事项或授权发送。重复相同的未提交线索会合并。摘要中的 `signal` 供上层合并提示，仍应另查最近成功时间和过期状态。

保留原事件号类型，整数 7 与字符串 "7" 不混用。请求键按接收职责分别核实，甲的答复不能关闭乙的未知投递。当前状态取最新适用证据，历史证据逐条核实时效；未核实的使用方即使从下一版清单消失，仍须处理。同一文件或同一来源在不同环节复用时不能充当独立验证。

## 每日检查候选

```sh
python -I -B scripts/facility_check.py task-xml --scope /private/inputs.json --state /private/history --first-run 2030-01-02T09:00
```

日期为本地时间示例。命令只打印 Windows 任务定义。实际启用前核实已安装的稳定版本、身份、范围、时间和提醒出口。任务使用当前用户登录态，每日执行一次本机 scan，启用可用后补跑，不唤醒机器。授权后应实测登录条件、漏跑、重复运行和采集器停摆。另在维护入口用 status 读取最后完整成功时间与各来源状态。可按约定设置范围字段 `due_hours`。查询不可用时直接报告缺口。停用时只撤新增任务，保留可核对的回执。
