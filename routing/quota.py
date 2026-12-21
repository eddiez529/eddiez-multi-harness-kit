"""Local scope restrictions, expiring observations and atomic spending holds."""
import argparse
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import json
import sqlite3

if __package__:
    from . import preferences as prefs
    from .catalog import ROLES, routes, stored_roles
else:
    import preferences as prefs
    from catalog import ROLES, routes, stored_roles

STATES = ("normal", "tight", "reserved", "disabled", "exhausted", "unknown")
OBSERVATIONS = """CREATE TABLE IF NOT EXISTS observation (
       pool TEXT, window TEXT, remaining INTEGER NOT NULL, demand INTEGER NOT NULL,
       until_utc TEXT NOT NULL, PRIMARY KEY(pool,window))"""
SCHEMA = (
    prefs.V1_SQL["pool_rule"],
    OBSERVATIONS,
    """CREATE TABLE IF NOT EXISTS allowance (
       pool TEXT PRIMARY KEY, project TEXT NOT NULL, cap INTEGER NOT NULL, expires TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS spending (
       request TEXT PRIMARY KEY, project TEXT NOT NULL, pool TEXT NOT NULL,
       role TEXT NOT NULL, provider TEXT NOT NULL, bound INTEGER NOT NULL, actual INTEGER)""",
)


