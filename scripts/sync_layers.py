"""Build standalone Charter files and the public policy reference from their owners."""
import argparse
from pathlib import Path
import re
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from routing.resolve import matrix
from skill_sources import SHARED_PROTECTIONS


def read(name):
    return (ROOT / name).read_text(encoding="utf8")


def section(text, start, end, body):
    if text.count(start) != 1 or text.count(end) != 1 or text.index(end) <= text.index(start):
        raise ValueError(f"Expected one bounded section: {start}")
    return text.split(start)[0] + start + "\n" + body + "\n" + end + text.split(end)[1]


def outputs():
    for name in ("coordination-and-recovery", "legacy-agreements", "role-model-configuration", "standard-ope"):
        template = read(f"templates/{name}.in")
        variants = tomllib.loads(read(f"templates/{name}.toml"))
        if sorted(re.findall(r"^{{([a-z]+)}}$", template, re.M)) != sorted(variants):
            raise ValueError(f"Check slots in {name}")
        for variant, package in [("standalone","work-charter"), ("t3","work-charter-t3")]:
            result = re.sub(r"^{{([a-z]+)}}\n", lambda m: variants[m[1]][variant], template, flags=re.M)
            yield f"skills/{package}/references/{name}.md", result
    key = "assets/role-models.default.yaml"
    yield "skills/work-charter-t3/" + key, read("skills/work-charter/" + key)
    target = "skills/work-charter-t3/SKILL.md"
    shared = read("instructions/shared.md").splitlines()
    paragraphs = []
    for prefix in SHARED_PROTECTIONS:
        line, = [s for s in shared if s.startswith(prefix)]
        paragraphs.append("- " + line)
    yield target, section(read(target), "<!-- shared:begin -->", "<!-- shared:end -->", "\n".join(paragraphs))
    page = "references/shared/task-routing.md"
    yield page, section(read(page), "<!-- routing:begin -->", "<!-- routing:end -->", matrix())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    different = []
    for filename, expected in outputs():
        if (ROOT / filename).read_bytes() != expected.encode():
            different.append(filename)
            if not args.check:
                (ROOT / filename).write_bytes(expected.encode())
    if args.check and different:
        raise SystemExit("Rebuild derived content: " + ", ".join(different))
    print("PASS", different)


if __name__ == "__main__":
    main()
