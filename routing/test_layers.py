"""Simulate multiple projects and independent callers without contacting a provider."""
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from routing import attempts, preferences, quota, strategy
from routing.resolve import resolve, proposal_targets

DS = "opencode-go/deepseek-v4.1-flash"
LOCAL = '[verified]\nclaudeAgent=["implementation","research"]\nopencode=["implementation"]\n'
CHANGE = 'schema = 1\n[choices]\nimplementation=["medium","claude_ds"]\n'


class RoutingCase(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.store = self.folder/"MultiHarnessWorkbench"/"t3-routing.sqlite3"
        self.store.parent.mkdir()
        self.registration = self.store.with_name("routing-local.toml")
        self.registration.write_text(LOCAL)
        self.enterContext(patch.object(preferences, "STORE", self.store))

    def choose(self, project="A", **kwargs):
        return resolve("implementation", "codex", cross=True, project_id=project, details=True, **kwargs)

    def persist(self, source):
        token = strategy.change(source)["preview"]
        return strategy.change(source, expect=token)

    def cli(self, name, *argv, error=False):
        result = subprocess.run([sys.executable,"-B",str(Path(__file__).with_name(name+".py")),*argv],
                                env=dict(os.environ,LOCALAPPDATA=str(self.folder),PYTHONUTF8="1"),
                                capture_output=True, encoding="utf8")
        self.assertEqual(result.returncode, 2 if error else 0, result.stderr)
        if not error:
            return json.loads(result.stdout)


class LivePolicyTests(RoutingCase):
    def test_cli_activation_rollback_and_project_overrides(self):
        path = self.folder/"candidate.toml"
        path.write_text(CHANGE)
        args = ("implementation","--current","codex","--cross","--project-id","B","--details")
        self.assertEqual(self.cli("resolve", *args)["target"]["providerInstanceId"],"claudeAgent")
        self.assertFalse(self.store.exists())
        preferences.set_preference(project_id="A",mode="go")
        view = self.cli("strategy", "preview", "--file", str(path))
        self.assertEqual(len(view["changes"]),1)
        self.assertEqual(view["scopes"][1]["project"],"A")
        self.cli("strategy","apply","--file",str(path),"--expect",view["preview"])
        self.cli("strategy","apply","--file",str(path),"--expect",view["preview"],error=True)
        result = self.cli("resolve",*args,"--mode","launch")
        self.assertEqual(result["revision"],1)
        self.assertEqual(result["modelSelection"]["instanceId"], "codex")
        self.assertEqual(self.choose()["target"]["providerInstanceId"], "claudeAgent")
        self.assertEqual(self.choose("B")["target"]["providerInstanceId"], "codex")
        token = self.cli("strategy","preview","--to","0")["preview"]
        self.cli("strategy","rollback","--to","0","--expect",token)
        self.assertEqual(self.choose("B")["revision"],2)
        self.assertEqual(self.choose("B")["target"]["providerInstanceId"],"claudeAgent")
        self.assertEqual(preferences.read_preference("A")["effective"],"go")

    def test_drift_validation_and_revocation(self):
        token = strategy.change(CHANGE)["preview"]
        quota.set_rule("go",None,"tight")
        with self.assertRaises(ValueError):
            strategy.change(CHANGE,expect=token)
        self.assertEqual(strategy.change()["revision"],0)
        for bad in ('[choices]\nimplementation=["ds"]', '[choices]\nimplementation=["neon"]',
                    '[choices]\ndelivery=["claude_ds"]', '[choices]\nimplementation=["medium","medium"]',
                    '[review]\nspecial=["high"]', '[proposals]\ncodex="medium"', '[choices]\nextra=[]'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                strategy.change("schema=1\n"+bad)
        self.registration.write_text(LOCAL+'[eligible]\nimplementation=["neon"]\n')
        self.persist('schema=1\n[choices]\nimplementation=["neon","medium"]')
        self.assertEqual(self.choose()["target"]["providerInstanceId"],"antigravity")
        self.registration.write_text(LOCAL)
        with self.assertRaises(ValueError):
            self.choose()
        self.assertIn("implementation",strategy.change()["blocked_current"])
        self.assertEqual(resolve("delivery","codex",cross=True,project_id="A")["providerInstanceId"],"codex")
        self.persist(CHANGE)
        self.assertEqual(self.choose()["revision"],2)

    def test_summary_has_one_opt_in_extension_and_keeps_bound_models(self):
        source = 'schema=1\n[choices]\nsummary=["high","terra","medium"]'
        options = dict(cross=True, project_id="A")
        old = resolve("summary", "codex", details=True, **options)
        with self.assertRaises(ValueError):
            strategy.change(source)
        self.registration.write_text(LOCAL + '[eligible]\nsummary=["high"]\n')
        self.assertEqual(resolve("summary", "codex", **options), old["target"])
        self.persist(source)
        for current in ("codex", "antigravity", "claudeAgent", "opencode"):
            route = resolve("summary", current, mode="launch", **options)
            self.assertEqual(route["modelSelection"], {
                "instanceId":"codex", "model":"gpt-6.3-astra", "options":{"reasoningEffort":"high"}})
            self.assertEqual(route["alternatives"], [old["target"], *old["alternatives"]])
            for target in [route["target"], *route["alternatives"]]:
                bound = resolve("summary", current, mode="continue", thread="handoff",
                                harness="codex", model=target["model"],
                                effort=target["options"]["reasoningEffort"], **options)
                self.assertEqual(bound["target"], target)
        quota.set_rule("chatgpt", None, "disabled")
        with self.assertRaises(ValueError):
            resolve("summary", "codex", **options)
        quota.set_rule("chatgpt", None, "normal")
        self.registration.write_text(LOCAL)
        self.assertIn("summary", strategy.change()["blocked_current"])
        with self.assertRaises(ValueError):
            resolve("summary", "codex", **options)
        self.assertEqual(self.choose()["target"]["providerInstanceId"], "claudeAgent")

    def test_summary_extension_rejects_unapproved_candidates(self):
        for invalid in (["neon"], ["xhigh"], ["high","medium"], ["ds"], ["opus"], "high"):
            with self.subTest(invalid=invalid):
                self.registration.write_text(LOCAL + '[eligible]\nsummary=' + json.dumps(invalid))
                with self.assertRaises(ValueError):
                    strategy.change()

    def test_legacy_continue_never_rebinds(self):
        binding = dict(mode="continue", thread="D", harness="opencode", model=DS, effort="high")
        self.persist('schema=1\n[choices]\nimplementation=["medium"]')
        self.assertEqual(self.choose()["alternatives"],[])
        self.assertEqual(self.choose(**binding)["target"]["options"],{"variant":"high"})
        self.assertEqual(self.choose(**{**binding,"harness":"claudeAgent"})["target"]["options"],{"effort":"high"})
        for invalid in ({"thread":""},{"harness":None},{"effort":"max"},{"model":"other"}):
            with self.assertRaises(ValueError):
                self.choose(**{**binding,**invalid})
        quota.set_rule("go",None,"disabled")
        with self.assertRaises(ValueError):
            self.choose(**binding)
        self.assertEqual(self.choose()["target"]["providerInstanceId"],"codex")

    def test_reviewer_and_proposals(self):
        args = dict(author="gpt",cross=True,project_id="A", mode="continue", reviewer="R",thread="R",
                    participants=["D"],harness="codex",model="gpt-6.3-astra",effort="high")
        self.assertEqual(resolve("review","codex",**args)["thread"],"R")
        for invalid in ({"participants":["R"]},{"reviewer":"someone"},{"different_family":True}):
            with self.assertRaises(ValueError):
                resolve("review","codex",**{**args,**invalid})
        result = proposal_targets("codex","gpt-6.3-astra",leader_effort="xhigh",cross=True,project_id="A",details=True)
        self.assertEqual([t["options"] for t in result["targets"]],
                         [{"reasoningEffort":"max"}, {"thought_level":"xhigh"}])
        qualified = proposal_targets("codex","gpt-6.3-astra",leader_effort="max",cross=True,project_id="A",details=True)
        self.assertEqual(qualified["targets"], result["targets"][1:])
        self.assertIn("decision_version",result)

    def test_visible_constraints_and_baseline_scope(self):
        auto = self.choose()
        self.assertEqual(auto["target"]["providerInstanceId"], "claudeAgent")
        self.assertFalse(auto["baseline_diff"]["candidates_changed"])
        local = resolve("implementation", "codex", project_id="A", details=True)
        self.assertEqual(local["query_constraints"]["cross_scope"], "current_only")
        self.assertFalse(local["query_constraints"]["cross"])
        self.assertEqual(local["baseline_diff"]["target"], local["target"])
        locked = self.choose(harness="codex", constraint_source="agreement")
        self.assertEqual(locked["query_constraints"]["declared_source"], "agreement")
        self.assertFalse(locked["query_constraints"]["authority_verified_by_tool"])
        self.assertEqual(locked["baseline_diff"]["target"], auto["target"])
        self.assertTrue(locked["baseline_diff"]["target_changed"])
        manual = self.choose(harness="opencode")
        self.assertEqual(manual["baseline_diff"]["added"], [manual["target"]])
        self.assertEqual(manual["baseline_diff"]["target"], auto["target"])
        preferences.set_preference(project_id="A", mode="chatgpt")
        same_first = self.choose(harness="codex")
        self.assertFalse(same_first["baseline_diff"]["target_changed"])
        self.assertTrue(same_first["baseline_diff"]["candidates_changed"])
        quota.set_rule("go", None, "disabled")
        self.assertFalse(self.choose(harness="codex")["baseline_diff"]["candidates_changed"])
        with self.assertRaises(ValueError):
            self.choose(harness="opencode")

    def test_launch_and_continuation_are_distinct(self):
        params = ["coordination", "--current", "codex", "--cross", "--project-id", "A",
                  "--harness", "codex", "--constraint-source", "user"]
        route = self.cli("resolve", *params, "--mode", "launch")
        self.assertEqual(route["modelSelection"]["instanceId"], "codex")
        self.assertEqual(route["baseline_diff"]["target"]["providerInstanceId"], "antigravity")
        follow = self.cli("resolve", *params, "--mode", "continue", "--thread", "O",
                          "--model", "gpt-6.3-astra", "--effort", "high")
        self.assertEqual(follow["baseline_diff"], {"not_compared": "binding"})
        self.assertEqual(follow["target"], route["target"])
        self.assertFalse(self.store.exists())

    def test_declared_participation_does_not_prove_history(self):
        args = dict(task="review", current="codex", author="gpt", reviewer="designer",
                    project_id="A", cross=True, details=True)
        with self.assertRaises(ValueError):
            resolve(**args, participants=["implementer", "designer"])
        reported = resolve(**args, participants=["implementer"])
        self.assertEqual(reported["independence"], "declared_participants_only")
        self.assertEqual(reported["declared_participant_count"], 1)
        constrained = resolve(**args, participants=["implementer"], different_family=True, harness="antigravity")
        self.assertEqual(constrained["baseline_diff"]["removed"], [])

    def test_read_only_project_attempts_and_renamed_condition(self):
        def listing():
            return self.cli("attempts", "list", "--project-id", "A")
        self.assertFalse(listing()["ledger_present"])
        self.assertFalse(self.store.exists())
        for i in range(3):
            attempts.record("A", "mail", "begin", str(i), "scope-1")
            attempts.record("A", "mail", "failed", str(i), "failure-" + str(i), effect="final")
        self.assertIsNone(listing()["conditions"]["mail"]["goal"])
        attempts.record("B", "other", "begin", "private-ticket", "private-ref", goal="separate")
        self.cli("attempts", "begin", "--project-id", "A", "--condition", "order",
                 "--ticket", "open-ticket", "--evidence", "first-ref", "--goal", "delivery")
        before = self.store.read_bytes()
        view = listing()
        self.assertEqual(set(view["conditions"]), {"mail", "order"})
        self.assertNotIn("private", str(view))
        mail = view["conditions"]["mail"]
        self.assertEqual((mail["streak"], mail["total"], mail["last_evidence"]), (3, 3, "failure-2"))
        order = view["conditions"]["order"]
        self.assertEqual((order["goal"], order["first_evidence"], order["pending"]),
                         ("delivery", "first-ref", "open-ticket"))
        for key in ("mail", "order"):
            with self.assertRaises(ValueError):
                self.choose(condition=key)
        for key in (None, "mail-renamed", "unrelated-ui"):
            details = self.choose(condition=key)
            self.assertEqual(details["attempts"], dict(ledger_present=True,
                             active_project_pauses=["mail"], pending=["order"]))
            for fragment in ("private", "open-ticket", "first-ref", "failure-2"):
                self.assertNotIn(fragment, str(details))
        self.assertEqual(before, self.store.read_bytes())
        attempts.record("A", "order", "passed", "open-ticket", "delivered", effect="final")
        with self.assertRaises(ValueError):
            attempts.record("A", "order", "begin", "req2", "other", goal="unrelated")
        self.assertEqual(self.choose()["attempts"]["pending"], [])
        attempts.record("A", "mail", "resume", "renewal", "explicit approval")
        self.assertEqual(self.choose()["attempts"]["active_project_pauses"], [])
        self.assertEqual(listing()["conditions"]["mail"]["failures"], 3)

    def test_tickets_pause_across_workers(self):
        p, k = "A", "normal-delivery"
        def launch(ticket):
            try:
                attempts.record(p,k,"begin",ticket,"initial")
                return ticket
            except ValueError:
                return None
        preferences.set_preference(project_id=p,mode="inherit")
        with ThreadPoolExecutor(2) as pool:
            jobs = list(filter(None,pool.map(launch,["req1","req2"])))
        self.assertEqual(len(jobs),1)
        with self.assertRaises(ValueError):
            self.choose(condition=k)
        attempts.record(p,k,"failed",jobs[0],"result", effect="final")
        for t in ("req3","req4"):
            self.cli("attempts","begin","--project-id",p,"--condition",k,"--ticket",t,"--evidence","new evidence")
            attempts.record(p,k,"failed",t,"result", effect="final")
        self.assertTrue(attempts.status(p,k)["paused"])
        self.assertIsNone(launch("req5"))
        self.cli("resolve","implementation","--project-id",p,"--current","codex","--condition",k,error=True)
        self.choose("B",condition=k)
        attempts.record(p,k,"resume","decision-1","approval record")
        self.assertEqual(launch("req5"),"req5")
        with self.assertRaises(ValueError):
            attempts.record(p,k,"passed","wrong","result", effect="final")
        status = attempts.record(p,k,"passed","req5","result", effect="final")
        self.assertEqual((status["failures"],status["streak"],status["total"]),(3,0,4))
        with self.assertRaises(sqlite3.IntegrityError):
            launch("req5")

    def test_expired_pool_and_unknown_active_pool(self):
        preferences._ensure_store()
        with closing(sqlite3.connect(self.store)) as db, db:
            db.execute("INSERT INTO preference VALUES('A','retired','2001-01-01T00:00:00Z')")
            db.execute("INSERT INTO preference VALUES('B','retired',NULL)")
        self.assertEqual(self.choose()["preference"]["effective"],"default")
        self.assertIn("error",strategy.change()["scopes"][-1]["preference"])
        with self.assertRaises(ValueError):
            self.choose("B")

    def test_explicit_terra_is_still_continuable(self):
        requested = dict(project_id="A", cross=True)
        target = resolve("evidence","codex",terra_xhigh=True,**requested)
        binding = dict(mode="continue", thread="D", harness="codex", model=target["model"],
                       effort=target["options"]["reasoningEffort"])
        self.assertEqual(resolve("evidence", "codex", **requested, **binding)["target"],target)
        for role in ("research","backend"):
            with self.assertRaises(ValueError):
                resolve(role, "codex", **requested, **binding)
        quota.set_rule("chatgpt", "A", "exhausted")
        with self.assertRaises(ValueError):
            resolve("evidence", "codex", **requested, **binding)

    def test_empty_project_and_unused_ticket(self):
        with self.assertRaises(ValueError):
            proposal_targets("codex","gpt-6.3-astra",leader_effort="xhigh",cross=True,project_id=" ")
        opened = attempts.record("P","goal","begin","request","basis")
        self.assertEqual((opened["registrations"],opened["total"]),(1,0))
        cancelled = attempts.record("P","goal","cancelled","request","no submission", effect="not-submitted")
        self.assertEqual((cancelled["total"],cancelled["cancelled"],cancelled["streak"]),(0,1,0))


class AttemptWindowTests(RoutingCase):
    def event(self, action, ticket, key="mail", **kw):
        return attempts.record("A", key, action, ticket, "ref-" + ticket, **kw)

    def submit(self, ticket, result="failed"):
        self.event("begin", ticket)
        return self.event(result, ticket, effect="final")

    def fail_three(self):
        for i in range(3):
            row = self.submit(str(i))
        self.assertEqual((row["streak"], row["window_failures"], row["paused"]), (3, 3, True))

    def test_only_one_more_and_no_silent_renewal(self):
        self.fail_three()
        reopened = self.event("resume", "one-more", allow=1)
        self.assertEqual((reopened["streak"], reopened["window_failures"], reopened["remaining"]), (3, 0, 1))
        self.submit("fourth")
        status = self.cli("attempts", "status", "--project-id", "A", "--condition", "mail")
        self.assertEqual((status["failures"], status["streak"], status["window_failures"]), (4, 4, 1))
        self.assertTrue(status["paused"])
        self.assertEqual(status["remaining"], 0)
        for op in ("begin", "resume", "grant"):
            with self.subTest(op=op), self.assertRaises(ValueError):
                self.event(op, "extra", **({"allow": 3} if op == "grant" else {}))
        with self.assertRaises(ValueError):
            self.choose(condition="mail")
        self.event("resume", "explicit-new-allocation", allow=1)
        row = self.submit("fifth", "passed")
        self.assertEqual((row["total"], row["streak"], row["remaining"]), (5, 0, 0))
        self.assertTrue(row["paused"])

    def test_initial_cap_applies_to_success_and_failure(self):
        for outcome in ("passed", "failed"):
            args = ["--project-id","A","--condition",outcome]
            self.cli("attempts", "grant", *args, "--allow","1","--ticket","decision-"+outcome,
                     "--evidence","signed-off")
            self.cli("attempts", "begin", *args, "--ticket","first","--evidence","basis")
            self.cli("attempts", outcome, *args, "--ticket","first","--evidence","receipt","--effect","final")
            self.cli("attempts", "begin", *args, "--ticket","second","--evidence","basis", error=True)
            self.assertEqual(attempts.status("A", outcome)["remaining"], 0)

    def test_explicit_and_implicit_resumption_never_expand_the_original_cap(self):
        self.event("grant", "five", allow=5)
        self.fail_three()
        self.assertEqual(attempts.status("A", "mail")["remaining"], 2)
        with self.assertRaises(ValueError):
            self.event("begin", "fourth")
        self.event("resume", "short", allow=1)
        row = self.submit("fourth")
        self.assertEqual((row["remaining"], row["resume_remaining"], row["paused"]), (1, 0, True))
        self.event("resume", "continue")
        self.assertEqual(self.submit("fifth")["remaining"], 0)
        with self.assertRaises(ValueError):
            self.event("begin", "sixth")

    def test_continue_after_three_reopens_three_without_erasing_streak(self):
        self.fail_three()
        self.event("resume", "ok")
        for i in range(4, 7):
            row = self.submit(str(i))
            self.assertEqual((row["streak"], row["paused"]), (i, i == 6))
        self.event("resume", "new-ok")
        row = self.submit("7", "passed")
        self.assertEqual((row["failures"], row["streak"], row["window_failures"]), (6, 0, 0))

    def test_pause_before_third_preserves_stop_and_acknowledges_late_receipt(self):
        self.submit("a")
        self.submit("b")
        self.event("pause", "investigate")
        self.event("resume", "continue")
        self.assertTrue(self.submit("c")["paused"])
        self.event("resume", "approved", allow=2)
        self.event("begin", "d")
        self.event("pause", "user-stop")
        attempts.record("A", "mail", "unsettled", "d", "wait-expired")
        handoff = attempts.list_project("A")["conditions"]["mail"]
        self.assertEqual(handoff["pending_ref"], "ref-d")
        self.assertEqual(handoff["unsettled_ref"], "wait-expired")
        self.assertEqual(handoff["decision_ref"], "ref-approved")
        result = self.event("passed", "d", effect="final")
        self.assertNotIn("pending_ref", attempts.list_project("A")["conditions"]["mail"])
        self.assertEqual((result["paused"], result["streak"], result["remaining"]), (True, 0, 1))
        self.event("resume", "approved-again", allow=5)
        self.assertTrue(self.submit("e")["paused"])

    def test_unsettled_never_releases_the_ticket_or_creates_a_failure(self):
        self.event("grant", "last", allow=1)
        self.event("begin", "pending-1")
        self.event("unsettled", "pending-1")
        for op, args in [("cancelled", {}), ("failed", {}), ("passed", {}),
                         ("failed", {"effect":"not-submitted"}), ("cancelled", {"effect":"final"}),
                         ("resume", {"allow":1}), ("grant", {"allow":1}), ("begin", {})]:
            with self.subTest(op=op), self.assertRaises(ValueError):
                self.event(op, "pending-1" if op in attempts.TERMINAL else "other", **args)
        row = self.cli("attempts", "list", "--project-id", "A")["conditions"]["mail"]
        self.assertTrue(row["unsettled"])
        self.assertEqual((row["pending"],row["total"],row["streak"],row["remaining"]), ("pending-1",0,0,0))
        final = self.event("passed", "pending-1", effect="final")
        self.assertEqual((final["pending"], final["total"], final["remaining"]), (None, 1, 0))
        self.assertFalse(final["unsettled"])
        with self.assertRaises(ValueError):
            self.event("cancelled", "pending-1", effect="not-submitted")

    def test_confirmed_no_attempt_returns_the_hold_exactly_once(self):
        self.event("grant", "last", allow=1)
        self.event("begin", "first")
        self.event("unsettled", "first")
        row = self.event("cancelled", "first", effect="not-submitted")
        self.assertEqual((row["total"], row["remaining"]), (0, 1))
        with self.assertRaises(ValueError):
            self.event("cancelled", "first", effect="not-submitted")
        self.assertTrue(self.submit("next")["paused"])

    def test_no_reused_grants_or_unbounded_malformed_input(self):
        for value in (True, False, 0, -2, 1.2, 2**63, "2", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.event("grant", "bad", allow=value)
        with self.assertRaises(ValueError):
            self.event("begin", "bad", allow=2)
        self.assertFalse(self.store.exists())
        self.event("grant", "single-allocation", allow=1)
        for key in ("mail","renamed"):
            with self.assertRaises(ValueError):
                self.event("grant", "single-allocation", key, allow=2)
        self.event("pause", "pause", "other")
        with self.assertRaises(ValueError):
            self.event("resume", "single-allocation", "other", allow=1)
        self.assertEqual(self.choose("B")["attempts"]["active_project_pauses"], [])

    def test_diagnosis_is_explicit_redacted_read_only_and_not_a_grant(self):
        self.event("pause", "secret-decision")
        self.event("begin", "secret-request", "receipt", goal="secret-goal")
        before = self.store.read_bytes()
        for key in ("mail", "receipt"):
            args = dict(project_id="A", condition=key, cross=True)
            with self.assertRaises(ValueError):
                resolve("evidence","codex",**args)
            out = resolve("evidence", "codex", diagnose=True, **args)
            self.assertTrue(out["diagnostic_only"])
            self.assertNotIn("secret", str(out))
            self.assertEqual(out["attempts"]["pending"], ["receipt"])
            self.assertEqual(out["attempts"]["active_project_pauses"], ["mail"])
            with self.assertRaises(ValueError):
                self.choose(condition=key, diagnose=True)
            with self.assertRaises(ValueError):
                resolve("evidence", "codex", diagnose=True, request="charge", bound=1, **args)
            with self.assertRaises(ValueError):
                attempts.guard("A", key)
        self.choose(condition="independent")
        self.assertFalse(attempts.status("A","independent")["recorded"])
        args = ["--project-id", "A", "--current", "codex", "--diagnose"]
        self.cli("resolve", "evidence", *args, error=True)
        self.cli("resolve", "proposals", *args, "--condition","mail", error=True)
        self.assertTrue(self.cli("resolve", "analysis", *args, "--condition","mail")["diagnostic_only"])
        self.assertEqual(before, self.store.read_bytes())
        quota.set_rule("chatgpt", "A", "disabled")
        with self.assertRaises(ValueError):
            resolve("evidence","codex",project_id="A",condition="mail",diagnose=True)

    def test_separate_processes_contend_for_one_slot(self):
        self.event("grant", "last", allow=1)
        args = [sys.executable, "-B", str(Path(__file__).with_name("attempts.py")),
                "begin", "--project-id", "A", "--condition", "mail", "--evidence", "ref", "--ticket"]
        env = dict(os.environ, LOCALAPPDATA=str(self.folder), PYTHONUTF8="1")
        with subprocess.Popen([*args,"a"], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as a, \
                subprocess.Popen([*args,"b"], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as b:
            outputs = [process.communicate(timeout=30) for process in (a, b)]
            self.assertEqual(sorted([a.returncode,b.returncode]), [0,2], outputs)
        row = attempts.status("A","mail")
        self.assertEqual((row["registrations"],row["remaining"]), (1,0))
        self.assertIn(row["pending"], ("a","b"))

    def test_pause_is_a_unique_decision_and_survives_late_results(self):
        self.event("grant", "once", allow=1)
        self.event("begin", "request")
        with self.assertRaises(ValueError):
            self.event("pause", "once")
        self.event("pause", "hold")
        self.event("passed", "request", effect="final")
        with self.assertRaises(ValueError):
            self.event("resume", "hold", allow=1)
        with self.assertRaises(ValueError):
            self.event("grant", "hold", key="other", allow=1)
        with self.assertRaises(ValueError):
            self.event("begin", "second")
        row = attempts.list_project("A")["conditions"]["mail"]
        self.assertEqual((row["pause_ref"], row["last_evidence"]), ("ref-hold", "ref-request"))
        self.event("resume", "new-decision", allow=1)
        with self.assertRaises(ValueError):
            self.event("pause", "new-decision", key="other")
        self.assertNotIn("pause_ref", attempts.list_project("A")["conditions"]["mail"])

    def test_legacy_pending_uses_exact_ticket_even_after_schema_upgrade(self):
        preferences.set_preference(project_id="A", mode="go")
        with closing(sqlite3.connect(self.store)) as db, db:
            db.execute(attempts.SCHEMA)
            db.execute("INSERT INTO attempt_event(project,subject,action,ticket,evidence) "
                       "VALUES('A','mail','begin','request-1 ','basis')")
        self.event("pause", "stop", key="other")
        with self.assertRaises(ValueError):
            self.event("passed", "request-1", effect="final")
        self.event("unsettled", "request-1 ")
        row = self.event("passed", "request-1 ", effect="final")
        self.assertEqual((row["total"], row["pending"]), (1, None))
        with self.assertRaises(ValueError):
            self.event("begin", "request-2 ")
        with self.assertRaises(ValueError):
            self.event("pause", "stop ")

    def test_legacy_history_is_read_only_until_a_verified_write(self):
        preferences.set_preference(project_id="A",mode="go")
        insert = "INSERT INTO attempt_event(project,subject,action,ticket,evidence) VALUES('A','mail',?,?,'ref')"
        with closing(sqlite3.connect(self.store)) as db, db:
            db.execute(attempts.SCHEMA)
            for i in range(3):
                for action in ("begin","failed"):
                    db.execute(insert,(action,str(i)))
            db.execute(insert,("resume","legacy"))
            db.execute(insert,("begin","open"))
        before = self.store.read_bytes()
        row = attempts.status("A","mail")
        self.assertEqual((row["paused"],row["streak"],row["legacy_unverified"]), (True,3,True))
        self.assertEqual(attempts.list_project("A")["conditions"]["mail"]["pending"], "open")
        self.assertEqual(self.choose()["attempts"]["active_project_pauses"], ["mail"])
        with self.assertRaises(ValueError):
            self.event("resume","wrong", allow=1)
        self.assertEqual(before, self.store.read_bytes())
        self.event("failed","open",effect="final")
        with self.assertRaises(ValueError):
            self.event("resume","unknown")
        self.event("resume","reconciled",allow=1)
        self.assertEqual(self.submit("fourth")["streak"],5)
        with closing(sqlite3.connect(self.store)) as db, db:
            with self.assertRaisesRegex(sqlite3.IntegrityError, "Update the attempt writer"):
                db.execute(insert,("begin","old-writer"))
        self.assertEqual(preferences.read_preference("A")["effective"], "go")