@contextmanager
def transaction():
    prefs._ensure_store()
    with closing(sqlite3.connect(prefs.STORE.resolve().as_uri()+"?mode=rw", uri=True)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        for sql in SCHEMA:
            db.execute(sql)
        yield db


def future(until):
    expiry = prefs.deadline(until)
    if not expiry or expiry <= datetime.now(timezone.utc):
        raise ValueError("A future expiry with timezone is required")
    return expiry.isoformat()


def check(pool, project):
    prefs.check_project(project)
    if pool not in prefs.modes() - {"default"}:
        raise ValueError("Unknown pool")


def _check_temporary(db, scope, pool, now, state, roles, stamp, replace):
    """A new temporary label must not silently shorten or weaken an active block."""
    row = db.execute("SELECT state,roles,expires FROM pool_rule "
                     "WHERE scope=? AND pool=? AND layer='temporary'", (scope, pool)).fetchone()
    if not row or prefs.deadline(row[2]) <= now:
        if replace:
            raise ValueError("No active temporary rule to replace")
        return
    if replace or row[0] not in ("reserved", "disabled", "exhausted"):
        return
    old_allowed = set(stored_roles(json.loads(row[1]))) if row[0] == "reserved" else set()
    new_allowed = (set(roles) if state == "reserved" else set()
                   if state in ("disabled", "exhausted") else ROLES)
    if stamp < prefs.deadline(row[2]) or new_allowed - old_allowed:
        raise ValueError("Would weaken a temporary restriction. Confirm scope, pool and expiry "
                         "before using --replace-temporary.")


def write_rule(db, now, available, *, pool, project_id, state=None, roles=(), until=None,
               clear_temporary=False, replace_temporary=False):
    prefs.check_project(project_id)
    if pool not in available - {"default"}:
        raise ValueError("Unknown pool")
    if replace_temporary and (clear_temporary or until is None):
        raise ValueError("Replacing a temporary rule requires a new expiry and state")
    if clear_temporary:
        if state is not None or until is not None or roles:
            raise ValueError("Clearing a temporary rule takes only a pool and scope")
        db.execute("DELETE FROM pool_rule WHERE scope=? AND pool=? AND layer='temporary'",
                   (project_id or "", pool))
        return
    if (state not in STATES or not isinstance(roles, (list, tuple)) or
            bool(roles) != (state == "reserved") or set(roles) - ROLES):
        raise ValueError("Only reserved requires a nonempty allowlist of known roles")
    stamp = prefs.deadline(until)
    if stamp and stamp <= now:
        raise ValueError("A future expiry with timezone is required")
    if stamp:
        _check_temporary(db, project_id or "", pool, now, state, roles, stamp, replace_temporary)
    db.execute("INSERT OR REPLACE INTO pool_rule VALUES(?,?,?,?,?,?)",
               (project_id or "", pool, state, json.dumps(sorted(set(roles))),
                stamp.isoformat() if stamp else None, "temporary" if stamp else "base"))


def set_rule(pool, project, state=None, roles=(), until=None, *, clear_temporary=False, replace_temporary=False):
    check(pool, project)
    with transaction() as db:
        now = datetime.now(timezone.utc)
        prefs.migrate(db, now)
        write_rule(db, now, prefs.modes(), pool=pool, project_id=project, state=state,
                   roles=roles, until=until, clear_temporary=clear_temporary, replace_temporary=replace_temporary)


def units(value, minimum=0):
    if type(value) is not int or not minimum <= value < 2**62:
        raise ValueError("Expected bounded nonnegative integer units")
    return value


def observe(pool, window, remaining, demand, until):
    """One reliable meter per window. Demand includes forecasts and committed work."""
    check(pool, None)
    if not window.strip():
        raise ValueError("Missing window")
    with transaction() as db:
        db.execute("INSERT OR REPLACE INTO observation VALUES(?,?,?,?,?)",
                   (pool, window, units(remaining), units(demand), future(until)))


def snapshot(project, db=None, now=None):
    prefs.check_project(project)
    if db is None:
        try:
            prefs.STORE.stat()
        except FileNotFoundError:
            return {}
        with closing(sqlite3.connect(prefs.STORE.resolve().as_uri()+"?mode=ro", uri=True)) as reader:
            reader.execute("BEGIN")
            return snapshot(project, reader, now)
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    now = now or datetime.now(timezone.utc)
    out = {}
    if "pool_rule" in tables:
        for scope, pool, state, roles, expiry, layer in prefs.active_rows(db, "pool_rule", now, project):
            if state not in STATES:
                raise ValueError("Invalid pool state")
            allowed = stored_roles(json.loads(roles))
            out.setdefault(pool, []).append(dict(scope=scope or "global", layer=layer, state=state,
                                                  roles=allowed, until=expiry))
    if "observation" in tables:
        for pool, window, remaining, demand, expiry in db.execute("SELECT * FROM observation"):
            status = ("unknown" if prefs.deadline(expiry) <= now else "exhausted" if remaining == 0
                      else "tight" if remaining <= demand else "normal")
            out.setdefault(pool, []).append(dict(scope="meter", state=status, window=window, until=expiry))
    return out


def pressure(limits, pool, role):
    """None excludes a route. No project preference overrides a hard constraint."""
    tight = False
    for rule in limits.get(pool, ()):
        state = rule["state"]
        if state in ("disabled", "exhausted") or (state == "reserved" and role not in rule["roles"]):
            return None
        tight |= state == "tight"
    return int(tight)


def authorize(pool, project, cap, until):
    check(pool, project)
    if not project or not any(v["pool"] == pool and v["billing"] == "metered"
                              for v in routes(prefs.STORE).values()):
        raise ValueError("Requires an explicit project and metered pool")
    with transaction() as db:
        # A pool has one cumulative cap. Re-authorizing cannot reset spent or pending units.
        db.execute("INSERT OR REPLACE INTO allowance VALUES(?,?,?,?)",
                   (pool, project, units(cap), future(until)))


def reserve(pool, project, request, role, provider, bound):
    check(pool, project)
    access = routes(prefs.STORE).get(provider)
    if not project or not request or not request.strip() or not access or access["pool"] != pool or (
            access["billing"] != "metered" or role not in access["verified"]):
        raise ValueError("Missing verified metered route or request identity")
    with transaction() as db:
        if pressure(snapshot(project, db), pool, role) is None:
            raise ValueError("Pool blocked")
        row = db.execute("SELECT cap,expires FROM allowance WHERE pool=? AND project=?",
                         (pool, project)).fetchone()
        if not row or prefs.deadline(row[1]) <= datetime.now(timezone.utc):
            raise ValueError("No current spending authorization")
        used = sum(r[0] for r in db.execute("SELECT coalesce(actual,bound) FROM spending WHERE pool=?", (pool,)))
        if used + units(bound, 1) > row[0]:
            raise ValueError("Budget exceeded")
        db.execute("INSERT INTO spending VALUES(?,?,?,?,?,?,NULL)",
                   (request, project, pool, role, provider, bound))
    return dict(request=request, pool=pool, held=bound)


def settle(pool, project, request, actual):
    prefs.check_project(project)
    with transaction() as db:
        row = db.execute("SELECT bound FROM spending WHERE request=? AND project=? AND pool=? AND actual IS NULL",
                         (request, project, pool)).fetchone()
        if not row:
            raise ValueError("Unknown or closed reservation")
        db.execute("UPDATE spending SET actual=? WHERE request=?", (units(actual), request))
        if actual > row[0]:
            db.execute("DELETE FROM allowance WHERE pool=?", (pool,))
    return dict(request=request, actual=actual, overrun=actual > row[0])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for action in ("show", "set", "observe", "authorize", "settle"):
        cmd = commands.add_parser(action)
        if action != "show":
            cmd.add_argument("pool")
        if action in ("show", "set"):
            group = cmd.add_mutually_exclusive_group(required=True)
            group.add_argument("--global", action="store_true")
            group.add_argument("--project-id")
        elif action != "observe":
            cmd.add_argument("--project-id", required=True)
        if action in ("observe", "authorize", "set"):
            cmd.add_argument("--until", required=action != "set")
        if action == "set":
            cmd.add_argument("state", nargs="?", choices=STATES)
            cmd.add_argument("--clear-temporary", action="store_true")
            cmd.add_argument("--replace-temporary", action="store_true")
            cmd.add_argument("--allow", nargs="+", default=[])
        elif action == "observe":
            cmd.add_argument("window")
            cmd.add_argument("--remaining", required=True, type=int)
            cmd.add_argument("--demand", required=True, type=int)
        elif action == "authorize":
            cmd.add_argument("--cap", required=True, type=int)
        elif action == "settle":
            cmd.add_argument("--request", required=True)
            cmd.add_argument("--actual", required=True, type=int)
    a = cli.parse_args()
    project = getattr(a, "project_id", None)
    try:
        if a.command == "set":
            set_rule(a.pool, project, a.state, a.allow, a.until, clear_temporary=a.clear_temporary,
                     replace_temporary=a.replace_temporary)
        if a.command == "observe":
            observe(a.pool, a.window, a.remaining, a.demand, a.until)
        if a.command == "authorize":
            authorize(a.pool, project, a.cap, a.until)
        result = settle(a.pool, project, a.request, a.actual) if a.command == "settle" else snapshot(project)
        print(json.dumps(result))
    except (ValueError, OSError, sqlite3.Error) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
