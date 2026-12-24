"""Isolated fixtures for discovery, receipts, recovery and dispatch boundaries."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from scripts.facility_check import task_xml
from workbench import facility as fc
from workbench.facility_sources import paths_changed, measurement


class Facility(unittest.TestCase):
    def setUp(self):
        holder = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(holder).resolve()
        self.state = self.root / "state"
        self.scope = self.root / "mapping.json"
        self.data = self.root / "data"
        self.data.mkdir()
        self.cfg = dict(schema=1, scope="pilot", identity="local", environment="unit", due_hours=24,
                        owners={"ops": "project-a", "client": "project-b", "cold": "project-c"},
                        bindings=[dict(owner="ops", environment="unit", project="project-a",
                                       checked_at="2020-01-01T00:00:00Z", active=True, thread="first")],
                        projects={}, sources={}, assets={"service": dict(
                            owner="ops", primary="plan", stage="intent", index="index",
                            selected="selector", runtime="actual", roster="audience",
                            consumers={"client": "test"})})
        for k in ("plan", "index", "actual", "test", "selector"):
            self.source(k, {"value": "private-value", "ignored": "private-body"})
        self.source("audience", {"members": {"client": None}}, keys=["members"])
        self.commit_config()

    def source(self, k, body, **kw):
        path = self.data / (k + ".json")
        path.write_text(json.dumps(body), encoding="utf-8")
        if "keys" not in kw:
            kw.setdefault("fields", [["value"]])
        self.cfg["sources"][k] = dict(path=str(path), **kw)
        return path

    def commit_config(self):
        self.scope.write_text(json.dumps(self.cfg), encoding="utf-8")

    def check(self, mode="scan", packet=None):
        return fc.execute(mode, self.scope, self.state, packet=packet)

    def submit(self, item, action="reported", **extra):
        return self.check("record", dict(asset="service", action=action,
                          event=item["event"], party=extra.pop("party", "ops"),
                          reference="local-ref", id=extra.pop("id", action), **extra))

    def test_no_writes_for_preview_or_status(self):
        self.assertEqual(self.check("status")["gaps"]["check"], "never-run")
        r = self.check("inspect")
        self.assertEqual(r["cases"][0]["handoff"], "no-visible-report")
        self.assertFalse(self.state.exists())
        self.assertNotIn("private-value", json.dumps(r))
        self.assertNotIn(str(self.root), json.dumps(r))
        self.check()
        old = (self.state / "facility-state.json").read_bytes()
        self.assertNotIn(b"private-body", old)
        self.source("actual", {"value": "new"})
        self.assertEqual(self.check("inspect")["cases"][0]["checks"]["runtime"], "different")
        self.assertEqual((self.state / "facility-state.json").read_bytes(), old)

    def test_dual_source_and_disappearing_proof(self):
        first = self.check()["cases"][0]
        r = self.submit(first, fingerprint=first["fingerprint"])
        self.assertFalse(r["cases"][0]["open"])
        self.assertEqual(self.submit(first, fingerprint=first["fingerprint"])["receipt"], "duplicate")
        self.assertEqual(len(self.check()["cases"]), 1)
        self.source("test", {"value": "previous"})
        self.assertIn("consumer-unverified", self.check()["cases"][0]["reasons"])
        self.cfg["sources"]["actual"] = dict(self.cfg["sources"]["plan"])
        self.commit_config()
        self.assertEqual(self.check()["cases"][0]["checks"]["runtime"], "unknown")
        self.assertTrue(self.check()["cases"][0]["open"])

    def test_same_origin_is_not_an_independent_witness(self):
        self.cfg["sources"]["actual"] = self.cfg["sources"]["plan"]
        self.commit_config()
        self.assertEqual(self.check()["cases"][0]["checks"]["runtime"], "same-origin")

    def test_quarterly_user(self):
        self.source("audience", {"members": {"client": None, "cold": None}}, keys=["members"])
        item = self.check()["cases"][0]
        self.assertEqual(item["unknown_consumers"], 1)
        note = self.submit(item, "impact", party="cold")["cases"][0]
        self.assertEqual(note["consumers"]["cold"], "unknown")
        self.assertEqual(note["coverage"], "declared-roster-matched")
        self.assertIn("consumer-unverified", note["reasons"])
        self.assertEqual(self.submit(item, "unaffected", party="cold")["cases"][0]
                         ["consumers"]["cold"], "declared-unaffected")

    def test_record_first_then_observe(self):
        event = fc.event_id("change-1")
        pending = self.submit(dict(event=event), "plan")["cases"][0]
        self.assertEqual(pending["handoff"], "plan-or-contact-only")
        self.assertIn("follow-up-due", self.submit(pending, "checkpoint")["cases"][0]["reasons"])
        self.source("plan", dict(value="x", id="change-1"), event=["id"])
        self.commit_config()
        item, = self.check()["cases"]
        self.assertEqual(item["event"], event)
        conflict = self.submit(item, fingerprint="0"*64)["cases"][0]
        self.assertEqual(conflict["handoff"], "conflict")

    def test_unknown_effect_and_owner_change(self):
        item = self.check()["cases"][0]
        self.submit(item, "unknown", request="token-1", purpose="switch")
        self.cfg["bindings"][0]["thread"] = "second"
        self.commit_config()
        dup = self.submit(item, "unknown", request="token-1", purpose="switch", id="other")
        self.assertEqual(dup["receipt"], "duplicate")
        with self.assertRaisesRegex(ValueError, "reconcile"):
            self.submit(item, "notice", request="token-2", purpose="switch")
        self.submit(item, "answered", request="token-1", purpose="switch")
        self.assertNotIn("check-existing-delivery", self.check()["cases"][0]["reasons"])
        self.assertEqual(fc.execute("route", self.scope, None, role="ops")["thread"], "second")
        self.cfg["bindings"].append(dict(self.cfg["bindings"][0], thread="another"))
        self.commit_config()
        self.assertNotIn("thread", fc.execute("route", self.scope, None, role="ops"))

    def test_offline_partial_previous_kept(self):
        self.check()
        (self.data / "plan.json").unlink()
        a = self.check()
        self.assertTrue(a["last_success"])
        self.assertTrue(a["sources"]["plan"]["last_success"])
        self.assertEqual(a["gaps"]["plan"], "not-observed")
        self.assertTrue(a["cases"][0]["open"])

    def test_interrupted_commit_and_single_writer(self):
        self.check()
        path = self.state / "facility-state.json"
        original = path.read_bytes()
        self.source("plan", {"value": "changed"})
        with patch.object(fc, "write_json", side_effect=OSError), self.assertRaises(OSError):
            self.check()
        self.assertEqual(path.read_bytes(), original)
        with fc.writer(self.state), self.assertRaises(FileExistsError):
            self.check()
        for _ in range(2):
            self.assertEqual(len(self.check()["cases"]), 2)

    def test_out_of_order_gap_rollback_redeploy(self):
        rows = [dict(n=i, id="id"+str(i), value=v) for i, v in enumerate("ABAB")]
        def feed(indices):
            self.source("plan", [rows[i] for i in indices], rows=[], sequence=["n"], event=["id"])
            self.commit_config()
            return self.check()
        self.assertEqual(feed([0, 2])["gaps"]["plan"], "gap")
        r = feed([1, 0, 2, 2])
        self.assertEqual(r["gaps"], {})
        self.assertEqual(next(x["event"] for x in r["cases"] if x["current"]), fc.event_id("id2"))
        final = feed([3, 2, 1])
        self.assertEqual(len(final["cases"]), 4)
        self.assertEqual(sum(c["current"] for c in final["cases"]), 1)
        rows[2]["value"] = "unexpected"
        self.assertIn("plan", feed([2])["gaps"])

    def test_readonly_status_detects_stall(self):
        self.check()
        with patch.object(fc, "now", return_value="2100-01-01T12:00:00Z"):
            self.assertEqual(self.check("status")["gaps"]["complete"], "overdue")

    def test_snapshot_rollbacks_and_ignored_fields(self):
        self.check()
        self.source("plan", {"value": "private-value", "ignored": "cosmetic"})
        self.assertEqual(len(self.check()["cases"]), 1)
        for v in ["next", "private-value", "next"]:
            self.source("plan", {"value": v})
            r = self.check()
        self.assertEqual(len(r["cases"]), 4)

    def test_duplicate_key_invalid_and_unsafe_state(self):
        (self.data / "plan.json").write_text('{"value":1,"value":2}', encoding="utf8")
        self.assertIn("plan", self.check()["gaps"])
        with self.assertRaises(ValueError):
            fc.execute("scan", self.scope, self.root)
        self.assertFalse((self.root / "facility-state.json").exists())

    @unittest.skipUnless(importlib.util.find_spec("yaml"), "optional YAML reader")
    def test_yaml_projection_and_duplicate_fields(self):
        path = self.data / "scope.yaml"
        spec = dict(path=str(path), fields=[["access", "group", "role"]])
        path.write_text("access:\n  group:\n    role: operator\n", encoding="utf8")
        self.assertEqual(measurement(spec, fc.now())[0]["value"], fc.digest(["operator"]))
        path.write_text("access:\n  group: x\n  group: y\n", encoding="utf8")
        with self.assertRaises(ValueError):
            measurement(spec, fc.now())

    def test_path_hints_git(self):
        root = self.root / "repo"
        root.mkdir()
        def git(*args):
            subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=t@example.invalid",
                            "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
                           cwd=root, check=True, capture_output=True)
        git("init", "-b", "main")
        (root / "old.yaml").write_text("demo: true")
        git("add", "old.yaml")
        git("commit", "-m", "base")
        spec = dict(path=str(root), kind="git")
        _, cp = paths_changed(spec, None)
        dest = root / "config" / "example.json"
        dest.parent.mkdir()
        (root / "old.yaml").rename(dest)
        git("add", "-A")
        git("commit", "-m", "move")
        dest.write_text('{"changed":true}')
        (root / "secret.txt").write_text("do not disclose")
        a, checkpoint = paths_changed(spec, cp)
        self.assertEqual(a["committed"]["count"], 2)
        self.assertEqual(a["untracked"]["count"], 1)
        self.assertEqual(a["unstaged_hints"]["count"], 1)
        self.assertNotIn("secret", json.dumps(a))
        git("switch", "-c", "new")
        self.assertEqual(paths_changed(spec, checkpoint)[0]["basis"], "branch-changed")

    def test_generated_task_and_local_command(self):
        xml = ET.fromstring(task_xml(self.scope, self.state, "2030-01-02T16:00"))
        self.assertEqual(xml.findtext(".//{*}StartWhenAvailable"), "true")
        self.assertEqual(xml.findtext(".//{*}DaysInterval"), "1")
        self.assertIn("scan", xml.findtext(".//{*}Arguments"))
        self.assertFalse(self.state.exists())
        cmd = [sys.executable, "-I", "-B", str(Path(__file__).resolve().parents[1] /
               "scripts/facility_check.py"), "scan", "--scope", str(self.scope),
               "--state", str(self.state), "--brief"]
        r = subprocess.run(cmd, capture_output=True, cwd=self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["unresolved"], 1)

    def test_report_and_actual_in_both_orders(self):
        self.cfg["assets"]["service"]["report"] = "memo"
        self.source("plan", dict(value="v1", id="change-a"), event=["id"])
        self.source("memo", dict(value="v2", id="change-b"), event=["id"])
        self.commit_config()
        result = self.check()
        self.assertEqual({i["handoff"] for i in result["cases"]}, {"no-visible-report", "report-only"})
        self.source("plan", dict(value="v2", id="change-b"), event=["id"])
        self.assertEqual(next(c for c in self.check()["cases"] if c["current"])["handoff"], "matched")
        self.source("memo", dict(value="v1", id="change-a"), event=["id"])
        self.assertEqual([c["handoff"] for c in self.check()["cases"]], ["matched", "matched"])

    def test_old_test_cannot_support_new_run(self):
        self.source("plan", dict(value="v1", at="2026-01-02T01:00:00Z"), time=["at"])
        self.source("test", dict(value="v1", at="2026-01-01T01:00:00Z"), time=["at"])
        self.commit_config()
        self.assertEqual(self.check()["cases"][0]["consumers"]["client"], "older-evidence")

    def test_new_and_renamed_files_do_not_imply_activation(self):
        self.cfg["projects"] = {"project": {"path": str(self.data), "kind": "directory"}}
        self.commit_config()
        self.check()
        (self.data / "something.txt").write_text("not an input", encoding="utf8")
        r = self.check()
        self.assertEqual(len(r["cases"]), 1)
        self.assertEqual(r["projects_with_hints"], 1)
        self.assertEqual(self.check()["projects_with_hints"], 0)

    def test_new_recipient_and_busy_case(self):
        r = self.check()["cases"][0]
        self.submit(r, "notice", request="offer", purpose="change")
        item = self.submit(r, "checkpoint")["cases"][0]
        self.assertEqual(item["next"], "reconcile-contact")
        self.submit(item, "answered", request="offer", purpose="change")
        self.assertEqual(self.check()["cases"][0]["next"], "check-prior-answer")
        with self.assertRaises(ValueError):
            self.submit(item, "unknown", request="offer", purpose="change")

    def test_loss_of_registered_consumer_does_not_close_work(self):
        first = self.check()["cases"][0]
        self.submit(first, fingerprint=first["fingerprint"])
        self.cfg["assets"]["service"]["consumers"].clear()
        self.commit_config()
        result = self.check()["cases"][0]
        self.assertEqual(result["consumers"]["client"], "unknown")
        self.assertTrue(result["open"])

    def test_changed_flag_is_not_a_clock_or_a_dispatch(self):
        first = self.check()
        self.assertTrue(first["changed"])
        second = self.check()
        self.assertFalse(second["changed"])
        self.assertEqual(first["signal"], self.check("status")["signal"])
        self.source("test", dict(value="old"))
        self.assertTrue(self.check()["changed"])

    def test_roles_expire_and_reject_wrong_scope(self):
        registration = self.cfg["bindings"][0]
        registration["until"] = "2020-01-02T00:00:00Z"
        self.commit_config()
        self.assertEqual(fc.execute("route", self.scope, None, role="ops")["status"], "stale")
        registration["environment"] = "elsewhere"
        self.commit_config()
        self.assertEqual(fc.execute("route", self.scope, None, role="ops")["status"], "wrong-scope")

    def test_later_event_cannot_revive_expired_runtime(self):
        self.source("plan", {"id": 7, "value": "B"}, event=["id"])
        self.cfg["assets"]["service"]["consumers"] = {}
        def feed(rows):
            self.source("actual", rows, rows=[], event=["id"], time=["at"],
                        sequence=["id"], max_age_hours=1)
            self.commit_config()
            return self.check()
        old = {"id": 7, "at": "2024-01-01T00:00:00Z", "value": "B"}
        newer = {"id": 8, "at": "2024-01-01T02:00:00Z", "value": "C"}
        with patch.object(fc, "now", return_value="2024-01-01T00:30:00Z"):
            self.assertEqual(feed([old])["cases"][0]["checks"]["runtime"], "matched")
        with patch.object(fc, "now", return_value="2024-01-01T02:15:00Z"):
            r = feed([newer])
            self.assertNotEqual(r["cases"][0]["checks"]["runtime"], "matched")
            self.assertTrue(r["cases"][0]["open"])

    def test_roster_belongs_to_change_and_stays_visible(self):
        self.source("plan", {"id": 8, "value": "new"}, event=["id"])
        self.source("audience", {"id": 7, "members": {"client": True}}, keys=["members"], event=["id"])
        self.commit_config()
        self.assertIn("coverage-gap", self.check()["cases"][0]["reasons"])
        self.source("audience", {"id": 8, "members": {"client": True, "cold": True}},
                    keys=["members"], event=["id"])
        self.assertEqual(self.check()["cases"][0]["unknown_consumers"], 1)
        self.source("audience", {"members": {"client": True}, "id": 8}, keys=["members"], event=["id"])
        self.assertTrue(self.check()["cases"][0]["open"])

    def test_disappearing_roster_member_without_id(self):
        self.source("audience", {"members": {"client": True, "cold": True}}, keys=["members"])
        first = self.check()["cases"][0]
        self.submit(first, fingerprint=first["fingerprint"])
        self.source("audience", {"members": {"client": True}}, keys=["members"])
        new = self.check()["cases"][0]
        self.assertEqual(new["unknown_consumers"], 1)
        self.assertIn("unregistered-consumer", new["reasons"])
        self.assertTrue(new["open"])

    def test_alias_cannot_separate_one_file(self):
        self.cfg["sources"]["actual"] = dict(self.cfg["sources"]["plan"], origin="another")
        self.commit_config()
        self.assertEqual(self.check()["cases"][0]["checks"]["runtime"], "same-origin")

    def test_copied_report_and_operational_evidence(self):
        self.cfg["assets"]["service"]["report"] = "memo"
        self.source("plan", dict(value="private-value", id=7), event=["id"])
        self.source("memo", dict(value="private-value", id=7), event=["id"], origin="copy")
        for ref in ["test", "actual"]:
            self.cfg["sources"][ref]["origin"] = "copy"
        self.commit_config()
        new = self.check()["cases"][0]
        self.assertEqual(new["checks"]["runtime"], "same-origin")
        self.assertEqual(new["consumers"]["client"], "same-origin")
        self.cfg["sources"]["plan"]["origin"] = "copy"
        self.commit_config()
        same = self.check()["cases"][0]
        self.assertEqual(same["handoff"], "matched")
        self.assertEqual(same["report_origin"], "shared")

    def test_different_recipient_cannot_clear_unknown(self):
        item = self.check()["cases"][0]
        self.submit(item, fingerprint=item["fingerprint"])
        self.submit(item, "unknown", request="r", purpose="switch")
        self.submit(item, "notice", party="client", request="r", purpose="switch")
        done = self.submit(item, "answered", party="client", request="r", purpose="switch")["cases"][0]
        self.assertEqual(len(done["contacts"]), 2)
        self.assertIn("check-existing-delivery", done["reasons"])
        self.assertTrue(done["open"])

    def test_unseen_batch_survives_second_scan(self):
        self.cfg["projects"] = {"app": dict(path=str(self.data), kind="directory")}
        self.commit_config()
        self.check()
        (self.data / "unknown.txt").write_text("new")
        self.check()
        self.check()
        b, = self.check("status")["pending_batches"]
        packet = dict(action="seen", project="app", batch=b["batch"])
        self.assertEqual(self.check("record", packet)["pending_batches"], [])
        self.assertEqual(self.check()["pending_batches"], [])

    def test_integer_change_number_aligns_with_report(self):
        packet = dict(id="one", asset="service", party="ops", occurrence=7, action="reported",
                      reference="ref", fingerprint=fc.digest(["b"]))
        self.check("record", packet)
        self.source("plan", dict(value="b", id=7), event=["id"])
        self.commit_config()
        row, = self.check()["cases"]
        self.assertEqual(row["handoff"], "matched")
        with self.assertRaises(ValueError):
            self.check("record", dict(packet, occurrence=True, id="not-an-id"))

    def test_new_receipt_never_refreshes_an_expired_claim(self):
        self.source("plan", {"id": 7, "value": "private-value"}, event=["id"])
        self.cfg["assets"]["service"]["report"] = "memo"
        def feed(rows):
            self.source("memo", rows, rows=[], event=["id"], time=["at"],
                        sequence=["id"], max_age_hours=1)
            self.commit_config()
            return next(c for c in self.check()["cases"] if c["current"])
        early = dict(id=7, value="private-value", at="2024-01-01T00:00:00Z")
        later = dict(id=8, value="new", at="2024-01-01T02:00:00Z")
        with patch.object(fc, "now", return_value="2024-01-01T00:15:00Z"):
            self.assertFalse(feed([early])["open"])
        with patch.object(fc, "now", return_value="2024-01-01T02:15:00Z"):
            current = feed([later])
            self.assertTrue(current["open"])
            self.assertNotEqual(current["handoff"], "matched")
            self.assertIn("report-expired", current["reasons"])
            self.assertTrue(next(c for c in self.check("status")["cases"] if c["current"])["open"])

    def test_consumer_list_cannot_verify_itself(self):
        path = self.source("test", {"members": {"client": True}, "value": "private-value"})
        self.cfg["sources"]["audience"]["path"] = str(path)
        self.commit_config()
        item = self.check()["cases"][0]
        self.assertEqual(item["coverage"], "not-enumerated")
        self.assertTrue(self.submit(item, fingerprint=item["fingerprint"])["cases"][0]["open"])

    def test_consumers_require_separate_evidence(self):
        self.cfg["assets"]["service"]["consumers"]["cold"] = "test"
        self.source("audience", {"members": {"client": True, "cold": True}}, keys=["members"])
        self.commit_config()
        item = self.check()["cases"][0]
        self.assertNotIn("matched", item["consumers"].values())
        self.assertTrue(self.submit(item, fingerprint=item["fingerprint"])["cases"][0]["open"])
        self.source("second", {"value": "private-value"})
        self.cfg["assets"]["service"]["consumers"]["cold"] = "second"
        self.commit_config()
        self.assertFalse(self.check()["cases"][0]["open"])

    def test_alias_origin_shared_by_user_and_roster(self):
        for k in ["test", "audience"]:
            self.cfg["sources"][k]["origin"] = "one"
        self.commit_config()
        item = self.check()["cases"][0]
        self.assertIn("coverage-gap", item["reasons"])

    def test_signal_keeps_unread_batch_order(self):
        self.cfg["projects"] = {"app": dict(path=str(self.data), kind="directory")}
        self.commit_config()
        self.check()
        for i in range(4):
            (self.data / str(i)).write_text("local")
            summary = self.check()
        self.assertEqual(summary["signal"], self.check("status")["signal"])
        batches = [r["batch"] for r in summary["pending_batches"]]
        self.assertEqual(batches, sorted(batches))
