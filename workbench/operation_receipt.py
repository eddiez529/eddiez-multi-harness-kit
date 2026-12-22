"""Bounded, local evidence for workbench-owned operations."""
from __future__ import annotations

import json
import os
import stat
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def safe(path: Path, *, missing=False):
    """Reject links and Windows offline placeholders before opening any content."""
    if (not path.is_absolute() or ".." in path.parts
            or path.drive.startswith("\\\\") or ":" in str(path)[len(path.drive):]):
        raise ValueError("Use a local absolute path without traversal or streams")
    for node in (*reversed(path.parents), path):
        try:
            info = node.lstat()
        except FileNotFoundError:
            if missing:
                return None
            raise
        # REPARSE_POINT, OFFLINE, RECALL_ON_OPEN, RECALL_ON_DATA_ACCESS
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x441400:
            raise ValueError("Linked or offline object")
    return info


def identity(info):
    return [info.st_dev, info.st_ino]


def write_json(path, data):
    safe(path, missing=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False,
                                     dir=path.parent, prefix=".pending-") as f:
        tmp = Path(f.name)
        try:
            json.dump(data, f, ensure_ascii=False, sort_keys=True, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
            f.close()
            safe(path, missing=True)
            tmp.replace(path)
        finally:
            f.close()
            tmp.unlink(missing_ok=True)


class Operation:
    """An unfinished receipt always needs reconciliation, even after a rollback."""

    def __init__(self, root, purpose, target):
        safe(root)
        key = uuid.uuid4().hex
        self.path = root / ("operation-" + key + ".json")
        self.data = dict(schema=1, operation=key, purpose=purpose, pid=os.getpid(),
                         target=str(target), started=now(), status="pending", events=[])
        write_json(self.path, self.data)

    def event(self, action, path, *, final=False):
        info = safe(path)
        self.data["events"].append(dict(at=now(), action=action, path=str(path),
                                        identity=identity(info)))
        if final:
            self.data["status"] = "completed"
        write_json(self.path, self.data)
