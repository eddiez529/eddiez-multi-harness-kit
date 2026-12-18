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


def state(project, subject, db):
    preferences.check_project(project)
    if not project or not subject or not subject.strip() or subject.strip() != subject:
        raise ValueError("Use the exact project and stable acceptance key")
    result = dict(failures=0, streak=0, registrations=0, total=0, cancelled=0, pending=None, paused=False, last=0)
    if db is None or not db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='attempt_event'").fetchone():
        return result
    for seq, action, ticket in db.execute(
            "SELECT seq,action,ticket FROM attempt_event WHERE project=? AND subject=? ORDER BY seq",
            (project, subject)):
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
    return result


def status(project, subject):
    try:
        preferences.STORE.stat()
    except FileNotFoundError:
        return state(project, subject, None)
    with closing(sqlite3.connect(preferences.STORE.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        return state(project, subject, db)


def guard(project, subject):
    current = status(project, subject)
    if current["pending"] or current["paused"]:
        raise ValueError("Unreconciled attempt or paused condition")
    return current


def record(project, subject, action, ticket, evidence):
    if not ticket or not ticket.strip() or not evidence or not evidence.strip():
        raise ValueError("Supply a unique operation or decision ID and an evidence reference")
    with quota.transaction() as db:
        db.execute(SCHEMA)
        current = state(project, subject, db)
        if action == "begin":
            if current["pending"] or current["paused"]:
                raise ValueError("Pending attempt or paused condition")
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
    parser.add_argument("action", choices=["status", "begin", "passed", "failed", "cancelled", "resume"])
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--condition", required=True)
    parser.add_argument("--ticket")
    parser.add_argument("--evidence")
    a = parser.parse_args()
    try:
        if a.action == "status":
            result = status(a.project_id, a.condition)
        else:
            result = record(a.project_id, a.condition, a.action, a.ticket, a.evidence)
        print(json.dumps(result))
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
