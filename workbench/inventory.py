"""On-demand, local inventory. No command here changes an inspected asset."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tomllib
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .operation_receipt import Operation, identity, now, safe, write_json

SCHEMA = 1
MAX_FILES = 2000
MAX_BYTES = 4 * 1024 * 1024
ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}")
ERRORS = (ValueError, OSError, TypeError, KeyError, AttributeError, RecursionError)


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True).encode()
    return hashlib.sha256(raw).hexdigest()


def distinct(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return data


def content(path, limit=MAX_BYTES):
    info = safe(path)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > limit:
        raise ValueError("Expected one bounded local file")
    with path.open("rb") as f:
        data = f.read(limit + 1)
    after = safe(path)
    if (identity(info) != identity(after) or len(data) != info.st_size
            or info.st_mtime_ns != after.st_mtime_ns):
        raise ValueError("Input changed while reading")
    return data


def read_json(path, limit=MAX_BYTES):
    return json.loads(content(path, limit).decode("utf-8-sig"), object_pairs_hook=distinct)


def failure(exc):
    if isinstance(exc, FileNotFoundError):
        return "not-observed"
    if isinstance(exc, PermissionError):
        return "access-denied"
    return "unverified-" + type(exc).__name__


def metadata(info):
    if stat.S_ISDIR(info.st_mode):
        return dict(identity=identity(info), type="directory")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("Unsupported entry")
    return dict(identity=identity(info), type="file", bytes=info.st_size,
                modified_ns=info.st_mtime_ns, links=info.st_nlink)


def list_names(src, key):
    names = src.get(key, [])
    if not isinstance(names, list) or not all(isinstance(n, str) and n for n in names):
        raise ValueError("Invalid list")
    return names


def receipt(folder, src):
    skill = folder.name.startswith("skill-publish-")
    name = "plan.json" if skill else "receipt.json"
    doc = read_json(folder / name)
    legacy = skill and set(doc) == {"target", "changes"}
    plan = doc["plan"] if skill and not legacy else doc
    target = Path(plan["target"])
    changes = plan["changes"] if skill else {"entry": {"old": doc["before"], "new": doc["after"]}}
    status = "legacy-unknown" if legacy else doc["status"]
    if not isinstance(changes, dict) or not isinstance(status, str):
        raise ValueError("Malformed receipt")
    # Digests are comparable across successive transitions. Never copy raw manifests.
    managed = plan.get("managed") if skill else {}
    prior = {digest(k): digest(v) for k, v in (managed or {}).items()}
    outputs = {}
    for key, delta in changes.items():
        prior[digest(key)] = digest(delta["old"])
        outputs[digest(key)] = digest(delta["new"])
    return dict(status=status if status in ("applied", "legacy-unknown") else "unresolved",
                sibling=target.parent == folder.parent, target=digest(str(target)),
                baseline=folder.name in list_names(src, "baselines"),
                prior=prior, outputs=outputs, has_inventory=isinstance(managed, dict),
                proof=digest(doc))


def directory(root, src, result):
    entries, gaps = result["entries"], result["gaps"]
    excludes = {k.casefold() for k in list_names(src, "exclude")}
    only = src["kind"] == "receipts"
    expected = set(list_names(src, "baselines" if only else "declared"))
    with os.scandir(root) as items:
        for count, item in enumerate(items, 1):
            if count > MAX_FILES:
                gaps["."] = "listing-limit"
                break
            key = item.name
            if key.casefold() in excludes:
                result["excluded"] += 1
                continue
            if only and not key.startswith(("skill-publish-", "instruction-publish-")):
                continue
            try:
                path = root / key
                info = safe(path)
                if getattr(info, "st_file_attributes", 0) & 4:
                    raise ValueError("System item")
                row = metadata(info)
                if only:
                    row.update(receipt(path, src))
                entries[key] = row
            except ERRORS as e:
                gaps[key] = failure(e)
    result["unconfirmed"] = sorted(expected - entries.keys())
    if "declared" in src and not only:
        result["unregistered"] = sorted(entries.keys() - expected)
    if only:
        for name in result["unconfirmed"]:
            gaps[name] = "missing-baseline"
        # A receipt that cannot restore today's installation may still be
        # needed after reverting to its successor's starting point.
        incoming = {}
        for key, row in entries.items():
            for part, new in row.pop("outputs").items():
                incoming.setdefault((row["target"], part, new), set()).add(key)
        for key, row in entries.items():
            if not row["sibling"] or row["status"] == "unresolved":
                gaps[key] = "check-recovery"
            if row["status"] == "legacy-unknown":
                result.setdefault("unknown_status", []).append(key)
            # Unchanged components can depend on a different earlier batch.
            # Absence can also be the result of an earlier uninstall or rollback.
            older, unmatched = set(), 0
            for part, old in row.pop("prior").items():
                candidates = incoming.get((row["target"], part, old), set()) - {key}
                unmatched += not candidates and old != digest(None)
                older.update(candidates)
            row["unmatched_inputs"] = unmatched
            row["possible_predecessors"] = sorted(older)
        result["retention"] = "check-all-required-rollback-steps"
        if "unknown_status" in result:
            result["unknown_status"].sort()


def recovery_coverage(entries):
    """Follow every plausible branch, including cycles from repeated versions."""
    pending = [k for k, v in entries.items() if v["baseline"]]
    seen = set()
    while pending:
        item = pending.pop()
        if item not in seen:
            seen.add(item)
            pending.extend(entries[item]["possible_predecessors"])
    unknown = sorted(k for k in seen if not entries[k]["has_inventory"]
                     or entries[k]["unmatched_inputs"])
    return sorted(seen), unknown


def project(root, src, result):
    for key in ("AGENTS.md", "GEMINI.md", "CLAUDE.md", ".git", "pyproject.toml",
                "package.json", "requirements.txt", ".venv"):
        path = root / key
        try:
            info = safe(path)
            row = metadata(info)
            if key.endswith(".md"):
                row["size_review"] = info.st_size > 16000
            result["entries"][key] = row
        except FileNotFoundError:
            continue
        except ERRORS as e:
            result["gaps"][key] = failure(e)
    if src.get("include_git") is True and ".git" in result["entries"]:
        try:
            result["git"] = repository(root)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            result["gaps"]["git"] = failure(exc)


def repository(root):
    """Read only registered checkout identities. Never change repository trust."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}

    def git(*args):
        return subprocess.run(
            ["git", "--no-optional-locks", "-C", str(root), *args],
            env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, timeout=10, check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout.decode("utf-8")

    top, common = git("rev-parse", "--path-format=absolute", "--show-toplevel",
                      "--git-common-dir").splitlines()
    if Path(top) != root:
        raise ValueError("Repository root mismatch")
    registrations = sorted(digest(os.path.normcase(t[9:])) for t in
                           git("worktree", "list", "--porcelain", "-z").split("\0")
                           if t.startswith("worktree "))
    return dict(common=digest(os.path.normcase(common)), checkout=digest(os.path.normcase(top)),
                registered=registrations)


def file_facts(path, src):
    kind = src["kind"]
    raw = content(path)
    result = {"sha256": hashlib.sha256(raw).hexdigest()}
    if kind == "package":
        pkg = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=distinct)
        for key in ("name", "version"):
            if not isinstance(pkg[key], str) or not re.fullmatch(r"[-+@a-zA-Z0-9._/]{1,160}", pkg[key]):
                raise ValueError("Invalid package metadata")
            result[key] = pkg[key]
    elif kind == "python":
        declared = tomllib.loads(raw.decode("utf-8-sig"))["project"]
        if "dependencies" in declared.get("dynamic", []):
            raise ValueError("Dynamic dependencies")
        items = list_names(declared, "dependencies")
        result["direct"] = sorted({re.match(r"[a-zA-Z0-9_.-]+", item.strip()).group().lower()
                                   for item in items})
    elif kind == "references":
        # Return configured labels, never lines, argument values or environment data.
        labels = src["terms"]
        if not isinstance(labels, dict) or not labels:
            raise ValueError("Missing terms")
        text = raw.decode("utf-8-sig").casefold().replace("\\", "/")
        result["mentions"] = []
        for key, term in labels.items():
            if not ID.fullmatch(key) or not isinstance(term, str) or not term:
                raise ValueError("Invalid reference term")
            if term.casefold().replace("\\", "/") in text:
                result["mentions"].append(key)
    else:
        raise ValueError("Unsupported file type")
    return result


