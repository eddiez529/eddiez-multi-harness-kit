"""Black-box and rollback checks. No live host, user config or network needed."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import publish_skills as pub
import publish_instructions as entries
import skill_sources as sources
from workbench import core


class Distribution(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.local = self.root / "owner"
        self.local.mkdir()
        self.options = dict(private={}, managed={})
        self.set_config()
        env = patch.dict(os.environ, MULTI_HARNESS_PRIVATE="", MULTI_HARNESS_EXTERNAL="")
        env.start()
        self.addCleanup(env.stop)
        self.target = self.root / "skills"
        self.key = "t3-codex"
        self.instance = core.Instance(self.key, "Codex", self.root, "AGENTS.md", "config.toml")

    def set_config(self):
        (self.local / "local.json").write_text(json.dumps(self.options))

    def fixture(self, path, text="fixture"):
        path.mkdir(parents=True)
        (path / "SKILL.md").write_text(text)
        return pub.manifest(path)

    def shared(self, *profiles):
        for scope in ("shared", "t3"):
            self.fixture_text(self.local / f"instances/{scope}.md", f"local {scope}")
        files = self.fixture(self.local / "skills/handbook")
        bundle = dict(profiles=list(profiles), skills={"handbook": {"files": files}},
                      external_profiles=[])
        self.options["shared_private"] = bundle
        self.set_config()
        return bundle

    @staticmethod
    def fixture_text(path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def apply(self, build):
        plan = build()
        with pub.publish_lock(self.target.parent):
            return pub.publish(self.target, (), plan, build) / "plan.json"

    def test_shared_selection_all_hosts_external_separate(self):
        bundle = self.shared(*sources.TARGETS)
        self.options["required_external"] = ["pdf"]
        self.set_config()
        files = self.fixture(self.local / "cache/pdf")
        self.fixture_text(self.local / "cache/verified.json",
                          json.dumps({"pdf": {"files": files, "pin": sources.LOCK["pdf"]}}))
        for key in sources.TARGETS:
            with self.subTest(key=key):
                plan = pub.profile_plan(self.target, key, self.local)
                self.assertEqual(set(plan["inventory"]), {*sources.PROFILES[key], "handbook"})
                text, _ = core.instruction_preview(key, "", self.local)
                self.assertIn("local shared", text)
                self.assertNotIn("本档案只用公开套件", text)
        bundle["external_profiles"] = [self.key]
        bundle["skills"]["handbook"]["defer"] = ["t3-dsh"]
        self.set_config()
        self.assertIn("pdf", pub.profile_plan(self.target, self.key, self.local)["changes"])
        self.assertNotIn("handbook", sources.origins("t3-dsh", self.local))
        self.assertNotIn("pdf", sources.origins("t3-claude", self.local))

    def test_selection_requires_explicit_members_and_exact_files(self):
        bundle = self.shared("t3-claude")
        self.assertNotIn("local shared", sources.instruction_body("t3-opencode", self.local))
        self.assertNotIn("handbook", sources.origins("t3-opencode", self.local))
        self.fixture_text(self.local / "skills/handbook/extra.log", "unexpected")
        with self.assertRaisesRegex(ValueError, "differ"):
            pub.profile_plan(self.target, "t3-claude", self.local)
        for name in ("mh-help", "pdf", "work-charter-t3", "workstation-toolchain", "../other"):
            bundle["skills"][name] = bundle["skills"]["handbook"]
            self.set_config()
            with self.assertRaises(ValueError):
                sources.selection("t3-claude", self.local)
            del bundle["skills"][name]
        self.set_config()
        (self.local / "instances/shared.md").unlink()
        with self.assertRaisesRegex(ValueError, "Missing required"):
            sources.instruction_body("t3-claude", self.local)

    def test_disconnect_withdraw_and_restore_after_public_update(self):
        key = "t3-claude"
        bundle = self.shared(key)
        build = lambda: pub.profile_plan(self.target, key, self.local)
        receipt = self.apply(build)
        self.assertFalse(build()["changes"])
        entry = self.root / "CLAUDE.md"
        preview = entries.execute(key, entry, self.local)
        entries.execute(key, entry, self.local, apply_plan=preview["plan_sha256"])
        with self.assertRaises(ValueError):
            entries.execute(key, entry)
        with self.assertRaises(ValueError):
            pub.profile_plan(self.target, key)
        with self.assertRaises(ValueError):
            entries.execute(key, entry, routing_only=True)
        public = "harness-ops"
        update = self.root / "upgrade"
        self.fixture(update, "new edition")
        origins = sources.origins(key, self.local)
        origins[public] = ("public", update)
        with patch.object(sources, "origins", return_value=origins):
            self.apply(build)
        bundle["profiles"] = []
        self.set_config()
        with self.assertRaises(ValueError):
            build()
        withdraw = lambda: pub.profile_plan(self.target, key, self.local, withdraw_private=True,
                                             confirmed_retirements=["handbook"])
        with patch.object(sources, "origins", return_value={k:v for k,v in origins.items() if k != "handbook"}):
            taken = self.apply(withdraw)
        self.assertEqual((self.target / public / "SKILL.md").read_text(), "new edition")
        self.assertFalse((self.target / "handbook").exists())
        with self.assertRaises(ValueError):
            pub.restore_plan(self.target, key, receipt)
        undo = lambda: pub.restore_plan(self.target, key, taken, confirmed_retirements=["handbook"])
        self.fixture(self.target / "handbook")
        with self.assertRaises(ValueError):
            undo()
        (self.target / "handbook").rename(self.root / "manual-copy")
        self.apply(undo)
        self.assertEqual(pub.manifest(self.target / "handbook"), bundle["skills"]["handbook"]["files"])
        self.assertEqual((self.target / public / "SKILL.md").read_text(), "new edition")

    def test_private_restore_does_not_require_source_or_new_selection(self):
        self.shared(self.key)
        receipt = self.apply(lambda: pub.profile_plan(self.target, self.key, self.local))
        self.local.rename(self.root / "unavailable")
        self.apply(lambda: pub.restore_plan(self.target, self.key, receipt))
        self.assertFalse((self.target / "handbook").exists())
        with self.assertRaises(ValueError):
            pub.restore_plan(self.target, self.key, receipt)

    def test_migrated_installation_rejects_legacy_configuration(self):
        self.shared(self.key)
        self.apply(lambda: pub.profile_plan(self.target, self.key, self.local))
        path = self.root / "AGENTS.md"
        preview = entries.execute(self.key, path, self.local)
        entries.execute(self.key, path, self.local, apply_plan=preview["plan_sha256"])
        before = path.read_bytes()
        self.options = {}
        self.set_config()
        (self.local / "instances").rename(self.local / "old-sources")
        with self.assertRaisesRegex(ValueError, "Missing shared selection"):
            entries.execute(self.key, path, self.local)
        self.options["private"] = {self.key: ["personal-infra-ops"]}
        self.set_config()
        with self.assertRaisesRegex(ValueError, "Missing shared selection"):
            pub.profile_plan(self.target, self.key, self.local)
        self.assertEqual(path.read_bytes(), before)

    def test_external_only_and_reselection_preserve_ownership(self):
        key = "t3-claude"
        bundle = self.shared()
        bundle["external_profiles"] = [key]
        self.options["required_external"] = ["pdf"]
        self.set_config()
        build = lambda: pub.profile_plan(self.target, key, self.local)
        with self.assertRaisesRegex(ValueError, "Required external"):
            build()
        files = self.fixture(self.local / "cache/pdf")
        self.fixture_text(self.local / "cache/verified.json",
                          json.dumps({"pdf": {"files": files, "pin": sources.LOCK["pdf"]}}))
        self.assertNotIn("local shared", sources.instruction_body(key, self.local))
        self.apply(build)
        bundle["external_profiles"] = []
        self.set_config()
        self.assertNotIn("pdf", build()["inventory"])
        self.apply(build)
        bundle["external_profiles"] = [key]
        self.set_config()
        self.assertEqual(build()["managed"]["pdf"], files)

    def test_legacy_private_merge_is_not_an_unrequested_withdrawal(self):
        old, new = "workstation-toolchain", "personal-infra-ops"
        files = self.fixture(self.target / old)
        self.fixture(self.local / "skills" / new)
        self.options["private"][self.key] = [new]
        self.set_config()
        receipt = self.root / "skill-publish-prior/plan.json"
        plan = dict(profile=self.key, target=str(self.target), ownership_schema=2,
                    inventory={old: dict(source="private")}, managed={old: files})
        self.fixture_text(receipt, json.dumps(dict(status="applied", plan=plan)))
        build = lambda: pub.profile_plan(self.target, self.key, self.local, baseline=receipt)
        self.assertEqual(build()["inventory"][old]["state"], "merge")
        installed = self.apply(build)
        self.assertFalse((self.target / old).exists())
        self.apply(lambda: pub.restore_plan(self.target, self.key, installed))
        self.assertEqual(pub.manifest(self.target / old), files)

    def test_workbench_rechecks_approved_files_before_copy(self):
        self.shared(self.key)
        with patch.dict(os.environ, MULTI_HARNESS_PRIVATE=str(self.local)):
            sim = core.Rehearsal(self.root / "simulation",
                                 core.Instance(self.key, "test", self.root / "source", "AGENTS.md", "config.toml"))
            sim.root.mkdir(parents=True)
            sim.record([])
            preview = sim.skill_plan(["handbook"])
            self.fixture_text(self.local / "skills/handbook/extra.txt", "unapproved")
            with self.assertRaisesRegex(ValueError, "differ"):
                sim.apply_skills(["handbook"], preview)
            self.assertFalse((sim.root / "skills/handbook").exists())

    def test_rehearsal_cannot_downgrade_an_already_migrated_host(self):
        for name in ("t3-codex", "t3-agy"):
            with self.subTest(name=name), patch.dict(os.environ, MULTI_HARNESS_PRIVATE=str(self.local)):
                home = self.root / name
                spec = sources.HOSTS[name]
                host = core.Instance(name, name, home, spec["entry"], spec["mcp"], spec.get("skills", "skills"))
                target = home / host.skills
                target.mkdir(parents=True)
                slug = "personal-infra-ops"
                source = self.local / "skills" / slug
                files = self.fixture(source)
                self.options = dict(shared_private=dict(profiles=[name], external_profiles=[],
                                                        skills={slug:dict(files=files)}))
                for scope in ("shared", "t3"):
                    self.fixture_text(self.local / f"instances/{scope}.md", "approved")
                self.set_config()
                build = lambda: pub.profile_plan(target, name)
                pub.publish(target, (), build(), build)
                demo = core.Rehearsal(self.root / "existing", host)
                demo.seed()
                expected = demo.skill_plan([slug])
                self.options = dict(private={name:[slug]})
                self.set_config()
                self.fixture_text(source / "extra.log", "unapproved source")
                self.fixture_text(target / slug / "extra.log", "unapproved live")
                fresh = core.Rehearsal(self.root / "fresh", host)
                for f in (fresh.seed, demo.seed, lambda: demo.skill_plan([slug]),
                          lambda: demo.apply_skills([slug], expected), build,
                          lambda: entries.prepare(name, home / spec["entry"])):
                    with self.assertRaisesRegex(ValueError, "Missing shared selection"):
                        f()
                self.assertFalse(fresh.root.exists())
                self.assertEqual(pub.manifest(demo.root / host.skills / slug), files)
                # The same legacy config is still valid on a never-migrated host.
                legacy = core.Instance(name, name, self.root / "other", host.instruction, host.mcp, host.skills)
                self.assertIn(slug, core.packages(name, host=legacy))
                source.rename(self.local / ("prior-" + name))

    def test_cli_workbench_cold_and_restore(self):
        for profile in sources.TARGETS:
            root = self.root / profile
            root.mkdir()
            target = root / "skills"
            instance = core.Instance(profile, profile, root, "entry", "mcp")
            def run(*params):
                result = subprocess.run([sys.executable, "-B", str(sources.ROOT / "publish_skills.py"),
                                         profile, str(target), *params], capture_output=True, check=True)
                return json.loads(result.stdout.splitlines()[0])
            preview = run()
            self.assertIn(preview["plan_sha256"], core.production_preview(instance))
            self.assertFalse(target.exists())
            if profile in sources.PUBLIC_ONLY:
                self.assertFalse(set(preview["inventory"]) & {"pdf", "zhihu"})
            else:
                self.assertEqual(preview["inventory"]["pdf"]["state"], "optional-missing")
            run("--apply-plan", preview["plan_sha256"])
            self.assertEqual(run()["changes"], [])
            self.assertEqual(set(p.name for p in target.iterdir()), set(sources.PROFILES[profile]))
            receipt = next(root.glob("skill-publish-*/plan.json"))
            restore = ("--restore", str(receipt))
            run(*restore, "--apply-plan", run(*restore)["plan_sha256"])
            self.assertEqual(list(target.iterdir()), [])

    @unittest.skipUnless(os.name == "nt", "Windows workbench")
    def test_workbench_compares_rendered_resident_core(self):
        with patch.dict(sys.modules, {"core": core}):
            from workbench import rule_review
        for profile in ("t3-codex", "t3-agy"):
            host = core.Instance(profile, profile, self.root, "entry.md", "mcp.json")
            entry = self.root / host.instruction
            text = core.render_instruction("", "\n\n".join(sources.compose(profile)))
            for drift in (False, True):
                data = text.replace("**独立审查 R**", "R") if drift else text
                entry.write_text(data, encoding="utf-8")
                _, findings = rule_review.collect([host])
                self.assertEqual(any(k.startswith("charter-drift:") for k in findings), drift)

    def test_open_isolation_and_rollback(self):
        for key, filename in (("t3-opencode", "AGENTS.md"), ("t3-claude", "CLAUDE.md"), ("t3-dsh", "AGENTS.md")):
            with self.subTest(profile=key):
                self.check_public_profile(key, filename)

    def check_public_profile(self, key, filename):
        (self.local / "instances").mkdir(exist_ok=True)
        for name in ("shared",key):
            (self.local / "instances" / (name+".md")).write_text("private-only")
        self.options["private"][key] = ["personal-infra-ops"]
        self.set_config()
        self.assertEqual(set(sources.origins(key,self.local)),set(sources.PROFILES[key]))
        target = self.root / filename
        plan = entries.execute(key,target,self.local)
        result = entries.execute(key,target,self.local,apply_plan=plan["plan_sha256"])
        data = target.read_text(encoding="utf-8")
        self.assertNotIn("private-only",data)
        self.assertNotIn("{{",data)
        self.assertEqual(data.count("同一验收条件连续三次"),1)
        self.assertIn("**Direct**", data)
        self.assertIn("**Team**", data)
        restore = entries.execute(key,target,restore=result["receipt"])
        entries.execute(key,target,restore=result["receipt"], apply_plan=restore["plan_sha256"])
        self.assertFalse(target.exists())

    def test_claude_preview_isolated_from_private_sources_and_other_homes(self):
        home = self.root / "claude-homes" / "sample"
        home.mkdir(parents=True)
        settings = home / "settings.json"
        settings.write_text('{"hooks": {}}')
        config = self.root / "settings.json"
        def choose(path):
            config.write_text(json.dumps({"providerInstances": {
                "claudeAgent": {"config": {"homePath": str(path)}}}}))
        with patch.object(core, "T3_HOME", self.root), patch.dict(os.environ, {
                "MULTI_HARNESS_PRIVATE": "not-valid", "MULTI_HARNESS_EXTERNAL": "not-valid"}):
            choose(self.root)
            with self.assertRaises(ValueError):
                core.claude_preview()
            choose(home)
            preview = core.claude_preview()
            self.assertIn("CLAUDE.md", preview)
            self.assertIn("work-charter-t3", preview)
            self.assertNotIn("personal-infra-ops", preview)
            self.assertEqual(list(home.iterdir()), [settings])
            self.assertEqual(settings.read_text(), '{"hooks": {}}')
            self.assertEqual(sources.PROFILES["t3-claude"], sources.PROFILES["t3-opencode"])
            with self.assertRaises(ValueError):
                entries.execute("t3-claude", home / "AGENTS.md")

    def test_incomplete_core_rejected(self):
        real = Path.read_text
        for term in ("**Team+A**", "Checkpoint", "多轮复用","同一验收条件连续三次","**独立审查 R**"):
            def missing(p, *args, **kwargs):
                body = real(p,*args,**kwargs)
                return body.replace(term,"") if p.name in {"shared.md","t3-charter.md"} else body
            with patch.object(Path,"read_text",missing), self.assertRaises(ValueError):
                sources.compose("t3-opencode")

    def test_approved_rename_and_restore(self):
        before = {}
        for old in sources.COMMON["renamed"].values():
            before[old] = self.fixture(self.target / old)
        self.fixture(self.target / "unrelated")
        self.options["managed"][self.key] = before
        self.set_config()
        build = lambda: pub.profile_plan(self.target, self.key, self.local)
        plan = build()
        receipt = pub.publish(self.target, (), plan, build) / "plan.json"
        self.assertFalse(build()["changes"])
        for new, old in sources.COMMON["renamed"].items():
            self.assertFalse((self.target / old).exists())
            self.assertTrue((self.target / new / "SKILL.md").exists())
        reverse = lambda: pub.restore_plan(self.target, self.key, receipt)
        file = self.target / "harness-ops/SKILL.md"
        data = file.read_bytes()
        file.write_text("manual")
        with self.assertRaises(ValueError):
            reverse()
        file.write_bytes(data)
        pub.publish(self.target, (), reverse(), reverse)
        self.assertEqual(before, {n:pub.manifest(self.target/n) for n in before})
        self.assertTrue((self.target / "unrelated/SKILL.md").exists())

    def test_disabled_old_name_never_becomes_enabled(self):
        old = self.target / "feishu"
        self.options["managed"][self.key] = {"feishu": self.fixture(old)}
        self.set_config()
        def disable(folder):
            return f'[[skills.config]]\npath = "{folder.as_posix()}/SKILL.md"\nenabled = false\n'
        config = self.root / "config.toml"
        config.write_text(disable(old), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "Disabled Skill"):
            pub.profile_plan(self.target, self.key, self.local)
        config.write_text(disable(old) + disable(self.target / "feishu-bot-messaging"), encoding="utf8")
        plan = pub.profile_plan(self.target, self.key, self.local)
        self.assertEqual(plan["inventory"]["feishu-bot-messaging"]["loaded"], "disabled")

    def test_refuse_unowned_changed_or_dual(self):
        old = self.target / "feishu"
        self.fixture(old)
        build = lambda: pub.profile_plan(self.target, self.key, self.local)
        with self.assertRaises(ValueError):
            build()
        self.options["managed"][self.key] = {"feishu": pub.manifest(old)}
        self.set_config()
        shutil.copytree(sources.ROOT / "skills/feishu-bot-messaging", self.target / "feishu-bot-messaging")
        with self.assertRaisesRegex(ValueError, "Both names"):
            build()

    def test_external_and_private(self):
        self.fixture(self.target / "pdf")
        self.fixture(self.local / "skills/personal-infra-ops")
        self.options["private"][self.key] = ["personal-infra-ops"]
        self.set_config()
        build = lambda: pub.profile_plan(self.target, self.key, self.local)
        without = build()
        self.assertNotIn("pdf", without["changes"])
        self.assertEqual(without["inventory"]["personal-infra-ops"]["source"], "private")
        self.options["required_external"] = ["pdf"]
        self.set_config()
        with self.assertRaisesRegex(ValueError, "Required external"):
            build()
        cache = self.local / "cache"
        approved = self.fixture(cache / "pdf")
        (cache / "verified.json").write_text(json.dumps({"pdf":dict(pin=sources.LOCK["pdf"], files=approved)}))
        self.assertEqual(build()["inventory"]["pdf"]["state"], "current")
        (cache / "pdf/SKILL.md").write_text("unknown changes")
        with self.assertRaisesRegex(ValueError, "External source changed"):
            build()

    def test_instruction_preserves_surroundings_and_restore(self):
        path = self.root / "AGENTS.md"
        original = b"\xef\xbb\xbfuser text\r\n<!-- multi-harness:begin -->\r\nold\r\n<!-- multi-harness:end -->\r\nafter"
        path.write_bytes(original)
        check = lambda **kwargs: entries.execute(self.key, path, self.local, **kwargs)
        plan = check()
        self.assertEqual(path.read_bytes(), original)
        result = check(apply_plan=plan["plan_sha256"])
        self.assertTrue(path.read_bytes().startswith(original[:13]))
        self.assertTrue(path.read_bytes().endswith(b"\r\nafter"))
        self.assertIn("三次", path.read_text("utf-8"))
        self.assertNotIn("{{", path.read_text("utf-8"))
        with self.assertRaises(ValueError):
            check(apply_plan=plan["plan_sha256"])
        receipt = result["receipt"]
        check(restore=receipt, apply_plan=check(restore=receipt)["plan_sha256"])
        self.assertEqual(path.read_bytes(), original)

    def test_rehearsal_scope_and_unreadable_mcp(self):
        (self.root / "config.toml").write_bytes(b"broken = [")
        demo = core.Rehearsal(self.root / "demo", core.Instance(self.key, "", self.root / "host", "AGENTS.md", "config.toml"))
        demo.instance.root.mkdir()
        (self.root / "config.toml").rename(demo.instance.root / "config.toml")
        demo.seed()
        with self.assertRaises(ValueError):
            demo.skill_plan(["work-charter"])
        self.assertIn("work-charter-t3", demo.skill_plan(["work-charter-t3"]))

    def test_receipt_only_from_opted_in_local_layer(self):
        agy = core.Instance("t3-agy", "", self.root, "GEMINI.md", "config.json")
        (self.root / agy.mcp).write_text("invalid")
        self.assertIsNone(core.codegraph_evidence(agy))
        records = self.local / "records"
        records.mkdir()
        payload = dict(RECEIPT="local proof", ACCEPTED="synthetic", DETAILS=["example observation"])
        (records / "codegraph.json").write_text(json.dumps(payload))
        with patch.dict(os.environ, MULTI_HARNESS_PRIVATE=str(self.local)):
            status, proof, details = core.codegraph_evidence(agy)
            self.assertIn("不可读", status)
            self.assertEqual((proof, details), ("local proof", ["example observation"]))
        app = (sources.ROOT / "workbench/app.pyw").read_text(encoding="utf8")
        import re
        self.assertIsNone(re.search(r"tests/[^ ]+[.]py:\d+|线程活动第 [0-9]+ 项", app))
        compile(app, "app.pyw", "exec")

    def test_duplicate_source_is_not_order_dependent(self):
        self.fixture(self.local / "skills/work-charter-t3")
        with self.assertRaisesRegex(ValueError, "Multiple providers"):
            sources.origins(self.key, self.local)

    def test_codegraph_single_writer_and_readonly_composition(self):
        for profile in sources.TARGETS:
            shared, specific = sources.compose(profile)
            joined = shared + "\n" + specific
            self.assertIn("单写者入口维护", shared)
            self.assertIn("只读调查、独立 R", shared)
            self.assertNotIn("Codex writes and maintains code graph indexes", joined)
            self.assertNotIn("Shell** (always works)", joined)
            self.assertNotIn("code-review-graph", joined.lower())
            if profile == "t3-agy":
                self.assertIn("IsDaemon=true", specific)
        (self.local / "instances").mkdir(parents=True)
        (self.local / "instances/shared.md").write_text("local single-writer {{ROOT}} {{PRIVATE}}", encoding="utf8")
        (self.local / "mcp").mkdir()
        (self.local / "mcp/catalog.json").write_text('["codegraph"]\n', encoding="utf8")
        for profile in sources.TARGETS:
            _, specific = sources.compose(profile, self.local)
            self.assertEqual("local single-writer" in specific, profile not in sources.PUBLIC_ONLY)
            self.assertNotIn("{{ROOT}}", specific)
            self.assertNotIn("{{PRIVATE}}", specific)
        with patch.dict(os.environ, MULTI_HARNESS_PRIVATE=str(self.local)):
            rows, unreadable = core.mcp_inventory(())
            self.assertEqual([row[0] for row in rows], ["codegraph"])
            self.assertEqual(unreadable, [])


if __name__ == "__main__":
    unittest.main()
