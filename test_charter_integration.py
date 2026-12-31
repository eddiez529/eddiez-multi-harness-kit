"""Exercise the public catalog, bounded Markdown checks and migration receipts offline."""
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import publish_instructions as entries
import publish_skills as pub
import skill_sources as sources
from scripts import mh_help, project_health, sync_layers
from workbench import core


class Isolated(unittest.TestCase):
    def setUp(self):
        sandbox = TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name).resolve()
        self.enterContext(patch.dict(os.environ, MULTI_HARNESS_PRIVATE="", MULTI_HARNESS_EXTERNAL=""))


class Help(Isolated):
    def test_offline_public_scope(self):
        data = mh_help.catalog()
        rows = data["command"]
        self.assertEqual(sum(c["primary"] for c in rows), 23)
        for path in ("docs/commands.md", "skills/work-charter-t3/references/command-index.md"):
            body = (sources.ROOT / path).read_text(encoding="utf-8")
            self.assertIn(data["revision"], body)
            for row in rows:
                self.assertIn(row["name"], body)
        def lookup(*args, expected=0):
            result = subprocess.run([sys.executable, "-I", "-B", str(sources.ROOT / "scripts/mh_help.py"),
                                     *args, "--json"], cwd=self.root, capture_output=True,
                                    env=dict(os.environ, MULTI_HARNESS_PRIVATE=str(self.root)))
            self.assertEqual(result.returncode, expected, result.stderr)
            return json.loads(result.stdout)["commands"]
        (self.root / "local.json").write_text("invalid")
        self.assertEqual(lookup("list"), rows)
        self.assertEqual(lookup("help", "额度调整")[0]["name"], "调整派单偏好")
        self.assertTrue(lookup("help", "文档管理"))
        self.assertEqual(lookup("help", "三方方案竞争")[0]["name"], "三旗舰方案竞争")
        self.assertEqual(lookup("help", "独立方案竞争")[0]["name"], "三旗舰独立方案竞争")
        for query, command, effect in [
            ("Team+A", "modes", "查询"), ("Team with Architect", "modes", "查询"),
            ("形成 Checkpoint", "checkpoint", "收尾"), ("从交接点接续", "resume", "可能接任"),
            ("工作转交", "handoff", "可能交权"),
            ("三旗舰方案竞争", "panel", "可能派发"), ("三方方案竞争", "panel", "可能派发"),
            ("三旗舰独立方案竞争", "independent", "可能派发"), ("独立方案竞争", "independent", "可能派发"),
        ]:
            with self.subTest(query=query):
                result, = lookup("help", query)
                self.assertEqual((result["id"], result["effect"]), (command, effect))
                self.assertIn(command, sync_layers.COMPOSER_DETAILS)
        self.assertNotEqual(lookup("help", "checkpoint")[0]["method"],
                            lookup("help", "从 Checkpoint 接续")[0]["method"])
        self.assertEqual(lookup("help", "unknown && mkdir effects", expected=1), [])
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["local.json"])

    def test_composer_help_follows_the_public_catalog(self):
        data = mh_help.catalog()
        text = sync_layers.composer_skill(data)
        self.assertEqual((sources.ROOT / sync_layers.COMPOSER_PATH).read_bytes(), text.encode())
        self.assertTrue(text.startswith("---\nname: mh-help\n"))
        self.assertIn(data["revision"], text)
        self.assertTrue(text.endswith("速查结束 · 本段仅供参考，不执行列举的操作。\n"))
        rows = {row["id"]: row for row in data["command"]}
        for row in rows.values():
            self.assertIn(row["name"], text)
        for key in sync_layers.COMPOSER_DETAILS:
            self.assertIn(rows[key]["summary"], text)
        rows["compare"]["name"] = "新比较名称"
        rows["compare"]["summary"] = "新说明"
        changed = sync_layers.composer_skill(data)
        self.assertIn("新比较名称　新说明", changed)
        self.assertEqual(changed.count("新比较名称"), 2)
        rows["compare"]["summary"] += "\nextra"
        with self.assertRaisesRegex(ValueError, "Multiline"):
            sync_layers.composer_skill(data)
        data["command"].remove(rows["compare"])
        with self.assertRaisesRegex(ValueError, "Missing composer command"):
            sync_layers.composer_skill(data)

    def test_default_profiles_leave_an_optional_copy_alone(self):
        for name in sources.TARGETS:
            target = self.root / name / "skills"
            path = target / "mh-help" / "SKILL.md"
            self.assertNotIn("mh-help", sources.origins(name))
            before = pub.profile_plan(target, name)
            path.parent.mkdir(parents=True)
            path.write_bytes(b"local copy")
            after = pub.profile_plan(target, name)
            self.assertEqual(set(before["changes"]), set(sources.COMMON["skills"]))
            self.assertEqual(before["changes"], after["changes"])
            self.assertNotIn("mh-help", after["managed"])
            self.assertNotIn("mh-help", after["removals"])
            self.assertEqual(path.read_bytes(), b"local copy")

    def test_collision(self):
        raw = mh_help.CATALOG.read_text(encoding="utf8")
        with patch.object(mh_help, "CATALOG", self.root / "commands.toml"):
            mh_help.CATALOG.write_text(raw.replace('id = "help"', 'id = "deliver"'), encoding="utf8")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                mh_help.catalog()


