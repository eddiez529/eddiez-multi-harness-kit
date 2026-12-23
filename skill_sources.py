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
FROZEN = frozenset(k for k, spec in HOSTS.items() if spec.get("frozen"))
TARGETS = tuple(k for k in HOSTS if k not in FROZEN)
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
for slug, owner in COMMON["merged"].items():
    if owner not in COMMON["skills"] + COMMON["private"]:
        raise ValueError("Unknown merge destination")
for group in PROFILES.values():
    checked([*group, *COMMON["external"], *COMMON["private"], *COMMON["renamed"].values(), *COMMON["merged"], *COMMON["retired"]])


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


def skill_file(raw_path):
    path = Path(os.path.normpath(Path(raw_path).expanduser()))
    return path if path.name.casefold() == "skill.md" else path / "SKILL.md"


def origins(profile, local=None, cache=None):
    """Return a unique candidate root for every selected package."""
    if profile in FROZEN:
        raise ValueError("Use the original frozen snapshot")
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
            if name in COMMON["merged"]:
                raise ValueError(f"Prepare the merged private Skill and selection first: {name}")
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
LOCAL_HEADER = "## 本机补充"


def resident_core(shared):
    """Validate the instruction owners before assembling a T3 profile."""
    core = _fragment(ROOT / "instructions/t3-charter.md")
    for term in ("**Direct**", "**Team**", "**独立审查 R**", "未参与被审成果",
                 "单模型", "一名 O", "一个负责人", "稳定目标", "长期项目规则",
                 "顶层 R", "多轮复用", "参与史", "原 R"):
        if term not in core:
            raise ValueError(f"Missing resident requirement: {term}")
    for prefix in SHARED_PROTECTIONS:
        if sum(line.startswith(prefix) for line in shared.splitlines()) != 1 or prefix in core:
            raise ValueError(f"Missing or repeated protection: {prefix}")
    for term in ("内层业务重试、并行派单共用同一个上限", "无法限制内部消耗时先拆成受控单步",
                 "计划不得增设验收要求", "仅跑相关检查", "无需重问", "单次选型不改长期配置"):
        if term not in shared:
            raise ValueError(f"Missing shared instruction: {term}")
    return core.removeprefix("# T3 Work Charter").strip()


# The editor keeps only these two public drafts. Generated rules and local
# grants are added at render time, never persisted in a reusable draft.
def _fragment(path):
    return path.read_text(encoding="utf-8-sig").strip().replace("](../", "](" + ROOT.as_posix() + "/")


def instruction_drafts(profile):
    if profile not in TARGETS:
        raise ValueError("Unknown target")
    folder = ROOT / "instructions"
    shared = _fragment(folder / "shared.md")
    host = _fragment(folder / (profile + ".md"))
    if host.count("{{CODEX_COMMON}}") != int(profile.endswith("codex")):
        raise ValueError("Unexpected or missing Codex fragment")
    if profile.endswith("codex"):
        host = host.replace("{{CODEX_COMMON}}", _fragment(folder / "codex-common.md"))
    return tuple(t.replace("{{ROOT}}", ROOT.as_posix()) for t in (shared, host))


def _section(text, heading):
    boundary = "\n" + heading + "\n"
    if text.count(boundary) != 1:
        raise ValueError(f"Expected one section: {heading}")
    before, after = text.split(boundary)
    return before.strip(), heading + "\n" + after.strip()


def entry_markers(profile):
    return (f"Multi-Harness 指令开始 · {profile}", f"Multi-Harness 指令结束 · {profile}")


def compose(profile, local=None, *, drafts=None):
    """Return the public prelude and profile tail in final reading order."""
    if profile not in TARGETS:
        raise ValueError("Unknown target")
    t3 = profile.startswith("t3-")
    public = profile in PUBLIC_ONLY
    local = None if public else private_root(local)
    shared, host = instruction_drafts(profile) if drafts is None else drafts
    intro, rules = _section(shared, "## Working Default")
    rules, reading = _section(rules, "## Shared Reading")
    start, end = entry_markers(profile)
    front = [start, intro]
    if public:
        front.append("本档案只用公开套件，无私有授权段是正常状态。不得借用其他实例的授权、配置、记忆、账户或工具。意外继承或能力不足时只停相关动作并报告。")
    if t3:
        routing = _fragment(ROOT / "instructions/t3-common.md").replace("{{ROOT}}", ROOT.as_posix())
        if not all(k in routing for k in ("不得据此预筛", "已耗次数", "--mode continue", "projectId",
                                         "跳过自动选型脚本和默认候选限制", "独立审查、既有绑定和停止项")):
            raise ValueError("Incomplete dispatch safeguards")
        front.append(routing)
    front.append(rules)
    tail = []
    if t3:
        tail.extend(("# T3 Work Charter", resident_core(shared)))
    if local:
        additions = []
        keys = ["shared"] + (["t3"] if t3 else []) + [profile.rsplit("-", 1)[-1], profile]
        for key in keys:
            path = check_location(local / "instances" / (key + ".md"))
            if path.is_file():
                additions.append(_fragment(path).replace("{{PRIVATE}}", local.as_posix())
                                 .replace("{{ROOT}}", ROOT.as_posix()))
        if additions:
            tail.extend([LOCAL_HEADER, *additions])
    tail.extend((reading, host.strip(), end))
    parts = ("\n\n".join(front), "\n\n".join(tail))
    if any("{{" in part for part in parts):
        raise ValueError("Unresolved instruction template")
    return parts


def instruction_body(profile, local=None, *, drafts=None):
    return "\n\n".join(compose(profile, local, drafts=drafts))
