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
from routing.resolve import model_family, named, resolve, proposal_targets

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


class NamedTests(RoutingCase):
    args = ("named", "--current", "codex", "--project-id", "A", "--role", "proposals", "--cross")

    def test_registered_identities_do_not_extend_automatic_choices(self):
        for alias, expected, flags in (("carbon", "gemini-4-carbon", ()),
                                       ("Opus", "claude-opus-5-5", ("--allow-opus",))):
            result = self.cli("resolve", *self.args, "--model", alias, *flags)
            self.assertEqual(result["target"], dict(providerInstanceId="antigravity", model=expected,
                                                     options={"thought_level": "high"}))
            self.assertEqual((result["pool"], result["billing"], result["limits"]),
                             ("gemini", "subscription", []))
        self.assertEqual(model_family("gemini-4-carbon"), "gemini")
        self.assertFalse(self.store.exists())
        with self.assertRaises(ValueError):
            self.choose(model="carbon")
        self.registration.write_text(LOCAL + '[eligible]\nimplementation=["carbon"]\n')
        with self.assertRaisesRegex(ValueError, "qualification"):
            strategy.change()

    def test_invalid_names_and_inapplicable_options_have_no_target(self):
        for flags, reason in (
            (["--model", "opus"], "限量 Opus"),
            (["--model", "claude-opus-5-6"], "未登记"),
            (["--model", "carbon", "--harness", "claudeAgent"], "无匹配"),
            (["--model", "opus", "--model", "carbon"], "只能指定一次"),
            (["--model", "neon"], "多种登记组合"),
            (["--model", "carbon", "--request", "id", "--bound", "1"], "unrecognized arguments"),
            (["--model", "carbon", "--mode", "continue"], "unrecognized arguments"),
        ):
            with self.subTest(flags=flags):
                proc = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("resolve.py")),
                                       *self.args, *flags], env=dict(os.environ, LOCALAPPDATA=str(self.folder),
                                                                   PYTHONUTF8="1"),
                                      capture_output=True, encoding="utf8")
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(proc.stdout, "")
                self.assertIn(reason, proc.stderr)
        self.assertFalse(self.store.exists())

    def test_multiple_instances_and_billing_are_not_ranked(self):
        self.registration.write_text(LOCAL + '[routes.extra]\nharness="antigravity"\npool="extra"\n'
                                     'models=["carbon"]\nverified=["analysis"]\nbilling="metered"\n')
        def lookup(**kw):
            return named("codex", "A", "analysis", model="carbon", cross=True, **kw)
        with self.assertRaisesRegex(ValueError, "extra.*metered"):
            lookup()
        with self.assertRaisesRegex(ValueError, "按量"):
            lookup(harness="extra")
        self.assertEqual(lookup(harness="antigravity")["pool"], "gemini")
        with self.assertRaisesRegex(ValueError, "无匹配"):
            named("codex", "A", "analysis", model="neon", harness="extra", cross=True)
        with self.assertRaisesRegex(ValueError, "无匹配"):
            named("codex", "A", "analysis", model="carbon")
        self.assertFalse(self.store.exists())

    def test_project_and_global_limits_and_attempts_are_read_only(self):
        def lookup(project="A", **kw):
            return named("codex", project, "analysis", model="carbon", cross=True, **kw)
        quota.set_rule("gemini", None, "reserved", ["analysis"])
        quota.set_rule("gemini", "A", "tight")
        self.assertEqual({r["state"] for r in lookup()["limits"]}, {"tight", "reserved"})
        with self.assertRaisesRegex(ValueError, "受限"):
            named("codex", "A", "review", model="carbon", cross=True)
        attempts.record("A", "upload", "pause", "stop", "ref")
        before = self.store.read_bytes()
        with self.assertRaisesRegex(ValueError, "paused condition"):
            lookup(condition="upload")
        self.assertEqual(lookup()["attempts"]["active_project_pauses"], ["upload"])
        self.assertEqual(before, self.store.read_bytes())
        quota.set_rule("gemini", "A", "exhausted")
        with self.assertRaisesRegex(ValueError, "受限"):
            lookup()
        self.assertEqual(lookup("B")["pool"], "gemini")
        quota.set_rule("gemini", None, "disabled")
        with self.assertRaisesRegex(ValueError, "受限"):
            lookup("B")

    def test_shared_pool_does_not_transfer_verification_or_options(self):
        def lookup(instance, role):
            return named("codex", "A", role, cross=True, model="ds", harness=instance, effort="high")
        for instance, option in (("claudeAgent", "effort"), ("opencode", "variant")):
            result = lookup(instance, "implementation")
            self.assertEqual(result["pool"], "go")
            self.assertEqual(result["target"]["options"], {option: "high"})
        self.assertEqual(lookup("claudeAgent", "research")["target"]["providerInstanceId"], "claudeAgent")
        with self.assertRaisesRegex(ValueError, "未核实"):
            lookup("opencode", "research")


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
            # This override deliberately narrows the role to the two original GPT models.
            self.assertEqual(route["alternatives"], [old["target"], old["alternatives"][0]])
            self.assertEqual(old["alternatives"][1]["model"], "gemini-4-neon")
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

    def test_each_recovery_failure_stops_even_with_balance(self):
        self.fail_three()
        self.event("resume", "two-repairs", allow=2)
        fourth = self.submit("fourth")
        self.assertEqual((fourth["streak"], fourth["window_failures"], fourth["remaining"]), (4, 1, 1))
        self.assertTrue(fourth["paused"])
        with self.assertRaisesRegex(ValueError, "paused condition"):
            self.event("begin", "fifth")
        with self.assertRaisesRegex(ValueError, "paused condition"):
            self.choose(condition="mail")
        self.event("resume", "use-balance")
        fifth = self.submit("fifth")
        self.assertEqual((fifth["window_failures"], fifth["remaining"], fifth["paused"]), (1, 0, True))
        self.event("resume", "more-repairs", allow=2)
        sixth = self.submit("sixth")
        self.assertEqual((sixth["streak"], sixth["window_failures"], sixth["remaining"]), (6, 1, 1))
        self.assertTrue(sixth["paused"])
        with self.assertRaises(ValueError):
            self.event("begin", "seventh")
        self.event("begin", "independent", key="other")
        self.event("passed", "independent", key="other", effect="final")
        self.assertTrue(attempts.status("A", "mail")["paused"])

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

    def test_unbounded_resume_stops_on_each_failure_until_pass(self):
        self.fail_three()
        args = ("--project-id", "A", "--condition", "mail")
        for i in range(4, 7):
            self.event("resume", f"ok-{i}")
            self.choose(condition="mail")
            row = self.submit(str(i))
            self.assertEqual((row["streak"], row["paused"], row["remaining"]), (i, True, None))
            with self.assertRaisesRegex(ValueError, "paused condition"):
                self.event("begin", "blocked")
            with self.assertRaisesRegex(ValueError, "paused condition"):
                self.choose(condition="mail")
        before = self.store.read_bytes()
        info = self.cli("resolve", "evidence", "--current", "codex", "--diagnose", *args)
        self.assertTrue(info["diagnostic_only"])
        self.assertEqual(info["attempts"]["active_project_pauses"], ["mail"])
        self.assertEqual(before, self.store.read_bytes())
        self.event("resume", "new-ok")
        row = self.submit("7", "passed")
        self.assertEqual((row["failures"], row["streak"], row["window_failures"]), (6, 0, 0))
        self.assertFalse(self.submit("8")["paused"])
        self.assertFalse(self.submit("9")["paused"])
        self.assertTrue(self.submit("10")["paused"])

    def test_cancelled_recovery_refunds_only_the_hold(self):
        self.event("grant", "five", allow=5)
        self.fail_three()
        self.event("resume", "bounded", allow=2)
        self.event("begin", "uncertain")
        self.event("unsettled", "uncertain")
        with self.assertRaises(ValueError):
            self.event("resume", "duplicate")
        row = self.event("cancelled", "uncertain", effect="not-submitted")
        self.assertEqual((row["streak"], row["window_failures"], row["paused"]), (3, 0, False))
        self.assertEqual((row["remaining"], row["resume_remaining"], row["total"]), (2, 2, 3))
        fourth = self.submit("retry")
        self.assertEqual((fourth["remaining"], fourth["resume_remaining"], fourth["paused"]), (1, 1, True))

    def test_old_v2_inflight_after_fourth_failure_can_still_settle(self):
        self.fail_three()
        self.event("resume", "old-decision", allow=3)
        self.submit("fourth")
        # The previous v2 writer could issue another ticket without a new
        # decision. Preserve that real hold and reconcile only its own result.
        with closing(sqlite3.connect(self.store)) as db, db:
            db.execute("INSERT INTO attempt_event(project,subject,action,ticket,evidence,event_version) "
                       "VALUES('A','mail','begin','old-fifth','old-ref',2)")
        before = self.store.read_bytes()
        row = attempts.list_project("A")["conditions"]["mail"]
        self.assertEqual((row["paused"], row["pending"], row["remaining"]), (True, "old-fifth", 1))
        self.assertEqual(before, self.store.read_bytes())
        with self.assertRaises(ValueError):
            self.event("resume", "too-soon")
        self.event("unsettled", "old-fifth")
        result = self.event("failed", "old-fifth", effect="final")
        self.assertEqual((result["streak"], result["total"], result["paused"]), (5, 5, True))
        self.event("resume", "reconciled")
        self.assertEqual(self.submit("sixth", "passed")["remaining"], 0)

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


