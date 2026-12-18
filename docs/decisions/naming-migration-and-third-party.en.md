# Skill renames and third-party dependencies

**English** · [简体中文](naming-migration-and-third-party.md)

Display names can evolve with a Skill's responsibilities. Technical identifiers also appear in discovery, installation paths, invocations, and release records. A rename is worth the migration cost when the original name seriously misrepresents scope or causes confusion with the repository itself.

## Current names and compatibility

The directory name and `name` in `SKILL.md` identify a package to hosts and tools. The display name helps readers. Whether a Skill is invoked at the right time also depends on its description and the host's instructions.

The `[renamed]` section of the [migration map](../../profiles/common.toml) records `new = old`. The table follows the direction of an upgrade.

| Previous identifier | Current identifier | Display name | Reason |
|---|---|---|---|
| `multi-harness` | `harness-ops` | Harness 配置、分发与诊断 | Distinguish maintenance and diagnostics from the entire kit. |
| `gpt-family-corrections` | `gpt-6-2-sol-guidance` | GPT-6.2 Sol 执行提示 | Make the target model explicit to prevent applying its guidance to other models. |
| `feishu` | `feishu-bot-messaging` | 飞书机器人消息与互动 | Limit the public package to bot messages, menus, callbacks, and delivery checks. Users retain their business rules and connection settings. |

The remaining six packages keep their technical names. For instance, `manage-project-docs` displays as Project Knowledge & Docs while keeping its installation and invocation name. Workstation settings and personal infrastructure records stay outside the repository.

## Upgrades and recovery for managed copies

The map tells the publisher where to look for the old directory. Whether it can migrate depends on ownership, local edits, collisions at the destination, and the user's disabled settings.

1. Check the repository name, directory, declaration, configuration keys, and installation receipt separately. Preserve historical release tags and agreements.
2. When changing both source and name, verify source equivalence first, then handle the rename.
3. Register the mapping at the source. Check paths, declarations, references, tests, the workbench, and the deployment preview. A display-only change requires no directory migration.
4. Verify ownership, digests, and disabled state. Preserve unmanaged copies and manual edits until conflicts are resolved. Establish a recovery point before switching to avoid exposing duplicate entry points.
5. Verify clean installation, upgrade, and recovery after failure separately. Rediscover and read the package through the target host. Preserve active work, assignments, pauses, and attempts already spent.

<a id="external-dependencies"></a>
## Third-party dependencies and host capabilities

The public suite ships an [external capability catalog](../../external/README.md) and [version records](../../external/lock.toml). PDF and Zhihu come from upstream providers. The suite neither downloads nor bundles their implementations. It contains nine first-party Skills. Verify external capabilities for the specific task and host.

| Capability | Where to obtain it | What to verify |
|---|---|---|
| Third-party Skill | Approved upstream or an offline copy outside the repository | Pinned version or commit, file digests, license, local changes, and actual loading |
| Built-in tool or plugin | Host or native plugin manager | Session visibility and whether the actual account and permissions support the task |
| MCP server | The host's MCP configuration interface | Effective configuration and an appropriate read-only call |
| Potential bundled third-party source | Establish origin and redistribution conditions first | Maintenance owner, notices, changes, upgrade path, and duplicate discovery prevention |

Scanning, previewing, and installing are separate operations. Resolve conflicting sources before using a same-name package. Removing a package from management requires a separate decision about uninstalling the existing copy. Without rendering tools, text checks can proceed while layout remains unverified.

## Attribution and source records

[Acknowledgements](../../ACKNOWLEDGEMENTS.md) records methods that informed this project. When reusing files, translations, scripts, templates, or tests, check the upstream repository and the applicable directory license. Record the source, pinned version, changes, and relevant notices.

Check each layer of origin. A root declaration cannot establish every subdirectory's license or attribution requirements. Keep third-party content and patches carrying that content out of release packages until distribution conditions are confirmed. Include materials required for a standalone package in that package's download.

[Setup and rollback](../getting-started/README.md) · [Design decisions](README.en.md)
