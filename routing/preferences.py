"""读回或更新本机 T3 的全局或项目额度偏好。无 --set 时只读。"""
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


def _snapshot(db, project_id, now, available=None):
    active = {}
    if db is not None:
        for key, mode, until in db.execute(
                "SELECT project, mode, until_utc FROM preference WHERE project IN ('', ?)",
                (project_id,)):
            if until is not None and deadline(until) <= now:
                continue
            if mode not in (available if available is not None else modes()):
                raise ValueError("偏好记录中的模式无效")
            active[key] = (mode, until)
    global_mode, global_until = active.get("", ("default", None))
    override, project_until = active.get(project_id, (None, None))
    return {
        "scope": "global" if project_id is None else "project",
        "project_id": project_id,
        "global": global_mode,
        "global_until": global_until,
        "project": (override or "inherit") if project_id is not None else None,
        "project_until": project_until,
        "effective": override or global_mode,
        "source": "project" if override else ("global" if "" in active else "default"),
    }


def read_preference(project_id=None):
    check_project(project_id)
    try:
        STORE.stat()
    except FileNotFoundError:
        return _snapshot(None, project_id, datetime.now(timezone.utc))
    # 重新打开连接，让长程任务看见另一端刚提交的变动。读取不建库。
    with closing(sqlite3.connect(STORE.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        return _snapshot(db, project_id, datetime.now(timezone.utc))


def _ensure_store():
    if STORE.exists():
        return
    STORE.parent.mkdir(parents=True, exist_ok=True)
    # 先在同卷初始化完整的空库，再原子发布。其他写者已建库时不能覆盖。
    with tempfile.TemporaryDirectory(dir=STORE.parent) as tmp:
        ready = Path(tmp) / STORE.name
        with closing(sqlite3.connect(ready)) as db:
            db.execute("""CREATE TABLE preference (
                project TEXT PRIMARY KEY NOT NULL, mode TEXT NOT NULL, until_utc TEXT)""")
        try:
            if os.name == "nt":
                ready.rename(STORE)  # Windows rename 不替换已存在的文件
            else:
                os.link(ready, STORE)
        except FileExistsError:
            pass


def set_preference(*, project_id, mode, until=None):
    check_project(project_id)
    if project_id is None and mode == "default" and until is not None:
        raise ValueError("全局恢复默认会清除偏好，不能指定截止时间")
    if mode == "inherit":
        if project_id is None or until is not None:
            raise ValueError("只有项目可跟随全局，清除覆盖不能指定截止时间")
    elif mode not in modes():
        raise ValueError("未知额度偏好")
    expires = deadline(until)
    if expires is not None and expires <= datetime.now(timezone.utc):
        raise ValueError("截止时间必须在未来")
    _ensure_store()
    # 一次事务只改一行，避免各项目同时设置时覆盖对方。
    with closing(sqlite3.connect(STORE.resolve().as_uri() + "?mode=rw", uri=True)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if mode == "inherit" or (project_id is None and mode == "default"):
            db.execute("DELETE FROM preference WHERE project = ?", (project_id or "",))
        else:
            db.execute("""INSERT INTO preference VALUES (?, ?, ?)
                       ON CONFLICT(project) DO UPDATE SET mode=excluded.mode,
                                                          until_utc=excluded.until_utc""",
                       (project_id or "", mode, expires.isoformat() if expires else None))
        result = _snapshot(db, project_id, datetime.now(timezone.utc))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--global", dest="global_scope", action="store_true")
    scope.add_argument("--project-id", help="宿主确认的 T3 projectId")
    parser.add_argument("--set", dest="mode")
    parser.add_argument("--until", help="明确指定的 ISO 8601 截止时刻，带时区")
    args = parser.parse_args()
    try:
        if args.mode:
            result = set_preference(project_id=args.project_id, mode=args.mode, until=args.until)
        elif args.until is not None:
            parser.error("--until 仅用于设置偏好")
        else:
            result = read_preference(args.project_id)
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