class SelectionTests(RoutingCase):
    def test_complex_coordinator_max_is_explicit_and_role_bound(self):
        def pick(role="complex_coordination", **options):
            return resolve(role, "codex", project_id="A", cross=True, details=True, **options)

        self.assertEqual(pick("coordination")["target"]["options"], {"thought_level": "high"})
        for flags in ({}, {"harness": "codex"}, {"model": "AS"}):
            self.assertEqual(pick(**flags)["target"]["options"], {"reasoningEffort": "xhigh"})
        launch = pick("coordination", complex_work=True, upgrade=True, mode="launch")
        self.assertEqual(launch["modelSelection"], dict(instanceId="codex", model="gpt-6.3-astra",
                                                       options={"reasoningEffort": "max"}))
        self.assertEqual(pick(effort="Max")["target"], launch["target"])
        bound = dict(mode="continue", thread="O", harness="codex", model="gpt-6.3-astra", effort="max")
        self.assertEqual(pick(**bound)["target"], launch["target"])
        with self.assertRaisesRegex(ValueError, "not approved"):
            pick("coordination", **bound, constraint_source="user")
        with self.assertRaises(ValueError):
            pick("coordination", model="AS", effort="max")

        self.persist('schema=1\n[choices]\ncomplex_coordination=["neon_xhigh"]')
        with self.assertRaises(ValueError):
            pick(upgrade=True)
        self.assertEqual(pick(**bound)["action"], "continue")
        quota.set_rule("chatgpt", "A", "disabled")
        with self.assertRaisesRegex(ValueError, "restricted"):
            pick(**bound)

    def test_named_new_and_exact_bound(self):
        opts = dict(project_id="A", cross=True, details=True)
        for task, level in (("implementation", "medium"), ("backend", "high"), ("analysis", "xhigh")):
            self.assertEqual(resolve(task, "codex", model="AS", **opts)["target"]["options"],
                             {"reasoningEffort": level})
        named = resolve("backend", "codex", model="astra", effort="XHigh", mode="launch", **opts)
        self.assertEqual(named["modelSelection"]["options"], {"reasoningEffort": "xhigh"})
        self.assertTrue(named["query_constraints"]["upgrade"])
        self.assertTrue(named["baseline_diff"]["target_changed"])
        self.assertEqual(resolve("coordination", "codex", model="Neo", **opts)["target"]["options"],
                         {"thought_level": "high"})
        self.assertEqual(resolve("evidence", "codex", model="Terra", effort="xhigh", **opts)["target"],
                         resolve("evidence", "codex", terra_xhigh=True, **opts)["target"])
        self.assertTrue(self.choose(model="DS", harness="opencode")["query_constraints"]["manual"])
        self.assertEqual(self.choose(effort="medium")["target"]["providerInstanceId"], "codex")
        for args in (dict(model="nova"), dict(model="AS", effort="max"), dict(model="as", harness="opencode"),
                     dict(model="ds", mode="continue", thread="D", harness="opencode", effort="high")):
            with self.assertRaises(ValueError):
                self.choose(**args)
        self.persist('schema=1\n[choices]\nimplementation=["medium"]\nevidence=["claude_ds"]\nanalysis=["neon_xhigh"]')
        for task, flags in (("implementation", dict(model="DS")), ("evidence", dict(terra=True)),
                            ("analysis", dict(model="as", effort="max"))):
            with self.assertRaises(ValueError):
                resolve(task, "codex", **opts, **flags)

    def test_delivery_upgrades_follow_model_order_pressure_and_binding(self):
        opts = dict(cross=True, project_id="A", details=True)
        for role in ("backend", "stateful", "delivery"):
            def pick(**kw):
                return resolve(role, "codex", **opts, **kw)
            with self.subTest(role=role):
                self.assertEqual(pick()["pool"], "chatgpt")
                self.assertEqual(pick(upgrade=True)["pool"], "chatgpt")
                target = pick(model="Neo", effort="XHigh", mode="launch")
                self.assertEqual(target["modelSelection"], dict(instanceId="antigravity",
                    model="gemini-4-neon", options={"thought_level": "xhigh"}))
                self.assertTrue(target["query_constraints"]["upgrade"])
                self.assertTrue(target["baseline_diff"]["target_changed"])
                binding = dict(mode="continue", thread="D", harness="antigravity",
                               model="gemini-4-neon", effort="xhigh")
                self.assertEqual(pick(**binding)["target"], target["target"])
                with self.assertRaises(ValueError):
                    pick(model="neon", effort="xhigh", harness="codex")
                with self.assertRaises(ValueError):
                    pick(model="neon", effort="xhigh", exclude="gemini")
                for state in ("tight", "reserved", "exhausted", "disabled"):
                    quota.set_rule("chatgpt", "A", state, ["review"] if state=="reserved" else [])
                    self.assertEqual(pick()["target"]["options"], {"thought_level":"high"})
                    self.assertEqual(pick(effort="xhigh")["target"], target["target"])
                    self.assertEqual(pick(upgrade=True)["target"], target["target"])
                quota.set_rule("chatgpt", "A", "normal")
                self.persist(f'schema=1\n[choices]\n{role}=["neon","high"]')
                self.assertEqual(pick(upgrade=True)["pool"], "gemini")
                self.persist(f'schema=1\n[choices]\n{role}=["high"]')
                with self.assertRaises(ValueError):
                    pick(model="Neo", effort="xhigh")
                self.assertEqual(pick(**binding)["target"], target["target"])
                quota.set_rule("gemini", "A", "exhausted")
                with self.assertRaises(ValueError):
                    pick(**binding)
                quota.set_rule("gemini", "A", "normal")
                self.persist("schema=1")

    def test_implementation_upgrade_is_local_and_explicit(self):
        source = 'schema=1\n[choices]\nimplementation=["claude_ds","neon","medium"]'
        opts = dict(model="neon", effort="xhigh")
        self.registration.write_text(LOCAL+'[eligible]\nimplementation=["neon"]')
        self.persist(source)
        with self.assertRaises(ValueError):
            self.choose(**opts)
        self.registration.write_text(LOCAL+'[eligible]\nimplementation=["neon","neon_xhigh"]')
        preferences.set_preference(project_id="A", mode="gemini")
        self.assertEqual(self.choose()["target"]["options"], {"thought_level":"high"})
        self.assertEqual(self.choose(**opts)["target"]["options"], {"thought_level":"xhigh"})
        self.assertEqual(self.choose(upgrade=True)["target"], self.choose(**opts)["target"])
        with self.assertRaises(ValueError):
            self.persist('schema=1\n[choices]\nimplementation=["neon_xhigh"]')
        self.persist(CHANGE)
        with self.assertRaises(ValueError):
            self.choose(**opts)
        self.assertEqual(self.choose(mode="continue", thread="D", harness="antigravity",
                                    model="gemini-4-neon", effort="xhigh")["action"], "continue")

    def test_review_focus_limits_and_binding(self):
        def pick(focus, author="gpt", **extra):
            return resolve("review", "codex", project_id="A", cross=True, details=True,
                           author=author, focus=focus, **extra)
        self.assertIn("warning", pick(None))
        self.assertEqual(pick("code")["pool"], "chatgpt")
        self.assertEqual(pick("design")["pool"], "gemini")
        self.assertEqual(pick("ui", "deepseek", complex_work=True)["pool"], "gemini")
        self.assertEqual(pick("ui", "gemini")["pool"], "chatgpt")
        self.assertEqual(pick("code", different_family=True)["pool"], "gemini")
        self.assertEqual(pick("code", mode="continue", harness="antigravity", thread="R", reviewer="R",
                              participants=["D"], model="gemini-4-neon", effort="high")["pool"], "gemini")
        with self.assertRaises(ValueError):
            pick("code", critical=True, model="Opus")
        self.assertEqual(pick("code", critical=True, model="Opus", allow_opus=True)["pool"], "gemini")
        quota.set_rule("chatgpt", "A", "tight")
        self.assertEqual(pick("code")["pool"], "gemini")

    def test_three_independent_deliveries_only_waive_duplicate_specialist(self):
        def pick(author, **kw):
            return resolve("review", "codex", project_id="A", cross=True, details=True, competition=True,
                           high_value=True, complex_work=True, author=author, **kw)["query_constraints"]["tier"]
        families = ["gpt", "gemini", "claude"]
        attested = dict(judged_families=families, judgment_scope="version 2; three independent receipts")
        self.assertEqual(pick("mixed", judged_families=families), "special")
        self.assertEqual(pick("gpt", judged_families=families[:2], judgment_scope="v2"), "special")
        self.assertEqual(pick("gpt", **attested, require_special=True), "special")
        with self.assertRaisesRegex(ValueError, "limited"):
            pick("gpt", model="opus")
        self.assertEqual(pick("mixed", **attested), "mixed")
        self.assertEqual(pick("gpt", **attested), "complex")
        for kwargs in (dict(different_family=True), dict(reviewer="A", participants=["A"])):
            with self.assertRaises(ValueError):
                pick("mixed", **attested, **kwargs)

    def test_competition_seats_and_material_are_independent(self):
        def pick(**kw):
            return proposal_targets("codex", project_id="A", cross=True, details=True, **kw)
        lead = dict(leader_model="gpt-6.3-astra", leader_effort="max")
        for role, n in (("host", 2), ("author", 1)):
            self.assertEqual(len(pick(comparison="standard", leader_role=role, **lead)["targets"]), n)
        for material in ("draft", "problem"):
            r = pick(comparison="independent", material=material, allow_opus=True, **lead)
            self.assertEqual(len(r["targets"]), 3)
            self.assertEqual(len({t["providerInstanceId"] for t in r["targets"]}), 2)
            self.assertEqual(r["material"], material)
        for author, expected in (("gpt-6.1-terra", ["gemini", "claude"]),
                                 ("gemini-4-hydrogen", ["gpt", "claude"]), ("mixed", ["gpt", "gemini"])):
            r = pick(comparison="panel", draft_author=author, leader_model="gemini-4-neon",
                     leader_effort="high", allow_opus=True)
            self.assertEqual([s["family"] for s in r["seats"]], expected)
        self.assertEqual(len(pick(comparison="independent", exclude_family=["claude"])["targets"]), 2)
        with self.assertRaisesRegex(ValueError, "limited"):
            pick(comparison="independent")
        quota.set_rule("chatgpt", "A", "disabled")
        panel = pick(comparison="panel", draft_author="gpt", allow_opus=True)
        self.assertEqual(len(panel["targets"]), 2)
        with self.assertRaisesRegex(ValueError, "restricted"):
            pick(comparison="independent", allow_opus=True)
        binding = dict(mode="continue", harness="antigravity", thread="prior", model="claude-opus-5-5")
        continued = pick(**binding, effort="high", allow_opus=True)
        self.assertEqual(continued["thread"], "prior")
        self.assertEqual(continued["targets"], [s["target"] for s in panel["seats"] if s["family"] == "claude"])
        with self.assertRaisesRegex(ValueError, "limited"):
            pick(**binding, effort="high")
        with self.assertRaises(ValueError):
            pick(**binding, effort="xhigh", allow_opus=True)
        with self.assertRaises(ValueError):
            pick(**binding, effort="high", allow_opus=True, comparison="panel", draft_author="gpt")

    def test_panel_from_scratch_counts_a_qualified_author_once(self):
        def panel(**kw):
            return proposal_targets("codex", project_id="A", cross=True, comparison="panel",
                                    material="problem", allow_opus=True, **kw)
        author = dict(leader_role="author", leader_model="gpt-6.3-astra", leader_effort="max")
        plan = panel(**author)
        self.assertEqual([s["host_contributes"] for s in plan["seats"]], [True, False, False])
        self.assertEqual([t["model"] for t in plan["targets"]], ["gemini-4-neon", "claude-opus-5-5"])
        for invalid in (dict(leader_role="host"), dict(leader_effort="high"), dict(draft_author="gpt"),
                        dict(leader_model="gemini-4-neon"), dict(exclude_family=["claude"])):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                panel(**{**author, **invalid})

    def test_bound_reviewer_rechecks_identity_and_participation(self):
        binding = dict(project_id="A", cross=True, author="gpt", focus="code", complex_work=True,
                       mode="continue", thread="original", harness="antigravity",
                       model="gemini-4-neon", effort="xhigh")

        def follow(reviewer, participants):
            return resolve("review", "codex", reviewer=reviewer, participants=participants, **binding)

        self.assertEqual(follow("original", ["D"])["thread"], "original")
        for reviewer, participants in (("other", ["D"]), ("original", []), ("original", ["D", "original"])):
            with self.subTest(reviewer=reviewer, participants=participants), self.assertRaises(ValueError):
                follow(reviewer, participants)

    def test_status_one_snapshot_never_writes(self):
        from routing.resolve import status
        with patch.object(strategy, "snapshot", wraps=strategy.snapshot) as snap:
            view = status("codex", "A", cross=True)
            snap.assert_called_once()
        self.assertEqual(len(view["roles"]), 13)
        for task, row in view["roles"].items():
            self.assertEqual(row["target"], resolve(task, "codex", cross=True, project_id="A"))
        self.assertFalse(self.store.exists())
        local = self.cli("resolve", "status", "--project-id", "A", "--current", "codex")
        self.assertNotEqual(local["roles"]["implementation"], view["roles"]["implementation"])
        preferences.set_preference(project_id="unrelated", mode="gemini")
        self.assertNotIn("unrelated", json.dumps(status("codex", "A")))
        limited = status("codex", "A", cross=True, exclude="chatgpt")
        self.assertEqual(limited["roles"]["delivery"]["pool"], "gemini")
        stopped = status("codex", "A", cross=True, exclude=["chatgpt", "gemini"])
        self.assertIn("unavailable", stopped["roles"]["delivery"])


