# Standalone Skills, the suite, and local configuration

**English** · [简体中文](single-vs-suite.md)

Choose the scope based on what you want to reuse. Install a single Skill for one method. Deploy the suite for shared routing, cross-host instructions, or coordinated configuration checks. Enable private material separately for each authorized instance.

## Installation options

| Scope | Requirements | Verification |
|---|---|---|
| One Skill | [Standalone release](../../release/README.md) or a complete `skills/<name>/` directory from a verified commit, with applicable licenses | Discover the Skill in a fresh session, open its instructions and references, and try a real task. |
| Public suite | Source or ZIP, Python 3.12, a stable source directory, and the target instance's configuration root | Inspect the preview before applying. Verify the entry point, Skills, and behavior on each instance. |
| Suite with local material | The public installation plus an external private root and authorized recipients | Check both that intended instances receive the additions and that other instances do not. |

The package includes its own references. Without the shared resolver, the T3 Charter still covers delivery ownership, handoff, and independent review. Cross-harness dispatch depends on the host, user permission, and available combinations. Installation grants no operational authority.

## Host profiles

| Profile | Native entry | Working arrangement | Workbench rehearsal |
|---|---|---|---|
| `desktop-codex` | `AGENTS.md` | Standalone Work Charter | Supported |
| `native-agy` | `GEMINI.md` | Native Antigravity workflow | Manage via CLI |
| `t3-codex` | `AGENTS.md` | Work Charter T3 | Supported |
| `t3-agy` | `GEMINI.md` | Work Charter T3 | Supported |
| `t3-opencode` | `AGENTS.md` | Work Charter T3, public first-party packages only | Manage via CLI |
| `t3-claude` | `CLAUDE.md` | Work Charter T3, public first-party packages only | Manage via CLI |
| `t3-dsh` | `AGENTS.md` | Work Charter T3, public first-party packages only | Manage via CLI |

Check the [host inventory](../../profiles/hosts.toml) and [profile manifests](../../profiles). Rule scanning covers all seven recognizable profiles. Rehearsal and MCP scanning cover the three marked as supported. Applying a workbench preview changes the rehearsal copy only. Use the [setup and rollback guide](../getting-started/README.md) for live installations.

## Missing components and local edits

- **No private root.** Public features remain available. If explicitly requested material cannot be found, check its location and permissions. A missing source does not justify removing an installed copy.
- **Missing external tool.** Text checks can continue without a PDF renderer. Layout remains unverified. See [external capabilities](../../external/README.md) for source and version checks.
- **Local name collision.** Check ownership and local edits. Preserve the existing copy before deciding whether to adopt, skip, or back it up for migration.
- **Change since preview.** Check the target again before writing. Repeat a stale preview. Recover an affected instance with its own backup and receipt while preserving other instances and work in flight.

## Role eligibility and upgrades

When several instances list the same model, check tools, data permissions, and [role eligibility](../../references/shared/resource-routing.md) per instance. Instances using the same subscription share a billing pool.

Before upgrading or renaming, check [ownership and migration](../decisions/naming-migration-and-third-party.en.md). For template changes, inspect both generated packages and instance entry points. Test standalone and suite installations separately.

[Architecture](README.en.md) · [Editing and verification](layers.md) · [Harness Ops](../skills/harness-ops/README.md)