class EngineeringGuardrails(Isolated):
    package = "work-charter-t3"
    page = "references/engineering-guardrails.md"

    def check_cards(self, text):
        # The guide uses one table, a short introduction and pairs of
        # heading/list paragraphs. Check every block, including the last.
        title, table, intro, *blocks = text.removesuffix("\n").split("\n\n")
        self.assertTrue(title.startswith("# "))
        self.assertNotIn("\n", title)
        self.assertFalse(list(sync_layers.anchors(intro)))
        rows = table.split("\n")[2:]
        self.assertLessEqual(len(rows), 12, "card limit")
        self.assertEqual(len(blocks), 2 * len(rows), "unpaired block")
        ids = set()
        for row, heading, body in zip(rows, blocks[::2], blocks[1::2], strict=True):
            self.assertTrue(re.fullmatch(r"## EG-[0-9]{2}", heading), "card heading")
            key = heading[3:]
            self.assertNotIn(key, ids, "duplicate card")
            ids.add(key)
            cells = [cell.strip() for cell in row.split("|")]
            self.assertEqual(len(cells), 5)
            self.assertTrue(cells[1] and cells[3])
            self.assertEqual(cells[2], f"[{key}](#{key.lower()})")
            lines = body.split("\n")
            self.assertLessEqual(len(lines), 10, "card body limit")
            fields = set()
            for line in lines:
                self.assertTrue(line.startswith("- ") and line[2:].strip(), "invalid list item")
                label, _, value = line[2:].partition("　")
                if value.strip():
                    fields.add(label)
            self.assertTrue({"触发", "假通过", "证伪", "跳过"} <= fields, "card fields")
        self.assertTrue({f"EG-{n:02}" for n in range(1, 9)} <= ids, "missing card")

    def test_delivered_cards_and_links(self):
        path = sources.ROOT / "skills" / self.package / self.page
        self.check_cards(path.read_text(encoding="utf8"))
        sync_layers.validate_methods(mh_help.catalog())
        for profile in sources.TARGETS:
            with self.subTest(profile=profile):
                entry = sources.instruction_body(profile)
                self.assertEqual(entry.count(self.page), 1)
                plan = pub.profile_plan(self.root / profile / "skills", profile)
                self.assertEqual(plan["managed"][self.package][self.page],
                                 hashlib.sha256(path.read_bytes()).hexdigest())

    def test_card_boundaries(self):
        def guide(count, extra=0):
            rows = ["| Feature | Card | Skip |", "| --- | --- | --- |"]
            parts = []
            for n in range(1, count + 1):
                key = f"EG-{n:02}"
                rows.append(f"| change | [{key}](#{key.lower()}) | skip |")
                body = "- 触发　a\n- 假通过　b\n- 证伪　c\n- 跳过　d"
                parts.extend((f"## {key}", body + "\n- more" * (extra if n == count else 6)))
            return "\n\n".join(["# Guide", "\n".join(rows), "Intro", *parts])

        full = guide(12, 6)
        self.check_cards(full)
        for bad, reason in (
            (guide(13), "card limit"),
            (guide(12, 7), "card body limit"),
            (full.replace("- more", "- more\n- overflow", 1), "card body limit"),
            (guide(7), "missing card"),
            (full.replace("## EG-02", "## EG-01"), "duplicate card"),
            (full.replace("## EG-02", "### EG-02"), "card heading"),
            (full.replace("## EG-02", "## EG-2"), "card heading"),
            (full.replace("- 跳过　d", "- 跳过　", 1), "card fields"),
            (full + "\n\n## EG-13\n\n- extra", "unpaired block"),
            (guide(8) + "\n  ## EG-09", "invalid list item"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(AssertionError, reason):
                self.check_cards(bad)

    def test_missing_page_or_anchor_breaks_installed_links(self):
        package = self.root / "skills" / self.package
        shutil.copytree(sources.ROOT / "skills" / self.package, package)
        page = package / self.page
        with patch.object(sync_layers, "ROOT", self.root):
            sync_layers.validate_methods({"command": []})
            page.write_text(page.read_text(encoding="utf8").replace("## EG-01", "## Gone"),
                            encoding="utf8")
            with self.assertRaisesRegex(ValueError, "Broken anchor"):
                sync_layers.validate_methods({"command": []})
            page.unlink()
            with self.assertRaisesRegex(ValueError, "Broken reference"):
                sync_layers.validate_methods({"command": []})


class CharterRoutes(Isolated):
    package = sources.ROOT / "skills/work-charter-t3"
    limits = {"role-a.md": 5200, "role-o.md": 5200, "role-d.md": 5200, "role-r.md": 5600}
    unique = {
        "SKILL.md": ("role-index",),
        "references/role-d.md": ("direct-mode",),
        "references/role-r.md": ("review-rubric",),
        "references/architecture-and-chassis.md": ("north-star", "chassis", "spine"),
        "references/t3-sessions.md": ("review-handoff", "first-return"),
    }
    definitions = {
        "role-r.md": "须证明相关实际消费方按约定识别并安全处置",
        "role-a.md": "在用 1～3 句日常大白话向用户回显并获明确确认前",
        "architecture-and-chassis.md": "同一语义判断由一个权威契约定义",
        "maintain-and-recover.md": ("The summary is at most 300 Unicode code points "
                                    "including spaces and line breaks, and at most 6 non-empty logical lines."),
    }

    def setUp(self):
        super().setUp()
        self.pages = {p.relative_to(self.package).as_posix(): p.read_bytes().decode("utf8")
                      for p in self.package.rglob("*.md")}

    def check_limits(self):
        for name, limit in self.limits.items():
            self.assertLessEqual(len(self.pages["references/" + name].encode()), limit, name)

    def check_owners(self):
        wanted = {("anchor", key) for keys in self.unique.values() for key in keys}
        parsed = {path: project_health.headings(text.encode(), wanted)
                  for path, text in self.pages.items()}
        for owner, keys in self.unique.items():
            sections = parsed[owner][3]
            anchors = list(sync_layers.anchors(self.pages[owner]))
            for key in keys:
                self.assertEqual(anchors.count(key), 1, key)
                self.assertTrue(sections.get(("anchor", key)), key)
                self.assertEqual([path for path, result in parsed.items() if key in result[0]], [owner], key)
        folded = {path: "".join(text.split()) for path, text in self.pages.items()}
        for owner, phrase in self.definitions.items():
            key = "".join(phrase.split())
            self.assertEqual({path: text.count(key) for path, text in folded.items() if key in text},
                             {"references/" + owner: 1}, phrase)
        for path, text in folded.items():
            self.assertNotIn("只要消费方仍可能把错误、缺失或过期结果当作有效", text, path)

    def test_role_limits_and_single_sources(self):
        self.check_limits()
        self.check_owners()
        for name, limit in self.limits.items():
            path = "references/" + name
            with self.subTest(name=name), patch.dict(self.pages, {path: "例" + "x" * (limit - 2)}):
                with self.assertRaisesRegex(AssertionError, name):
                    self.check_limits()
        for owner, keys in self.unique.items():
            for key in keys:
                marker = f'<a id="{key}"></a>'
                self.assertIn(marker, self.pages[owner])
                for path, bad in ((owner, self.pages[owner].replace(marker, "")),
                                  ("assets/duplicate.md", marker.replace('"', "'"))):
                    with self.subTest(key=key, path=path), patch.dict(self.pages, {path: bad}):
                        with self.assertRaisesRegex(AssertionError, key):
                            self.check_owners()
        for phrase in self.definitions.values():
            with self.subTest(phrase=phrase), patch.dict(self.pages, {"assets/duplicate.md": phrase}):
                with self.assertRaisesRegex(AssertionError, re.escape(phrase)):
                    self.check_owners()

    def test_preserved_anchors_and_command_routes(self):
        required = {
            "SKILL.md": ("work-charter 日常交付 授权与交付 least-sufficient-work-arrangement "
                         "shared-protections-and-method-autonomy 长程执行 方案竞争与派发 单项请求 按当前动作继续"),
            "references/plan-and-allocation.md": ("设计与交付 design-after-stop 分期与依赖 共享设施交接 "
                                                  "stage-deltas stage-doc-check 同一次交付维护文档 覆盖前和恢复"),
            "references/t3-sessions.md": ("独立线程和子任务 为这项工作选-harness-与模型 新角色及辅助任务 "
                                           "交接时让接收方真正能开工 session-recovery"),
            "references/coordination-and-recovery.md": "check-reviewer-participation",
            "references/retrospective-and-rules.md": "主动轻重分级与暂停止损 尊重授权与一份记录跟到底",
            "references/change-rules.md": "工程防坑卡的增减",
            "references/retrospect.md": "stop-report 本地自调边界 local-read-only 停下后分别核定",
            "references/team-handoff.md": "先确认接续范围 形成-checkpoint 从-checkpoint-接续 额度调整与-d-接管",
            "references/reassessment.md": "独立比较 还原事实独立判断 执行中局部偏航质疑",
            "references/audit-and-adopt.md": "audit-or-repair build-the-responsibility-map",
            "references/project-health.md": "指令体检 项目体检",
            "references/engineering-guardrails.md": "eg-09",
        }
        for path, keys in required.items():
            ids = list(sync_layers.anchors(self.pages[path]))
            for key in keys.split():
                self.assertEqual(ids.count(key), 1, (path, key))
        commands = {c["id"]: c for c in mh_help.catalog()["command"]}
        for command, route in {
            "rules": "change-rules.md#规则融合方法", "retro": "retrospect.md#复盘方法",
            "reassess": "reassessment.md#还原事实独立判断",
            "audit": "audit-and-adopt.md#build-the-responsibility-map",
        }.items():
            self.assertIn("skills/work-charter-t3/references/" + route, commands[command].get("also", []))

    def test_explicit_upgrade_and_assessment(self):
        catalog = mh_help.catalog()
        sync_layers.validate_methods(catalog)
        page = "upgrade-and-assess.md"
        base = "skills/work-charter-t3/references/"
        for term in ("采纳新版并体检", "upgrade-assess"):
            item, = mh_help.select(catalog["command"], term)
            self.assertEqual((item["id"], item["name"]), ("upgrade-assess", "采纳新版并体检"))
            self.assertEqual(item["method"].partition("#")[0], base + page)
        ordinary, = mh_help.select(catalog["command"], "工作转交")
        self.assertEqual(ordinary["method"].partition("#")[0], base + "team-handoff.md")
        self.assertNotIn(base + page, [p.partition("#")[0] for p in ordinary.get("also", [])])

        def links(text):
            return {link for _, link in project_health.headings(text.encode())[1]}

        guide = self.pages["references/" + page]
        self.assertLessEqual(len(guide.encode()), 4800)
        actions = self.section("SKILL.md", "按当前动作继续")
        self.assertIn("references/" + page, {p.partition("#")[0] for p in links(actions)})
        self.assertIn(page, {p.partition("#")[0] for p in links(self.pages["references/team-handoff.md"])})
        targets = links(guide)
        self.assertIn("team-handoff.md#形成-checkpoint", targets)
        self.assertIn("team-handoff.md#从-checkpoint-接续", targets)
        self.assertLessEqual({"reassessment.md", "audit-and-adopt.md", "project-health.md"},
                             {p.partition("#")[0] for p in targets})

    def section(self, path, heading):
        data = self.pages[path].encode()
        key = ("title", heading)
        span = project_health.headings(data, {key})[3].get(key)
        self.assertTrue(span, (path, heading))
        return data[span["start_byte"]:span["end_byte"]].decode()

    def check_routes(self):
        skill = self.pages["SKILL.md"]
        section = self.section("SKILL.md", "按角色直达")
        rows = [line for line in section.splitlines() if line.startswith("|")][2:]
        expected = {"A": "role-a.md", "O": "role-o.md", "D": "role-d.md",
                    "R": "role-r.md", "Direct D": "role-d.md#direct-mode"}
        self.assertEqual(len(rows), len(expected))
        for row in rows:
            _, name, link, _ = row.split("|")
            role = name.strip().split("（", 1)[0].strip("`")
            self.assertIn(role, expected)
            self.assertIn(f"](references/{expected.pop(role)})", project_health.without_inline_code(link), role)
        self.assertIn("](references/coordination-and-recovery.md#check-reviewer-participation)", skill)
        for page, heading, target in (
            ("coordination-and-recovery.md", "Check Reviewer Participation", "role-r.md"),
            ("t3-sessions.md", "交接时让接收方真正能开工", "role-r.md"),
            ("t3-sessions.md", "交接时让接收方真正能开工", "role-o.md"),
        ):
            section = self.section("references/" + page, heading)
            self.assertIn(target, [link for _, link in project_health.headings(section.encode())[1]], page)
        for name in ("role-d.md", "role-o.md", "plan-and-allocation.md", "t3-sessions.md"):
            self.assertIn("](role-r.md#review-rubric)", self.pages["references/" + name], name)

    def test_role_routes(self):
        self.check_routes()
        for path, link in (("SKILL.md", "references/role-r.md"),
                           ("references/coordination-and-recovery.md", "role-r.md"),
                           ("references/t3-sessions.md", "role-o.md")):
            bad = self.pages[path].replace(f"]({link})", "](role-a.md)")
            with self.subTest(path=path), patch.dict(self.pages, {path: bad}), self.assertRaises(AssertionError):
                self.check_routes()


@unittest.skipUnless(sys.platform == "win32", "Windows workbench")
class CharterScan(Isolated):
    def test_method_versions_and_queue(self):
        with patch.dict(sys.modules, {"core": core}):
            from workbench import rule_review as review
        host = core.Instance("t3-claude", "Test", self.root / "host", "CLAUDE.md", "")
        packages = core.packages(host.name)
        for name, origin in packages.items():
            shutil.copytree(origin, host.root / host.skills / name)
        entry = core.render_instruction("", sources.instruction_body(host.name))
        (host.root / host.instruction).write_text(entry, encoding="utf8")
        # Redirect only the source package and persistent queue. Use real manifests and collection.
        source = self.root / "skills"
        package = "work-charter-t3"
        packages[package] = shutil.copytree(packages[package], source / package)
        self.enterContext(patch.object(core, "SOURCE", source))
        self.enterContext(patch.object(core, "packages", return_value=packages))
        self.enterContext(patch.object(core, "STATE", self.root / "state"))

        scenarios = {key: review.digest("scenario:" + key)[:16]
                     for key in ("team-binding", "reviewer", "compaction")}
        data = review.scan([host])
        for id_ in scenarios.values():
            review.record(id_, data["items"][id_]["version"], "checked", "baseline", True)
        data = review.read_queue()
        self.assertEqual(review.scan([host])["items"], data["items"])
        for method, expected in (
            ("role-a.md", {"team-binding"}), ("role-d.md", {"team-binding"}),
            ("role-o.md", {"team-binding", "reviewer"}), ("role-r.md", {"reviewer"}),
            ("plan-and-allocation.md", {"team-binding"}), ("engineering-guardrails.md", {"reviewer"}),
            ("change-rules.md", {"reviewer"}), ("architecture-and-chassis.md", set()),
            ("t3-sessions.md", set(scenarios)),
            ("coordination-and-recovery.md", set(scenarios)),
        ):
            with self.subTest(method=method):
                path = packages[package] / "references" / method
                before = data["items"]
                self.assertEqual({k for k, i in scenarios.items() if path.as_posix() in before[i]["paths"]},
                                 expected)
                updated = path.read_text(encoding="utf8") + "\nUpdated.\n"
                path.write_text(updated, encoding="utf8")
                review.scan([host])
                data = review.read_queue()
                current = data["items"]
                self.assertEqual({k for k, i in scenarios.items() if before[i]["version"] != current[i]["version"]},
                                 expected)
                for key, i in scenarios.items():
                    if key in expected:
                        self.assertEqual(current[i]["status"], "待复核")
                        self.assertEqual(current[i]["history"][0]["evidence"], "baseline")
                    else:
                        self.assertEqual(current[i], before[i])
                item = data["inventory"][host.name + ":" + path.as_posix()]
                self.assertEqual(item["hash"], review.digest(updated))
                change = review.digest("change:" + path.as_posix())[:16]
                pending = {row["id"]: row for row in review.pending(data)["items"]}
                self.assertEqual(pending[change]["paths"], [path.as_posix()])
                self.assertEqual(pending[change]["instances"], [host.name])


class Health(Isolated):
    def test_bounds_and_utf8(self):
        for size, count, expected in ((300, 6, True), (301, 6, False), (300, 7, False)):
            text = ("例\n" * (count - 1)).ljust(size, "例").encode()
            (self.root / "scope.md").write_bytes(b"\xff" + text + b"\xfe")
            item, = project_health.examine(self.root, "project", summaries=[("scope.md", 1, len(text)+1)])
            self.assertEqual(item["codepoints"], size)
            self.assertEqual(item["nonempty_lines"], count)
            self.assertIs(item["within_bounds"], expected)

    def test_only_selected_bytes(self):
        with patch.object(Path, "lstat", side_effect=AssertionError):
            self.assertEqual(project_health.examine(self.root, "instructions"), [])
        entry = self.root / "AGENTS.md"
        entry.write_text("[manual](elsewhere.md#old)\n[x](#unknown)\n" + "x"*17000)
        with patch.object(Path, "open", side_effect=AssertionError):
            item, = project_health.examine(self.root, "instructions", [entry.name], metadata_only=True)
            self.assertEqual(item["status"], "metadata")
        item, = project_health.examine(self.root, "instructions", [entry.name])
        self.assertEqual(item["long_lines"], [3])
        self.assertEqual(item["check_anchor_lines"], [2])
        self.assertEqual(item["unverified_links"], [1])
        for name in ("../scope.md", "missing.md", "data.json", str(entry)):
            bad, = project_health.examine(self.root, "instructions", [name])
            self.assertEqual(bad["status"], "unverified")
        with patch.object(project_health, "MAX_BYTES", 12):
            big, = project_health.examine(self.root, "project", [entry.name])
            self.assertIn("over-budget", big["reason"])

    def test_changed_selection(self):
        path = self.root / "work-charter.md"
        path.write_bytes(b"before")
        old = path.lstat()
        path.write_bytes(b"replaced")
        with self.assertRaisesRegex(ValueError, "changed"):
            project_health.read_range(path, old, 0, 3)

    def test_sections_are_bounded_and_exact(self):
        path = self.root / "guide.md"
        path.write_bytes(("# 总览\r\n<a id=\"live\"></a>\r\n\r\n## 现行 ###\r\n"
                          "正文\r\n### 子项\r\n数据\r\n## 历史\r\n尾行").encode("utf-8-sig"))
        item, current, child, last, anchor = project_health.examine(
            self.root, "project", [path.name], sections=[(path.name, t) for t in ("现行", "子项", "历史")],
            anchors=[(path.name, "live")])
        self.assertEqual(item["status"], "structure")
        self.assertEqual(current["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        for row, start, end in ((current, 4, 7), (child, 6, 7), (last, 8, 9), (anchor, 4, 7)):
            self.assertEqual((row["status"], row["start_line"], row["end_line"]),
                             ("located", start, end))
            self.assertEqual(row["sha256"], current["sha256"])
        self.assertNotIn("正文", json.dumps(current, ensure_ascii=False))
        path.write_bytes(path.read_bytes().replace("数据".encode(), "更新".encode()))
        updated = project_health.examine(self.root, "project", [path.name],
                                          sections=[(path.name, "现行")])[-1]
        self.assertNotEqual(current["sha256"], updated["sha256"])

    def test_examples_and_ambiguous_sections(self):
        f = "入口.md"
        (self.root / f).write_text(
            "`[例](other.md)` `<a id=\"ok\"></a>`\n"
            "```md\n# 相同\n<a id=\"ok\"></a>\n```\n"
            "<a id=\"ok\"></a>\n# 当前\n"
            "<a id=\"bad\"></a>\n## 重复\n<a id=\"bad\"></a>\n## 重复\n"
            "<a id=\"orphan\"></a>\n正文\n# 其他\n", encoding="utf8")
        item, found, duplicate, example, explicit, twice, orphan = project_health.examine(
            self.root, "project", [f], sections=[(f, s) for s in ("当前", "重复", "相同")],
            anchors=[(f, s) for s in ("ok", "bad", "orphan")])
        self.assertNotIn("unverified_links", item)
        self.assertEqual(found["status"], "located")
        self.assertEqual(explicit["start_line"], 7)
        for row in (duplicate, example, twice, orphan):
            self.assertEqual(row["status"], "unverified")
            self.assertNotIn("start_line", row)

    def test_section_request_does_not_grant_file_access(self):
        path = self.root / "scope.md"
        path.write_bytes(b"# Allowed\n# Hidden\n")
        selectors = [(path.name, "Hidden")]
        with patch.object(Path, "lstat", side_effect=AssertionError):
            result, = project_health.examine(self.root, "project", sections=selectors)
            self.assertEqual(result["status"], "unverified")
        with patch.object(Path, "open", side_effect=AssertionError):
            result = project_health.examine(self.root, "project", [path.name],
                                            metadata_only=True, sections=selectors)
            self.assertEqual([r["status"] for r in result], ["metadata", "unverified"])
        with patch.object(project_health, "read_range", wraps=project_health.read_range) as read:
            summary, hidden = project_health.examine(self.root, "project",
                summaries=[(path.name, 0, 9)], sections=selectors)
            self.assertEqual(summary["status"], "summary")
            self.assertEqual(hidden["status"], "unverified")
            read.assert_called_once_with(path, path.lstat(), 0, 9)
        with patch.object(project_health, "MAX_BYTES", 2):
            result = project_health.examine(self.root, "project", [path.name], sections=selectors)
            self.assertEqual([r["status"] for r in result], ["unverified", "unverified"])

    def test_section_cli(self):
        (self.root / "guide.md").write_text('<a id="s"></a>\n# 范围\n说明', encoding="utf8")
        cli = [sys.executable, "-B", project_health.__file__, "project", "--root", str(self.root),
               "--file", "guide.md", "--anchor", "guide.md", "s", "--section", "guide.md"]
        for title, code in (("范围", 0), ("旧标题", 2)):
            p = subprocess.run([*cli, title], capture_output=True)
            self.assertEqual(p.returncode, code, p.stderr)
            results = json.loads(p.stdout)["results"]
            self.assertEqual(results[-1]["start_line"], 2)
            self.assertEqual(results[1]["status"], "located" if not code else "unverified")

    def test_section_moves_and_duplicate_html_id(self):
        name = "plan.md"
        path = self.root / name
        body = "<a id='active'></a>\n## 窗口\n执行中\n### 验证\n核对\n## 历史\n"
        def locate(prefix):
            path.write_text(prefix + body, encoding="utf-8")
            return project_health.examine(self.root, "project", [name], anchors=[(name, "active")])[-1]
        before = locate("")
        after = locate("历史留版\n" * 80000)
        self.assertNotEqual(before["sha256"], after["sha256"])
        self.assertEqual((after["start_line"], after["end_line"]), (80002, 80005))
        self.assertEqual(locate('<span id="active"></span>\n')["status"], "unverified")

    def test_inline_backticks_before_fence_do_not_expose_example(self):
        path = self.root / "instructions.md"
        for fence in ("```", "````", "~~~"):
            with self.subTest(fence=fence):
                path.write_bytes((
                    "```示例```\n\n" + fence + '\n<a id="live"></a>\n'
                    "## 当前\n允许写入\n## 示例结束\n" + fence + "\n\n## 当前\n暂停写入\n"
                ).encode())
                _, heading, marker = project_health.examine(
                    self.root, "instructions", [path.name], sections=[(path.name, "当前")],
                    anchors=[(path.name, "live")])
                self.assertEqual((heading["start_line"], heading["end_line"]), (10, 11))
                self.assertEqual(marker["status"], "unverified")

    def test_only_markdown_line_endings_change_section_bounds(self):
        path = self.root / "agreement.md"
        for newline in ("\n", "\r\n", "\r"):
            for sep in ("\u2028", "\u2029", "\x85", "\v", "\f"):
                with self.subTest(newline=newline, sep=sep):
                    lines = ["## 当前", "说明" + sep + "## 历史", "暂停写入", "## 归档"]
                    path.write_bytes(newline.join(lines).encode())
                    _, current, phantom, final = project_health.examine(
                        self.root, "project", [path.name],
                        sections=[(path.name, s) for s in ("当前", "历史", "归档")])
                    self.assertEqual((current["start_line"], current["end_line"]), (1, 3))
                    self.assertEqual(phantom["status"], "unverified")
                    self.assertEqual((final["start_line"], final["end_line"]), (4, 4))

    def test_structure_line_counts(self):
        path = self.root / "counts.md"
        for raw, count in ((b"", 0), (b"\xef\xbb\xbf", 0), (b"\r", 1),
                           (b"\r\n\n\r", 3), (b"a\r\nb\rc\n", 3), (b"a\r\nb\rc", 3)):
            with self.subTest(raw=raw):
                path.write_bytes(raw)
                item, = project_health.examine(self.root, "project", [path.name])
                self.assertEqual((item["status"], item["bytes"], item["lines"]),
                                 ("structure", len(raw), count))

    def test_raw_section_ranges_and_summary_cli(self):
        path = self.root / "guide.md"
        prefix = '# 开始\r\n<a id="active"></a>\n \r'
        section = "## 现行\r\n说明\u2028# 甲\u2029# 乙\x85# 丙\v# 丁\f# 戊\n"
        child = "### 子节\r数据\r\n"
        adjacent = "## 短节\n"
        final = "# 结尾\r"
        body = prefix + section + child + adjacent
        raw = (body + final).encode("utf-8-sig")
        path.write_bytes(raw)
        cli = [sys.executable, "-B", project_health.__file__, "project", "--root", str(self.root)]
        args = ["--file", path.name, "--anchor", path.name, "active"]
        for title in ("开始", "现行", "子节", "短节", "结尾"):
            args.extend(["--section", path.name, title])
        result = subprocess.run(cli + args, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        item, first, current, nested, short, last, anchor = json.loads(result.stdout)["results"]
        self.assertEqual((item["lines"], item["bytes"]), (9, len(raw)))
        self.assertNotIn("说明".encode(), result.stdout)
        for row, start, end, expected in (
                (first, 1, 8, body), (current, 4, 7, section + child),
                (anchor, 4, 7, section + child), (nested, 6, 7, child),
                (short, 8, 8, adjacent), (last, 9, 9, final)):
            lo, hi = row["start_byte"], row["end_byte"]
            self.assertEqual((row["start_line"], row["end_line"], row["lines"]),
                             (start, end, end - start + 1))
            self.assertEqual((raw[lo:hi], row["bytes"]), (expected.encode(), hi - lo))
            self.assertEqual(row["sha256"], hashlib.sha256(raw).hexdigest())
        lo, hi = first["start_byte"], first["end_byte"]
        self.assertEqual(lo, 3)
        self.assertEqual(project_health.read_range(path, path.lstat(), lo, hi).encode(), body.encode())
        result = subprocess.run(cli + ["--summary", path.name, str(lo), str(hi)], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        summary, = json.loads(result.stdout)["results"]
        self.assertEqual((summary["status"], summary["codepoints"], summary["nonempty_lines"]),
                         ("summary", len(body), 12))

    def test_summary_logical_lines_differ_from_markdown_lines(self):
        path = self.root / "guide.md"
        for separator in ("\u2028", "\u2029", "\x85", "\v", "\f", "\x1c", "\x1d", "\x1e"):
            for count in (6, 7):
                with self.subTest(separator=separator, count=count):
                    raw = separator.join(["a"] * count).encode()
                    path.write_bytes(raw)
                    item, summary = project_health.examine(
                        self.root, "project", [path.name], [(path.name, 0, len(raw))])
                    self.assertEqual((item["lines"], summary["nonempty_lines"]), (1, count))
                    self.assertIs(summary["within_bounds"], count == 6)
                    self.assertEqual(summary["hints"], [] if count == 6 else ["shorten summary"])

    def test_last_section_uses_same_read_through_unterminated_line(self):
        path = self.root / "guide.md"
        raw = "# 范围\r\n末行".encode()
        path.write_bytes(raw)
        with patch.object(Path, "open", wraps=path.open) as opened:
            item, row = project_health.examine(self.root, "project", [path.name],
                                               sections=[(path.name, "范围")])
            self.assertEqual(opened.call_count, 1)
        self.assertEqual((item["lines"], row["lines"], row["start_byte"], row["end_byte"]),
                         (2, 2, 0, len(raw)))

    def test_unbound_anchors_have_no_range(self):
        path = self.root / "guide.md"
        path.write_bytes(b'<a id="dup"></a>\r# First\n<a id="dup"></a>\r\n# Second\n'
                         b'<a id="orphan"></a>')
        for key in ("orphan", "dup"):
            result = subprocess.run([sys.executable, "-B", project_health.__file__, "project",
                                     "--root", str(self.root), "--file", path.name,
                                     "--anchor", path.name, key], capture_output=True)
            self.assertEqual(result.returncode, 2, result.stderr)
            item, row = json.loads(result.stdout)["results"]
            self.assertEqual((item["lines"], row["status"]), (5, "unverified"))
            self.assertFalse({"start_line", "end_line", "lines", "start_byte", "end_byte", "bytes"} & row.keys())

    def test_example_templates_and_project_copy(self):
        package = sources.ROOT / "skills/work-charter-t3"
        template = (package / "assets/templates/continuity-anchor.md").read_text(encoding="utf8")
        sample = template.split("```md\n")[1].split("```")[0]
        (self.root / "AGENTS.md").write_text(sample, encoding="utf8")
        shutil.copy(sources.ROOT / "docs/MULTI-HARNESS.md", self.root)
        shutil.copy(package / "assets/work-charter.md", self.root / "WORK-CHARTER.md")
        rows = project_health.examine(self.root, "project", ["AGENTS.md"],
                                      sections=[("AGENTS.md", "项目必读"), ("AGENTS.md", "按需查阅")])
        self.assertEqual([r["status"] for r in rows], ["structure", "located", "located"])
        lines = sample.splitlines()
        for row, expected, absent in ((rows[1], "WORK-CHARTER.md", "MULTI-HARNESS.md"),
                                      (rows[2], "MULTI-HARNESS.md", "WORK-CHARTER.md")):
            span = "\n".join(lines[row["start_line"] - 1:row["end_line"]])
            self.assertIn(expected, span)
            self.assertNotIn(absent, span)
        guide = (self.root / "MULTI-HARNESS.md").read_text(encoding="utf8")
        self.assertIn("https://github.com/eddiez529/eddiez-multi-harness-kit", guide)
        for link in re.findall(r"\]\(([^)]+)\)", guide):
            self.assertTrue(link.startswith(("https://", "#")), link)
        self.assertIn("项目入口结束", sample.splitlines()[-1])


class Migrations(Isolated):
    profile = "t3-codex"
    prior = "manage-project-docs"
    receiver = "work-charter-t3"

    def setUp(self):
        super().setUp()
        self.target = self.root / "skills"

    def install(self, slug, previous=b"old"):
        path = self.target / slug
        path.mkdir(parents=True)
        (path / "SKILL.md").write_bytes(previous)
        return pub.manifest(path)

    def receipt(self, name, profile=None, applied=True):
        manifest = pub.manifest(self.target / name)
        row = dict(target=str(self.target), profile=profile or self.profile, managed={name: manifest},
                   changes={name: {"old": None, "new": manifest}} if applied else {})
        path = self.root / "skill-publish-old" / "plan.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(dict(status="applied", plan=row)))
        return path

    def test_matching_copy_does_not_convey_ownership(self):
        shutil.copytree(sources.ROOT / "skills" / self.receiver, self.target / self.receiver)
        receipt = self.receipt(self.receiver, applied=False)
        builder = lambda: pub.profile_plan(self.target, self.profile, baseline=receipt)
        first = builder()
        self.assertNotIn(self.receiver, first["managed"])
        applied = pub.publish(self.target, (), first, builder)
        again = pub.profile_plan(self.target, self.profile, baseline=applied / "plan.json")
        self.assertNotIn(self.receiver, again["managed"])
        self.assertFalse(again["changes"])
        (self.target / self.receiver / "SKILL.md").write_bytes(b"edited")
        with self.assertRaisesRegex(ValueError, "Unmanaged"):
            pub.profile_plan(self.target, self.profile, baseline=applied / "plan.json")

    def test_migration_restore_and_receipt_scope(self):
        expected = self.install(self.prior)
        baseline = self.receipt(self.prior)
        builder = lambda: pub.profile_plan(self.target, self.profile, baseline=baseline)
        first = builder()
        instance = core.Instance(self.profile, "Codex", self.root, "AGENTS.md", "config.toml")
        with patch.object(core, "profile_plan", return_value=first):
            self.assertIn(self.receiver, core.production_preview(instance))
        applied = pub.publish(self.target, (), first, builder) / "plan.json"
        self.assertFalse((self.target / self.prior).exists())
        restore = lambda: pub.restore_plan(self.target, self.profile, applied)
        undo = restore()
        raw = applied.read_bytes()
        altered = json.loads(raw)
        altered["plan"]["removals"] = {}
        applied.write_text(json.dumps(altered))
        with self.assertRaisesRegex(ValueError, "Cannot restore"):
            restore()
        applied.write_bytes(raw)
        pub.publish(self.target, (), undo, restore)
        self.assertEqual(pub.manifest(self.target / self.prior), expected)
        self.assertIsNone(pub.manifest(self.target / self.receiver))

    def test_changed_predecessor_and_disabled_path(self):
        self.install(self.prior)
        receipt = self.receipt(self.prior)
        instance = core.Instance(self.profile, "Codex", self.root, "AGENTS.md", "config.toml")
        for p in (self.target / self.prior, self.target / self.prior / "SKILL.md"):
            (self.root / "config.toml").write_text(
                '[[skills.config]]\npath = ' + json.dumps(p.as_posix()) + '\nenabled = false\n')
            self.assertIn(self.prior, core.local_skills(instance)[1])
            with self.assertRaisesRegex(ValueError, "Disabled"):
                pub.profile_plan(self.target, self.profile, baseline=receipt)
        (self.root / "config.toml").write_text("")
        (self.target / self.prior / "SKILL.md").write_bytes(b"user edits")
        with self.assertRaisesRegex(ValueError, "Unproven ownership"):
            pub.profile_plan(self.target, self.profile, baseline=receipt)


    def test_supplement_proves_only_a_matching_legacy_gap(self):
        self.install(self.prior)
        proof = self.receipt(self.prior)
        older = proof.parent.with_name("skill-publish-first") / "plan.json"
        older.parent.mkdir()
        proof.rename(older)
        baseline = self.receipt(self.prior, applied=False)
        with self.assertRaisesRegex(ValueError, "Unproven"):
            pub.profile_plan(self.target, self.profile, baseline=baseline)
        build = lambda: pub.profile_plan(self.target, self.profile, baseline=baseline,
                                         ownership_receipts=[older])
        plan = build()
        migrated = pub.publish(self.target, (), plan, build) / "plan.json"
        # Same bytes reintroduced by the user after a migration belong to the user.
        self.install(self.prior)
        with self.assertRaisesRegex(ValueError, "Unproven"):
            pub.profile_plan(self.target, self.profile, baseline=migrated, ownership_receipts=[older])
        with self.assertRaisesRegex(ValueError, "current baseline"):
            pub.profile_plan(self.target, self.profile, ownership_receipts=[older])

    def test_disabled_merge_is_checked_at_restore_and_again_under_lock(self):
        self.install(self.prior)
        receipt = self.receipt(self.prior)
        config = self.root / "config.toml"
        def disabled(name):
            path = self.target / "extra" / ".." / name
            return '[[skills.config]]\npath = ' + json.dumps(path.as_posix()) + '\nenabled = false\n'
        config.write_text(disabled(self.prior))
        instance = core.Instance(self.profile, "Codex", self.root, "AGENTS.md", "config.toml")
        self.assertIn(self.prior, core.local_skills(instance)[1])
        build = lambda: pub.profile_plan(self.target, self.profile, baseline=receipt)
        with self.assertRaisesRegex(ValueError, "Disabled"):
            build()
        both = disabled(self.prior) + disabled(self.receiver)
        config.write_text(both)
        current = pub.publish(self.target, (), build(), build) / "plan.json"
        restore = lambda: pub.restore_plan(self.target, self.profile, current)
        reverse = restore()
        config.write_text(disabled(self.receiver))
        with self.assertRaisesRegex(ValueError, "Disabled Skill configuration changed"):
            restore()
        with pub.publish_lock(self.target.parent), self.assertRaisesRegex(ValueError, "Disabled"):
            pub.publish(self.target, (), reverse, restore)
        self.assertFalse((self.target / self.prior).exists())
        config.write_text(both)
        pub.publish(self.target, (), reverse, restore)
        self.assertIn(self.prior, core.local_skills(instance)[1])

    def test_other_host_rename_and_undo_need_enablement_evidence(self):
        old = "feishu"
        profile = "t3-dsh"
        prior = self.install(old)
        baseline = self.receipt(old, profile)
        with self.assertRaisesRegex(ValueError, "Confirm host"):
            pub.profile_plan(self.target, profile, baseline=baseline)
        build = lambda: pub.profile_plan(self.target, profile, baseline=baseline,
                                         confirmed_retirements=[old])
        plan = build()
        self.assertEqual(plan["inventory"][old]["state"], "rename")
        receipt = pub.publish(self.target, (), plan, build) / "plan.json"
        with self.assertRaisesRegex(ValueError, "Confirm host"):
            pub.restore_plan(self.target, profile, receipt)
        restore = lambda: pub.restore_plan(self.target, profile, receipt, confirmed_retirements=[old])
        pub.publish(self.target, (), restore(), restore)
        self.assertEqual(pub.manifest(self.target / old), prior)

    def test_profiles_and_private_selection(self):
        self.assertEqual(len(sources.TARGETS), 5)
        for name in sources.TARGETS:
            self.assertEqual(set(sources.PROFILES[name]), set(sources.COMMON["skills"]))
        for name in sources.FROZEN:
            with self.assertRaises(ValueError):
                entries.prepare(name, self.root / sources.ENTRY_NAMES[name])
            with self.assertRaises(ValueError):
                sources.origins(name)
        old = next(k for k, v in sources.COMMON["merged"].items() if v in sources.COMMON["private"])
        (self.root / "local.json").write_text(json.dumps({"private": {self.profile: [old]}}))
        with self.assertRaisesRegex(ValueError, "merged private"):
            sources.origins(self.profile, self.root)
        for name in sources.PUBLIC_ONLY:
            self.assertEqual(list(sources.origins(name, self.root)), sources.COMMON["skills"])

    def test_other_hosts_require_explicit_enablement_check(self):
        self.install(self.prior)
        baseline = self.receipt(self.prior, profile="t3-dsh")
        with self.assertRaisesRegex(ValueError, "Confirm host"):
            pub.profile_plan(self.target, "t3-dsh", baseline=baseline)
        plan = pub.profile_plan(self.target, "t3-dsh", baseline=baseline, confirmed_retirements=[self.prior])
        self.assertEqual(plan["removals"][self.prior]["receiver"], self.receiver)


if __name__ == "__main__":
    unittest.main()
