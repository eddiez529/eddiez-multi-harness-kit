# Eddiez Multi-Harness Kit versions · 版本与安装

[GitHub Releases](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) · [Release plans](series/) · [Development inventory](skills-development.json) · [Earlier releases](skills.json)

目录中也保留历次开发候选。实际发布内容见 GitHub Releases 和[版本记录](../CHANGELOG.md)。The series includes development candidates. See GitHub Releases and the [changelog](../CHANGELOG.md) for public versions.

## 选择版本

需要规则、工作台与模型策略配套使用时，选 `suite-v<版本>`。只需要一个独立包时，选 `<Skill 目录名>-v<版本>`。到发布页核对标签和对应提交。这里的清单固定拟发行内容，发行记录以实际可访问的标签、发布页和附件为准。

- 套件 ZIP 解压到固定位置，按[安装指南](../docs/getting-started/README.md)预览。它包含全部九个自有 Skill，外部依赖只有来源说明。
- 单包 ZIP 解压后，将完整的同名目录安装到宿主的 Skill 根目录。保留随附的 LICENSE。已有同名目录时先检查本地修改，再决定如何替换。
- GitHub 自动生成的源码包覆盖整个仓库。只想下载独立包时，在对应发布的附件中选择以 Skill 名开头的 ZIP。
- 使用 SHA-256 比对下载的 ZIP 和发布说明。解压后核对宿主能发现并读取正确的 Skill。保留原版本和安装回执以便恢复。

旧版 [Work Charter v0.13.1](https://github.com/eddiez529/eddiez-multi-harness-kit/releases/tag/work-charter-v0.13.1)、[PowerShell v0.3.7](https://github.com/eddiez529/eddiez-multi-harness-kit/releases/tag/use-powershell-safely-v0.3.7) 与 [Project Docs v0.7.0](../archive/standalone/manage-project-docs/v0.7.0.md) 保留原始版本记录。[独立仓历史索引](../archive/standalone/README.md)收录原始提交、包目录树、历史文档和发行说明。

## Choose a version

The [standalone archive](../archive/standalone/README.md) preserves older Project Docs and PowerShell documents, release notes, commit IDs, and package tree IDs.

Use a `suite-v<version>` tag for matching instructions, tools and model policy. Choose `<skill-name>-v<version>` for an independent package. Confirm the tag, commit, release and asset on GitHub. The plan and development inventory describe source inputs. They do not attest to a publication.

The suite includes nine first-party Skills. Extract it to a stable location and follow the [setup guide](../docs/getting-started/README.md). For a single Skill, select its named ZIP under release assets. GitHub's automatic source downloads contain the entire repository. Compare the ZIP's SHA-256 with the release notes. Install the complete named directory, keep the included license and preserve local changes before replacing a previous copy.

<a id="maintainers"></a>
## Maintainers · 维护者

日常开发用提交和[开发清单](skills-development.json)识别内容，本机分发以实际副本和安装回执为准。修改 Skill 后刷新开发清单和来源映射即可运行打包测试，无需新增版本描述。正式发行前，分别对照套件和各独立包最近一次核实完整的发行，只为本批建立一份计划。下列命令均不会推送或修改 GitHub。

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

七个独立包分别按 `skills/<slug>/` 内容比较。仅改使用指南只发套件。根目录 `LICENSE` 也在独立 ZIP 内，若有变动，按提示核对哪些包需要重发。`harness-ops` 与 `gpt-6-2-sol-guidance` 仅随套件提供。草稿保留原比较基线，版本号可调整，需补齐中英文发行说明。

Every changed independent Skill needs a version. Leave other versions empty, including the two suite-only Skills. Guide-only updates ship with the suite. Review any root license change separately because it affects the contents of independent ZIPs.

### 2. Build and verify

从干净的发行提交构建到仓外新目录。构建时重新核对基线与计划。离线复验从同一提交重建产物并逐字节比较，后续标签不改变这批产物。

Use a clean release commit and a new absolute directory outside the checkout. The build checks the plan against current publication evidence. Verification rebuilds in memory from the same checkout and compares every output byte offline.

```sh
python -B scripts/release_set.py --suite <X.Y.Z> --commit <full-commit> --remote --output <new-folder>
python -B scripts/release_set.py --suite <X.Y.Z> --commit <full-commit> --verify <same-folder>
```

### 3. Publish and reconcile

Follow the [repository authorization and release rules](../AGENTS.md#scope-and-ownership). An authorized push to `origin/main` includes the corresponding GitHub Releases unless the user requested a branch-only push. Upload each ZIP to its own release. Attach `SHA256SUMS` and `release-set.json` to the suite and designate only the suite as Latest. The script does not perform any of these writes.

发行中断后从原提交和原产物目录对账，按已有授权只补缺项。同名标签指向不同提交或附件摘要不符时，保留现场，核实冲突再处理。全部完成后核对 Latest 和远端实际结果，在仓外留存回执。

```sh
python -B scripts/release_set.py --suite <X.Y.Z> --commit <full-commit> --remote --reconcile <same-folder>
```

Reconciliation reads the exact release commit even if HEAD has advanced, verifies the original artifacts and reports each expected tag, release and attachment. Resume only missing work. Inspect drafts and conflicts before proceeding. Exit codes are 0 for complete, 1 for outstanding items and 2 for invalid input or failed checks. Check Latest separately and keep the receipt outside the repository.

For an authorized connector or offline replay, replace `--remote` with `--github-json <file>` or `--github-json -` for standard input. Supply a JSON object with `repository` set to `eddiez529/eddiez-multi-harness-kit`, `complete` set to true and the full `tags` and `releases` arrays from all GitHub API pages. Include tag names and peeled commit SHAs, release status, and asset names, states, sizes and SHA-256 digests. Keep exports outside the checkout. The caller must confirm completeness and freshness before relying on an export for publication.
