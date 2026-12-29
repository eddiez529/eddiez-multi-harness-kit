"""Check an explicit set of local Markdown inputs. No discovery, writes or model calls."""
from __future__ import annotations

import argparse
from codecs import BOM_UTF8
import hashlib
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


def read_bytes(path, info, start, end, *, digest=None):
    with path.open("rb", buffering=0) as handle:
        if stamp(os.fstat(handle.fileno())) != stamp(info):
            raise ValueError("changed before read")
        handle.seek(start)
        data = handle.read(end - start)
        if (len(data) != end - start or stamp(path.lstat()) != stamp(info)
                or stamp(os.fstat(handle.fileno())) != stamp(info)):
            raise ValueError("changed during read")
    if digest is not None:
        digest.update(data)
    return data


def read_range(path, info, start, end, *, digest=None):
    data = read_bytes(path, info, start, end, digest=digest)
    return data.decode("utf-8" if start else "utf-8-sig")


def markdown_lines(data):
    """Yield absolute offsets and line bodies, preserving the original newline widths."""
    start = len(BOM_UTF8) if data.startswith(BOM_UTF8) else 0
    for ending in re.finditer(rb"\r\n?|\n", data):
        yield start, data[start:ending.start()]
        start = ending.end()
    if start < len(data):
        yield start, data[start:]


def without_inline_code(line):
    """Mask code spans without turning an example link or anchor into a real one."""
    parts = []
    start = width = 0
    for tick in re.finditer(r"\x60+", line):
        length = tick.end() - tick.start()
        if not width:
            parts.extend((line[start:tick.start()], " "))
            width = length
        elif length == width:
            width, start = 0, tick.end()
    if not width:
        parts.append(line[start:])
    return "".join(parts)


def headings(data, wanted=()):
    """Collect ordinary links and locate requested ATX sections in the same pass."""
    names, links, long_lines = set(), [], []
    found, active, pending = {}, [], []
    fence = None
    comment = False

    def close_sections(level, end_line, end_byte):
        while active and active[-1][0] >= level:
            _, span = active.pop()
            span.update(end_line=end_line, end_byte=end_byte,
                        lines=end_line - span["start_line"] + 1,
                        bytes=end_byte - span["start_byte"])

    i = 0
    for i, (start_byte, raw) in enumerate(markdown_lines(data), 1):
        line = raw.decode("utf-8")
        if comment:
            comment = "-->" not in line
            continue
        match = re.match(r"^ {0,3}(\x60{3,}|~{3,})", line)
        if fence is not None:
            if match and match[1].startswith(fence) and not line[match.end():].strip(" \t"):
                fence = None
            continue
        if match:
            # Backtick info strings cannot contain backticks. A matching
            # run on the same line may instead be ordinary inline code.
            if match[1][0] == "~" or "`" not in line[match.end():]:
                pending.clear()
                fence = match[1]
                continue
        if len(raw) > 4096 and not line.lstrip().startswith("|"):
            long_lines.append(i)
        if not line.strip():
            continue
        visible = without_inline_code(line)
        if "<!--" in visible:
            comment = "-->" not in visible.split("<!--", 1)[1]
            visible = visible.split("<!--", 1)[0]
        links.extend((i, m) for m in re.findall(r"\]\(([^)]+)\)", visible))
        # Count other HTML ids too: even an unsupported marker can make a name ambiguous.
        ids = re.findall(r"""(?<![\w-])id\s*=\s*(["'])([^"']+)\1""", visible)
        standalone = re.fullmatch(r""" {0,3}<a\s+id=(["'])([^"']+)\1\s*></a>\s*""", line)
        for _, anchor in ids:
            names.add(anchor)
            key = ("anchor", anchor)
            if key in wanted:
                if key in found or not standalone:
                    found[key] = None  # Duplicate or not a section marker.
                else:
                    found[key] = {}
                    pending.append(key)
        if standalone:
            continue
        heading = re.match(r"^ {0,3}(#{1,6})(?:[ \t]+|$)", line)
        if heading:
            level = len(heading[1])
            title = re.sub(r"[ \t]#+$", "", line[heading.end():].strip()).rstrip()
            names.add(re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-"))
            close_sections(level, i - 1, start_byte)
            span = {"start_line": i, "start_byte": start_byte}
            key = ("title", title)
            if title and key in wanted:
                found[key] = None if key in found else span
            for anchor in pending:
                if found[anchor] is not None:
                    found[anchor] = span
            if wanted:
                active.append((level, span))
        pending.clear()
    close_sections(1, i, len(data))
    return names, links, long_lines, found, i


def examine(root, mode, files=(), summaries=(), metadata_only=False, *, sections=(), anchors=()):
    """No input means no file system access. Never fall back to inventory()."""
    requests = [(f, None, None) for f in files] + list(summaries)
    queries = [(f, "title", t) for f, t in sections] + [(f, "anchor", a) for f, a in anchors]
    if len(requests) > MAX_FILES or len(queries) > MAX_FILES:
        raise ValueError("split into smaller selections")
    results, parsed = [], {}
    located = {}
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
            if partial:
                text = read_range(path, info, lo, hi)
                # Summaries retain Unicode logical line boundaries, unlike Markdown spans.
                lines = sum(bool(line.strip()) for line in
                            re.split(r"\r\n|[\r\n\v\f\x1c-\x1e\x85\u2028\u2029]", text))
                item.update(status="summary", codepoints=len(text), nonempty_lines=lines,
                            within_bounds=len(text) <= 300 and lines <= 6)
                if not item["within_bounds"]:
                    item["hints"].append("shorten summary")
                continue
            wanted = {(kind, value) for f, kind, value in queries if f == name}
            digest = hashlib.sha256() if wanted else None
            data = read_bytes(path, info, lo, hi, digest=digest)
            text = data.decode("utf-8-sig")
            heads, links, long_lines, found, lines = headings(data, wanted)
            if digest is not None:
                located[name] = (digest.hexdigest(), found)
            item.update(status="structure", long_lines=long_lines, lines=lines)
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
    # Selectors do not grant access. Resolve only against a successful full --file read.
    for name, kind, value in queries:
        row = {"file": name, kind: value, "status": "unverified"}
        if name not in located:
            row["reason"] = "requires a complete --file read"
        else:
            digest, found = located[name]
            span = found.get((kind, value))
            if span:
                row.update(status="located", sha256=digest, **span)
            else:
                row["reason"] = "missing, ambiguous or unsupported section"
        results.append(row)
    return results


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=["instructions", "project"])
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--file", action="append", default=[])
    cli.add_argument("--section", nargs=2, action="append", default=[], metavar=("PATH", "TITLE"),
                     help="Locate an exact ATX heading in an explicitly selected --file.")
    cli.add_argument("--anchor", nargs=2, action="append", default=[], metavar=("PATH", "ID"),
                     help="Locate a unique standalone anchor preceding a heading in a --file.")
    cli.add_argument("--summary", nargs=3, action="append", default=[], metavar=("PATH", "START", "END"))
    cli.add_argument("--metadata-only", action="store_true")
    args = cli.parse_args()
    try:
        rows = examine(args.root, args.mode, args.file, args.summary, args.metadata_only,
                       sections=args.section, anchors=args.anchor)
    except ValueError as exc:
        cli.error(str(exc))
    print(json.dumps({"mode": args.mode, "scope": "selected files only", "results": rows}, ensure_ascii=False))
    return 2 if any(item["status"] == "unverified" for item in rows) else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
