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


def _empty():
    return dict(failures=0, streak=0, registrations=0, total=0, cancelled=0, pending=None, paused=False, last=0)


def _apply(result, seq, action, ticket):
    result["last"] = seq
    if action == "begin":
        result["pending"] = ticket
        result["registrations"] += 1
    elif action in ("failed", "passed", "cancelled"):
        result["pending"] = None
        if action == "cancelled":
            result["cancelled"] += 1
        else:
            result["total"] += 1
        if action == "failed":
            result["failures"] += 1
            result["streak"] += 1
        if action == "passed":
            result["streak"] = 0
    elif action == "resume":
        result["streak"] = 0
    else:
        raise ValueError("Unknown attempt event")
    result["paused"] = result["streak"] >= 3


def _has(db, table):
    return db is not None and db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone() is not None


def state(project, subject, db):
    preferences.check_project(project)
    if not project or not subject or not subject.strip() or subject.strip() != subject:
        raise ValueError("Use the exact project and stable acceptance key")
    result = _empty()
    if _has(db, "attempt_event"):
        for event in db.execute("SELECT seq,action,ticket FROM attempt_event "
                                "WHERE project=? AND subject=? ORDER BY seq", (project, subject)):
            _apply(result, *event)
    return result


def project_states(project, db, *, evidence=False):
    """Project-local history. Multiple keys may describe the same outcome."""
    preferences.check_project(project)
    if not project:
        raise ValueError("A real T3 project is required")
    rows = {}
    if not _has(db, "attempt_event"):
        return rows
    for key, seq, action, ticket, ref in db.execute(
            "SELECT subject,seq,action,ticket,evidence FROM attempt_event WHERE project=? ORDER BY seq", (project,)):
        if key not in rows:
            rows[key] = _empty()
            if evidence:
                rows[key].update(goal=None, first_evidence=ref)
        _apply(rows[key], seq, action, ticket)
        if evidence:
            rows[key]["last_evidence"] = ref
    if evidence and _has(db, "attempt_goal"):
        for key, goal in db.execute("SELECT subject,goal FROM attempt_goal WHERE project=?", (project,)):
            if key in rows:
                rows[key]["goal"] = goal
    return rows


def snapshot(project, db, condition=None):
    if condition is not None:
        _require_open(state(project, condition, db))
    rows = project_states(project, db)
    # Dispatch output never copies local evidence, ticket IDs or free-text goals.
    return dict(ledger_present=_has(db, "attempt_event"),
                active_project_pauses=sorted(k for k, v in rows.items() if v["paused"]),
                pending=sorted(k for k, v in rows.items() if v["pending"]))


def list_project(project):
    def report(db):
        return dict(project=project, ledger_present=_has(db, "attempt_event"),
                    conditions=project_states(project, db, evidence=True))
    try:
        preferences.STORE.stat()
    except FileNotFoundError:
        return report(None)
    with closing(sqlite3.connect(preferences.STORE.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        return report(db)


def status(project, subject):
    try:
        preferences.STORE.stat()
    except FileNotFoundError:
        return state(project, subject, None)
    with closing(sqlite3.connect(preferences.STORE.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        return state(project, subject, db)


def guard(project, subject):
    return _require_open(status(project, subject))


def _require_open(current):
    if current["pending"] or current["paused"]:
        raise ValueError("Unreconciled attempt or paused condition")
    return current


def record(project, subject, action, ticket, evidence, *, goal=None):
    if goal is not None and (action != "begin" or not isinstance(goal, str) or not goal.strip()):
        raise ValueError("A goal is a nonempty acceptance label for begin")
    if not ticket or not ticket.strip() or not evidence or not evidence.strip():
        raise ValueError("Supply a unique operation or decision ID and an evidence reference")
    with quota.transaction() as db:
        db.execute(SCHEMA)
        current = state(project, subject, db)
        if action == "begin":
            if current["pending"] or current["paused"]:
                raise ValueError("Pending attempt or paused condition")
            if goal is not None:
                db.execute("CREATE TABLE IF NOT EXISTS attempt_goal (project TEXT NOT NULL, "
                           "subject TEXT NOT NULL, goal TEXT NOT NULL, PRIMARY KEY(project,subject))")
                db.execute("INSERT OR IGNORE INTO attempt_goal VALUES(?,?,?)", (project, subject, goal))
                stored = db.execute("SELECT goal FROM attempt_goal WHERE project=? AND subject=?",
                                    (project, subject)).fetchone()[0]
                if goal != stored:
                    raise ValueError("Check the existing acceptance goal before reusing this key")
        elif action == "resume":
            if not current["paused"] or current["pending"]:
                raise ValueError("Resume requires a paused condition and explicit approval")
        elif action not in ("passed", "failed", "cancelled") or current["pending"] != ticket:
            raise ValueError("Reconcile the exact open ticket")
        db.execute("INSERT INTO attempt_event(project,subject,action,ticket,evidence) VALUES(?,?,?,?,?)",
                   (project,subject,action,ticket,evidence))
        return state(project, subject, db)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["list", "status", "begin", "passed", "failed", "cancelled", "resume"])
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--condition")
    parser.add_argument("--goal", help="可选的非敏感验收目标短名，随 begin 登记")
    parser.add_argument("--ticket")
    parser.add_argument("--evidence")
    a = parser.parse_args()
    try:
        if a.action == "list":
            if any(v is not None for v in (a.condition, a.ticket, a.evidence, a.goal)):
                parser.error("list accepts only --project-id")
            result = list_project(a.project_id)
        elif not a.condition or (a.goal is not None and a.action != "begin"):
            parser.error("Supply --condition. Only begin accepts --goal")
        elif a.action == "status":
            result = status(a.project_id, a.condition)
        else:
            result = record(a.project_id, a.condition, a.action, a.ticket, a.evidence, goal=a.goal)
        print(json.dumps(result))
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
