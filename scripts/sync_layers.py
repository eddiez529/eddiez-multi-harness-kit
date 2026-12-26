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


COMPOSER_PATH = "optional/skills/mh-help/SKILL.md"
# Only the selection and order of the explanatory rows belong to this view.
COMPOSER_DETAILS = ("modes", "compare", "panel", "independent", "assess", "refresh",
                    "checkpoint", "resume", "handoff", "status", "quota", "preference")


def composer_skill(data):
    """Render a self-contained T3 draft from the public catalog, without installation state."""
    groups, by_id = {}, {}
    for item in data["command"]:
        groups.setdefault(item["group"], []).append(item["name"])
        by_id[item["id"]] = item
    lines = [
        "---", "name: mh-help",
        "description: Multi-Harness 中文口令速查。仅供用户在输入框展开查阅，不用于执行列举的任务。",
        "---", "",
        f"Multi-Harness · 口令速查 · {data['revision']}",
        "仅供查阅，以下是用法示例。看完删除速查，另写需要的请求。", "",
    ]
    for group, names in groups.items():
        lines.append(f"▍{group}　" + " · ".join(names))
    lines += ["", "常用口令区别"]
    for key in COMPOSER_DETAILS:
        if key not in by_id:
            raise ValueError(f"Missing composer command: {key}")
        item = by_id[key]
        lines.append(f"{item['name']}　{item['summary']}")
    lines += ["", "速查结束 · 本段仅供参考，不执行列举的操作。"]
    # Each entry must stay on one line, including when pasted in a composer.
    if any(line and line.splitlines() != [line] for line in lines):
        raise ValueError("Multiline entry in composer help")
    return "\n".join(lines) + "\n"


def pages(data, *, navigation):
    title = "方法导航" if navigation else "常用口令速查"
    lines = ["# Multi-Harness · " + title, "",
             f"公开目录 {data['revision']} · 本版用法。部署、启用状态和授权另行确认。",
             "", "只查帮助不执行列出的动作。按真实意图、对象和范围办理，示例、引用和否定不触发。"]
    if not navigation:
        lines += ["",
                  "- **在输入框里查**　在 T3 Code [选装 `mh-help`](getting-started/README.md#选装输入框速查) 后，输入半角 `:mh` 并选中 `mh-help`。展开到草稿的精简版列出口令名称和几组容易混淆的用法。",
                  "- **在本页或终端查**　下表列出每项的作用、别名和方法位置。在套件根目录运行 `python -B scripts/mh_help.py list` 查看列表，或用 `python -B scripts/mh_help.py help 方案竞争` 查某一项。",
                  "- **结合项目询问**　把「功能清单」发给 Agent，请它结合当前项目解释适用的功能。发送消息会调用模型。仅查看草稿、本页或终端结果无需模型。",
                  ]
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
    yield COMPOSER_PATH, composer_skill(data)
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
        if destination.resolve() != destination or destination.is_symlink() or destination.is_junction():
            raise ValueError("Linked output: " + filename)
        if not destination.exists() or destination.read_bytes() != expected.encode():
            different.append(filename)
            if not args.check:
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(expected.encode())
    if args.check and different:
        raise SystemExit("Rebuild derived content: " + ", ".join(different))
    print("PASS", different)


if __name__ == "__main__":
    main()
