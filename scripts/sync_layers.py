"""Generate the public command pages and routing defaults from their owners."""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from routing.resolve import matrix
from scripts.mh_help import catalog
import skill_sources


def read(name):
    return (ROOT / name).read_text(encoding="utf8")


def section(text, start, end, body):
    if text.count(start) != 1 or text.count(end) != 1 or text.index(end) <= text.index(start):
        raise ValueError(f"Expected one bounded section: {start}")
    return text.split(start)[0] + start + "\n" + body + "\n" + end + text.split(end)[1]


def anchors(text):
    for line in text.splitlines():
        if re.match(r"^#{1,6} ", line):
            yield re.sub(r"[^\w -]", "", line.split(" ", 1)[1].strip().lower()).replace(" ", "-")
        yield from re.findall(r'<a id="([^"]+)">', line)


def validate_methods(data):
    @lru_cache(None)
    def heads(path):
        return list(anchors(read(path)))

    for item in data["command"]:
        for dest in (item["method"], *item.get("also", [])):
            path, _, anchor = dest.partition("#")
            if not re.fullmatch(r"(?:skills|references)/(?:[\w-]+/)*[\w-]+\.md", path):
                raise ValueError(f"Invalid method: {dest}")
            if heads(path).count(anchor) != 1:
                raise ValueError(f"Missing or ambiguous action: {dest}")
    # Links within the installed Charter must survive a heading rename.
    root = ROOT / "skills/work-charter-t3"
    for src in root.rglob("*.md"):
        if src.name == "command-index.md":
            continue
        for link in re.findall(r"\]\(([^)]+)\)", src.read_text(encoding="utf-8")):
            if "://" in link:
                continue
            target, _, fragment = link.partition("#")
            p = (src.parent / target).resolve() if target else src
            if not p.is_relative_to(root) or (not p.is_file() and p != root / "references/command-index.md"):
                raise ValueError(f"Broken reference: {src.name} {link}")
            if fragment and heads(p).count(fragment) != 1:
                raise ValueError(f"Broken anchor: {src.name} {link}")


def pages(data, *, navigation):
    title = "方法导航" if navigation else "常用口令速查"
    lines = ["# Multi-Harness · " + title, "",
             f"公开目录 {data['revision']} · 本版用法。部署、启用状态和授权另行确认。",
             "", "只查帮助不执行列出的动作。按真实意图、对象和范围办理，示例、引用和否定不触发。"]
    if not navigation:
        lines += ["", "直接阅读无需模型。终端可在套件根目录运行 "
                  "`python -B scripts/mh_help.py list` 或 `python -B scripts/mh_help.py help 方案竞争`。"
                  "发送“功能清单”会使用对话模型。"]
    for primary, heading in ((True, "常用入口"), (False, "其他可以点名的功能")):
        lines += ["", "## " + heading, "", "| 分类 | 关键词 | 效果 | 说明 | 方法 |", "|---|---|---|---|---|"]
        for c in data["command"]:
            if c["primary"] != primary:
                continue
            label = " / ".join([c["name"], *c.get("aliases", [])])
            paths = [c["method"], *c.get("also", [])]
            if navigation:
                links = " · ".join("`" + p + "`" for p in paths)
            else:
                links = " · ".join(f"[{p.split('#')[-1]}](../{p})" for p in paths)
            lines.append(f"| {c['group']} | {label} | {c['effect']} | {c['summary']} | {links} |")
    if navigation:
        lines += ["", "路径以同版套件为准。skills/ 下优先用本实例已启用的同名包。"
                  "权限、选型与时限按方法原文。禁用、冲突、版本不符时不能靠此表绕过。"]
    return "\n".join(lines) + "\n"


def outputs():
    data = catalog()
    validate_methods(data)
    for name in skill_sources.TARGETS:
        skill_sources.instruction_body(name, local="")
    yield "docs/commands.md", pages(data, navigation=False)
    yield "skills/work-charter-t3/references/command-index.md", pages(data, navigation=True)
    page = "references/shared/task-routing.md"
    yield page, section(read(page), "<!-- routing:begin -->", "<!-- routing:end -->", matrix())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    different = []
    for filename, expected in outputs():
        destination = ROOT / filename
        if destination.is_symlink() or destination.is_junction():
            raise ValueError("Linked output: " + filename)
        if not destination.exists() or destination.read_bytes() != expected.encode():
            different.append(filename)
            if not args.check:
                destination.write_bytes(expected.encode())
    if args.check and different:
        raise SystemExit("Rebuild derived content: " + ", ".join(different))
    print("PASS", different)


if __name__ == "__main__":
    main()
