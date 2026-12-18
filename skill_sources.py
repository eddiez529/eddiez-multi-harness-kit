"""Resolve installed profiles without downloading or guessing ownership."""
from __future__ import annotations

import json
import os
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAMES = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
def config(path):
    return tomllib.loads((ROOT / path).read_text(encoding="utf-8"))


HOSTS = config("profiles/hosts.toml")
ENTRY_NAMES = {key: host["entry"] for key, host in HOSTS.items()}
TARGETS = tuple(HOSTS)
PUBLIC_ONLY = frozenset(key for key, host in HOSTS.items() if host.get("public_only"))
if not {"t3-opencode", "t3-claude", "t3-dsh"} <= PUBLIC_ONLY or any(
        HOSTS[k].get("mcp") or HOSTS[k].get("rehearsal") for k in PUBLIC_ONLY):
    raise ValueError("Public profiles cannot inherit private tools or data")
for host in HOSTS.values():
    if host["entry"] not in ("AGENTS.md", "GEMINI.md", "CLAUDE.md") or host.get("skills","skills") not in (
            "skills", "config/skills") or host.get("mcp","") not in ("","config.toml","config/mcp_config.json"):
        raise ValueError("Invalid host layout")


COMMON = config("profiles/common.toml")
EXTERNAL = config("external/catalog.toml")
LOCK = config("external/lock.toml")


def checked(names):
    names = tuple(names)
    if len(set(names)) != len(names) or any(not NAMES.fullmatch(n) for n in names):
        raise ValueError("Duplicate or invalid Skill name in profile")
    return names


PROFILES = {
    key: checked(COMMON["skills"] + config(f"profiles/{key}.toml")["skills"])
    for key in TARGETS
}
for group in PROFILES.values():
    checked([*group, *COMMON["external"], *COMMON["private"], *COMMON["renamed"].values()])


def check_location(path):
    if os.name == "nt" and path.drive.startswith(chr(92) * 2):
        raise ValueError("A local path is required")
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError(f"Expected absolute path: {path}")
    for part in (path, *path.parents):
        if part.is_symlink() or part.is_junction():
            raise ValueError(f"Physical directory required: {part}")
    return path


def private_root(value=None):
    if value is None:
        value = os.environ.get("MULTI_HARNESS_PRIVATE")
    if not value:
        return None
    path = check_location(Path(value))
    if path.is_relative_to(ROOT) or not (path / "local.json").is_file():
        raise ValueError("Missing or nested private source. Check MULTI_HARNESS_PRIVATE.")
    return path


def local_config(root):
    if root is None:
        return {}
    return json.loads(check_location(root / "local.json").read_bytes())


def origins(profile, local=None, cache=None):
    """Return a unique candidate root for every selected package."""
    public = PROFILES[profile]
    if profile in PUBLIC_ONLY:
        return {n: ("public", ROOT / "skills" / n) for n in public}
    local = private_root(local)
    settings = local_config(local)
    if cache is None:
        cache = os.environ.get("MULTI_HARNESS_EXTERNAL")
    elif not cache:
        cache = None
    if cache:
        cache = check_location(Path(cache))
        if cache.is_relative_to(ROOT):
            raise ValueError("Keep external cache outside the distribution checkout")
    elif local:
        cache = local / "cache"
    choices = {n: ("public", ROOT / "skills" / n) for n in public}
    if local:
        for name in checked(settings.get("private", {}).get(profile, [])):
            if name not in COMMON["private"]:
                raise ValueError(f"Unsupported private source: {name}")
            choices[name] = ("private", local / "skills" / name)
    for name in COMMON["external"]:
        if EXTERNAL[name]["kind"] != "skill":
            raise ValueError(f"Not a distributable Skill: {name}")
        choices[name] = ("external", cache / name if cache else None)
    for name, (source, path) in choices.items():
        if path is not None:
            check_location(path)
        if local and source != "private" and (local / "skills" / name).exists():
            raise ValueError(f"Multiple providers for {name}")
        if cache and source != "external" and (cache / name).exists():
            raise ValueError(f"Unexpected duplicate in cache: {name}")
    return choices


SHARED_PROTECTIONS = (
    "遵守实际指令优先级", "在已有权限内保留核查依据", "能依据现有决定解决的问题", "纠正规则时检查实际维护源",
    "先核对用户最新目标", "同一验收条件连续三次", "谁向用户取得", "全面重评默认双旗舰",
)


def resident_core(shared):
    base = ROOT / "skills/work-charter-t3"
    body = (base / "SKILL.md").read_text(encoding="utf-8-sig").strip()
    start, end = "<!-- resident:begin -->", "<!-- resident:end -->"
    if body.count(start) != 1 or body.count(end) != 1 or body.index(start) >= body.index(end):
        raise ValueError("Invalid resident markers")
    core = body.split(start)[1].split(end)[0].strip()
    for term in ("**Direct**", "**Team**", "**独立审查 R**", "未参与被审成果",
                 "T3 额度偏好", "单模型", "一名 O", "一个负责人", "稳定目标", "长期项目规则"):
        if term not in core:
            raise ValueError(f"Missing resident requirement: {term}")
    for prefix in SHARED_PROTECTIONS:
        paragraphs = [line[2:] for line in body.splitlines() if line.startswith("- " + prefix)]
        if (len(paragraphs) != 1 or core.count(prefix) or shared.splitlines().count(paragraphs[0]) != 1):
            raise ValueError(f"Missing or inconsistent protection: {prefix}")
    if "内层业务重试、并行派单共用同一个上限" not in shared:
        raise ValueError("Missing retry protection")
    core = re.sub(r"\]\(((?:assets|references)/)", lambda m: "](" + base.as_posix() + "/" + m[1], core)
    return core


def compose(profile, local=None):
    """Render portable source references and optionally append an owner's local policy."""
    if profile not in TARGETS:
        raise ValueError("Unknown target")
    local = None if profile in PUBLIC_ONLY else private_root(local)
    folder = ROOT / "instructions"
    def read(p):
        return p.read_text(encoding="utf-8-sig").strip().replace("](../", "](" + ROOT.as_posix() + "/")
    shared, specific = read(folder / "shared.md"), read(folder / (profile + ".md"))
    if profile.endswith("codex"):
        if specific.count("{{CODEX_COMMON}}") != 1:
            raise ValueError("Missing Codex fragment")
        specific = specific.replace("{{CODEX_COMMON}}", read(folder / "codex-common.md"))
    if specific.count("{{T3_CORE}}") != int(profile.startswith("t3-")):
        raise ValueError("Missing or unexpected Charter marker")
    if profile.startswith("t3-"):
        core = resident_core(shared)
        specific = specific.replace("{{T3_CORE}}", core) + "\n\n" + read(folder / "t3-common.md")
    if local:
        family = profile.rsplit("-", 1)[-1]
        for key in ("shared", family, profile):
            extra = check_location(local / "instances" / (key + ".md"))
            if extra.is_file():
                specific += "\n\n" + read(extra).replace("{{PRIVATE}}", local.as_posix())
    return tuple(s.replace("{{ROOT}}", ROOT.as_posix()) for s in (shared, specific))
