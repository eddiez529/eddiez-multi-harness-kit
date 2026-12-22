"""Run with python -B -m unittest workbench.test_inventory."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from workbench import core, inventory as inv


class InventoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.state = self.base / "history"
        self.root = self.base / "source"
        self.root.mkdir()
        self.source = {"kind": "directory", "path": str(self.root), "declared": ["expected"]}
        self.config = {"schema": 1, "scope": "fixture", "identity": "host-user",
                       "sources": {"one": self.source}}

    def scan(self):
        return inv.persist(self.config, self.state)["sources"]["one"]

    def test_existing_unregistered_and_identity(self):
        item = self.root / "unexpected"
        item.write_bytes(b"a")
        one = self.scan()
        self.assertEqual(one["observation"]["unregistered"], ["unexpected"])
        self.assertEqual(one["observation"]["unconfirmed"], ["expected"])
        self.assertEqual(self.scan()["item"], one["item"])
        self.assertEqual(len(list(self.state.glob("observation-*.json"))), 1)
        item.rename(self.root / "renamed")
        item.write_bytes(b"bb")
        two = self.scan()
        self.assertNotEqual(one["item"], two["item"])
        self.assertEqual(two["changed"], ["unexpected"])
        self.assertEqual(two["added"], ["renamed"])
        item.unlink()
        self.assertEqual(self.scan()["unseen"], ["unexpected"])

    def test_out_of_order_and_failed_read_keep_last_success(self):
        self.source["observed_at"] = "2025-03-01T01:00:00+00:00"
        (self.root / "expected").mkdir()
        one = self.scan()
        (self.root / "expected").rmdir()
        self.source["observed_at"] = "2025-02-28T00:00:00+00:00"
        late = self.scan()
        self.assertEqual(late["last_success"], one["observed_at"])
        self.assertNotIn("unseen", late)
        self.source.pop("observed_at")
        with patch.object(inv, "observe", side_effect=PermissionError):
            self.assertEqual(self.scan()["reason"], "access-denied")
        self.assertEqual(self.scan()["unseen"], ["expected"])

    def test_scope_reduction_and_missing_root_are_not_disappearance(self):
        (self.root / "expected").mkdir()
        self.scan()
        self.source["exclude"] = ["expected"]
        change = self.scan()
        self.assertEqual(change["status"], "baseline")
        self.assertNotIn("unseen", change)
        self.root.rename(self.base / "other")
        self.assertEqual(self.scan()["status"], "unknown")
        self.root.mkdir()
        self.assertEqual(self.scan()["status"], "identity-changed")

    def test_no_recursion_and_no_link_reads(self):
        real = self.root / "real"
        real.mkdir()
        (real / "hidden").touch()
        self.assertNotIn("hidden", str(self.scan()))
        try:
            (self.root / "alias").symlink_to(real, target_is_directory=True)
        except OSError:
            self.skipTest("Link creation unavailable")
        observed = self.scan()
        self.assertEqual(observed["status"], "unknown")
        self.assertIn("alias", observed["observation"]["gaps"])
        with self.assertRaises(ValueError):
            inv.content(self.root / "alias" / "hidden")

    def test_windows_offline_and_reparse_flags_are_exclusions(self):
        info = self.root.stat()
        for flags in (0x400, 0x1000, 0x40000, 0x400000):
            fake = type("Flags", (), {"st_mode": info.st_mode, "st_file_attributes": flags})
            with patch.object(Path, "lstat", return_value=fake), self.assertRaises(ValueError):
                inv.safe(self.root)

    def test_git_is_opt_in_and_failure_remains_unknown(self):
        (self.root / ".git").mkdir()
        self.source.update(kind="project")
        with patch.object(inv, "repository", side_effect=PermissionError) as read:
            self.scan()
            read.assert_not_called()
            self.source["include_git"] = True
            row = self.scan()
            self.assertEqual(row["status"], "unknown")
            self.assertEqual(row["observation"]["gaps"]["git"], "access-denied")

    def test_state_lock_scope_and_budget(self):
        self.config["history_limit"] = 1
        self.scan()
        index = self.state / "inventory-index.json"
        before = index.read_bytes()
        (self.root / "extra").mkdir()
        self.assertIn("not_saved", inv.persist(self.config, self.state))
        with inv.writer(self.state), self.assertRaises(FileExistsError):
            self.scan()
        self.config["identity"] = "other"
        with self.assertRaises(ValueError):
            self.scan()
        self.assertEqual(before, index.read_bytes())
        with self.assertRaises(ValueError):
            inv.persist(self.config, self.root / "state")
        self.assertFalse((self.root / "state").exists())

    def test_inspect_limits_and_retention(self):
        launcher = self.base / "start"
        launcher.write_text("run /tools/example --private-value", encoding="utf8")
        self.config["sources"]["start"] = dict(kind="references", path=str(launcher),
                                               terms={"one": "/tools/example"})
        report, _ = inv.run(self.config)
        self.assertEqual(report["reference_hints"], {"one": ["start"]})
        self.assertNotIn("private-value", str(report))
        self.config["retain"] = {"one": {"decision": "original", "versions":
                                  {k: r["version"] for k, r in report["sources"].items()}}}
        self.assertEqual(inv.run(self.config)[0]["sources"]["one"]["retention"], "retain")
        self.assertEqual(inv.run(self.config, thorough=True)[0]["sources"]["one"]["retention"], "recheck")
        with patch.object(inv, "observe", wraps=inv.observe) as probe:
            limited, _ = inv.run(self.config, ["one"])
            probe.assert_called_once_with(self.source)
            self.assertEqual(limited["sources"]["one"]["retention"], "recheck")
        launcher.write_text("changed", encoding="utf8")
        self.assertEqual(inv.run(self.config)[0]["sources"]["one"]["retention"], "recheck")

    def test_receipts_and_predecessors(self):
        self.source.update(kind="receipts", baselines=["skill-publish-current"])
        for key, old, new in [("previous", "a", "b"), ("current", "b", "c"),
                              ("other", "f", "g"), ("legacy", "x", "a")]:
            folder = self.root / ("skill-publish-" + key)
            folder.mkdir()
            plan = dict(target=str(self.root / "skills"), changes={"demo": dict(old=old, new=new)})
            doc = plan if key == "legacy" else dict(plan=plan, status="applied")
            (folder / "plan.json").write_text(json.dumps(doc), encoding="utf8")
        row = self.scan()
        self.assertEqual(row["possible_recovery_chain"], ["skill-publish-current",
                         "skill-publish-legacy", "skill-publish-previous"])
        self.assertEqual(row["observation"]["unknown_status"], ["skill-publish-legacy"])
        (self.root / "skill-publish-current" / "plan.json").write_text("{}")
        self.assertIn("skill-publish-current", self.scan()["observation"]["gaps"])

    def test_stateless_decisions_follow_scope_identity_and_new_consumers(self):
        version = inv.run(self.config)[0]["sources"]["one"]["version"]
        self.config["retain"] = {"one": dict(decision="keep", versions={"one": version})}

        def result():
            return inv.run(self.config)[0]["sources"]["one"]["retention"]

        self.assertEqual(result(), "retain")
        for key in ("identity", "scope"):
            with patch.dict(self.config, {key: "changed"}):
                self.assertEqual(result(), "recheck")
        launch = self.base / "launch"
        self.config["sources"]["launch"] = dict(kind="references", path=str(launch),
                                                terms={"one": "demo"})
        self.assertEqual(result(), "recheck")
        launch.write_text("different")
        self.assertEqual(result(), "retain")
        launch.write_text("run demo")
        self.assertEqual(result(), "recheck")

    def test_partial_updates_across_components_and_missing_baseline(self):
        self.source.update(kind="receipts", baselines=["skill-publish-2"])
        for i, (component, managed) in enumerate([("a", {"a": "a1"}),
                                                  ("b", {"a": "a1", "b": "b1"})], 1):
            loc = self.root / f"skill-publish-{i}"
            loc.mkdir()
            delta = dict(old=None, new=managed[component])
            plan = dict(target=str(self.root / "skills"), managed=managed,
                        changes={component: delta})
            (loc / "plan.json").write_text(json.dumps(dict(plan=plan, status="applied")))
        report, _ = inv.run(self.config)
        self.assertFalse(report["partial"])
        self.assertEqual(report["sources"]["one"]["possible_recovery_chain"],
                         ["skill-publish-1", "skill-publish-2"])
        (self.root / "skill-publish-1").rename(self.root / "missing")
        report, _ = inv.run(self.config)
        self.assertTrue(report["partial"])
        self.assertEqual(report["sources"]["one"]["unconfirmed_predecessors"], ["skill-publish-2"])
        self.source["baselines"] = ["absent"]
        self.assertEqual(self.scan()["observation"]["gaps"]["absent"], "missing-baseline")

    def test_changed_worktree_registration_is_visible(self):
        self.source.update(kind="project", include_git=True)
        (self.root / ".git").mkdir()
        with patch.object(inv, "repository", side_effect=[{"registered": []}, {"registered": ["new"]}]):
            self.scan()
            self.assertTrue(self.scan()["git_changed"])

    def test_absent_state_can_be_a_transition_and_partial_does_not_replace_baseline(self):
        self.source.update(kind="receipts", baselines=["instruction-publish-3"])
        for i, (before, after) in enumerate([(None, "a"), ("a", None), (None, "b")], 1):
            tx = self.root / f"instruction-publish-{i}"
            tx.mkdir()
            doc = dict(status="applied", target=str(self.root / "AGENTS.md"),
                       before=before, after=after)
            (tx / "receipt.json").write_text(json.dumps(doc), encoding="utf-8")
        initial = self.scan()
        self.assertEqual(initial["possible_recovery_chain"],
                         [f"instruction-publish-{i}" for i in (1, 2, 3)])
        self.assertEqual(initial["status"], "baseline")
        (self.root / "instruction-publish-1").rename(self.root / "missing")
        partial = self.scan()
        self.assertEqual(partial["status"], "unknown")
        self.assertNotIn("version", partial)
        self.assertNotIn("unseen", partial)
        self.assertEqual(partial["last_success"], initial["observed_at"])
        with patch.object(inv, "observe", side_effect=PermissionError):
            self.assertEqual(self.scan()["last_success"], initial["observed_at"])
        (self.root / "missing").rename(self.root / "instruction-publish-1")
        restored = self.scan()
        self.assertEqual(restored["status"], "compared")
        self.assertEqual(restored["added"], [])

    def test_project_entry_size_and_package_projections(self):
        (self.root / "AGENTS.md").write_bytes(b"a" * 16001)
        self.source.update(kind="project")
        package = self.root / "package.json"
        package.write_text('{"name":"demo","version":"1.0","private":"do not publish"}')
        project = self.root / "pyproject.toml"
        project.write_text('[project]\ndependencies=["uvicorn[standard]>=0.1"]')
        self.config["sources"].update(pkg=dict(kind="package", path=str(package)),
                                      dep=dict(kind="python", path=str(project)))
        results = inv.run(self.config)[0]["sources"]
        self.assertTrue(results["one"]["observation"]["entries"]["AGENTS.md"]["size_review"])
        self.assertEqual(results["dep"]["observation"]["entries"]["."]["direct"], ["uvicorn"])
        self.assertNotIn("do not publish", str(results))

    def test_rehearsal_receipt_on_success_and_failure(self):
        demo = core.Rehearsal(self.base / "sandbox", core.Instance(
            "t3-codex", "", self.root, "AGENTS.md", "config.toml"))
        with patch.dict(os.environ, MULTI_HARNESS_PRIVATE="", MULTI_HARNESS_EXTERNAL=""):
            demo.seed()
            selection = ["work-charter-t3"]
            plan = demo.skill_plan(selection)
            with patch.object(demo, "record", side_effect=OSError), self.assertRaises(OSError):
                demo.apply_skills(selection, plan)
            self.assertEqual(demo.skill_plan(selection), plan)
            backup = demo.apply_skills(selection, plan)
            self.assertTrue(backup.is_dir())
            receipts = [inv.read_json(f) for f in demo.root.glob("operation-*.json")]
            self.assertEqual(sorted(r["status"] for r in receipts), ["completed", "pending"])
            done = next(r for r in receipts if r["status"] == "completed")
            events = {e["action"]: e for e in done["events"]}
            self.assertEqual(events["stage"]["identity"], events["install"]["identity"])
            self.assertEqual(events["keep-rollback"]["path"], str(backup))


if __name__ == "__main__":
    unittest.main()
