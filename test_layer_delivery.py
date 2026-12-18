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
            self.assertEqual(body.count("同一验收条件连续三次"),1)
            self.assertEqual("routing/resolve.py" in body,name.startswith("t3-"))
            self.assertEqual(body.count("## Codex-Specific"), int(name.endswith("codex")))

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
        for pkg in ("work-charter", "work-charter-t3"):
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
        self.assertEqual(len(core.instances()),3)
        self.assertEqual(len(core.scan_instances()),7)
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
