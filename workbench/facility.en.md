# Checking shared infrastructure handoffs

[简体中文](facility.md)

Run from the kit root with Python 3.12. Confirm the machine, account, permitted sources and person responsible for each change. Use absolute local paths. Keep configuration, inputs and state separate, private and outside the public checkout. The checker sends no messages, runs no models and contacts no services.

## Read before recording

```sh
python -I -B scripts/facility_check.py status --scope /private/inputs.json --state /private/history --brief
python -I -B scripts/facility_check.py inspect --scope /private/inputs.json --state /private/history
python -I -B scripts/facility_check.py route --scope /private/inputs.json --owner ops
```

- `status` reads saved state without scanning sources. Check last success, the oldest open item, source gaps and outstanding work. No history, stale evidence and failed collection need different responses.
- `inspect` previews a comparison in memory. It does not advance history. Confirm new events in a saved scan before referencing them.
- `route` previews the private target only when a single active binding matches the registered project and environment. The sender still checks the live thread, accepted handoff, access, budget, prior delivery and authority. See [role coordination](../skills/work-charter-t3/references/plan-and-allocation.md#共享设施交接).
- With permission to maintain local state, replace `inspect` with `scan`. The first scan also identifies unmatched items. Exit 0 means the command ran, 2 indicates a collection or binding gap, and 1 indicates failure to execute. Always inspect `uncovered`, `gaps`, `cases` and `projects` for actual coverage and outcomes.

## Example configuration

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

Try `{"version":"b","change":"roll-2"}`, `{"revision":"b"}`, `{"used":"a","ok":true}` and `{"verified":"a","change":"roll-1"}` in source order. The index matches the plan. Runtime differs. The consumer has not verified this change and the full consumer list is unknown. Keep the old endpoint pending further evidence.

## Evidence and coverage

Each registered file must be safe to parse in full. Request a redacted projection from its owner if some fields cannot be read. Use JSON or TOML. YAML requires an existing PyYAML installation and uses text scalars without aliases, explicit tags, anchors or duplicate keys. Use matching types and field order. Do not use secrets or personal data as inputs. Keep fingerprints and hints private.

- `fields` contains ordered paths of keys or zero-based offsets. Alternatively use `keys` to compare a mapping's key set. Require a successful export with `check` and `equals`. Use `time` for a timestamp with an offset and `max_age_hours` for an agreed freshness window. Without a timestamp the observation only dates the read.
- Give all copies of one source the same `origin`. The default uses the file path. A copied message cannot independently verify a deployment. Use a distinct asset alias per environment. Set the primary stage to intent, selected, runtime or recovery. Reference optional index, selected, runtime, recovery and per-consumer sources with values comparable to the primary. Use null for a consumer with no evidence. An independent `roster` uses `keys` to compare consumer aliases. It only establishes coverage of the declared list.
- `event` selects an occurrence identifier. Use a common `namespace` for matching sources. Redeploying the same version needs a fresh identifier. An optional `report` source must share occurrence identifiers with the primary. For ordered receipts, `rows` selects an array ([] at the root), `sequence` selects an increasing integer and all other field paths start at an individual entry. Continuity covers only the observed interval. Snapshots can miss intervening rollbacks.
- Under `projects`, register trusted local checkouts by alias with `{"kind":"git","path":"/local/repo"}` or select `directory` for direct children. Git reports committed path differences, staged paths and grouped hints for untracked files and unstaged metadata. It does not inspect unknown file bodies. Ignored paths and changes fully reversed between two observations may be invisible. Investigate checkout switches, history gaps, permission failures and budget limits. Coordinate a new baseline using separate state, preserving unresolved items and original delivery evidence.
- Private `bindings` list owner, environment, project, thread, active (boolean), checked_at (with timezone) and optional until. The project must match owners. Recheck recipients after a transfer. A different scope, identity or environment requires separate state.

## Record and recover

Create a minimal reference using non-sensitive aliases in a local JSON file.

```json
{"id":"note-1","asset":"shared-service","occurrence":"roll-2","party":"ops","action":"reported","reference":"check-2"}
```

Use `python -I -B scripts/facility_check.py record --scope /private/inputs.json --state /private/history --input /private/note.json`. Use either an original occurrence or a collected event key. An optional fingerprint is the digest of the independently obtained reported values in field order, using `inventory.digest`. A reference alone needs comparison. Never copy the expected digest as proof. Keep generated reports and notifications out of deployment sources.

| Action | Meaning |
|---|---|
| plan, checkpoint, withdrawn | A plan, its agreed review point or withdrawal of an unimplemented plan |
| reported, rollback, failed | The reported outcome. Check unmatched events and unknown effects |
| impact, unaffected | A consumer identified by party, or evidence it needs no change |
| notice, unknown, accepted, answered | Preserve the purpose, request key and receiving role. Reconcile unknown results before retrying |

A single writer replaces observations, cases and checkpoints together. Replaying a receipt ID does not add a second item. After interruption check outstanding deliveries, the writer and saved state before handling a stale lock. Preserve records and open work before adjusting storage. Disagreements, retirement and deployment decisions stay with the responsible people.

## Path hints and delivery scope

Unread summaries remain in `pending_batches`. After checking one, use record with `{"action":"seen","project":"demo","batch":"returned-batch-id"}`. This acknowledges only the path hint. The signal field helps group reminders. Always check the last success time and expired sources separately.

Preserve the original type of an occurrence ID. Integer 7 and string "7" remain distinct. Request keys are scoped to recipients. One answer cannot clear another recipient's unknown delivery. Check each historical observation for expiry and use the latest applicable evidence for current state. Unresolved consumers survive removal from a later roster. Copies from the same file or declared origin do not count as independent verification.

## Daily check preview

```sh
python -I -B scripts/facility_check.py task-xml --scope /private/inputs.json --state /private/history --first-run 2030-01-02T09:00
```

The local start time is an example. This prints a Windows task definition without registering it. Check the stable installation, operator, schedule, scope and reminder destination before activation. The task runs a daily local scan while the user is logged in, requests catch-up and never wakes the machine. Test missed runs, duplicate triggers and collector failure on the intended host. Independently check status at the maintenance entry. Set optional `due_hours` only to an agreed interval. To disable the pilot, remove its trigger within authorization and preserve records.
