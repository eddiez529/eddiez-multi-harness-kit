"""Optional single-step guard for one project's costly acceptance condition."""
import argparse
from contextlib import closing
import json
import sqlite3

if __package__:
    from . import quota, preferences
else:
    import quota, preferences

SCHEMA = """CREATE TABLE IF NOT EXISTS attempt_event (
    seq INTEGER PRIMARY KEY, project TEXT NOT NULL, subject TEXT NOT NULL,
    action TEXT NOT NULL, ticket TEXT NOT NULL, evidence TEXT NOT NULL,
    UNIQUE(project, subject, action, ticket))"""
TERMINAL = {"passed": "final", "failed": "final", "cancelled": "not-submitted"}
DECISIONS = ("grant", "pause", "resume")
ACTIONS = (*DECISIONS, "begin", "unsettled", *TERMINAL)
FAILURE_LIMIT = 3


def _has(db, table):
    return db is not None and db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone() is not None


def _versioned(db):
    columns = {row[1] for row in db.execute("PRAGMA table_info(attempt_event)")}
    if ("event_version" in columns) != ("units" in columns):
        raise ValueError("Incomplete attempt ledger migration")
    return "event_version" in columns


def _prepare(db):
    # Called only in the writer's BEGIN IMMEDIATE transaction. A v1 client names
    # its columns explicitly, so adding a nullable allowance alone is unsafe.
    db.execute(SCHEMA)
    if not _versioned(db):
        db.execute("ALTER TABLE attempt_event ADD COLUMN event_version INTEGER NOT NULL DEFAULT 1")
        db.execute("ALTER TABLE attempt_event ADD COLUMN units INTEGER")
    db.execute("""CREATE TRIGGER IF NOT EXISTS attempt_require_v2 BEFORE INSERT ON attempt_event
                  WHEN NEW.event_version IS NOT 2
                  BEGIN SELECT RAISE(ABORT, 'Update the attempt writer before submitting'); END""")


def _empty():
    return dict(failures=0, streak=0, window_failures=0, remaining=None, resume_remaining=None,
                registrations=0, total=0, cancelled=0, pending=None, unsettled=False,
                manual_pause=False, legacy_unverified=False, paused=False, last=0)


def _valid_units(n):
    return type(n) is int and 0 < n < 2**63


def _count(row, delta):
    # A short resumption may narrow an existing allocation. Preserve its balance.
    for key in ("remaining", "resume_remaining"):
        if row[key] is not None:
            row[key] += delta
            if row[key] < 0:
                raise ValueError("Attempt ledger exceeds the recorded limit")


def _apply(row, seq, action, ticket, version, units):
    if version not in (1, 2) or (units is not None and (
            version != 2 or action not in ("grant", "resume") or not _valid_units(units))):
        raise ValueError("Unknown attempt ledger version or invalid allowance")
    row["last"] = seq
    if action == "grant":
        if units is None:
            raise ValueError("Missing allowance")
        row["remaining"] = units
    elif action == "begin":
        row["pending"] = ticket
        row["registrations"] += 1
        _count(row, -1)
    elif action == "unsettled":
        row["unsettled"] = True
    elif action in TERMINAL:
        row["pending"] = None
        row["unsettled"] = False
        if action == "cancelled":
            row["cancelled"] += 1
            _count(row, 1)
        else:
            row["total"] += 1
            if action == "failed":
                row["failures"] += 1
                row["streak"] += 1
                row["window_failures"] += 1
            else:
                row["streak"] = row["window_failures"] = 0
    elif action == "pause":
        row["manual_pause"] = True
    elif action == "resume":
        row["manual_pause"] = False
        # Reopen without clearing the streak. A pause before the third
        # failure leaves the original window intact.
        if row["streak"] >= FAILURE_LIMIT:
            row["window_failures"] = 0
        # Historical decisions did not record how many tries were authorized.
        row["legacy_unverified"] = version == 1
        if row["resume_remaining"] == 0:
            row["resume_remaining"] = None
        if units is not None:
            if row["remaining"] in (None, 0):
                row["remaining"] = units
            else:
                row["resume_remaining"] = min(units, row["resume_remaining"] or row["remaining"])
    else:
        raise ValueError("Unknown attempt event")
    # After the third failure, every new failure needs another decision.
    failure_stop = row["streak"] >= FAILURE_LIMIT and row["window_failures"] > 0
    row["paused"] = bool(row["manual_pause"] or row["legacy_unverified"] or failure_stop or
                         (not row["pending"] and 0 in (row["remaining"], row["resume_remaining"])))


