"""Local workbench scans and review queue."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import hmac
import json
import msvcrt
from pathlib import Path
import re
import secrets
import sys
from urllib.parse import unquote

import core


SCAN_SCOPE = "仅核对套件与宿主配置，不判定业务项目规则的含义或效力。"
SCENARIOS = {
    "team-binding": "核对 Direct、Team 和 Team+A 的角色绑定，区分阶段回看、局部换人与正式换模式。",
    "reviewer": "检验主导家族、混合方案、限量 Opus 与独立 R 的分工、复用和建线授权。",
    "compaction": "检验 T3 各端压缩后保留 Charter 核心并按需重读。",
}
CHARTER_METHODS = ("t3-sessions.md", "coordination-and-recovery.md")
# Other methods (including architecture-and-chassis) keep their own change items.
SCENARIO_METHODS = {
    "team-binding": ("role-a.md", "role-o.md", "role-d.md", "plan-and-allocation.md"),
    "reviewer": ("role-r.md", "role-o.md", "engineering-guardrails.md", "change-rules.md"),
    "compaction": (),
}
RECORD_COMMAND = 'python -B "{path}" record {id} --version {version} --conclusion "结论" --evidence "证据"'
RULE_LINK = re.compile(r"\]\(<?([^\s>)]+)>?\)|`((?:[A-Za-z]:/|/)[^\s`]+\.md)`", re.I)
OLD_ROUTE = re.compile(r"\x2ecodex[/\\]+reference[/\\]+[\w./\\-]+", re.I)
REPO_ROUTE = re.compile(r"(?<![\w/])references/(?:shared|codex|antigravity|t3-antigravity)/[\w.-]+\.md")


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def shared_anchors(text):
    """Shared instruction targets use simple headings or explicit HTML ids."""
    headings = re.findall(r"^#{1,6}\s+(.+)$", text, re.M)
    return {re.sub(r"[^\w -]", "", h.strip().lower()).replace(" ", "-") for h in headings} | set(
        re.findall(r"""<a\s+id=["']([^"']+)["']""", text))


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def queue_path():
    return core.STATE / "rule-review.json"


def read_queue():
    raw = core.read(queue_path())
    if raw is None:
        return {"last_success": None, "last_error": None, "inventory": {}, "items": {}}
    data = json.loads(raw)
    if data.get("version") != 1:
        raise ValueError("无法读取此版本的规则审查清单")
    return data


@contextmanager
def queue_writer():
    path = queue_path().with_suffix(".lock")
    core.clean_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise ValueError("另一项扫描或回填正在写入，请稍后重试") from exc
        try:
            yield read_queue()
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def save_queue(data):
    data["version"] = 1
    core.atomic_write(queue_path(), (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())


def mcp_fingerprint_key():
    path = core.STATE / "rule-review-mcp.key"
    key = core.read(path)
    if key is None:
        key = secrets.token_bytes(32)
        core.atomic_write(path, key)
    if len(key) != 32:
        raise ScanError("MCP 本机指纹密钥无效")
    return key


def collect(targets, *, mcp_key=None):
    inventory, findings, documents, entries = {}, {}, {}, {}
    shared_path = core.REPO / "instructions/shared.md"
    anchors = shared_anchors((core.read(shared_path) or b"").decode("utf-8-sig"))

    def observe(key, path, instance, kind, value, **evidence):
        inventory[key] = dict(path=path.as_posix(), instance=instance, kind=kind, hash=digest(value), **evidence)

    def flag(code, path, instance, title, value, detail=""):
        key = f"{code}:{path.as_posix()}:{detail}"
        item = findings.setdefault(key, dict(kind="检查发现", title=title, instances=[],
                             paths=[path.as_posix()], version=digest(value), scenario=detail))
        item["instances"] = sorted({*item["instances"], instance})

    def document(path, instance, kind, observable=True, optional=False):
        if path not in documents:
            try:
                raw = core.read(path)
                if kind == "现役指令" and raw is not None:
                    entries[path] = raw.decode("utf-8")
                documents[path] = raw.decode("utf-8-sig").replace("\r\n", "\n") if raw is not None else None
            except (OSError, ValueError) as exc:
                if not optional:
                    raise ScanError(f"无法读取 {kind} · {path}") from exc
                documents[path] = None
        text = documents[path]
        if text and kind == "指令源":
            text = text.replace("{{ROOT}}", core.REPO.as_posix())
        observe(f"{instance}:{path.as_posix()}", path, instance, kind, text,
                readable=text is not None, discovered="待核验", loaded="待核验")
        if text is None:
            flag("missing", path, instance, "文件不可读或缺失" if optional else "文件缺失", None)
        elif observable:
            for match in RULE_LINK.finditer(text):
                link, _, fragment = unquote(match[1] or match[2]).partition("#")
                if not link and fragment == "browser-interaction-preference" and kind in {"指令源", "现役指令"}:
                    link = shared_path.as_posix()
                if not link.lower().endswith(".md") or "://" in link or link.startswith(("//", "\\\\")):
                    continue
                dest = (path.parent / link).resolve()
                if not dest.is_file():
                    flag("broken", path, instance, "仓库文档链接缺失", link, link)
                elif dest == shared_path and fragment and fragment not in anchors:
                    flag("broken-anchor", path, instance, "共享指令章节缺失", text, fragment)
            if kind in {"指令源", "现役指令"}:
                for link in set(REPO_ROUTE.findall(text)):
                    if (not (core.REPO / link).is_file() and
                            (not core.sources.selection(instance).root or
                             not (core.sources.selection(instance).root / link).is_file())):
                        flag("broken", path, instance, "指令引用缺失", link, link)
            for route in set(OLD_ROUTE.findall(text)):
                flag("old-route", path, instance, "核查旧 Codex 规则路径", route, route)
        return text

    for target in targets:
        name = target.name
        if name in core.sources.FROZEN:
            continue
        source = core.REPO / "instructions"
        parts = [document(path, name, "指令源") for path in (source / "shared.md", source / f"{name}.md")]
        if name.startswith("t3-"):
            document(source / "t3-common.md", name, "指令源")
            document(source / "t3-charter.md", name, "指令源")
        if name.endswith("codex"):
            document(source / "codex-common.md", name, "指令源")
        entry = target.root / target.instruction
        text = document(entry, name, "现役指令")
        if text is not None and all(p is not None for p in parts):
            block = core.instruction_block(text)
            body = core.sources.instruction_body(name)
            if (block and core.sources.LOCAL_HEADER in block[1]
                    and not core.sources.selection(name).root):
                flag("entry-source", entry, name, "缺少本机补充源，无法比较完整入口", text)
            elif not block or block[1] != body:
                flag("entry-drift", entry, name, "现役指令与 Git 源不一致", [text, body])
            if block:
                try:
                    metrics = core.instruction_metrics(name, entries[entry])
                except ValueError as exc:
                    flag("entry-layout", entry, name, "现役指令结构不完整", text, str(exc))
                else:
                    if metrics["exceeds_observed_prefix"]:
                        flag("entry-size", entry, name, "现役入口超过宿主实测可见范围", metrics)
            if name.startswith("t3-"):
                canonical = core.SOURCE / "work-charter-t3/SKILL.md"
                document(canonical, name, "Charter 主源")
                expected = core.sources.resident_core(core.instruction_sources(target)[0])
                if not block or block[1].count(expected) != 1:
                    flag("charter-drift", entry, name, "常驻 T3 Charter 核心与主源不一致", [text, documents[canonical]],
                         SCENARIOS["team-binding"] + SCENARIOS["reviewer"])
        for group in core.reference_catalog(target):
            for path in group.values():
                document(path, name, "Reference")
        document(core.REPO / "references/INDEX.md", name, "Reference")
        for path in (core.REPO / "profiles/hosts.toml", core.REPO / "profiles/common.toml",
                     core.REPO / f"profiles/{name}.toml"):
            document(path, name, "档案", observable=False)
        if name.startswith("t3-"):
            for filename in ("policy.toml", "resolve.py", "strategy.py", "attempts.py", "catalog.py",
                             "preferences.py", "quota.py"):
                document(core.REPO / "routing" / filename, name, "路由", observable=False)

        installed = target.root / target.skills
        try:
            enabled, disabled = core.local_skills(target)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise ScanError(f"无法列出本机 Skill · {installed}") from exc
        available = core.packages(name)
        for skill in sorted(enabled | disabled | set(available)):
            candidates = (installed / skill, installed / ".system" / skill)
            folder = next((folder for folder in candidates if (folder / "SKILL.md").is_file()), candidates[0])
            document(folder / "SKILL.md", name, "Skill" if skill in enabled else "Skill（停用或缺失）",
                     observable=skill in available, optional=skill not in available)
            if skill in available:
                origin = available[skill]
                source_manifest = core.manifest(origin)
                live_manifest = core.manifest(folder)
                if live_manifest != source_manifest:
                    flag("skill-drift", folder / "SKILL.md", name, "已发布 Skill 与 Git 源不一致",
                         [live_manifest, source_manifest], origin.as_posix())
                for relative in source_manifest or {}:
                    if relative.endswith(".md"):
                        document(origin / relative, name, "Skill 主源")

        if not target.mcp:
            continue
        path = target.root / target.mcp
        try:
            services = core.servers(core.read(path) or b"", path.suffix == ".toml")
        except (ValueError, OSError) as exc:
            raise ScanError(f"无法解析 MCP 配置 · {path}") from exc
        enabled_services = sorted(k for k, v in services.items() if isinstance(v, dict) and v.get("enabled") is not False)
        command_fields = ("command", "url", "httpUrl", "serverUrl", "args")
        projected = {service: {k: services[service][k] for k in command_fields if k in services[service]}
                     for service in enabled_services}
        serialized = json.dumps(projected, ensure_ascii=False, sort_keys=True).encode()
        public_config = (hmac.digest(mcp_key, serialized, "sha256").hex() if mcp_key
                         else {name: sorted(values) for name, values in projected.items()})
        observe(f"{name}:mcp-config", path, name, "MCP 配置", public_config,
                configured=enabled_services, discovered="待核验", loaded="待核验")
        for filename in ("catalog.json", "codegraph_readonly.cjs"):
            if filename.endswith(".cjs") and "codegraph" not in enabled_services:
                continue
            origin = core.REPO / "mcp" / filename
            data = core.read(origin)
            observe(f"{name}:{origin.as_posix()}", origin, name, "MCP 主源",
                    hashlib.sha256(data).hexdigest() if data is not None else None, readable=data is not None)
            if data is None:
                flag("mcp-source", origin, name, "MCP 主源文件缺失", None)
        # AGY keeps public tool definitions locally. This is cached discovery evidence.
        cache = target.root / "antigravity-acp/mcp"
        for service in enabled_services:
            if not core.NAME.fullmatch(service):
                continue
            for schema in sorted((cache / service).glob("*.json")):
                try:
                    definition = json.loads(core.read(schema))
                except (OSError, ValueError, TypeError):
                    definition = None
                if isinstance(definition, dict) and isinstance(definition.get("name"), str):
                    tool = {k: definition[k] for k in ("name", "description", "parameters", "inputSchema") if k in definition}
                    observe(f"{name}:{schema.as_posix()}", schema, name, "MCP 工具缓存", tool,
                            tool=tool["name"], discovered="本机缓存", loaded="待核验")
                else:
                    flag("mcp-cache", schema, name, "MCP 工具缓存不可读或格式不完整", None)
    return inventory, findings


class ScanError(ValueError):
    """A scanner-generated diagnostic limited to stage and local path."""


def scan(targets=None):
    with queue_writer() as data:
        at = now()
        stage = "读取实例配置"
        try:
            targets = core.scan_instances() if targets is None else tuple(
                t for t in targets if t.name not in core.sources.FROZEN)
            if not targets:
                raise ScanError("没有可扫描的实例")
            stage = "盘点实例的指令、Reference、Skill 与 MCP"
            inventory, findings = collect(targets, mcp_key=mcp_fingerprint_key())
        except (OSError, ValueError, KeyError, TypeError) as exc:
            detail = str(exc)[:300] if isinstance(exc, ScanError) else stage
            data["last_error"] = {"time": at, "type": type(exc).__name__, "detail": detail}
            save_queue(data)
            raise ValueError(f"规则扫描失败（{type(exc).__name__}），已保留上次成功清单") from exc
        covered = {t.name for t in targets}
        data["coverage"] = {name: ("scanned" if name in covered else "not-scanned")
                            for name in core.sources.TARGETS}
        data["frozen"] = sorted(core.sources.FROZEN)
        previous = data["inventory"]
        # An omitted host is unknown, not evidence that its files or findings vanished.
        inventory.update({k: v for k,v in previous.items() if v["instance"] not in covered})
        candidates = dict(findings)
        for key, scenario in SCENARIOS.items():
            affected = sorted(t.name for t in targets if t.name.startswith("t3-"))
            if not affected:
                continue
            paths = [core.SOURCE / "work-charter-t3/SKILL.md", core.REPO / "instructions/shared.md",
                     core.REPO / "instructions/t3-charter.md", core.REPO / "instructions/t3-common.md",
                     *(core.REPO / f"instructions/{n}.md" for n in affected)]
            paths.extend(core.SOURCE / "work-charter-t3/references" / method
                         for method in CHARTER_METHODS + SCENARIO_METHODS[key])
            if key in {"team-binding", "reviewer"}:
                paths.extend([core.REPO / "references/shared/task-routing.md",
                              core.REPO / "references/shared/resource-routing.md",
                              core.REPO / "references/shared/routing-operations.md",
                              core.REPO / "routing/policy.toml", core.REPO / "routing/resolve.py"])
            if key == "compaction":
                paths.append(core.REPO / "references/t3-antigravity/context-recovery.md")
            path_strings = [path.as_posix() for path in paths]
            selected = {key: v["hash"] for key, v in inventory.items()
                        if v["path"] in path_strings and v["instance"] in affected}
            candidates["scenario:" + key] = dict(kind="待精读", title=scenario, instances=affected,
                paths=path_strings, version=digest(selected), scenario=scenario)
        if data["last_success"]:
            changed = {}
            for key in sorted(previous.keys() | inventory.keys()):
                old, new = previous.get(key), inventory.get(key)
                if old != new:
                    item = new or old
                    changed.setdefault(item["path"], set()).add(item["instance"])
            for path, affected in changed.items():
                versions = {key: item for key, item in inventory.items() if item["path"] == path}
                candidates["change:" + path] = dict(kind="待精读", title=f"核对变更 · {Path(path).name}",
                    instances=sorted(affected), paths=[path],
                    version=digest(versions), scenario="从变更原文追到同一个决策点，列出影响和验例。")
        items = data["items"]
        active_findings = set()
        for key, values in candidates.items():
            id_ = digest(key)[:16]
            old = items.get(id_)
            if values["kind"] == "检查发现":
                active_findings.add(id_)
                if old and old["status"] != "已消失":
                    unseen = set(old["instances"]) - covered
                    if unseen:
                        values["instances"] = sorted(set(values["instances"]) | unseen)
            if old and old["version"] == values["version"] and old["instances"] == values["instances"] and old["status"] != "已消失":
                continue
            history = old["history"] if old else []
            if old and old.get("result"):
                history = history + [{"version": old["version"], **old["result"]}]
            items[id_] = dict(values, id=id_, first_seen=old["first_seen"] if old else at,
                              updated_at=at, status="待复核" if history else "待处理", history=history)
        for id_, item in items.items():
            if item["kind"] == "检查发现" and set(item["instances"]) <= covered and id_ not in active_findings and item["status"] != "已消失":
                item.update(status="已消失", updated_at=at)
        data.update(last_success=at, last_error=None, inventory=inventory)
        save_queue(data)
        return data


def record(id_, version, conclusion, evidence, close):
    if not conclusion.strip() or not evidence.strip():
        raise ValueError("请填写结论和证据")
    with queue_writer() as data:
        item = data["items"].get(id_)
        if not item or item["version"] != version or item["status"] not in {"待处理", "待复核"}:
            raise ValueError("事项或来源版本已变化，请重新读取")
        if item["kind"] == "检查发现":
            if set(item["instances"]) & core.sources.FROZEN:
                raise ValueError("先完整复扫受影响实例，冻结项须按对应版本核验")
            if any(data.get("coverage", {}).get(n) != "scanned" for n in item["instances"]):
                raise ValueError("先完整复扫受影响实例")
        if item.get("result"):
            item["history"].append({"version": version, **item["result"]})
        at = now()
        item.update(status="已结项" if close else "待复核", updated_at=at,
                    result=dict(conclusion=conclusion, evidence=evidence, recorded_at=at))
        save_queue(data)


def pending(data):
    return {**{k: data[k] for k in ("last_success", "last_error")},
            "scope_note": SCAN_SCOPE, "coverage": data.get("coverage", {}), "inventory_count": len(data["inventory"]),
            "items": [v for v in data["items"].values() if v["status"] in {"待处理", "待复核"}]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("scan", "list"):
        sub.add_parser(action)
    result = sub.add_parser("record")
    result.add_argument("id")
    result.add_argument("--version", required=True)
    result.add_argument("--conclusion", required=True)
    result.add_argument("--evidence", required=True)
    result.add_argument("--close", action="store_true")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if args.action == "record":
        record(args.id, args.version, args.conclusion, args.evidence, args.close)
    else:
        print(json.dumps(pending(scan() if args.action == "scan" else read_queue()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
