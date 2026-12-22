"""Exercise the public catalog, bounded Markdown checks and migration receipts offline."""
import json
import os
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
from scripts import mh_help, project_health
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
        self.assertEqual(sum(c["primary"] for c in rows), 20)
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
        self.assertEqual(lookup("help", "unknown && mkdir effects", expected=1), [])
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["local.json"])

    def test_collision(self):
        raw = mh_help.CATALOG.read_text(encoding="utf8")
        with patch.object(mh_help, "CATALOG", self.root / "commands.toml"):
            mh_help.CATALOG.write_text(raw.replace('id = "help"', 'id = "deliver"'), encoding="utf8")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                mh_help.catalog()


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
