"""Local, explicit evidence only. Retain fingerprints, not paths or document bodies."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tomllib

from .inventory import MAX_FILES, content, digest, distinct, metadata, timestamp
from .operation_receipt import identity, safe


def require(test, message="invalid-input"):
    if not test:
        raise ValueError(message)


def alias(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}", value))
    return value


def local(path):
    root = Path(path)
    require(root.is_absolute() and not root.drive.startswith("\\\\") and ".." not in root.parts)
    return root


def yaml_data(text):
    # Optional, only for an explicitly selected YAML document. No implicit types or tags.
    import yaml

    try:
        for token in yaml.scan(text, Loader=yaml.BaseLoader):
            require(not isinstance(token, (yaml.AliasToken, yaml.AnchorToken, yaml.TagToken)))
        node = yaml.compose(text, Loader=yaml.BaseLoader)

        def build(n):
            if isinstance(n, yaml.ScalarNode):
                return n.value
            if isinstance(n, yaml.SequenceNode):
                return [build(x) for x in n.value]
            require(isinstance(n, yaml.MappingNode))
            return distinct([(build(k), build(v)) for k, v in n.value])

        return build(node)
    except yaml.YAMLError:
        raise ValueError("invalid-yaml") from None


def document(path):
    raw = content(local(path)).decode("utf-8-sig")
    suffix = Path(path).suffix.lower()
    if suffix in (".yaml", ".yml"):
        return yaml_data(raw)
    if suffix == ".toml":
        return tomllib.loads(raw)
    require(suffix == ".json")
    return json.loads(raw, object_pairs_hook=distinct)


def select(row, key):
    """Field paths are explicit lists of keys and zero-based array offsets."""
    require(isinstance(key, list))
    for part in key:
        if isinstance(row, list):
            require(type(part) is int and part >= 0)
        else:
            require(isinstance(row, dict) and isinstance(part, str))
        row = row[part]
    return row


def event_id(value, namespace=""):
    # Preserve the source ID type. A JSON boolean is not an integer identifier.
    require(type(value) in (int, str) and str(value).strip() and len(str(value)) <= 256)
    return "e-" + digest([namespace, value])[:24]


def measurement(spec, stamp):
    """Normalize whitelisted fields. A feed is a full snapshot or an ordered journal."""
    data = document(spec["path"])
    rows = [data] if "rows" not in spec else select(data, spec["rows"])
    require(isinstance(rows, list) and 0 < len(rows) <= MAX_FILES)
    result = []
    for row in rows:
        if "check" in spec:
            require(select(row, spec["check"]) == spec["equals"])
        at = stamp
        if "time" in spec:
            raw_time = select(row, spec["time"])
            at = timestamp(raw_time).isoformat()
            require(timestamp(at) <= timestamp(stamp))
        if "max_age_hours" in spec and "rows" not in spec:
            require("time" in spec and age(at, stamp) <= spec["max_age_hours"])
        if "keys" in spec:
            mapping = select(row, spec["keys"])
            require(isinstance(mapping, dict))
            values = sorted(mapping.keys())
        else:
            require(isinstance(spec["fields"], list) and spec["fields"])
            values = [select(row, key) for key in spec["fields"]]
            require(all(x is not None and x != "" for x in values))
        value = digest(values)
        record = dict(value=value, at=at)
        if "keys" in spec:
            record["members"] = [digest(x) for x in values]
        if "event" in spec:
            e = select(row, spec["event"])
            record["event"] = event_id(e, spec.get("namespace", ""))
        if "rows" in spec:
            n = select(row, spec["sequence"])
            require(type(n) is int and n >= 0 and "event" in record)
            record["seq"] = n
        result.append(record)
    return result


def age(start, end=None):
    ref = timestamp(end) if end else datetime.now(timezone.utc)
    return (ref - timestamp(start)).total_seconds() / 3600


def git(root, *args):
    """Disable optional mutations, external helpers and implicit network fetches."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="")
    result = subprocess.run(
        ["git", "--no-optional-locks", "-C", str(root),
         "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false",
         "-c", "core.hooksPath=/dev/null", *args],
        env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        check=True, timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    require(len(result.stdout) <= 8 * 1024 * 1024)
    return result.stdout


def names(data):
    paths = data.split(b"\0")
    require(not paths[-1] and len(paths) <= MAX_FILES + 1, "path-limit")
    return [os.fsdecode(item) for item in paths[:-1]]


def summarize(paths):
    kinds = Counter()
    for path in paths:
        suffix = Path(path).suffix.lower()
        if suffix in {".toml", ".json", ".yaml", ".yml", ".ini", ".service", ".timer", ".xml"}:
            kinds["structured"] += 1
        elif suffix in {".py", ".ps1", ".sh", ".cmd", ".js", ".ts"}:
            kinds["script"] += 1
        else:
            kinds["other"] += 1
    return dict(count=len(paths), types=dict(kinds), batch=digest(sorted(os.fsencode(x).hex() for x in paths))[:20])


def paths_changed(spec, previous):
    root = local(spec["path"])
    info = safe(root)
    require(stat.S_ISDIR(info.st_mode))
    checkpoint = {"identity": digest([identity(info), str(root), spec["kind"]])}
    old = previous if previous and previous["identity"] == checkpoint["identity"] else {}
    report = {"coverage": "metadata-only", "basis": "compared" if old else "baseline"}
    if previous and not old:
        report["basis"] = "root-changed"
    if spec["kind"] == "directory":
        items = {}
        for entry in root.iterdir():
            require(len(items) < MAX_FILES)
            items[digest(entry.name)] = digest(metadata(safe(entry)))
        prior = old.get("items", {})
        report.update(coverage="direct-children", changed=sum(
            prior.get(k) != items.get(k) for k in prior.keys() | items.keys()) if old else None)
        checkpoint["items"] = items
    else:
        require(spec["kind"] == "git")
        safe(root / ".git")
        require(Path(os.fsdecode(git(root, "rev-parse", "--show-toplevel").strip())) == root)
        head = git(root, "rev-parse", "--verify", "HEAD").decode("ascii").strip()
        branch = digest(git(root, "rev-parse", "--abbrev-ref", "HEAD").hex())
        checkpoint.update(head=head, branch=branch)
        report.update(coverage="committed-paths", ignored="not-covered")
        if old:
            prior = old["head"]
            require(re.fullmatch("[0-9a-f]{40}|[0-9a-f]{64}", prior))
            if old["branch"] != branch:
                report["basis"] = "branch-changed"
            else:
                try:
                    git(root, "merge-base", "--is-ancestor", prior, head)
                except subprocess.CalledProcessError:
                    report["basis"] = "history-gap"
                else:
                    report["committed"] = summarize(names(git(
                        root, "diff-tree", "--no-commit-id", "-r", "--no-renames",
                        "--no-ext-diff", "--no-textconv", "--name-only", "-z", prior, head)))
        report["staged"] = summarize(names(git(
            root, "diff-index", "--cached", "--no-renames", "--name-only", "-z", head)))
        report["untracked"] = summarize(names(git(root, "ls-files", "--others", "--exclude-standard", "-z")))
        # Compare metadata to the index stat cache. Do not run clean filters on unknown files.
        dirty = []
        data = git(root, "ls-files", "--cached", "--debug", "-z")
        pos = 0
        count = 0
        while pos < len(data):
            count += 1
            require(count <= MAX_FILES)
            end = data.index(b"\0", pos)
            name = os.fsdecode(data[pos:end])
            entry = Path(name)
            require(not entry.anchor and ".." not in entry.parts)
            match = re.compile(rb"  ctime: [^\n]+\n  mtime: (\d+):(\d+)\n(?:[^\n]*\n){2}  size: (\d+)\s+flags: [^\n]*\n").match(data, end + 1)
            require(match)
            pos = match.end()
            sec, ns, size = map(int, match.groups())
            st = safe(root / entry, missing=True)
            if not st or (st.st_size, st.st_mtime_ns) != (size, sec * 10**9 + ns):
                dirty.append(name)
        report["unstaged_hints"] = summarize(dirty)
        require(git(root, "rev-parse", "--verify", "HEAD").decode("ascii").strip() == head)
    require(identity(safe(root)) == identity(info))
    return report, checkpoint