class LayeredSettingsTests(RoutingCase):
    END = "2099-01-01T00:00:00Z"

    def test_expiry_uses_all_layers_and_hidden_base(self):
        set_pref = preferences.set_preference
        set_pref(project_id=None, mode="go")
        set_pref(project_id=None, mode="gemini", until="2098-12-31T22:00:00Z")
        value = set_pref(project_id="A", mode="chatgpt", until=self.END)
        self.assertEqual(value["after_expiry"]["effective"], "go")
        value = set_pref(project_id="A", mode="gemini", base_only=True)
        self.assertEqual(value["after_expiry"]["source"], "project")
        self.assertEqual(value["effective"], "chatgpt")
        value = set_pref(project_id="A", mode="inherit", base_only=True)
        self.assertEqual(value["after_expiry"]["source"], "global")
        self.assertEqual(set_pref(project_id="A", clear_temporary=True)["effective"], "gemini")
        set_pref(project_id="A", mode="default", until=self.END)
        self.assertEqual(set_pref(project_id="A", mode="go")["project_until"], None)
        self.assertEqual(set_pref(project_id="A", mode="inherit")["source"], "global")
        set_pref(project_id=None, mode="gemini", until=self.END)
        set_pref(project_id=None, mode="default", base_only=True)
        self.assertEqual(set_pref(project_id="A", mode="chatgpt", until=self.END)["after_expiry"]["source"], "default")
        for invalid in (dict(mode="go", base_only=True, until=self.END), dict(clear_temporary=True, mode="go")):
            with self.assertRaises(ValueError):
                set_pref(project_id="A", **invalid)

    def test_layers_intersect_and_expire(self):
        def pressure(role, time=None):
            return quota.pressure(quota.snapshot("A", now=time), "gemini", role)
        for state in ("normal", "tight"):
            quota.set_rule("gemini", "A", "disabled")
            quota.set_rule("gemini", "A", state, until=self.END)
            self.assertIsNone(pressure("testing"))
            self.assertIsNone(pressure("testing", preferences.deadline(self.END)))
        quota.set_rule("gemini", "A", "reserved", ["testing", "review"])
        quota.set_rule("gemini", "A", "reserved", ["coordination", "review"], self.END)
        self.assertEqual([pressure(r) for r in ("testing", "review", "coordination")], [None, 0, None])
        quota.set_rule("gemini", "A", "normal")
        self.assertIsNone(pressure("testing"))
        quota.set_rule("gemini", "A", clear_temporary=True)
        self.assertEqual(pressure("testing"), 0)

    def test_migration_blocks_old_clients_and_round_trips_without_resurrection(self):
        with quota.transaction() as db:
            db.execute("INSERT INTO preference VALUES('A','go',?)", (self.END,))
            db.execute("INSERT INTO preference VALUES('B','retired','2001-01-01T00:00:00Z')")
            db.execute("INSERT INTO pool_rule VALUES('A','go','disabled','[]',NULL)")
            db.execute("INSERT INTO spending VALUES('ticket','A','cash','review','codex',7,NULL)")
        original = self.store.read_bytes()
        view = strategy.settings()
        self.assertEqual(view["before"], view["after"])
        self.assertEqual(original, self.store.read_bytes())
        strategy.settings(expect=view["preview"])
        with quota.transaction() as db:
            for stmt in ("DELETE FROM preference WHERE project='A'",
                         "SELECT project, mode, until_utc FROM preference",
                         "SELECT * FROM pool_rule WHERE project='A'",
                         "INSERT OR REPLACE INTO pool_rule VALUES('A','go','normal','[]',NULL)",
                         "INSERT INTO preference VALUES('A','gemini',NULL)"):
                with self.assertRaises(sqlite3.OperationalError):
                    db.execute(stmt)
            self.assertEqual(db.execute("SELECT request, bound FROM spending").fetchone(), ("ticket", 7))
        preferences.set_preference(project_id="A", mode="gemini", base_only=True)
        with self.assertRaisesRegex(ValueError, "overlapping"):
            strategy.settings(restore_layout=True)
        preferences.set_preference(project_id="A", clear_temporary=True)
        view = strategy.settings(restore_layout=True)
        strategy.settings(restore_layout=True, expect=view["preview"])
        with quota.transaction() as db:
            db.execute("DELETE FROM preference WHERE project='A'")
        strategy.settings(expect=strategy.settings()["preview"])
        self.assertEqual(preferences.read_preference("A")["effective"], "default")
        self.assertIsNone(quota.pressure(quota.snapshot("A"), "go", "testing"))

    def test_batch_previews_and_hidden_change_conflicts_are_atomic(self):
        changes = [dict(project_id="A", mode="chatgpt"), dict(project_id="B", mode="gemini"),
                   dict(project_id="B", pool="chatgpt", state="disabled", until=self.END)]
        view = strategy.settings(changes)
        self.assertFalse(self.store.exists())
        strategy.settings(changes, view["preview"])
        preferences.set_preference(project_id="A", mode="go", until=self.END)
        changes[1]["mode"] = "go"
        view = strategy.settings(changes)
        preferences.set_preference(project_id="A", mode="gemini", base_only=True)
        self.assertEqual(preferences.read_preference("A")["effective"], "go")
        with self.assertRaisesRegex(ValueError, "Stale"):
            strategy.settings(changes, view["preview"])
        self.assertEqual(preferences.read_preference("B")["effective"], "gemini")
        with self.assertRaises(ValueError):
            strategy.settings(changes + [dict(project_id=None, mode="unknown")])
        view = strategy.settings(changes)
        with ThreadPoolExecutor(max_workers=2) as workers:
            jobs = [workers.submit(strategy.settings, changes, view["preview"]) for _ in range(2)]
        self.assertEqual(sum(isinstance(job.exception(), ValueError) for job in jobs), 1)
        self.assertEqual(preferences.read_preference("B")["effective"], "go")

    def test_migrated_temporary_protections_cannot_be_silently_relaxed(self):
        sooner = "2098-01-01T00:00:00Z"
        with quota.transaction() as db:
            db.execute("INSERT INTO pool_rule VALUES('A','go','disabled','[]',?)", (self.END,))
        for state, until in (("normal", self.END), ("tight", sooner), ("exhausted", sooner)):
            with self.assertRaisesRegex(ValueError, "weaken"):
                quota.set_rule("go", "A", state, until=until)
        self.assertIsNone(quota.pressure(quota.snapshot("A", now=preferences.deadline(sooner)), "go", "implementation"))
        with strategy.reader() as db:
            self.assertEqual(preferences.layout(db), 1)
        strategy.settings(expect=strategy.settings()["preview"])
        self.assertEqual(self.choose()["pool"], "chatgpt")
        change = dict(project_id="A", pool="go", state="reserved", roles=["implementation"], until=self.END)
        with self.assertRaisesRegex(ValueError, "weaken"):
            strategy.settings([change])
        batch = [dict(change, replace_temporary=True)]
        strategy.settings(batch, strategy.settings(batch)["preview"])
        self.assertEqual(self.choose()["pool"], "go")
        for roles in (["review"], ["implementation", "testing"]):
            with self.assertRaisesRegex(ValueError, "weaken"):
                quota.set_rule("go", "A", "reserved", roles, self.END)
        quota.set_rule("go", "A", "exhausted", until=self.END)
        with self.assertRaises(ValueError):
            quota.set_rule("go", "A", "normal", replace_temporary=True)
        self.cli("quota", "set", "go", "tight", "--project-id", "A", "--until", sooner, error=True)
        self.cli("quota", "set", "go", "tight", "--project-id", "A", "--until", sooner,
                 "--replace-temporary")
        self.assertEqual(quota.pressure(quota.snapshot("A"), "go", "implementation"), 1)

    def test_eligibility_change_rejects_whole_batch_even_during_apply(self):
        extra = LOCAL + '[eligible]\nimplementation=["neon"]\n'
        self.registration.write_text(extra)
        self.persist('schema=1\n[choices]\nimplementation=["neon","medium"]')
        changes = [dict(project_id=k, mode="gemini") for k in ("A", "B")]
        token = strategy.settings(changes)["preview"]
        self.registration.write_text(LOCAL)
        self.assertNotEqual(strategy.settings(changes)["preview"], token)
        with self.assertRaisesRegex(ValueError, "Stale"):
            strategy.settings(changes, token)
        self.registration.write_text(extra)
        original = strategy.routes
        reads = []

        def revoke_on_readback(store, grants=None):
            if reads:
                self.registration.write_text(LOCAL)
            reads.append(True)
            return original(store, grants)
        with patch.object(strategy, "routes", side_effect=revoke_on_readback):
            with self.assertRaisesRegex(ValueError, "registration changed"):
                strategy.settings(changes, token)
        for key in ("A", "B"):
            self.assertEqual(preferences.read_preference(key)["project"], "inherit")

    def test_proposals_verified_alternate_does_not_rebind_or_change_family(self):
        self.registration.write_text(LOCAL + '[routes.second]\npool="other"\nharness="codex"\n'
                                     'verified=["proposals"]\nbilling="subscription"\nmodels=["max"]')
        def plan(**opts):
            return proposal_targets("codex", project_id="A", cross=True, details=True, **opts)
        args = dict(comparison="standard", leader_role="host")
        self.assertEqual(plan(**args)["targets"][0]["providerInstanceId"], "codex")
        quota.set_rule("chatgpt", "A", "disabled")
        self.assertEqual(plan(**args)["targets"][0]["providerInstanceId"], "second")
        with self.assertRaisesRegex(ValueError, "restricted"):
            plan(mode="continue", harness="codex", thread="author", model="gpt-6.3-astra", effort="max")
        quota.set_rule("other", "A", "reserved", ["review"])
        with self.assertRaisesRegex(ValueError, "restricted"):
            plan(**args)
