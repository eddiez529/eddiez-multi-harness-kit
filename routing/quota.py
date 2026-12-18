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
SCHEMA = (
    """CREATE TABLE IF NOT EXISTS pool_rule (
       project TEXT, pool TEXT, state TEXT NOT NULL, roles TEXT NOT NULL, expires TEXT,
       PRIMARY KEY(project,pool))""",
    """CREATE TABLE IF NOT EXISTS observation (
       pool TEXT, window TEXT, remaining INTEGER NOT NULL, demand INTEGER NOT NULL,
       until_utc TEXT NOT NULL, PRIMARY KEY(pool,window))""",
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


def set_rule(pool, project, state, roles=(), until=None):
    check(pool, project)
    if state not in STATES or bool(roles) != (state == "reserved") or set(roles) - ROLES:
        raise ValueError("Only reserved requires a nonempty allowlist of known roles")
    with transaction() as db:
        db.execute("INSERT OR REPLACE INTO pool_rule VALUES(?,?,?,?,?)",
                   (project or "", pool, state, json.dumps(sorted(set(roles))), future(until) if until else None))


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
        for scope, pool, state, roles, expiry in db.execute(
                "SELECT * FROM pool_rule WHERE project IN ('',?) ORDER BY project", (project,)):
            if expiry and prefs.deadline(expiry) <= now:
                continue
            if state not in STATES:
                raise ValueError("Invalid pool state")
            allowed = stored_roles(json.loads(roles))
            out.setdefault(pool, []).append(dict(scope=scope or "global", state=state, roles=allowed, until=expiry))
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
            cmd.add_argument("state", choices=STATES)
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
            set_rule(a.pool, project, a.state, a.allow, a.until)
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
