"""Private-free, offline regression checks for managed hosts and generated packages."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

import publish_skills as pub
import publish_instructions as instructions
import skill_sources as src
from workbench import core
from scripts import sync_layers


class LayerDelivery(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, MULTI_HARNESS_PRIVATE="", MULTI_HARNESS_EXTERNAL=""))
        self.enterContext(patch.object(core, "HOME", self.root))
        self.enterContext(patch.object(core, "T3_HOME", self.root))
        self.enterContext(patch.object(core, "STATE", self.root/"state"))
        dsh = self.root/"dsh-homes"/"t3-dsh"
        (dsh/"agents").mkdir(parents=True)
        providers = {
            "dsh": {"driver":"acpRegistry", "config":{"source":"local"},
                    "environment":[{"name":"DSH_HOME", "value":str(dsh)},
                                   {"name":"DSH_AGENTS_HOME", "value":str(dsh/"agents")}]},
            "codex": {"config":{"homePath":str(self.root/"codex")}},
            "opencode": {"environment":[{"name":"XDG_CONFIG_HOME","value":str(self.root/"xdg")}]},
            "claudeAgent": {"config":{"homePath":str(self.root/"claude-homes"/"sample")}}}
        (self.root/"settings.json").write_text(json.dumps(dict(providerInstances=providers)))
        for path in ("xdg/opencode", "claude-homes/sample"):
            (self.root/path).mkdir(parents=True)

    def test_dsh_preview_requires_both_isolated_roots(self):
        providers = json.loads((self.root/"settings.json").read_bytes())["providerInstances"]
        provider = providers["dsh"]
        host = core.instance("t3-dsh", providers)
        self.assertEqual(host.root, self.root/"dsh-homes"/"t3-dsh")
        self.assertIn("plan_sha256", core.dsh_preview())
        self.assertEqual(src.PROFILES[host.name], src.PROFILES["t3-claude"])
        self.assertFalse((host.root/"AGENTS.md").exists())
        self.assertFalse((host.root/"skills").exists())
        env = provider["environment"]
        for entries in (env[:1], env[1:], env + [dict(env[0], name="dsh_home")],
                        [env[0], dict(env[1], value=str(self.root/".agents"))],
                        [dict(env[0], value=str(self.root/"claude-homes"/"sample")), env[1]]):
            with self.subTest(entries=entries), patch.dict(provider, environment=entries):
                with self.assertRaises(ValueError):
                    core.instance("t3-dsh", providers)

    def test_generated_layers(self):
        for path, target in sync_layers.outputs():
            with self.subTest(path=path):
                self.assertEqual((src.ROOT/path).read_bytes(),target.encode())
        for name in src.TARGETS:
            body = "\n\n".join(src.compose(name))
            self.assertNotIn("{{",body)
            self.assertIn("秘密信息和凭据仅用授权通道，不进输出、日志或 Git", body)
            self.assertEqual(body.count("同一验收条件连续三次"),1)
            self.assertEqual(body.count("完整实读项目声明的适用必读内容"), 1)
            self.assertLess(body.index("完整实读项目声明"), body.index("routing/resolve.py"))
            self.assertEqual("routing/resolve.py" in body,name.startswith("t3-"))
            self.assertEqual(body.count("## Codex-Specific"), int(name.endswith("codex")))

    def test_entry_order_and_draft_isolation(self):
        owner = self.root / "owner"
        (owner / "instances").mkdir(parents=True)
        (owner / "local.json").write_text("{}")
        for scope in ("shared", "t3", "agy", "codex"):
            (owner / f"instances/{scope}.md").write_text(f"fixture-local-{scope} " + "{{PRIVATE}}")
        first = core.instruction_sources(core.instance("t3-agy"))[0]
        self.assertNotIn("fixture-local-", first)
        for name in src.TARGETS:
            with self.subTest(name=name):
                target = core.instance(name)
                common, host = core.instruction_sources(target)
                self.assertEqual(first, common)
                self.assertNotIn("fixture-local-", host)
                raw = "用户说明\r\n"
                preview, metrics = core.instruction_preview(name, raw, owner, drafts=(first, host))
                self.assertEqual(metrics["bytes"], len(preview.encode()))
                self.assertEqual(metrics["characters"], len(preview))
                self.assertEqual(metrics["managed_bytes"], len(core.instruction_block(preview)[0].encode()))
                offsets = metrics["offsets"]
                self.assertEqual(offsets["start"], preview.encode().index(src.entry_markers(name)[0].encode()))
                self.assertTrue(preview.startswith(raw))
                self.assertNotIn("\n", preview.replace("\r\n", ""))
                self.assertEqual(core.instruction_preview(name, preview, owner)[0], preview)
                t3 = name.startswith("t3-")
                local = name not in src.PUBLIC_ONLY
                self.assertEqual("fixture-local-shared" in preview, local)
                self.assertEqual("fixture-local-t3" in preview, t3 and local)
                self.assertEqual(owner.as_posix() in preview, local)
                self.assertEqual("fixture-local-agy" in preview, name.endswith("agy"))
                self.assertEqual("fixture-local-codex" in preview, name.endswith("codex"))
                self.assertEqual("local_layer" in offsets, local)
                if t3:
                    self.assertLess(offsets["resolver"], offsets["protections"])
                    self.assertIn("t3-sessions.md", preview)
                    self.assertIn("coordination-and-recovery.md", preview)
                    self.assertLess(offsets["charter"], offsets.get("local_layer", offsets["reading"]))
                    for i in range(8):
                        self.assertLess(offsets["resolver"], offsets[f"rule_{i}"])
                        self.assertLess(offsets[f"rule_{i}"], offsets["charter"])
                else:
                    self.assertNotIn("resolver", offsets)
                    self.assertNotIn("charter", offsets)
                if local:
                    self.assertLess(offsets["local_layer"], offsets["reading"])
                    if t3:
                        self.assertLess(offsets["charter"], offsets["local_layer"])
                self.assertLess(offsets["reading"], offsets["end"])
                self.assertFalse(metrics["exceeds_observed_prefix"])
                if not local:
                    self.assertIn("无私有授权段是正常状态", preview)
                    self.assertEqual(core.instruction_preview(name, raw)[0], preview)

    def test_entry_regressions(self):
        name = "t3-agy"
        shared, host = src.instruction_drafts(name)
        text, _ = core.instruction_preview(name, "")
        for old in ("/routing/resolve.py", src.entry_markers(name)[1], src.SHARED_PROTECTIONS[5]):
            with self.subTest(old=old), self.assertRaises(ValueError):
                core.instruction_metrics(name, text.replace(old, ""))
        # A valid end line cannot compensate for grants before the protected clauses.
        with self.assertRaisesRegex(ValueError, "order"):
            core.instruction_metrics(name, text.replace("# Global Guidance", src.LOCAL_HEADER))
        with self.assertRaisesRegex(ValueError, "Unresolved"):
            core.instruction_preview(name, "", drafts=(shared, host + "{{MISSING}}"))
        nested = '{"outer":{"inner":1}}'
        example, _ = core.instruction_preview(name, "", drafts=(shared, host + "\n" + nested))
        self.assertIn(nested, example)
        with self.assertRaisesRegex(ValueError, "Public profile"):
            core.instruction_preview("t3-dsh", "", drafts=(shared, src.LOCAL_HEADER))
        # Text outside the managed block cannot supply missing clauses.
        with self.assertRaises(ValueError):
            core.instruction_metrics(name, "/routing/resolve.py\n" + text.replace("/routing/resolve.py", ""))

    def test_full_file_prefix_guard_and_restore(self):
        import publish_instructions as publish
        name = "t3-agy"
        entry = self.root/"GEMINI.md"
        threshold = src.HOSTS[name]["observed_prefix_bytes"]
        initial = ("笔记\r\n" * 1400).encode()
        entry.write_bytes(initial)
        plan, _, candidate = publish.prepare(name, entry)
        self.assertTrue(plan["metrics"]["exceeds_observed_prefix"])
        self.assertNotIn(src.entry_markers(name)[1].encode(), candidate[:threshold])
        with self.assertRaisesRegex(ValueError, "visible prefix"):
            publish.execute(name, entry, apply_plan=publish.execute(name, entry)["plan_sha256"])
        self.assertEqual(entry.read_bytes(), initial)
        self.assertFalse(list(self.root.glob("instruction-publish-*")))
        # Preserve rollback of the previous entry even if it exceeded today's budget.
        old = core.render_instruction("user note\n", "A"*29566).encode() + b"tail\n"
        entry.write_bytes(old)
        plan = publish.execute(name, entry)
        self.assertFalse(plan["metrics"]["exceeds_observed_prefix"])
        receipt = publish.execute(name, entry, apply_plan=plan["plan_sha256"])["receipt"]
        self.assertTrue(entry.read_bytes().endswith(b"tail\n"))
        reverse = publish.execute(name, entry, restore=receipt)
        publish.execute(name, entry, restore=receipt, apply_plan=reverse["plan_sha256"])
        self.assertEqual(entry.read_bytes(), old)

    @unittest.skipUnless(sys.platform == "win32", "Windows workbench")
    def test_shared_links_and_source_detection(self):
        with patch.dict(sys.modules, {"core":core}):
            from workbench import rule_review
        shared = (src.ROOT/"instructions/shared.md").read_text("utf-8")
        self.assertTrue({"authority-and-protected-effects", "shared-protections", "review-triggers",
                         "project-knowledge", "shared-reading", "browser-interaction-preference"}
                        <= rule_review.shared_anchors(shared))
        name = "t3-codex"
        host = core.instance(name)
        host.root.mkdir(parents=True)
        owner = self.root/"owner"
        (owner/"instances").mkdir(parents=True)
        (owner/"local.json").write_text("{}")
        (owner/"instances/shared.md").write_text("local")
        entry = host.root/host.instruction
        text, _ = core.instruction_preview(name, "", owner)
        entry.write_bytes(text.encode())
        def codes():
            return {key.split(":",1)[0] for key in rule_review.collect([host])[1]}
        self.assertIn("entry-source", codes())
        with patch.dict(os.environ, MULTI_HARNESS_PRIVATE=str(owner)):
            self.assertFalse({"entry-source","entry-drift","broken-anchor"} & codes())
            link = (src.ROOT/"instructions/shared.md").as_posix()
            entry.write_bytes((text + f"[bad]({link}#nonexistent)").encode())
            self.assertIn("broken-anchor", codes())

    def test_routing_only_preserves_existing_public_layout(self):
        for name in src.PUBLIC_ONLY:
            text, _ = core.instruction_preview(name, "keep local notes\r\n", None)
            source = src.ROOT.as_posix()
            legacy = text.replace(source, "previous-root").replace("须核实本机登记实例、完整型号与计费池", "原规则")
            upgraded, _ = instructions.routing_preview(name, legacy)
            self.assertEqual(instructions.routing_preview(name, upgraded)[0], upgraded)
            self.assertIn("跳过自动排序和默认候选限制，但须核实本机登记实例、完整型号与计费池", upgraded)
            self.assertNotIn("原规则", upgraded)
            self.assertNotIn("previous-root/routing/resolve.py", upgraded)
            self.assertNotIn("previous-root/references/shared/task-routing.md", upgraded)
            self.assertEqual(upgraded.split("## Working Default")[1], legacy.split("## Working Default")[1])
            self.assertIn("keep local notes", upgraded)
            with self.assertRaises(ValueError):
                instructions.routing_preview(name, legacy.replace("## T3 托管入口", "other"))
            with self.assertRaises(ValueError):
                instructions.routing_preview(name, legacy.replace("/task-routing.md", "/other.md"))
        with self.assertRaises(ValueError):
            instructions.routing_preview("t3-codex", "")

    def test_missing_named_route_protections_block_assembly(self):
        original = src._fragment
        for clause in ("须核实本机登记实例、完整型号与计费池", "未登记或涉按量计费先请示",
                       "未指定项按登记组合补齐，有歧义先问", "参数报错须修正重跑，禁借故跳过"):
            def damaged(path):
                text = original(path)
                return text.replace(clause, "") if path.name == "t3-common.md" else text
            with self.subTest(clause=clause), patch.object(src, "_fragment", damaged):
                with self.assertRaisesRegex(ValueError, "Incomplete dispatch safeguards"):
                    src.compose("t3-codex")

    def test_stale_rule_is_replaced_at_the_owner_and_not_reintroduced(self):
        old = "Old default claims to be a permanent role binding."
        for name in src.TARGETS:
            with self.subTest(profile=name):
                prior = core.render_instruction("local note", old)
                body = "\n\n".join(src.compose(name))
                now = core.render_instruction(prior, body)
                self.assertNotIn(old, now)
                self.assertIn("local note", now)
                self.assertEqual(now.count("规则不能仅凭自身声明"), 1)
                self.assertEqual("不能单独证明用户指定" in now, name.startswith("t3-"))
                self.assertEqual(core.render_instruction(now, body), now)
        for pkg in ("work-charter-t3",):
            directory = src.ROOT / "skills" / pkg
            entry = (directory / "SKILL.md").read_text("utf8")
            link = "references/coordination-and-recovery.md#check-reviewer-participation"
            self.assertIn(f"]({link})", entry)
            if pkg == "work-charter-t3":
                core_text = src.resident_core((src.ROOT / "instructions/shared.md").read_text("utf8"))
                self.assertIn(link, core_text)
            clause = (directory / link.split("#")[0]).read_text("utf8")
            self.assertIn("Check Reviewer Participation", clause)
            self.assertIn("Repetition and circular references", clause)

    def test_operator_receipt_is_separate_from_private_grants(self):
        owner = self.root/"owner"
        owner.mkdir()
        for name in src.PUBLIC_ONLY:
            root = core.instance(name).root
            target = root/"skills"
            target.mkdir()
            first = pub.profile_plan(target, name)
            package = target/"work-charter-t3"
            package.mkdir()
            (package/"SKILL.md").write_text("old")
            first["managed"]["work-charter-t3"] = pub.manifest(package)
            receipt = root/"skill-publish-example"/"plan.json"
            receipt.parent.mkdir()
            receipt.write_text(json.dumps(dict(status="applied", plan=first)))
            (owner/"local.json").write_text(json.dumps(dict(
                private={name:["personal-infra-ops"]},receipts={name:str(receipt)})))
            with self.assertRaises(ValueError):
                pub.profile_plan(target,name)
            with patch.dict(os.environ,MULTI_HARNESS_PRIVATE=str(owner)):
                result = pub.profile_plan(target,name)
                self.assertEqual(set(result["inventory"]),set(src.PROFILES[name]))
                self.assertIn(pub.digest(result), core.production_preview(core.instance(name)))
                (package/"SKILL.md").write_text("unexpected")
                with self.assertRaises(ValueError):
                    pub.profile_plan(target,name)

    @unittest.skipUnless(sys.platform == "win32","Windows workbench")
    def test_scan_all_and_detect_missing_or_stale(self):
        with patch.dict(sys.modules, {"core":core}):
            from workbench import rule_review
        hosts = [core.instance(n) for n in src.TARGETS]
        for h in hosts:
            h.root.mkdir(parents=True, exist_ok=True)
            text = core.render_instruction("", "\n\n".join(src.compose(h.name)))
            (h.root/h.instruction).write_text(text,encoding="utf8")
            for slug, folder in core.packages(h.name).items():
                shutil.copytree(folder,h.root/h.skills/slug)
        self.assertEqual({i.name for i in core.instances()}, {"t3-codex", "t3-agy"})
        self.assertEqual(len(core.scan_instances()),5)
        self.assertFalse(set(src.TARGETS) & src.FROZEN)
        first = rule_review.scan()
        self.assertIn("不判定业务项目", rule_review.pending(first)["scope_note"])
        self.assertEqual(set(first["coverage"].values()), {"scanned"})
        for h in hosts:
            self.assertEqual(h.name+":mcp-config" in first["inventory"],bool(h.mcp))
        self.assertFalse([i for i in first["items"].values() if i["kind"]=="检查发现"
                          and i["title"] in ("常驻 T3 Charter 核心与主源不一致","已发布 Skill 与 Git 源不一致")])
        host = core.instance("t3-claude")
        (host.root/host.instruction).write_text("old")
        (host.root/"skills/work-charter-t3/SKILL.md").write_text("old")
        second = rule_review.scan()
        findings = [i for i in second["items"].values() if i["kind"]=="检查发现"
                    and "t3-claude" in i["instances"]]
        self.assertTrue(any("Charter 核心" in i["title"] for i in findings))
        self.assertTrue(any("已发布 Skill" in i["title"] for i in findings))
        third = rule_review.scan(core.instances())
        self.assertEqual(third["coverage"]["t3-claude"],"not-scanned")
        self.assertFalse(any(third["items"][i["id"]]["status"]=="已消失" for i in findings))

    @unittest.skipUnless(sys.platform == "win32","Windows workbench")
    def test_partial_scan_cannot_erase_shared_finding(self):
        with patch.dict(sys.modules, {"core":core}):
            from workbench import rule_review as review
        hosts = [core.instance(n) for n in ("t3-codex","t3-claude")]
        def collect(targets, **kw):
            data = dict(kind="检查发现", instances=sorted(t.name for t in targets), paths=["file"],
                        title="common", version="v1", scenario="condition")
            return {}, {"shared": data}
        with patch.object(review, "collect", collect):
            review.scan(hosts)
            partial = review.scan(hosts[:1])
        id_ = review.digest("shared")[:16]
        self.assertIn("t3-claude",partial["items"][id_]["instances"])
        with self.assertRaises(ValueError):
            review.record(id_,"v1","fixed","local-only",True)
        with patch.object(review, "collect", return_value=({},{})):
            self.assertNotEqual(review.scan(hosts[:1])["items"][id_]["status"],"已消失")
            self.assertEqual(review.scan(hosts)["items"][id_]["status"],"已消失")


    @unittest.skipUnless(sys.platform == "win32", "Windows workbench")
    def test_frozen_findings_stay_open_after_active_rescan(self):
        with patch.dict(sys.modules, {"core": core}):
            from workbench import rule_review as review
        hosts = [core.instance(n) for n in src.TARGETS]
        data = review.read_queue()
        for key, names in (("old", ["desktop-codex"]), ("mixed", ["native-agy", "t3-agy"])):
            id_ = review.digest(key)[:16]
            data["items"][id_] = dict(id=id_, kind="检查发现", title=key, paths=["file"],
                                      instances=names, status="待处理", version="v1",
                                      first_seen="earlier", history=[], scenario="test")
        data["coverage"] = {"desktop-codex": "scanned", "native-agy": "scanned"}
        review.save_queue(data)
        shared = dict(kind="检查发现", title="mixed", instances=["t3-agy"], paths=["file"],
                      version="v1", scenario="test")
        with patch.object(review, "collect", return_value=({}, {"mixed": shared})):
            current = review.scan(hosts)
        self.assertEqual(set(current["frozen"]), src.FROZEN)
        for key in ("old", "mixed"):
            id_ = review.digest(key)[:16]
            self.assertTrue(set(current["items"][id_]["instances"]) & src.FROZEN)
            with self.assertRaisesRegex(ValueError, "先完整复扫"):
                review.record(id_, "v1", "done", "one profile", True)

    def test_outside_provider_roots_rejected_before_io(self):
        for path in [self.root.parent/"outside", self.root/".." / "outside",
                     Path(os.sep * 2 + "example.invalid/share/unapproved")]:
            providers = {"opencode":{"environment":[{"name":"XDG_CONFIG_HOME", "value":str(path)}]},
                         "codex":{"config":{"homePath":str(path)}}}
            for profile in ("t3-opencode","t3-codex"):
                with self.subTest(profile=profile,path=path), patch.object(
                        Path,"is_dir",side_effect=AssertionError("probe")), patch.object(
                        src,"check_location",side_effect=AssertionError("stat")), self.assertRaises(ValueError):
                    core.instance(profile,providers)
