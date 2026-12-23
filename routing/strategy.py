"""Versioned local T3 policy. Only the operator commands activate changes."""
import argparse
from contextlib import contextmanager, closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import tomllib

if __package__:
    from . import preferences as prefs, quota, attempts
    from .catalog import POLICY, routes
else:
    import preferences as prefs, quota, attempts
    from catalog import POLICY, routes

TABLE = "routing_revision"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def has(db, name):
    return db is not None and db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()


@contextmanager
def reader():
    try:
        prefs.STORE.stat()
    except FileNotFoundError:
        yield None
        return
    with closing(sqlite3.connect(prefs.STORE.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        yield db


def revision(db, number=None):
    if number == 0 or (number is None and not has(db, TABLE)):
        return 0, "schema = 1\n"
    if has(db, TABLE):
        row = db.execute("SELECT rev, source FROM routing_revision "
                         "WHERE ? IS NULL OR rev=? ORDER BY rev DESC LIMIT 1", (number, number)).fetchone()
        if row:
            return row
    raise ValueError("Unknown policy revision")


def validate(source, grants, blocked=None):
    doc = tomllib.loads(source)
    if type(doc.get("schema")) is not int or doc["schema"] != 1 or doc.keys() - {"schema","choices","review"}:
        raise ValueError("Expected schema = 1, optional [choices] and [review]")
    result = {}
    for section, rows in (("choices", POLICY["t3"]), ("review", POLICY["t3_review"])):
        changes = doc.get(section, {})
        if not isinstance(changes, dict) or changes.keys() - rows.keys():
            raise ValueError(f"Unknown roles in {section}")
        result[section] = {}
        for role, row in rows.items():
            baseline = row if section == "review" else row["choices"]
            keys = changes.get(role, baseline)
            if (not isinstance(keys, list) or not keys or not all(isinstance(k,str) for k in keys)
                    or len(keys) != len(set(keys))):
                raise ValueError(f"Invalid candidates for {role}")
            allowed = set(baseline) | set(grants.get(role, ()))
            if section == "choices":
                # A local grant for an upgrade must not make it an automatic fallback.
                allowed.difference_update(row.get("upgrades", {}).values())
            if set(keys) - allowed or (section == "review" and set(keys) != set(baseline)):
                if blocked is None:
                    raise ValueError(f"Candidates outside approved scope: {role}")
                blocked[role] = "Candidates outside approved scope"
                keys = []
            result[section][role] = keys
    return result


def snapshot(project, *, include_attempts=False, condition=None, diagnose=False):
    """One dispatch reads one registration and one database snapshot."""
    prefs.check_project(project)
    grants = {}
    access = routes(prefs.STORE, grants)
    with reader() as db:
        now = datetime.now(timezone.utc)
        rev, source = revision(db)
        blocked = {}
        policy = validate(source, grants, blocked)
        pref = prefs._snapshot(db, project, now, {"default", *(e["pool"] for e in access.values())})
        limits = {} if db is None else quota.snapshot(project, db, now)
        warnings = None
        if project and (include_attempts or condition is not None):
            warnings = attempts.snapshot(project, db, condition, diagnose=diagnose)
    token = digest([rev, POLICY, policy, grants, access, pref, limits])
    return dict(revision=rev, decision_version=token, access=access, policy=policy, blocked=blocked,
                grants=grants, preference=pref, limits=limits, attempts=warnings)


def report(db, source=None, restore=None):
    grants = {}
    access = routes(prefs.STORE, grants)
    pools = {r["pool"] for r in access.values()}
    rev, current = revision(db)
    if restore is not None:
        _, source = revision(db, restore)
    candidate = source if source is not None else current
    blocked = {}
    prior = validate(current, grants, blocked)
    proposed = prior if source is None else validate(candidate, grants)
    now = datetime.now(timezone.utc)
    scopes = {}
    column = "scope" if prefs.layout(db) == 2 else "project"
    for table in ("preference", "pool_rule"):
        if has(db, table):
            for row in db.execute(f"SELECT DISTINCT {column} FROM {table} ORDER BY {column}"):
                scopes[row[0]] = None
    states = []
    for key in sorted(set(scopes) | {""}):
        try:
            pref = prefs._snapshot(db, key or None, now, pools | {"default"})
        except ValueError as exc:
            pref = {"error": str(exc)}
        limits = {} if db is None else quota.snapshot(key or None, db, now)
        states.append(dict(project=key or None, preference=pref, limits=limits,
                           unknown_pools=sorted(limits.keys() - pools)))
    changes = [dict(section=s, role=r, before=prior[s].get(r), after=keys)
               for s, rows in proposed.items() for r, keys in rows.items() if prior[s].get(r) != keys]
    result = dict(revision=rev, changes=changes, effective=proposed, scopes=states,
                  eligible=grants, versions=[], unavailable=[], blocked_current=blocked)
    for section, rows in proposed.items():
        for role, keys in rows.items():
            for key in keys:
                if not any(e["harness"] == POLICY["models"][key][0] and
                           key in e.get("models", [key]) and
                           ("review" if section == "review" else role) in e["verified"]
                           and e["billing"] == "subscription" for e in access.values()):
                    result["unavailable"].append([role, key])
    if has(db, TABLE):
        result["versions"] = [list(r) for r in db.execute("SELECT rev, stamp FROM routing_revision ORDER BY rev")]
    result["preview"] = digest([POLICY, access, candidate, result])
    return result, candidate


def change(source=None, restore=None, expect=None):
    if expect is None:
        with reader() as db:
            return report(db, source, restore)[0]
    if (source is None) == (restore is None):
        raise ValueError("Choose one input")
    with quota.transaction() as db:
        view, candidate = report(db, source, restore)
        if not expect or expect != view["preview"]:
            raise ValueError("Stale preview. Recheck policy, registration and quota.")
        if candidate == revision(db)[1]:
            return {"revision": view["revision"], "unchanged": True}
        db.execute("CREATE TABLE IF NOT EXISTS routing_revision (rev INTEGER PRIMARY KEY, "
                   "stamp TEXT NOT NULL, source TEXT NOT NULL)")
        cursor = db.execute("INSERT INTO routing_revision(stamp,source) VALUES(?,?)",
                            (datetime.now(timezone.utc).isoformat(), candidate))
        return {"revision": cursor.lastrowid, "previous": view["revision"], "changes": view["changes"]}


def _apply_settings(db, changes, now, modes):
    seen = set()
    for change in changes:
        if not isinstance(change, dict) or "project_id" not in change:
            raise ValueError("Each change needs an explicit project_id (null for global)")
        rule = "pool" in change
        allowed = {"project_id", "until", "clear_temporary"}
        allowed.update(("pool", "state", "roles", "replace_temporary") if rule else ("mode", "base_only"))
        if change.keys() - allowed or any(type(change[k]) is not bool for k in
                                         ("clear_temporary", "base_only", "replace_temporary") if k in change):
            raise ValueError("Invalid settings change")
        prefs.check_project(change["project_id"])
        key = (change["project_id"], change.get("pool"))
        if key in seen:
            raise ValueError("Specify each scope and setting only once")
        seen.add(key)
        if rule:
            quota.write_rule(db, now, modes, **change)
        else:
            prefs.write(db, now, modes, **change)


def _settings_view(db, projects, modes, now):
    return [dict(project=project, preference=prefs._snapshot(db, project, now, modes),
                 limits=quota.snapshot(project, db, now) if db is not None else {}) for project in projects]


def settings(changes=None, expect=None, *, restore_layout=False):
    """Preview on an in-memory copy. Recheck and apply the exact batch under one write lock."""
    if changes is not None and (not isinstance(changes, list) or not changes or restore_layout):
        raise ValueError("Expected a non-empty JSON list of changes")
    with (reader() if expect is None else quota.transaction()) as db:
        now = datetime.now(timezone.utc)
        version = prefs.layout(db)
        if restore_layout and version != 2:
            raise ValueError("Not a layered routing database")
        grants = {}
        access = routes(prefs.STORE, grants)
        modes = {"default", *(r["pool"] for r in access.values())}
        with closing(sqlite3.connect(":memory:")) as trial:
            prefs.copy_settings(db, trial, now)
            if has(db, "observation"):
                trial.execute(quota.OBSERVATIONS)
                trial.executemany("INSERT INTO observation VALUES(?,?,?,?,?)",
                                  db.execute("SELECT * FROM observation"))
            if changes is not None:
                _apply_settings(trial, changes, now, modes)
            elif restore_layout:
                prefs.restore_legacy(trial, now)
            keys = {op["project_id"] for op in changes} if changes else {None}
            if None in keys:
                for table in prefs.TABLES:
                    keys.update(row[0] or None for row in prefs.active_rows(db, table, now, all_scopes=True))
            projects = sorted(keys, key=lambda k: k or "")
            before = _settings_view(db, projects, modes, now)
            after = _settings_view(trial, projects, modes, now)
        view = dict(schema=version, target_schema=1 if restore_layout else 2,
                    before=before, after=after, changes=changes)
        view["preview"] = digest([POLICY, revision(db), access, grants, view])
        if expect is None:
            return view
        if not expect or expect != view["preview"]:
            raise ValueError("Stale settings preview. No changes applied. Preview again.")
        if restore_layout:
            prefs.restore_legacy(db, now)
        else:
            prefs.migrate(db, now)
            if changes is not None:
                _apply_settings(db, changes, now, modes)
        readback = _settings_view(db, projects, modes, datetime.now(timezone.utc))
        verified = {}
        if (readback != after or prefs.layout(db) != view["target_schema"]
                or routes(prefs.STORE, verified) != access or verified != grants):
            raise ValueError("Settings or registration changed during write. Preview again.")
        return dict(view, applied=True, readback=readback)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["audit", "preview", "apply", "rollback", "settings", "migrate", "restore-layout"])
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--file", type=Path)
    group.add_argument("--to", type=int)
    parser.add_argument("--expect")
    a = parser.parse_args()
    if a.action in ("settings", "migrate", "restore-layout"):
        if (a.action == "settings") != (a.file is not None) or a.to is not None:
            parser.error("settings --file PATH | migrate | restore-layout [--expect HASH]")
        try:
            changes = json.loads(a.file.read_text(encoding="utf-8-sig")) if a.file else None
            if a.file and not isinstance(changes, list):
                raise ValueError("Expected a list of changes")
            result = settings(changes, a.expect, restore_layout=a.action == "restore-layout")
            print(json.dumps(result, ensure_ascii=False))
        except (TypeError, ValueError, OSError, sqlite3.Error) as exc:
            parser.error(str(exc))
        return
    write = a.action in ("apply", "rollback")
    if (write != (a.expect is not None) or (a.action == "audit") != (a.file is None and a.to is None)
            or (a.action == "apply" and not a.file) or (a.action == "rollback" and a.to is None)):
        parser.error("preview --file PATH | --to REV, apply --file PATH --expect HASH, rollback --to REV --expect HASH")
    try:
        source = a.file.read_text(encoding="utf-8-sig") if a.file else None
        print(json.dumps(change(source, a.to, a.expect), ensure_ascii=False))
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
