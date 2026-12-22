"""Browse this kit's public vocabulary offline. Queries are data, never commands."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import tomllib
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog" / "commands.toml"


def field(value):
    return unicodedata.normalize("NFKC", value).strip().casefold()


def catalog():
    # No cwd, settings, environment, package discovery, service or dispatch lookup.
    if any(p.is_symlink() or p.is_junction() for p in (CATALOG, CATALOG.parent)):
        raise ValueError("Unexpected link in public catalog")
    data = tomllib.loads(CATALOG.read_text(encoding="utf-8"))
    if data.get("schema") != 1 or not data.get("revision") or not data.get("command"):
        raise ValueError("Unknown or empty public catalog")
    names = set()
    for item in data["command"]:
        if not all(isinstance(item[k], str) and item[k].strip() for k in
                   ("name", "id", "group", "method", "effect", "summary", "owner")):
            raise ValueError("Invalid public command")
        if not re.fullmatch("[a-z][a-z0-9-]*", item["id"]) or type(item["primary"]) is not bool:
            raise ValueError("Invalid ID or display group")
        for name in (item["name"], item["id"], *item.get("aliases", [])):
            key = field(name)
            if not key or key in names:
                raise ValueError(f"Empty or duplicate command: {name}")
            names.add(key)
    return data


def select(rows, term):
    key = field(term)
    if not key:
        return rows
    for item in rows:
        if key in map(field, (item["name"], item["id"], *item.get("aliases", []))):
            return [item]
    return [item for item in rows if key in (field(item["group"]), field(item["owner"]))]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("help", "list"), default="help", nargs="?")
    parser.add_argument("query", nargs="?", default="", help="Name, alias, group or owner")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = catalog()
        rows = select(data["command"], args.query)
    except (OSError, TypeError, ValueError, KeyError):
        print("Public catalog missing or invalid. Check docs/commands.md in the same release.", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"scope": "public", "revision": data["revision"], "commands": rows},
                         ensure_ascii=False))
    else:
        print("Multi-Harness · 公开目录", data["revision"], "· 本版用法，未查询当前启用状态")
        for item in rows:
            print(f"{item['group']} / {item['name']} [{item['effect']}]  {item['summary']}")
            if args.action == "help" and args.query:
                print("  ", item["method"], *item.get("also", []))
        if not rows:
            print("无匹配的公开用法。用 list 查看目录。")
    return 0 if rows else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
