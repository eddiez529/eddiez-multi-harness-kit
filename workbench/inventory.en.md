# Local environment and asset inventory

**English** · [简体中文](inventory.md)

Use Python 3.12 from the suite root. Review every source and confirm the account that will run the command. A scope file describes what to read and cannot grant access. Use only approved, non-sensitive names and search terms. Replace the example paths with absolute local paths. Keep the scope file and state outside the checkout and the directories being inspected. Reports contain local paths. Keep them private.

## First run

Adapt this example and save it as your scope file.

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

Run the first command to print a report without saving it. The second checks just the two named sources. The third enables local history and rechecks retention decisions within the same scope.

```sh
python -B -X utf8 -m workbench.inventory scan --scope /private/inputs.json
python -B -X utf8 -m workbench.inventory inspect --scope /private/inputs.json --source tool --source launcher
python -B -X utf8 -m workbench.inventory scan --scope /private/inputs.json --state /private/history --full
```

## Reading the results

- A `directory` source compares immediate children with `declared` on the first scan. Name deeper directories separately. Links, offline placeholders, access errors, and limits can leave gaps. Use `item` for metadata on a single object.
- `project` checks common project markers and instruction file sizes. A file over 16,000 bytes warrants a look. Check the actual startup context to establish truncation. `package` reads the package name and version. `python` lists static, direct project dependencies.
- `references` looks for literal mentions in a named file. Use the referenced source ID as the label in `terms`. Reports show labels and digests without the matching lines. A match alone cannot prove execution, and a missing match cannot rule out dynamic, remote, or infrequent use.
- If the scope covers Git metadata and linked checkouts, set `"include_git": true` on that project. The tool uses the local Git installation to hash paths for the common Git directory, checkout, and registered worktrees. It leaves trust settings alone. Check actual use, local changes, and retention requirements before acting on a stale registration.
- Point `receipts` at the parent of the suite’s transaction directories. List registered directory names in `baselines`. The tool follows old and new component digests, including components unchanged in the latest batch. Potential predecessors may form branches. Missing baselines or unmatched inputs leave gaps. Verify backups against the intended recovery point with the original publisher before deciding what to keep.

## History and retention

`inspect` reads only named sources and ignores scan history. For `scan`, specify a dedicated private directory with `--state` to save snapshots, differences, and export receipts under a single writer. Unchanged observations do not create duplicate archives. Supply an `observed_at` timestamp with a UTC offset for a dated export. Stale, failed, and partial readings preserve evidence from the last complete observation.

Set `identity` to a label for the actual machine and account. The tool relies on the declared scope and identity. It cannot authenticate the operator or discover unlisted launchers. Use separate state directories for different identities or scope names.

To record an existing decision to keep a tool, add the following top-level field. Substitute each source’s reported `version` and include the launchers that reference the tool.

```json
{"retain": {"tool": {"decision": "decision-7", "versions": {"tool": "…", "launcher": "…"}}}}
```

Missing or changed evidence, new references, `"reopen": true`, and `--full` prompt a recheck. A decision to retain an item grants no permission to change it.

The default `history_limit` is 32 changed observations. At the limit, the tool reports the result without pruning history. If you find a pending `operation-*.json` receipt or a write lock, check for an active writer and reconcile the snapshots with the actual output. An interrupted receipt alone cannot establish ownership.

Exit code 0 means the requested read completed. Code 2 indicates incomplete coverage or a history limit. Code 1 indicates an input or state error. Neither command moves, uninstalls, or deletes inspected assets. See the [inventory workflow](../references/shared/environment-setup.md) for decisions about existing assets.