def observe(src):
    root = Path(src["path"])
    info = safe(root)
    kind = src["kind"]
    result = dict(root=identity(info), entries={}, excluded=0, gaps={})
    if kind in ("directory", "receipts", "project"):
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError("Expected a local directory")
        if kind == "project":
            project(root, src, result)
        else:
            directory(root, src, result)
    elif kind == "item":
        result["entries"]["."] = metadata(info)
    elif kind in ("python", "package", "references"):
        result["entries"]["."] = {**metadata(info), **file_facts(root, src)}
    else:
        raise ValueError("Unsupported source kind")
    if result["root"] != identity(safe(root)):
        raise ValueError("Root changed during observation")
    return result


def timestamp(value):
    t = datetime.fromisoformat(value)
    if t.tzinfo is None:
        raise ValueError("Observation time requires an offset")
    return t.astimezone(timezone.utc)


def sample(src, previous, context):
    captured = now()
    at = src.get("observed_at", captured)
    basis = digest({k: v for k, v in src.items() if k not in ("observed_at", "owner")})
    prior = previous if previous and previous["scope"] == basis else None
    change = {"status": "unknown", "captured": captured}
    if previous and not prior:
        change["reason"] = "scope-changed"
    observation = None
    try:
        if timestamp(at) > timestamp(captured) or prior and timestamp(at) < timestamp(prior["at"]):
            raise ValueError("Stale or future observation")
        observation = observe(src)
        change["observation"] = observation
        if src["kind"] == "receipts":
            chain, unknown = recovery_coverage(observation["entries"])
            change["possible_recovery_chain"] = chain
            if unknown:
                change["unconfirmed_predecessors"] = unknown
                for key in unknown:
                    observation["gaps"].setdefault(key, "incomplete-predecessors")
        # Finalize every coverage check before publishing a version or baseline.
        if observation["gaps"]:
            change["reason"] = "partial"
        else:
            version = digest([context, basis, src.get("owner"), observation])
            if prior and timestamp(at) == timestamp(prior["at"]) and version != prior["version"]:
                raise ValueError("Conflicting evidence at the same time")
            current = dict(scope=basis, at=at, version=version, observation=observation)
            if not prior:
                change["status"] = "baseline"
            elif prior["observation"]["root"] != observation["root"]:
                change["status"] = "identity-changed"
            else:
                before, after = prior["observation"]["entries"], observation["entries"]
                change.update(status="compared",
                              git_changed=prior["observation"].get("git") != observation.get("git"),
                              added=sorted(after.keys() - before.keys()),
                              changed=sorted(k for k in before.keys() & after.keys()
                                             if before[k] != after[k]),
                              unseen=sorted(before.keys() - after.keys()))
            change.update(version=version, observed_at=at)
            return change, current
    except ERRORS as exc:
        change["reason"] = failure(exc)
    if previous:
        change["last_success"] = previous["at"]
    return change, previous


