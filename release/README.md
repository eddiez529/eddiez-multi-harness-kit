# Eddiez Multi-Harness Kit versions · 版本与安装

[GitHub Releases](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) · [Release plans](series/) · [Development inventory](skills-development.json) · [Earlier releases](skills.json)

目录中也保留历次开发候选。实际发布内容见 GitHub Releases 和[版本记录](../CHANGELOG.md)。The series includes development candidates. See GitHub Releases and the [changelog](../CHANGELOG.md) for public versions.

## 选择版本

新批次统一使用 `suite-v<版本>`。到发布页核对标签、提交和附件。较早的独立包按原标签获取，使用该版的安装说明。

- 套件 ZIP 包含四个核心 Skill、常驻指令、[口令速查页](../docs/commands.md)和终端工具。解压到固定位置，先按[安装指南](../docs/getting-started/README.md)核对旧副本和禁用状态。
- T3 Code 的[输入框速查 `mh-help`](../docs/getting-started/README.md#选装输入框速查) 随同一份 ZIP 提供，可单独选装。它沿用套件版本，没有单独的下载包或版本标签。
- 旧版的独立包保留原有许可与方法。需要继续使用旧端时，固定对应版本和入口。
- 升级前保存本地改动和上一版回执，核对[迁移说明](../skills/work-charter-t3/references/migration.md)。
- 使用 SHA-256 比对下载的 ZIP 和发布说明。解压后核对宿主能发现并读取正确的 Skill。保留原版本和安装回执以便恢复。

旧版 [Work Charter v0.13.1](https://github.com/eddiez529/eddiez-multi-harness-kit/releases/tag/work-charter-v0.13.1)、[PowerShell v0.3.7](https://github.com/eddiez529/eddiez-multi-harness-kit/releases/tag/use-powershell-safely-v0.3.7) 与 [Project Docs v0.7.0](../archive/standalone/manage-project-docs/v0.7.0.md) 保留原始版本记录。[独立仓历史索引](../archive/standalone/README.md)收录原始提交、包目录树、历史文档和发行说明。

## Choose a version

The [standalone archive](../archive/standalone/README.md) preserves older Project Docs and PowerShell documents, release notes, commit IDs, and package tree IDs.

Use the `suite-v<version>` tag and its ZIP for new releases. Older independent packages remain available under their original tags.

The suite contains four core Skills, matching instructions, a [command guide](../docs/commands.md) and a local lookup tool. The same ZIP includes the [optional T3 composer guide](../docs/getting-started/README.md#optional-composer-guide), `mh-help`. It uses the suite version and has no separate download or tag.

Follow the [setup guide](../docs/getting-started/README.md). Keep older hosts paired with their original files until migration is verified.

<a id="maintainers"></a>
## Maintainers · 维护者

以提交和[开发清单](skills-development.json)识别候选，以实际副本和回执识别安装。开发时无需新建版本描述。新批次只建一份套件描述，保留全部旧版记录。

Use Python 3.12 in a Git checkout with the relevant commits and historical tags available. Daily development and local distribution use the commit, development inventory and installation receipts. Refresh the manifests before running the packaging tests. Reserve a new series file for a release batch.

### 1. Plan from committed files

默认只看已提交内容和本地标签，结果标为未核实。正式规划时使用获准的 GitHub 连接。`--remote` 通过 `gh` 分页读取标签和 Release。程序逐包追溯到最近一次声明该包的已发布套件，核对提交、发布状态及附件的大小和摘要。标签和 Release 同时缺失时，先对账原批次，不能直接回退到更早的单包版本。

The first command uses local tags for an unverified preview. The next two use read-only GitHub queries through an authorized `gh` connection. They trace each independent package to the last published suite that declared it and check the tag commits, publication status and uploaded assets against Git content. All three use HEAD unless given a full commit ID.

```sh
python -B scripts/release_set.py --plan
python -B scripts/release_set.py --plan --remote
python -B scripts/release_set.py --plan --remote --toml
```

Only the last command prints a draft. Review the suggested versions, complete the bilingual notes and save the plan as `release/series/suite-v<X.Y.Z>.toml`. Keep the generated `[baseline]` tag-to-commit map. Older plans remain intact. Their numbers inform suggestions, while their digests never establish publication.

新批次使用 schema 2，四个包的 version 留空。核对根许可。在 public_docs 中为 Profile、双语首页和指南各写处置与依据，并列出已核对的链接和章节。暂缓须记录用户决定和待办。旧批次仍按原格式复验。

Use schema 2 with empty package versions. Review the root license. Complete the public_docs fields with the status and reason for each page group and list the checked targets, including relevant headings. Keep the source snapshot and the profile approval separate.

### 2. Build and verify

从干净的发行提交构建到仓外新目录。构建时重新核对基线与计划。离线复验从同一提交重建产物并逐字节比较，后续标签不改变这批产物。

Use a clean release commit and a new absolute directory outside the checkout. The build checks the plan against current publication evidence. Verification rebuilds in memory from the same checkout and compares every output byte offline.

```sh
python -B scripts/release_set.py --suite <X.Y.Z> --commit <full-commit> --remote --output <new-folder>
python -B scripts/release_set.py --suite <X.Y.Z> --commit <full-commit> --verify <same-folder>
```

### 3. Publish and reconcile

Follow the [repository authorization and release rules](../AGENTS.md#scope-and-ownership). An authorized push to `origin/main` includes the corresponding suite Release unless the user requested a branch-only push. Upload the suite ZIP to that release. Attach `SHA256SUMS` and `release-set.json` to the suite and designate only the suite as Latest. The script does not perform any of these writes.

发行中断后从原提交和原产物目录对账，按已有授权只补缺项。同名标签指向不同提交或附件摘要不符时，保留现场，核实冲突再处理。全部完成后核对 Latest 和远端实际结果，在仓外留存回执。

```sh
python -B scripts/release_set.py --suite <X.Y.Z> --commit <full-commit> --remote --reconcile <same-folder>
```

Reconciliation reads the exact release commit even if HEAD has advanced, verifies the original artifacts and reports each expected tag, release and attachment. Resume only missing work. Inspect drafts and conflicts before proceeding. Exit codes are 0 for complete, 1 for outstanding items and 2 for invalid input or failed checks. Check Latest separately and keep the receipt outside the repository.

For an authorized connector or offline replay, replace `--remote` with `--github-json <file>` or `--github-json -` for standard input. Supply a JSON object with `repository` set to `eddiez529/eddiez-multi-harness-kit`, `complete` set to true and the full `tags` and `releases` arrays from all GitHub API pages. Include tag names and peeled commit SHAs, release status, and asset names, states, sizes and SHA-256 digests. Keep exports outside the checkout. The caller must confirm completeness and freshness before relying on an export for publication.