def _key(project, subject):
    preferences.check_project(project)
    if not project or not isinstance(subject, str) or not subject or subject.strip() != subject:
        raise ValueError("Use the exact project and stable acceptance key")


def _history(db, project, subject=None, *, evidence=False):
    rows = {}
    if not _has(db, "attempt_event"):
        return rows
    fields = "event_version, units" if _versioned(db) else "1, NULL"
    sql = f"SELECT subject,seq,action,ticket,evidence,{fields} FROM attempt_event WHERE project=?"
    args = [project]
    if subject is not None:
        sql += " AND subject=?"
        args.append(subject)
    for key, seq, action, ticket, ref, version, units in db.execute(sql + " ORDER BY seq", args):
        if key not in rows:
            rows[key] = _empty()
            if evidence:
                rows[key].update(goal=None, first_evidence=ref)
        _apply(rows[key], seq, action, ticket, version, units)
        if evidence:
            rows[key]["last_evidence"] = ref
            if action in ("grant", "resume"):
                rows[key]["decision_ref"] = ref
                rows[key].pop("pause_ref", None)
            elif action == "pause":
                rows[key]["pause_ref"] = ref
            elif action == "begin":
                rows[key]["pending_ref"] = ref
            elif action == "unsettled":
                rows[key]["unsettled_ref"] = ref
            elif action in TERMINAL:
                rows[key].pop("pending_ref", None)
                rows[key].pop("unsettled_ref", None)
    if evidence and _has(db, "attempt_goal"):
        for key, goal in db.execute("SELECT subject,goal FROM attempt_goal WHERE project=?", (project,)):
            if key in rows:
                rows[key]["goal"] = goal
    return rows


def state(project, subject, db):
    _key(project, subject)
    return _history(db, project, subject).get(subject, _empty())


def project_states(project, db, *, evidence=False):
    """Project-local history. Multiple keys may describe the same outcome."""
    preferences.check_project(project)
    if not project:
        raise ValueError("A real T3 project is required")
    return _history(db, project, evidence=evidence)


def snapshot(project, db, condition=None, *, diagnose=False):
    rows = project_states(project, db)
    if condition is not None:
        _key(project, condition)
        if not diagnose:
            _require_open(rows.get(condition, _empty()))
    # Dispatch output never copies local evidence, ticket IDs or free-text goals.
    return dict(ledger_present=_has(db, "attempt_event"),
                active_project_pauses=sorted(k for k, v in rows.items() if v["paused"]),
                pending=sorted(k for k, v in rows.items() if v["pending"]))