def run(config, selection=None, last=None, *, thorough=False):
    sources = config["sources"]
    if config.get("schema") != SCHEMA or not sources or not isinstance(sources, dict):
        raise ValueError("An explicit inventory scope is required")
    ids = list(dict.fromkeys(selection or sources))
    if any(not ID.fullmatch(key) or key not in sources for key in ids):
        raise ValueError("Select only named sources from this scope")
    if not ID.fullmatch(config["scope"]) or not ID.fullmatch(config["identity"]):
        raise ValueError("Name the scope and execution identity")
    context = digest([SCHEMA, config["scope"], config["identity"], sys.platform])
    if last and last["context"] != context:
        raise ValueError("Choose a separate state directory for another scope or identity")
    rows, baseline = {}, {}
    for key in ids:
        src = sources[key]
        previous = (last or {}).get("baseline", {}).get(key)
        row, saved = sample(src, previous, context)
        row.update(path=src["path"], owner=src.get("owner", "unknown"), kind=src["kind"])
        if saved:
            baseline[key] = saved
        row["item"] = digest([context, key, row.get("version"), row.get("reason")])[:16]
        rows[key] = row
    evidence = {}
    for key, row in rows.items():
        obs = row.get("observation", {})
        for label in obs.get("entries", {}).get(".", {}).get("mentions", []):
            evidence.setdefault(label, []).append(key)
    for key, rule in config.get("retain", {}).items():
        if key not in rows:
            continue
        links = rule["versions"]
        if not rule.get("decision") or key not in links:
            raise ValueError("A retention decision needs its source and object version")
        # Selective reads must never silently validate out-of-scope consumers.
        consumers = {k for k, src in sources.items()
                     if src.get("kind") == "references" and key in src.get("terms", {})}
        valid = all(v and rows.get(k, {}).get("version") == v for k, v in links.items())
        complete = all(rows.get(k, {}).get("version") for k in consumers)
        valid = valid and complete and set(evidence.get(key, ())).issubset(links)
        rows[key]["retention"] = ("recheck" if thorough or not valid or rule.get("reopen")
                                  else "retain")
    report = dict(schema=SCHEMA, context=context, scope=config["scope"], identity=config["identity"],
                  reference_hints=evidence,
                  captured=now(), partial=any(r["status"] == "unknown" for r in rows.values()),
                  full_review=thorough, sources=rows, excluded_sources=len(sources) - len(rows))
    report["id"] = digest(report)[:20]
    return report, dict(context=context, baseline=baseline)


