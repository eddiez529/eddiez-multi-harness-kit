"""Check an explicit set of local Markdown inputs. No discovery, writes or model calls."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
from urllib.parse import unquote, urlsplit

MAX_FILES = 32
MAX_BYTES = 2 * 1024 * 1024
ENTRY_HINT = 16_000


def local_file(root, name):
    if not root.is_absolute() or ".." in root.parts or str(root).startswith(("//", "\\\\")):
        raise ValueError("expected absolute local root")
    rel = Path(name)
    if (not rel.parts or rel.anchor or rel.is_reserved() or
            any(p.endswith((" ", ".")) or ":" in p for p in (*root.parts[1:], *rel.parts))):
        raise ValueError("outside scope")
    if rel.suffix.lower() not in {".md", ".markdown"}:
        raise ValueError("explicit Markdown files only")
    path = root / rel
    for p in (*reversed(path.parents), path):
        info = p.lstat()
        # Windows reparse points, offline files and on-access cloud placeholders.
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x441400:
            raise ValueError("link or placeholder")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("not a file")
    return path, info


def stamp(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def read_range(path, info, start, end):
    with path.open("rb", buffering=0) as handle:
        if stamp(os.fstat(handle.fileno())) != stamp(info):
            raise ValueError("changed before read")
        handle.seek(start)
        data = handle.read(end - start)
        if (len(data) != end - start or stamp(path.lstat()) != stamp(info)
                or stamp(os.fstat(handle.fileno())) != stamp(info)):
            raise ValueError("changed during read")
    return data.decode("utf-8" if start else "utf-8-sig")


def headings(text):
    names, links, long_lines = set(), [], []
    fence = None
    for i, line in enumerate(text.splitlines(), 1):
        match = re.match(r"^ {0,3}(\x60{3,}|~{3,})", line)
        if match and fence is None:
            fence = match[1]
            continue
        if fence is not None:
            if match and match[1].startswith(fence) and not line[match.end():].strip():
                fence = None
            continue
        if len(line.encode()) > 4096 and not line.lstrip().startswith("|"):
            long_lines.append(i)
        if re.match(r"^#{1,6} ", line):
            names.add(re.sub(r"[^\w -]", "", line.split(" ", 1)[1].lower().strip()).replace(" ", "-"))
        names.update(re.findall('id="([^"]+)"', line))
        links.extend((i, m) for m in re.findall(r"\]\(([^)]+)\)", line))
    return names, links, long_lines


def examine(root, mode, files=(), summaries=(), metadata_only=False):
    """No input means no file system access. Never fall back to inventory()."""
    requests = [(f, None, None) for f in files] + list(summaries)
    if len(requests) > MAX_FILES:
        raise ValueError("split into smaller selections")
    results, parsed = [], {}
    budget = MAX_BYTES
    for name, start, end in requests:
        item = {"file": name, "status": "unverified", "hints": []}
        results.append(item)
        try:
            path, info = local_file(root, name)
            size = item["bytes"] = info.st_size
            if mode == "instructions" and size > ENTRY_HINT:
                item["hints"].append("check visible entry")
            if metadata_only:
                item["status"] = "metadata"
                continue
            partial = start is not None
            lo, hi = (int(start), int(end)) if partial else (0, size)
            if not 0 <= lo <= hi <= size or hi - lo > budget:
                raise ValueError("invalid or over-budget range")
            budget -= hi - lo
            text = read_range(path, info, lo, hi)
            if partial:
                lines = sum(bool(line.strip()) for line in text.splitlines())
                item.update(status="summary", codepoints=len(text), nonempty_lines=lines,
                            within_bounds=len(text) <= 300 and lines <= 6)
                if not item["within_bounds"]:
                    item["hints"].append("shorten summary")
                continue
            heads, links, long_lines = headings(text)
            item.update(status="structure", long_lines=long_lines)
            if not text.strip():
                item["hints"].append("empty file")
            if long_lines:
                item["hints"].append("check history in current state")
            if mode == "instructions":
                begin, finish = "<!-- multi-harness:begin -->", "<!-- multi-harness:end -->"
                if begin in text or finish in text:
                    if text.count(begin) != 1 or text.count(finish) != 1 or text.find(begin) >= text.find(finish):
                        item["hints"].append("incomplete managed entry")
            parsed[path] = (heads, links, item)
        except FileNotFoundError:
            item["reason"] = "missing"
        except (ValueError, OSError) as exc:
            item["reason"] = str(exc) if type(exc) is ValueError else type(exc).__name__

    for path, (_, links, item) in parsed.items():
        # Purely lexical lookup. Unselected targets do not even get a stat().
        for i, link in links:
            try:
                url = urlsplit(link)
                if url.scheme or url.netloc:
                    continue
                dest = Path(os.path.normpath(path.parent / unquote(url.path))) if url.path else path
                if dest not in parsed:
                    item.setdefault("unverified_links", []).append(i)
                elif url.fragment and unquote(url.fragment) not in parsed[dest][0]:
                    item.setdefault("check_anchor_lines", []).append(i)
            except (ValueError, OSError):
                item.setdefault("unverified_links", []).append(i)
    return results


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=["instructions", "project"])
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--file", action="append", default=[])
    cli.add_argument("--summary", nargs=3, action="append", default=[], metavar=("PATH", "START", "END"))
    cli.add_argument("--metadata-only", action="store_true")
    args = cli.parse_args()
    try:
        rows = examine(args.root, args.mode, args.file, args.summary, args.metadata_only)
    except ValueError as exc:
        cli.error(str(exc))
    print(json.dumps({"mode": args.mode, "scope": "selected files only", "results": rows}, ensure_ascii=False))
    return 2 if any(item["status"] == "unverified" for item in rows) else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
