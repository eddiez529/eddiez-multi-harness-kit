# Eddiez Multi-Harness Kit versions · 版本与安装

[GitHub Releases](https://github.com/eddiez529/eddiez-multi-harness-kit/releases) · [Release plan](series/suite-v0.5.2.toml) · [Development inventory](skills-development.json) · [Earlier releases](skills.json)

套件 0.5.2 只更新文档，九个 Skill 沿用原版本。Suite 0.5.2 updates documentation only. All nine Skills retain their existing versions.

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

## Maintainers · 维护者

From a clean checkout with the historical tags available, pass an exact commit and a new directory outside the checkout. Python 3.12 is required. The second command rebuilds in memory and compares every output byte.

```sh
python -B scripts/release_set.py --suite 0.5.2 --commit <full-commit> --output <new-absolute-folder>
python -B scripts/release_set.py --suite 0.5.2 --commit <full-commit> --verify <same-folder>
```

The builder creates ZIPs, bilingual notes, a checksums file and a release index. It never pushes, creates tags or publishes releases. The suite is the only entry designated for GitHub's Latest marker. Keep historical descriptors intact and add a separate series file for another suite (leave unchanged Skills at `version = ""` so only changed Skills receive new standalone tags). Authorized pushes to `origin/main` are synchronized with building, verifying, tagging and publishing the corresponding GitHub Releases (e.g. via `gh release create`) unless a branch-only push is explicitly requested. Before publishing, verify which tags already exist and reconcile previous attempts. The checkout includes historical installer tools that expect Git metadata. Use the setup guide for an extracted suite.