def _read(report):
    try:
        preferences.STORE.stat()
    except FileNotFoundError:
        return report(None)
    with closing(sqlite3.connect(preferences.STORE.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        return report(db)


def list_project(project):
    return _read(lambda db: dict(project=project, ledger_present=_has(db, "attempt_event"),
                                 scope="recorded_attempts_only",
                                 conditions=project_states(project, db, evidence=True)))


def status(project, subject):
    row = _read(lambda db: state(project, subject, db))
    return dict(row, recorded=bool(row["last"]), scope="recorded_attempts_only")


def guard(project, subject):
    return _require_open(status(project, subject))


def _require_open(current):
    if current["pending"] or current["paused"]:
        raise ValueError("Unreconciled attempt or paused condition")
    return current


def _check_action(row, action, ticket, allow):
    if action == "begin":
        _require_open(row)
    elif action == "grant":
        _require_open(row)
        if row["remaining"] is not None:
            raise ValueError("Cannot replace an active allocation")
    elif action == "resume":
        if not row["paused"] or row["pending"]:
            raise ValueError("Resume requires a paused condition and explicit approval")
        if allow is None and (row["remaining"] == 0 or row["legacy_unverified"]):
            raise ValueError("Verify the actual remaining authorization and supply --allow")
    elif action == "pause":
        if row["manual_pause"]:
            raise ValueError("Already paused")
    elif ticket != row["pending"]:
        raise ValueError("Reconcile the exact open ticket")


def record(project, subject, action, ticket, evidence, *, goal=None, allow=None, effect=None):
    _key(project, subject)
    if action not in ACTIONS or effect != TERMINAL.get(action):
        raise ValueError("Use final for a verified outcome, not-submitted for cancellation, unsettled if unknown")
    if goal is not None and (action != "begin" or not isinstance(goal, str) or not goal.strip()):
        raise ValueError("A goal is a nonempty acceptance label for begin")
    if (action == "grant" and allow is None) or (allow is not None and (
            action not in ("grant", "resume") or not _valid_units(allow))):
        raise ValueError("Use a positive --allow for grant or an explicitly bounded resume")
    # Older open tickets can include surrounding whitespace. Reconcile them
    # verbatim against pending, but never create a new noncanonical identifier.
    if (not isinstance(ticket, str) or not ticket.strip() or
            ((action == "begin" or action in DECISIONS) and ticket != ticket.strip()) or
            not isinstance(evidence, str) or not evidence.strip()):
        raise ValueError("Supply a unique operation or decision ID and an evidence reference")
    with quota.transaction() as db:
        _prepare(db)
        current = state(project, subject, db)
        _check_action(current, action, ticket, allow)
        if action in DECISIONS:
            prior = db.execute("SELECT ticket FROM attempt_event WHERE project=? AND action IN (?,?,?)",
                               (project, *DECISIONS))
            if any(old.strip() == ticket for (old,) in prior):
                raise ValueError("Decision already recorded in this project")
        if goal is not None:
            db.execute("CREATE TABLE IF NOT EXISTS attempt_goal (project TEXT NOT NULL, "
                       "subject TEXT NOT NULL, goal TEXT NOT NULL, PRIMARY KEY(project,subject))")
            db.execute("INSERT OR IGNORE INTO attempt_goal VALUES(?,?,?)", (project, subject, goal))
            stored = db.execute("SELECT goal FROM attempt_goal WHERE project=? AND subject=?",
                                (project, subject)).fetchone()[0]
            if goal != stored:
                raise ValueError("Check the existing acceptance goal before reusing this key")
        db.execute("INSERT INTO attempt_event(project,subject,action,ticket,evidence,event_version,units) "
                   "VALUES(?,?,?,?,?,2,?)", (project, subject, action, ticket, evidence, allow))
        return state(project, subject, db)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["list", "status", *ACTIONS])
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--condition")
    parser.add_argument("--goal", help="可选的非敏感验收目标短名，随 begin 登记")
    parser.add_argument("--ticket")
    parser.add_argument("--evidence")
    parser.add_argument("--allow", type=int, help="本次明确批准的次数")
    parser.add_argument("--effect", choices=sorted(set(TERMINAL.values())))
    a = parser.parse_args()
    try:
        if a.action in ("list", "status"):
            if any(v is not None for v in (a.ticket, a.evidence, a.goal, a.allow, a.effect)):
                parser.error("Read-only queries do not accept event fields")
            if a.action == "list" and a.condition is not None:
                parser.error("list accepts only --project-id")
            result = list_project(a.project_id) if a.action == "list" else status(a.project_id, a.condition)
        else:
            result = record(a.project_id, a.condition, a.action, a.ticket, a.evidence,
                            goal=a.goal, allow=a.allow, effect=a.effect)
        print(json.dumps(result))
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
