"""Local configuration workbench. Writes are confined to a rehearsal directory."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import tomllib
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener


REPO = Path(os.environ.get("MULTI_HARNESS_REPO", Path(__file__).resolve().parents[1])).resolve()
HOME = Path.home()
T3_HOME = HOME / ".t3/userdata"
STATE = Path(os.environ.get("LOCALAPPDATA", HOME)) / "MultiHarnessWorkbench"
sys.path.insert(0, str(REPO))
import skill_sources as sources
from publish_skills import SOURCE, manifest, approved_manifest, current_receipt, require_selection, profile_plan, verify_native_volume, digest
from workbench.operation_receipt import Operation

BEGIN = "<!-- multi-harness:begin -->"
END = "<!-- multi-harness:end -->"
LEGACY_BEGIN = "<!-- magpie:begin · written by magpie from its Library -->"
LEGACY_END = "<!-- magpie:end -->"
MARKERS = ((BEGIN, END), (LEGACY_BEGIN, LEGACY_END))
NAME = re.compile(r"[A-Za-z0-9_-]+")
TABLE = re.compile(r"(?m)^[ \t]*\[\[?[^\r\n]+\][ \t]*(?:#.*)?$")


@dataclass(frozen=True)
class Instance:
    name: str
    title: str
    root: Path
    instruction: str
    mcp: str
    skills: str = "skills"


def instance(name: str, providers=None) -> Instance:
    if name in sources.FROZEN:
        raise ValueError("冻结实例请按原快照核对")
    spec = sources.HOSTS[name]
    layout = spec["layout"]
    if layout == "desktop":
        root = HOME / ".codex"
    elif layout == "gemini":
        root = HOME / ".gemini"
    else:
        if providers is None:
            providers = json.loads((T3_HOME / "settings.json").read_bytes())["providerInstances"]
        if layout == "antigravity":
            root = T3_HOME / "providers/antigravity" / hashlib.sha256(b"antigravity").hexdigest()
        elif layout == "dsh":
            provider = providers[layout]
            config = provider.get("config", {})
            if provider.get("driver") != "acpRegistry" or config.get("source") != "local":
                raise ValueError("Expected a local DSH ACP provider")
            root = T3_HOME / "dsh-homes" / name
            for key, expected in (("DSH_HOME", root), ("DSH_AGENTS_HOME", root / "agents")):
                values = [item.get("value") for item in provider.get("environment", [])
                          if str(item.get("name")).upper() == key]
                if len(values) != 1 or not isinstance(values[0], str) or Path(values[0]) != expected:
                    raise ValueError(f"Check the dedicated {key} for T3 DSH")
                sources.check_location(expected)
        elif layout == "opencode":
            roots = [Path(e["value"]) for e in providers[layout].get("environment", [])
                     if e["name"] == "XDG_CONFIG_HOME"]
            if len(roots) != 1:
                raise ValueError("请先核对 OpenCode 独立配置根")
            root = roots[0] / "opencode"
        elif layout in ("codex", "claudeAgent"):
            value = providers[layout]["config"]["homePath"]
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Missing dedicated home")
            root = Path(value)
            if layout == "claudeAgent" and root.parent != T3_HOME / "claude-homes":
                raise ValueError("未确认 T3 Claude Code 独立配置根")
        else:
            raise ValueError("Unknown layout")
        # Validate the lexical boundary before any filesystem or network probe.
        if (not root.is_absolute() or not root.is_relative_to(T3_HOME) or root == T3_HOME
                or ".." in root.parts or root.drive.startswith(chr(92) * 2)):
            raise ValueError("未确认 T3 独立配置根")
        sources.check_location(root)
        if layout in ('opencode', 'claudeAgent', 'dsh') and not root.is_dir():
            raise ValueError("未确认 T3 独立配置根")
    return Instance(name, spec["title"], sources.check_location(root), spec["entry"],
                    spec.get("mcp",""), spec.get("skills","skills"))


def instances() -> tuple[Instance, ...]:
    providers = json.loads((T3_HOME / "settings.json").read_bytes())["providerInstances"]
    return tuple(instance(k, providers) for k, spec in sources.HOSTS.items() if k in sources.TARGETS and spec.get("rehearsal"))


def scan_instances():
    providers = json.loads((T3_HOME / "settings.json").read_bytes())["providerInstances"]
    result = []
    for key in sources.TARGETS:
        spec = sources.HOSTS[key]
        if key.startswith("t3-") and spec["layout"] not in providers and spec["layout"] != "antigravity":
            continue
        host = instance(key, providers)
        if host.root.is_dir():
            result.append(host)
    return tuple(result)


def clean_path(path: Path) -> None:
    if not path.is_absolute() or ".." in path.parts or any(
        p.is_symlink() or p.is_junction() for p in (path, *path.parents)
    ):
        raise ValueError(f"路径必须是无重解析链接的绝对路径：{path}")


def read(path: Path) -> bytes | None:
    clean_path(path)
    return path.read_bytes() if path.exists() else None


def instruction_block(raw: str) -> re.Match | None:
    blocks = []
    for begin, end in MARKERS:
        pattern = re.escape(begin) + r"\r?\n(.*?)\r?\n" + re.escape(end)
        found = list(re.finditer(pattern, raw, re.S))
        if raw.count(begin) != len(found) or raw.count(end) != len(found):
            raise ValueError("指令区块标记不完整")
        blocks.extend(found)
    if len(blocks) > 1:
        raise ValueError("指令区块标记重复")
    return blocks[0] if blocks else None


def render_instruction(raw: str, body: str) -> str:
    previous = instruction_block(raw)
    if any(marker in body for pair in MARKERS for marker in pair):
        raise ValueError("正文不可包含托管区块标记")
    newline = "\r\n" if "\r\n" in raw else "\n"
    block = newline.join((BEGIN, body.replace("\r\n", "\n").replace("\n", newline), END)) if body else ""
    if previous:
        return raw[:previous.start()] + block + raw[previous.end():]
    return raw + (newline * 2 if raw else "") + block + newline if block else raw


def instruction_metrics(profile: str, raw: str, *, allow_local=None) -> dict:
    """Measure the full rendered file. Locate directives only inside the managed block."""
    block = instruction_block(raw)
    if not block:
        raise ValueError("Missing managed instruction block")
    body = block[1]
    start, end = sources.entry_markers(profile)
    expected = [("start", start)]
    if profile.startswith("t3-"):
        expected.append(("resolver", "/routing/resolve.py"))
    expected.append(("protections", "### Shared Protections"))
    expected.extend((f"rule_{i}", key) for i, key in enumerate(sources.SHARED_PROTECTIONS))
    if profile.startswith("t3-"):
        expected.append(("charter", "# T3 Work Charter"))
    if sources.LOCAL_HEADER in body:
        if allow_local is None:
            actual = sources.selection(profile)
            allow_local = bool(actual.root) if actual.shared or profile in sources.PUBLIC_ONLY else True
        if not allow_local:
            raise ValueError("Public profile includes local grants")
        expected.append(("local_layer", sources.LOCAL_HEADER))
    expected.extend((("reading", "## Shared Reading"), ("end", end)))
    if not body.startswith((start + "\n", start + "\r\n")):
        raise ValueError("Missing start line")
    if not body.endswith("\n" + end):
        raise ValueError("Missing end line")
    offsets = {}
    for label, keyword in expected:
        if body.count(keyword) != 1:
            raise ValueError(f"Missing or repeated instruction: {label}")
        offsets[label] = len(raw[:block.start(1) + body.index(keyword)].encode())
    # The eight shared clauses need not have any particular order among themselves.
    limits = [v for k, v in offsets.items() if k.startswith("rule_")]
    first, last = min(limits + [offsets["protections"]]), max(limits + [offsets["protections"]])
    order = [offsets.get("resolver", 0), first, last, offsets.get("charter", last),
             offsets.get("local_layer", offsets["reading"]), offsets["reading"], offsets["end"]]
    if order != sorted(order):
        raise ValueError("Check the order of protected instructions")
    size = len(raw.encode())
    observed = sources.HOSTS[profile].get("observed_prefix_bytes")
    return dict(bytes=size, characters=len(raw), managed_bytes=len(block[0].encode()),
                offsets=offsets, over_target=size > 16000, observed_prefix_bytes=observed,
                exceeds_observed_prefix=observed is not None and size > observed)


def instruction_sources(instance: Instance) -> tuple[str, str]:
    return sources.instruction_drafts(instance.name)


def instruction_preview(profile, raw, local=None, *, drafts=None):
    require_selection(profile, sources.selection(profile, local), {}, raw)
    body = sources.instruction_body(profile, local, drafts=drafts)
    rendered = render_instruction(raw, body)
    return rendered, instruction_metrics(profile, rendered, allow_local=bool(sources.selection(profile, local).root))


def host_selection(host):
    """The rehearsal is a copy, but migration history belongs to its actual host."""
    selected = sources.selection(host.name)
    current_receipt(host.root / host.skills, host.name, selected=selected)
    entry = (read(host.root / host.instruction) or b"").decode("utf-8")
    require_selection(host.name, selected, {}, entry)
    return selected


def packages(profile, *, host=None):
    selected = host_selection(host) if host else sources.selection(profile)
    paths = {}
    for name, (_, path) in sources.origins(profile, selected=selected).items():
        if name in selected.pins:
            approved_manifest(selected, name, path)
        if path is not None and (path / "SKILL.md").is_file():
            paths[name] = path
    return paths


def opencode_preview():
    return public_preview(instance("t3-opencode"))


def claude_preview():
    return public_preview(instance("t3-claude"))


def dsh_preview():
    return public_preview(instance("t3-dsh"))


def public_preview(host):
    import publish_instructions
    plan = publish_instructions.execute(host.name, host.root / host.instruction)
    return json.dumps(plan, ensure_ascii=False, indent=2) + "\n" + production_preview(host)


def production_preview(instance):
    target = instance.root / instance.skills
    clean_path(target)
    verify_native_volume(target.parent)
    plan = profile_plan(target, instance.name)
    mode = "含本机补充" if sources.selection(instance.name).root else "公开套件"
    rows = [instance.title + " · " + digest(plan), mode]
    for name, item in plan["inventory"].items():
        rows.append(f"{name}  {item['source']} → {item['actual_source']}  {item['state']}"
                    f"  必需={item['required']}  已安装={item['installed']}  加载={item['loaded']}"
                    f"  最近核验={item['last_verified'] or '无记录'}")
        rows.append(f"  版本 {item.get('pin', '—')}  来源摘要 {item['source_sha256']}"
                    f"  现役摘要 {item['installed_sha256']}")
        if item.get("retire"):
            rows.append(f"  迁出旧名 {item['retire']}")
        if item.get("receiver"):
            rows.append(f"  合入 {item['receiver']}")
    return "\n".join(rows)


def reference_catalog(instance: Instance) -> tuple[dict[str, Path], dict[str, Path]]:
    root = REPO / "references"
    shared = {path.name: path for path in sorted((root / "shared").glob("*.md"))}
    scopes = {"t3-agy": ("antigravity", "t3-antigravity"), "native-agy": ("antigravity",),
              "t3-codex": ("codex",), "desktop-codex": ("codex",)}.get(instance.name, ())
    specific = {f"{scope}/{path.name}": path for scope in scopes
                for path in sorted((root / scope).glob("*.md"))}
    return shared, specific


def servers(raw: bytes, is_toml: bool) -> dict:
    if not raw.strip():
        return {}
    doc = tomllib.loads(raw.decode("utf-8-sig")) if is_toml else json.loads(raw)
    values = doc.get("mcp_servers" if is_toml else "mcpServers", {})
    if not isinstance(values, dict):
        raise ValueError("MCP 服务表格式无效")
    return values


def local_skills(instance: Instance) -> tuple[set[str], set[str]]:
    root = instance.root / instance.skills
    paths = sorted(root.glob("*/SKILL.md"))
    disabled = set()
    if instance.mcp.endswith(".toml"):
        paths.extend((root / ".system").glob("*/SKILL.md"))
        raw = read(instance.root / instance.mcp) or b""
        config = tomllib.loads(raw.decode("utf-8-sig")).get("skills", {}).get("config", [])
        disabled = {os.path.normcase(os.path.normpath(str(sources.skill_file(item["path"]))))
                    for item in config if item.get("path") and item.get("enabled") is False}
    on, off = set(), set()
    for path in paths:
        destination = off if os.path.normcase(os.path.normpath(str(path))) in disabled else on
        destination.add(path.parent.name)
    return on, off - on


def mcp_inventory(targets: tuple[Instance, ...]) -> tuple[list[tuple], list[str]]:
    states: dict[str, dict[str, tuple[str, str]]] = {}
    unreadable = []
    for target in targets:
        try:
            entries = servers(read(target.root / target.mcp) or b"", target.mcp.endswith(".toml"))
        except (OSError, ValueError):
            unreadable.append(target.name)
            continue
        for name, entry in entries.items():
            if not isinstance(entry, dict):
                state, method = "待核验", ""
            elif entry.get("enabled") is False:
                state, method = "已停用", ""
            elif name == "codegraph" and any(
                isinstance(arg, str) and Path(arg).name.casefold() == "codegraph_readonly.cjs"
                for arg in (entry.get("args") or [])
            ):
                state, method = "已开放", "本地直启＋只读适配"
            elif entry.get("command"):
                state, method = "已开放", "本地直启"
            elif any(entry.get(key) for key in ("url", "httpUrl", "serverUrl")):
                state, method = "已开放", "远程直连"
            else:
                state, method = "待核验", "接入方式待核验"
            states.setdefault(name, {})[target.name] = state, method

    catalog = REPO / "mcp/catalog.json"
    local = sources.private_root()
    if local and (local / "mcp/catalog.json").is_file():
        catalog = sources.check_location(local / "mcp/catalog.json")
    for name in json.loads(catalog.read_bytes()):
        states.setdefault(name, {})
    rows = []
    for name, assignments in sorted(states.items(), key=lambda item: item[0].casefold()):
        exposed = [assignments.get(target.name, (
            "待核验" if target.name in unreadable else "—", ""
        ))[0] for target in targets]
        methods = {target.title: assignments[target.name][1] for target in targets
                   if target.name in assignments and assignments[target.name][1]}
        unique = set(methods.values())
        if len(unique) > 1:
            method_summary = " / ".join(f"{title}：{method}" for title, method in methods.items())
        else:
            method_summary = next(iter(unique), "目录条目，待接入评估" if not assignments else "—")
        rows.append((name, *exposed, method_summary))
    return rows, unreadable


def codegraph_evidence(instance: Instance) -> tuple[str, str, list[str]] | None:
    if instance.name != "t3-agy":
        return None
    local = sources.private_root()
    if not local or not (local / "records/codegraph.json").is_file():
        return None
    evidence = json.loads(read(local / "records/codegraph.json"))
    try:
        current = servers(read(instance.root / instance.mcp) or b"", False).get("codegraph")
    except (OSError, ValueError):
        status = "现役配置不可读，当前状态待核验"
    else:
        digest = hashlib.sha256(json.dumps(current, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        if current is None:
            status = "现役未登记，保留历史回执"
        elif digest != evidence["ACCEPTED"]:
            status = "已登记 · 配置与验收基线不同，待复验"
        else:
            status = "历史行为已验证 · 当前条目与验收基线一致"
    details = evidence.get("DETAILS", [])
    if not isinstance(details, list) or not all(isinstance(line, str) for line in details):
        raise ValueError("验收说明必须是文本列表")
    return status, evidence["RECEIPT"], details or ["本机未提供历史验收详情。"]


def string_value(value) -> str:
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list) and all(isinstance(x, str) for x in value):
        return "[" + ", ".join(map(string_value, value)) + "]"
    if isinstance(value, dict) and all(isinstance(x, str) for x in value.values()):
        return "{ " + ", ".join(f"{string_value(k)} = {string_value(v)}" for k, v in value.items()) + " }"
    raise ValueError("连接定义支持字符串、字符串列表及字符串映射")


def render_server(raw: bytes, is_toml: bool, name: str, entry: dict | None) -> bytes:
    if not NAME.fullmatch(name):
        raise ValueError("MCP 名称仅支持字母、数字、连字符和下划线")
    previous = servers(raw, is_toml)
    if previous.get(name) == entry:
        return raw
    if entry is not None and (not isinstance(entry, dict) or not isinstance(entry.get("command"), str)
                              or not entry["command"].strip()):
        raise ValueError("首版支持本机 stdio 服务，请提供 command")
    expected = dict(previous)
    if entry is None:
        expected.pop(name, None)
    else:
        expected[name] = entry
    if not is_toml:
        doc = json.loads(raw) if raw.strip() else {}
        doc["mcpServers"] = expected
        return (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode()
    source = raw.decode("utf-8")
    tables = list(TABLE.finditer(source))
    own = re.compile(r"\[mcp_servers\." + re.escape(name) + r"(?:\.[^\]]+)?\]")
    spans = [(m.start(), tables[i+1].start() if i+1 < len(tables) else len(source))
             for i, m in enumerate(tables) if own.match(m.group().strip())]
    if name in previous and not spans:
        raise ValueError("现有 TOML 为非标准表写法，无法安全定位该服务")
    new = source
    for start, end in reversed(spans):
        new = new[:start] + new[end:]
    if entry is not None:
        new += "\n" + f"[mcp_servers.{name}]\n"
        new += "".join(f"{string_value(k)} = {string_value(v)}\n" for k, v in entry.items())
    old_doc, new_doc = tomllib.loads(source), tomllib.loads(new)
    old_doc.pop("mcp_servers", None)
    new_doc.pop("mcp_servers", None)
    if old_doc != new_doc or servers(new.encode(), True) != expected:
        raise ValueError("TOML 预检发现旁带修改")
    return new.encode()


def atomic_write(path: Path, content: bytes) -> None:
    clean_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
            temp = Path(out.name)
            out.write(content)
            out.flush()
            os.fsync(out.fileno())
        temp.replace(path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


class Rehearsal:
    def __init__(self, root: Path, instance: Instance):
        self.instance = instance
        self.root = root / instance.name
        clean_path(self.root)
        if self.root.resolve().is_relative_to(instance.root.resolve()) or self.root.resolve().is_relative_to(REPO.resolve()):
            raise ValueError("演练目录与现役配置或 Git 主源重叠")

    def seed(self) -> None:
        selection = host_selection(self.instance)
        if read(self.root / "managed.json") is not None:
            return
        i = self.instance
        instruction = read(i.root / i.instruction) or b""
        # Only the known local CodeGraph service is needed for the comparison.
        # Never copy unrelated credentials or connection settings into the rehearsal.
        toml = i.mcp.endswith(".toml")
        try:
            known = servers(read(i.root / i.mcp) or b"", toml).get("codegraph")
        except (ValueError, OSError):
            known = None
        mcp = b""
        if isinstance(known, dict) and set(known) <= {"command", "args"} and known.get("command"):
            mcp = render_server(b"", toml, "codegraph", known)
        self.root.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="import-", dir=self.root.parent) as tmp:
            stage = Path(tmp) / i.name
            atomic_write(stage / i.instruction, instruction)
            atomic_write(stage / i.mcp, mcp)
            skills = stage / i.skills
            skills.mkdir(parents=True, exist_ok=True)
            installed = []
            prior = None
            for name in sources.origins(i.name, selected=selection):
                live = i.root / i.skills / name
                clean_path(live)
                files = manifest(live)
                if files is not None:
                    if name in selection.pins and files != selection.pins[name]:
                        # An older installed version may only be copied if the
                        # active receipt still proves ownership of these bytes.
                        if prior is None:
                            prior = profile_plan(live.parent, i.name)
                        if prior["changes"].get(name, {}).get("old") != files:
                            raise ValueError(f"Unknown installed private copy: {name}")
                    shutil.copytree(live, skills / name)
                    if manifest(skills / name) != files:
                        raise ValueError(f"安装内容已变化：{name}")
                    installed.append(name)
            atomic_write(stage / "managed.json", json.dumps(sorted(installed)).encode())
            stage.rename(self.root)

    def record(self, names: list[str]) -> None:
        atomic_write(self.root / "managed.json", json.dumps(sorted(names)).encode())

    def installed(self) -> list[str]:
        return json.loads((self.root / "managed.json").read_bytes())

    def skill_plan(self, selected: list[str]) -> dict:
        plan = {}
        clean_path(self.root / self.instance.skills)
        owned = set(self.installed())
        choices = packages(self.instance.name, host=self.instance)
        if set(selected) - choices.keys():
            raise ValueError("当前目标没有这些可用来源，请取消旧项或核实配置")

        for name in sorted(owned | set(selected)):
            if not NAME.fullmatch(name):
                raise ValueError("Skill 名称无效")
            target = self.root / self.instance.skills / name
            before = manifest(target)
            after = manifest(choices[name]) if name in selected else None
            if name in selected and (after is None or "SKILL.md" not in after):
                raise ValueError(f"源码缺少 SKILL.md：{name}")
            if name not in owned and before is not None:
                raise ValueError(f"同名目录已存在且未纳管：{name}")
            if before != after:
                plan[name] = before, after
        return plan

    def apply_skills(self, selected: list[str], plan: dict) -> Path | None:
        if self.skill_plan(selected) != plan:
            raise ValueError("内容已变化，请重新预览")
        if not plan:
            return None
        base = self.root / self.instance.skills
        operation = Operation(self.root, "rehearse-skills", base)
        backup = Path(tempfile.mkdtemp(prefix="skills-", dir=self.root))
        operation.event("reserve-rollback", backup)
        touched = []
        try:
            for name, (before, after) in plan.items():
                target = base / name
                staged = backup / ("new-" + name)
                if after is not None:
                    shutil.copytree(packages(self.instance.name, host=self.instance)[name], staged)
                    operation.event("stage", staged)
                    if manifest(staged) != after:
                        raise ValueError(f"源码已变化：{name}")
                if manifest(target) != before:
                    raise ValueError(f"目标已变化：{name}")
                if before is not None:
                    target.rename(backup / name)
                touched.append(name)
                if before is not None:
                    operation.event("backup", backup / name)
                if after is not None:
                    staged.rename(target)
                    operation.event("install", target)
            self.record(selected)
        except Exception:
            for name in reversed(touched):
                target = base / name
                if target.exists():
                    target.rename(backup / ("failed-" + name))
                if (backup / name).exists():
                    (backup / name).rename(target)
            raise
        try:
            operation.event("keep-rollback", backup, final=True)
        except (OSError, ValueError) as error:
            raise RuntimeError(f"演练已应用，回执待对账，请核实 {backup}") from error
        return backup


def read_source(value: str, kind: str = "Skill") -> tuple[str, list[str]]:
    entry = "SKILL.md" if kind == "Skill" else "README.md"
    uri = urlsplit(value)
    if uri.scheme in {"https", "http"}:
        if uri.scheme != "https" or uri.username or uri.password:
            raise ValueError("请使用不含凭据的 HTTPS 源码地址")
        parts = uri.path.strip("/").split("/")
        if uri.hostname == "github.com" and len(parts) >= 2:
            owner, repo = parts[:2]
            if len(parts) == 2:
                value = f"https://api.github.com/repos/{owner}/{repo}/contents/{entry}"
            elif len(parts) >= 4 and parts[2] in {"tree", "blob"}:
                ref, *path = parts[3:]
                if parts[2] == "tree":
                    path.append(entry)
                value = f"https://raw.githubusercontent.com/{owner}/{repo}/{ref}/" + "/".join(path)
        class HTTPSRedirects(HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                url = urlsplit(newurl)
                if url.scheme != "https" or url.username or url.password:
                    raise ValueError("远程来源重定向到不支持的地址")
                return super().redirect_request(req, fp, code, msg, headers, newurl)

        with build_opener(HTTPSRedirects()).open(value, timeout=10) as response:
            body = response.read(256_001)
        if len(body) > 256_000:
            raise ValueError("源码入口超过读取上限")
        if value.startswith("https://api.github.com/"):
            import base64
            body = base64.b64decode(json.loads(body)["content"])
        content = body.decode("utf-8-sig")
        if kind == "Skill" and not content.startswith("---"):
            raise ValueError("URL 未返回 Skill 正文，请提供 SKILL.md 或仓库子目录")
        if re.match(r"(?i)\s*(?:<!doctype html|<html)", content):
            raise ValueError("请提供源码、README 原文或 GitHub 仓库地址")
        references = re.findall(r"\]\(((?!https?://|#)[^)]+)\)", content)
        return content, sorted(set(references))
    path = Path(value).expanduser().resolve(strict=True)
    if kind == "Skill" and path.is_file() and path.name.casefold() != "skill.md":
        raise ValueError("请选择 Skill 文件夹或 SKILL.md")
    folder = path if path.is_dir() else path.parent
    source = folder / entry if path.is_dir() else path
    if kind == "MCP" and path.is_dir() and not source.is_file():
        raise ValueError("目录缺少 README.md，请选择具体源码或清单")
    if source.stat().st_size > 256_000:
        raise ValueError("源码入口超过读取上限")
    content = source.read_text(encoding="utf-8-sig")
    files = []
    for root, directories, names in folder.walk():
        directories[:] = sorted(n for n in directories if not n.startswith(".")
                                and not (root / n).is_junction())
        files.extend((root / n).relative_to(folder).as_posix() for n in sorted(names)
                     if not (root / n).is_symlink())
        if len(files) >= 150:
            break
    return content, files[:150]
