"""读回或更新本机 T3 的全局或项目额度偏好。默认只读。"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import tempfile


if __package__:
    from .catalog import routes
else:
    from catalog import routes


def modes():
    return {"default", *(v["pool"] for v in routes(STORE).values())}


def _store_path():
    local = Path(os.environ.get("LOCALAPPDATA") or ".")
    if not local.is_absolute():
        local = Path.home() / "AppData" / "Local" if os.name == "nt" else Path.home()
    return local / "MultiHarnessWorkbench" / "t3-routing.sqlite3"


STORE = _store_path()


def check_project(project_id):
    # 只有显式选择全局时才用 None。空串专供数据库内的全局行。
    if project_id is not None and (not isinstance(project_id, str) or not project_id.strip()
                                   or project_id != project_id.strip() or "\0" in project_id):
        raise ValueError("需要宿主返回的非空 projectId")


def deadline(value):
    if value is None:
        return None
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError("截止时间须包含时区，如 2027-01-01T08:00:00+08:00")
    return stamp.astimezone(timezone.utc)


# v1 clients read/delete WHERE project = ? and insert positional rows. Changing both
# the scope column and the arity prevents a downgrade from ignoring or erasing a layer.
V1 = {"preference": ("project", "mode", "until_utc"),
      "pool_rule": ("project", "pool", "state", "roles", "expires")}
V1_SQL = {
    "preference": """CREATE TABLE preference (
        project TEXT PRIMARY KEY NOT NULL, mode TEXT NOT NULL, until_utc TEXT)""",
    "pool_rule": """CREATE TABLE IF NOT EXISTS pool_rule (
        project TEXT, pool TEXT, state TEXT NOT NULL, roles TEXT NOT NULL, expires TEXT,
        PRIMARY KEY(project,pool))""",
}
LAYER = """layer TEXT NOT NULL CHECK(layer IN ('base','temporary')),
           CHECK((layer='base') = ({} IS NULL))"""
TABLES = {
    "preference": f"""CREATE TABLE preference (
        scope TEXT NOT NULL, mode TEXT NOT NULL, until_utc TEXT, {LAYER.format('until_utc')},
        PRIMARY KEY(scope,layer))""",
    "pool_rule": f"""CREATE TABLE pool_rule (
        scope TEXT NOT NULL, pool TEXT NOT NULL, state TEXT NOT NULL, roles TEXT NOT NULL, expires TEXT,
        {LAYER.format('expires')}, PRIMARY KEY(scope,pool,layer))""",
}


def layout(db):
    if db is None:
        return 1
    versions = {}
    for table, old in V1.items():
        columns = tuple(r[1] for r in db.execute(f"PRAGMA table_info({table})"))
        if columns == old:
            versions[table] = 1
        elif columns == ("scope", *old[1:], "layer"):
            versions[table] = 2
        elif columns:
            raise ValueError(f"Unknown {table} layout")
    if versions.get("preference") == 2 and versions.get("pool_rule") == 2:
        return 2
    if versions.get("preference") != 1 or 2 in versions.values():
        raise ValueError("Incomplete routing settings schema")
    return 1


def active_rows(db, table, now, project=None, *, all_scopes=False):
    if db is None:
        return
    version = layout(db)
    if table == "pool_rule" and not db.execute("PRAGMA table_info(pool_rule)").fetchone():
        return
    scope = "scope" if version == 2 else "project"
    query = "" if all_scopes else f"WHERE {scope} IN ('',?)"
    order = scope + (",pool" if table == "pool_rule" else "") + (",layer" if version == 2 else "")
    for row in db.execute(f"SELECT * FROM {table} {query} ORDER BY {order}", () if all_scopes else (project,)):
        fields = row[:-1] if version == 2 else row
        until = fields[-1]
        if until is not None and deadline(until) <= now:
            continue
        layer = "base" if until is None else "temporary"
        if version == 2 and row[-1] != layer:
            raise ValueError("Inconsistent routing layer")
        yield (*fields, layer)


def copy_settings(source, dest, now):
    """Copy only live routing rules, never spending, attempts or unrelated tables."""
    for table, sql in TABLES.items():
        dest.execute(sql)
        fields = ",".join("?" for _ in range(len(V1[table]) + 1))
        dest.executemany(f"INSERT INTO {table} VALUES({fields})",
                         active_rows(source, table, now, all_scopes=True))


def migrate(db, now):
    if not db.in_transaction:
        raise ValueError("Migration requires the writer transaction")
    if layout(db) == 2:
        return
    rows = {t: list(active_rows(db, t, now, all_scopes=True)) for t in TABLES}
    for table, sql in TABLES.items():
        db.execute(f"DROP TABLE IF EXISTS {table}")
        db.execute(sql)
        fields = ",".join("?" for _ in range(len(V1[table]) + 1))
        db.executemany(f"INSERT INTO {table} VALUES({fields})", rows[table])


def restore_legacy(db, now):
    """Downgrade only when there is a lossless v1 representation. No shadow tables survive."""
    if layout(db) != 2:
        raise ValueError("Expected layered routing settings")
    rows = {t: list(active_rows(db, t, now, all_scopes=True)) for t in TABLES}
    for table, values in rows.items():
        count = 1 if table == "preference" else 2
        if len({row[:count] for row in values}) != len(values):
            raise ValueError("Cannot downgrade overlapping layers. Keep the compatible reader and writer.")
    for table, sql in V1_SQL.items():
        db.execute(f"DROP TABLE {table}")
        db.execute(sql)
        fields = ",".join("?" for _ in V1[table])
        db.executemany(f"INSERT INTO {table} VALUES({fields})", [r[:-1] for r in rows[table]])


def _snapshot(db, project_id, now, available=None):
    active = {"global": {}, "project": {}}
    for key, mode, until, layer in active_rows(db, "preference", now, project_id):
        if mode not in (available if available is not None else modes()):
            raise ValueError("偏好记录中的模式无效")
        active["project" if key else "global"][layer] = dict(mode=mode, until=until)

    def choice(scope, at):
        layers = active[scope]
        temporary = layers.get("temporary")
        if temporary and deadline(temporary["until"]) > at:
            return temporary
        return layers.get("base", {})

    def effective(at):
        for scope in ("project", "global"):
            selected = choice(scope, at)
            if selected:
                return dict(source=scope, effective=selected["mode"], until=selected["until"])
        return dict(source="default", effective="default", until=None)

    global_row, local = choice("global", now), choice("project", now)
    selected = effective(now)
    until = selected["until"]
    return {
        "scope": "global" if project_id is None else "project",
        "project_id": project_id,
        "global": global_row.get("mode", "default"),
        "global_until": global_row.get("until"),
        "project": local.get("mode", "inherit") if project_id is not None else None,
        "project_until": local.get("until"),
        "layers": active, **selected,
        "after_expiry": effective(deadline(until)) if until else None,
    }


def read_preference(project_id=None):
    check_project(project_id)
    try:
        STORE.stat()
    except FileNotFoundError:
        return _snapshot(None, project_id, datetime.now(timezone.utc))
    # 重新打开连接，让长程任务看见另一端刚提交的变动。读取不建库。
    with closing(sqlite3.connect(STORE.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        return _snapshot(db, project_id, datetime.now(timezone.utc))


def _ensure_store():
    if STORE.exists():
        return
    STORE.parent.mkdir(parents=True, exist_ok=True)
    # 先在同卷初始化完整的空库，再原子发布。其他写者已建库时不能覆盖。
    with tempfile.TemporaryDirectory(dir=STORE.parent) as tmp:
        ready = Path(tmp) / STORE.name
        with closing(sqlite3.connect(ready)) as db:
            db.execute(V1_SQL["preference"])
        try:
            if os.name == "nt":
                ready.rename(STORE)  # Windows rename 不替换已存在的文件
            else:
                os.link(ready, STORE)
        except FileExistsError:
            pass


def validate_change(project_id, mode, until, clear_temporary, base_only, available, now):
    check_project(project_id)
    if clear_temporary:
        if mode is not None or until is not None or base_only:
            raise ValueError("仅清临时偏好时不可同时设置其他值")
        return None
    if until is not None and base_only:
        raise ValueError("--base-only 与 --until 互斥")
    if mode == "inherit" and (project_id is None or until is not None):
        raise ValueError("只有项目可跟随全局，清除覆盖不能指定截止时间")
    if mode == "default" and project_id is None and until is not None:
        raise ValueError("全局恢复默认会清除偏好，不能指定截止时间")
    if mode not in available and mode != "inherit":
        raise ValueError("未知额度偏好")
    expires = deadline(until)
    if expires is not None and expires <= now:
        raise ValueError("截止时间必须在未来")
    return expires.isoformat() if expires else None


def write(db, now, available, *, project_id, mode=None, until=None, clear_temporary=False, base_only=False):
    stamp = validate_change(project_id, mode, until, clear_temporary, base_only, available, now)
    scope = project_id or ""
    if not stamp and not base_only:
        db.execute("DELETE FROM preference WHERE scope=? AND layer='temporary'", (scope,))
    if clear_temporary:
        return
    if mode == "inherit" or (project_id is None and mode == "default"):
        db.execute("DELETE FROM preference WHERE scope=? AND layer='base'", (scope,))
    else:
        db.execute("INSERT OR REPLACE INTO preference VALUES (?,?,?,?)",
                   (scope, mode, stamp, "temporary" if stamp else "base"))


def set_preference(*, project_id, mode=None, until=None, clear_temporary=False, base_only=False):
    validate_change(project_id, mode, until, clear_temporary, base_only, modes(), datetime.now(timezone.utc))
    _ensure_store()
    with closing(sqlite3.connect(STORE.resolve().as_uri() + "?mode=rw", uri=True)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        now = datetime.now(timezone.utc)
        available = modes()
        migrate(db, now)
        write(db, now, available, project_id=project_id, mode=mode, until=until,
              clear_temporary=clear_temporary, base_only=base_only)
        return _snapshot(db, project_id, now, available)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--global", dest="global_scope", action="store_true")
    scope.add_argument("--project-id", help="宿主确认的 T3 projectId")
    parser.add_argument("--set", dest="mode")
    parser.add_argument("--clear-temporary", action="store_true")
    parser.add_argument("--base-only", action="store_true")
    parser.add_argument("--until", help="明确指定的 ISO 8601 截止时刻，带时区")
    args = parser.parse_args()
    try:
        if args.mode is not None or args.clear_temporary:
            result = set_preference(project_id=args.project_id, mode=args.mode, until=args.until,
                                    clear_temporary=args.clear_temporary, base_only=args.base_only)
        elif args.until is not None or args.base_only:
            parser.error("--until 仅用于设置偏好")
        else:
            result = read_preference(args.project_id)
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