@contextmanager
def writer(state):
    safe(state, missing=True)
    state.mkdir(exist_ok=True)
    safe(state)
    lock = state / ".inventory.lock"
    with lock.open("xb"):
        pass
    try:
        yield
    finally:
        lock.unlink()


def persist(config, state, thorough=False):
    """Store immutable versions and atomically update one private index."""
    safe(state, missing=True)
    for src in config["sources"].values():
        origin = Path(src["path"])
        if not origin.is_absolute() or ".." in origin.parts:
            raise ValueError("Invalid source path")
        overlapping = state.is_relative_to(origin)
        if overlapping and state != origin and src["kind"] == "directory":
            child = state.relative_to(origin).parts[0]
            overlapping = child.casefold() not in {k.casefold() for k in list_names(src, "exclude")}
        if origin.is_relative_to(state) or overlapping:
            raise ValueError("Use state outside inspected sources")
    with writer(state):
        index = state / "inventory-index.json"
        limit = config.get("history_limit", 32)
        if type(limit) is not int or limit < 1:
            raise ValueError("Invalid history budget")
        previous = None
        if safe(index, missing=True):
            previous = read_json(index, 32 * MAX_BYTES)
            if previous["schema"] != SCHEMA or previous["format"] != "inventory-index":
                raise ValueError("Unexpected state file")
        elif any(p.name != ".inventory.lock" for p in state.iterdir()):
            raise ValueError("Use an empty private directory or reconcile the last run")
        report, fresh = run(config, last=previous, thorough=thorough)
        signature = digest({k: [v["item"], v.get("retention"), v.get("observation"),
                                 v["owner"], v["path"]] for k, v in report["sources"].items()})
        history = (previous or {}).get("history", [])
        fresh.update(schema=SCHEMA, format="inventory-index", last_check=report["captured"],
                     signature=signature, history=history)
        if len(json.dumps(fresh, ensure_ascii=False, indent=2).encode()) >= 32 * MAX_BYTES:
            raise ValueError("Index too large")
        if (previous or {}).get("signature") != signature:
            if len(history) >= limit:
                report["not_saved"] = "history-limit"
                return report
            export = state / ("observation-" + report["id"] + ".json")
            if safe(export, missing=True):
                raise ValueError("Observation already exists")
            receipt = Operation(state, "inventory-export", export)
            write_json(export, report)
            receipt.event("export", export)
            if read_json(export, 32 * MAX_BYTES) != report:
                raise ValueError("Readback mismatch")
            history.append(report["id"])
            write_json(index, fresh)
            receipt.event("index", index, final=True)
        else:
            write_json(index, fresh)
        return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("scan", "inspect"))
    parser.add_argument("--scope", required=True, type=Path)
    parser.add_argument("--source", action="append", help="Exact source ID, repeat for known consumers")
    parser.add_argument("--state", type=Path, help="Opt in to a dedicated private directory for scan")
    parser.add_argument("--full", action="store_true", help="Recheck retention decisions within scope")
    args = parser.parse_args(argv)
    if args.action == "inspect" and (not args.source or args.state or args.full):
        parser.error("inspect needs --source and never uses the scan index")
    if args.action == "scan" and args.source:
        parser.error("Use inspect for a subset")
    try:
        config = read_json(args.scope)
        if args.state:
            if args.scope.is_relative_to(args.state):
                raise ValueError("Store the scope separately")
            report = persist(config, args.state, args.full)
        else:
            report, _ = run(config, args.source, thorough=args.full)
    except ERRORS as e:
        print("Inventory unavailable: " + failure(e), file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if report["partial"] or "not_saved" in report else 0


if __name__ == "__main__":
    raise SystemExit(main())
