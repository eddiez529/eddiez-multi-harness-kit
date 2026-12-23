import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from routing import preferences, quota
from routing.resolve import resolve, proposal_targets

UNTIL = "2099-05-01T00:00:00Z"


class Resources(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(preferences, "STORE", self.root/"db"))

    def pick(self, task, **kwargs):
        return resolve(task, "codex", project_id="p", cross=True, **kwargs)

    def local(self, text):
        (self.root/"routing-local.toml").write_text(text, encoding="utf8")

    def test_dsh_acp_is_explicit_and_independent_with_shared_go_limit(self):
        self.local('[verified]\nopencode=["evidence"]\nclaudeAgent=["evidence"]')
        with self.assertRaisesRegex(ValueError, "unverified"):
            self.pick("evidence", harness="dsh")
        self.local('[verified]\ndsh=["evidence"]')
        target = self.pick("evidence", harness="dsh", mode="launch")
        model = '["opencode-go","opencode-go/glm-5.3"]'
        self.assertEqual(target["modelSelection"], dict(instanceId="dsh", model=model, options={}))
        self.assertEqual(target["pool"], "go")
        self.assertEqual(self.pick("evidence")["providerInstanceId"], "codex")
        self.assertEqual(self.pick("evidence", harness="dsh", mode="continue",
                                   thread="bound", model=model, effort="default")["action"], "continue")
        for wrong in ("high", "max"):
            with self.assertRaises(ValueError):
                self.pick("evidence", harness="dsh", mode="continue",
                          thread="bound", model=model, effort=wrong)
        for task in ("research", "implementation", "delivery"):
            with self.assertRaises(ValueError):
                self.pick(task, harness="dsh")
        with self.assertRaises(ValueError):
            self.pick("evidence", harness="dsh", exclude="go")
        self.local('[verified]\ndsh=["evidence"]\n[eligible]\nevidence=["dsh_glm"]')
        with self.assertRaisesRegex(ValueError, "Invalid additional qualification"):
            self.pick("evidence")

    def test_unverified_does_not_route_and_roles_are_specific(self):
        self.assertEqual(self.pick("implementation")["model"], "gpt-6.3-astra")
        self.assertEqual(self.pick("evidence")["model"], "gpt-6.1-terra")
        self.local('[verified]\nclaudeAgent=["implementation","evidence"]')
        for t in ("research", "ui_operation", "summary"):
            self.assertEqual(self.pick(t)["options"], {"reasoningEffort":"max"})
        self.assertEqual(self.pick("implementation")["options"], {"effort":"high"})
        self.assertEqual(self.pick("backend")["options"], {"reasoningEffort":"high"})
        self.assertEqual(self.pick("backend", upgrade=True)["options"], {"reasoningEffort":"xhigh"})
        self.assertEqual(self.pick("analysis", upgrade=True)["options"], {"reasoningEffort":"max"})
        quota.set_rule("chatgpt", None, "tight")
        self.assertEqual(self.pick("evidence")["providerInstanceId"], "claudeAgent")
        self.assertEqual(self.pick("research")["providerInstanceId"], "codex")
        self.assertEqual(self.pick("backend")["providerInstanceId"], "antigravity")

    def test_evidence_prefers_verified_go_and_respects_eligibility(self):
        self.local('[verified]\nclaudeAgent=["evidence"]')
        plan = self.pick("evidence", details=True)
        self.assertEqual(plan["target"]["providerInstanceId"], "claudeAgent")
        self.assertEqual(plan["target"]["options"], {"effort": "high"})
        terra = self.pick("evidence", terra=True)
        self.assertEqual(plan["alternatives"], [terra])
        self.assertEqual(self.pick("evidence", exclude="go"), terra)
        self.assertEqual(self.pick("implementation")["providerInstanceId"], "codex")
        quota.set_rule("go", None, "tight")
        self.assertEqual(self.pick("evidence"), terra)
        quota.set_rule("go", "p", "disabled")
        with self.assertRaises(ValueError):
            self.pick("evidence", harness="claudeAgent")

    def test_research_and_ui_have_opposite_defaults_and_separate_verification(self):
        self.local('[verified]\nclaudeAgent=["research"]')
        terra = self.pick("research", terra=True)
        deepseek = self.pick("research", harness="claudeAgent")
        self.assertEqual(self.pick("research"), deepseek)
        self.assertEqual(self.pick("ui_operation", details=True)["alternatives"], [])
        self.local('[verified]\nclaudeAgent=["research","ui_operation"]')
        ui = self.pick("ui_operation", details=True)
        self.assertEqual((ui["target"], ui["alternatives"]), (terra, [deepseek]))
        self.assertEqual(self.pick("research", details=True)["alternatives"], [terra])
        self.assertEqual(self.pick("ui_operation", exclude="chatgpt"), deepseek)
        self.assertEqual(self.pick("research", exclude="go"), terra)

    def test_opencode_requires_explicit_selection_even_with_go_preference(self):
        tasks = ["evidence", "research", "ui_operation", "implementation", "testing"]
        old = '[verified]\nopencode=' + json.dumps(tasks)
        preferences.set_preference(project_id="p", mode="go")
        for enabled in (False, True):
            self.local(old + ('\nclaudeAgent=' + json.dumps(tasks) if enabled else ''))
            for task in [*tasks, "batch"]:
                with self.subTest(task=task, enabled=enabled):
                    plan = resolve(task, "opencode", project_id="p", cross=True, details=True)
                    self.assertEqual(plan["target"]["providerInstanceId"], "claudeAgent" if enabled else "codex")
                    self.assertNotIn("opencode", [t["providerInstanceId"] for t in plan["alternatives"]])
                    legacy = self.pick(task, harness="opencode", details=True)
                    self.assertEqual(legacy["target"], dict(providerInstanceId="opencode",
                        model="opencode-go/deepseek-v4.1-flash", options={"variant": "high"}))
                    self.assertEqual(legacy["alternatives"], [])
                    with self.assertRaises(ValueError):
                        resolve(task, "opencode", project_id="p")
                    with self.assertRaises(ValueError):
                        self.pick(task, harness="opencode", exclude="go")
        self.local(old)
        with self.assertRaises(ValueError):
            self.pick("implementation", exclude="chatgpt")
        with self.assertRaises(ValueError):
            self.pick("evidence", harness="opencode", terra=True)

    def test_claude_agent_has_own_verification_and_shares_go(self):
        from routing.resolve import model_family
        self.local('[verified]\nopencode=["evidence"]')
        with self.assertRaises(ValueError):
            self.pick("evidence", harness="claudeAgent")
        self.local('[verified]\nopencode=["evidence"]\nclaudeAgent=["evidence"]')
        route = self.pick("evidence", harness="claudeAgent", details=True)
        self.assertEqual(route["pool"], "go")
        self.assertEqual(route["target"], dict(providerInstanceId="claudeAgent",
            model="opencode-go/deepseek-v4.1-flash", options={"effort": "high"}))
        self.assertEqual(model_family(route["target"]["model"]), "deepseek")
        self.assertEqual(self.pick("evidence")["providerInstanceId"], "claudeAgent")
        with self.assertRaises(ValueError):
            self.pick("delivery", harness="claudeAgent")
        with self.assertRaises(ValueError):
            resolve("evidence", "claudeAgent")
        self.assertEqual(len(proposal_targets("claudeAgent", route["target"]["model"],
            leader_effort="high", project_id="p", cross=True)), 2)
        quota.set_rule("go", "p", "disabled")
        self.assertEqual(self.pick("evidence")["providerInstanceId"], "codex")
        for provider in ("claudeAgent", "opencode"):
            with self.assertRaises(ValueError):
                self.pick("evidence", harness=provider)

    def test_batch_requests_use_implementation_without_expanding_old_grants(self):
        self.local('[verified]\nclaudeAgent=["batch","testing"]')
        self.assertEqual(self.pick("testing")["providerInstanceId"], "claudeAgent")
        for task in ("batch", "implementation"):
            self.assertEqual(self.pick(task)["providerInstanceId"], "codex")
        self.local('[verified]\nclaudeAgent=["implementation"]')
        self.assertEqual(self.pick("batch", details=True), self.pick("implementation", details=True))
        self.assertEqual(self.pick("batch")["options"], {"effort": "high"})
        self.assertEqual(self.pick("batch", exclude="go")["providerInstanceId"], "codex")

        with quota.transaction() as db:
            db.execute("INSERT INTO pool_rule VALUES(?,?,?,?,NULL)",
                       ("p", "go", "reserved", '["batch","testing"]'))
        before = preferences.STORE.read_bytes()
        self.assertEqual(self.pick("batch")["providerInstanceId"], "codex")
        self.assertEqual(self.pick("implementation")["providerInstanceId"], "codex")
        self.assertEqual(quota.snapshot("p")["go"][0]["roles"], ["testing"])
        self.assertEqual(preferences.STORE.read_bytes(), before)
        with self.assertRaises(ValueError):
            quota.set_rule("go", "p", "reserved", ["batch"])
        quota.set_rule("go", "p", "reserved", ["implementation"])
        self.assertEqual(self.pick("batch")["providerInstanceId"], "claudeAgent")

    def test_retired_only_reservation_blocks_and_unknown_names_still_fail(self):
        self.local('[verified]\nclaudeAgent=["implementation","testing","batch"]')
        with quota.transaction() as db:
            db.execute("INSERT INTO pool_rule VALUES(?,?,?,?,NULL)",
                       ("", "go", "reserved", '["batch"]'))
        for task in ("implementation", "batch", "testing"):
            self.assertEqual(self.pick(task)["providerInstanceId"], "codex")
        self.local('[verified]\nclaudeAgent=["batch","typo"]')
        with self.assertRaises(ValueError):
            self.pick("implementation")

    def test_old_batch_hold_counts_until_settled_by_original_request(self):
        self.local('[routes.backup]\npool="cash"\nharness="codex"\nverified=["implementation"]\n'
                   'models=["medium"]\nbilling="metered"')
        quota.authorize("cash", "p", 10, UNTIL)
        with quota.transaction() as db:
            db.execute("INSERT INTO spending VALUES(?,?,?,?,?,?,NULL)",
                       ("old", "p", "cash", "batch", "backup", 7))
        with self.assertRaisesRegex(ValueError, "Budget exceeded"):
            self.pick("implementation", harness="backup", request="new", bound=4)
        quota.settle("cash", "p", "old", 6)
        self.pick("batch", harness="backup", request="new", bound=4)
        with quota.transaction() as db:
            rows = db.execute("SELECT request,role,actual FROM spending ORDER BY request").fetchall()
        self.assertEqual(rows, [("new", "implementation", None), ("old", "batch", 6)])

    def test_project_and_global_intersect_for_all_routes(self):
        quota.set_rule("gemini", None, "reserved", ["coordination"])
        quota.set_rule("gemini", "p", "normal")
        self.assertEqual(self.pick("coordination")["providerInstanceId"], "antigravity")
        self.assertEqual(self.pick("ui_design")["providerInstanceId"], "codex")
        with self.assertRaises(ValueError):
            self.pick("review", author="gpt", different_family=True)
        quota.set_rule("gemini", None, "normal")
        quota.set_rule("gemini", "p", "disabled")
        for current in ("codex", "antigravity"):
            with self.assertRaises(ValueError):
                proposal_targets(current, "gemini-4-neon", leader_effort="xhigh", cross=True, project_id="p")
        self.assertEqual(len(proposal_targets("codex", "gpt-6.3-astra", leader_effort="max",
                                             cross=True, project_id="b")), 1)
        self.assertEqual(len(proposal_targets("opencode", "opencode-go/deepseek-v4.1-flash",
                                             leader_effort="max", cross=True, project_id="b")), 2)
        quota.set_rule("chatgpt", "p", "exhausted")
        for t, args in [("review",dict(author="gpt")), ("research",dict(terra=True)), ("backend",{})]:
            with self.assertRaises(ValueError):
                self.pick(t, **args)

    def test_independence_and_special_tiers(self):
        for author in ("deepseek", "deepseek-v4.1-flash", "opencode-go/deepseek-v4.1-flash"):
            r = self.pick("review", author=author, reviewer="r", participants=["o","d"])
            self.assertEqual(r["options"], {"reasoningEffort":"high"})
        with self.assertRaises(ValueError):
            self.pick("review", author="gpt", reviewer="r", participants=["r"])
        self.assertEqual(self.pick("review", author="gpt", different_family=True)["model"], "gemini-4-neon")
        self.assertEqual(self.pick("review", author="gpt", critical=True)["options"], {"reasoningEffort":"max"})
        quota.set_rule("chatgpt", None, "tight")
        self.assertEqual(self.pick("review", author="gemini")["model"], "gemini-4-neon")
        quota.set_rule("gemini", "p", "disabled")
        with self.assertRaises(ValueError):
            self.pick("review", author="gpt", competition=True, complex_work=True, high_value=True)

    def extra(self, pool, billing="subscription"):
        self.local(f'[routes.backup]\npool="{pool}"\nharness="codex"\nverified=["backend"]\n'
                   f'models=["high"]\nbilling="{billing}"')

    def test_distinct_routes_and_shared_meter(self):
        self.extra("chatgpt")
        quota.observe("chatgpt","short",1,5,UNTIL)
        quota.observe("chatgpt","week",0,2,UNTIL)
        self.assertEqual(self.pick("backend")["providerInstanceId"], "antigravity")
        with self.assertRaises(ValueError):
            self.pick("backend", exclude="gemini")
        self.extra("second")
        self.assertEqual(self.pick("backend")["providerInstanceId"], "backup")
        quota.observe("chatgpt","week",9,2,UNTIL)
        self.assertEqual(self.pick("backend")["providerInstanceId"], "backup")
        quota.observe("chatgpt","short",10,5,UNTIL)
        self.assertEqual(self.pick("backend")["providerInstanceId"], "codex")

    def test_constraints_cannot_be_omitted_or_overwritten(self):
        with self.assertRaises(ValueError):
            resolve("review", "codex", author="gpt", cross=True)
        with self.assertRaises(ValueError):
            proposal_targets("codex","gpt-6.3-astra",leader_effort="max",cross=True)
        with self.assertRaises(ValueError):
            self.pick("research", exclude=["chatgpt","go"])
        with self.assertRaises(ValueError):
            self.pick("research", exclude="")
        quota.set_rule("gemini",None,"tight")
        self.assertEqual(self.pick("review",author="gpt")["providerInstanceId"],"codex")
        quota.set_rule("chatgpt",None,"tight")
        self.assertEqual(self.pick("review",author="gpt")["providerInstanceId"],"antigravity")

    def test_metered_diagnostics_never_reserve_a_comparison(self):
        self.extra("cash", "metered")
        quota.authorize("cash", "p", 10, UNTIL)
        with patch.object(quota, "reserve", wraps=quota.reserve) as reserve:
            result = self.pick("backend", details=True, harness="backup", request="single", bound=6)
            self.assertEqual(result["baseline_diff"], {"not_compared": "metered"})
            reserve.assert_called_once()

    def test_ledger(self):
        self.extra("cash","metered")
        self.assertNotIn("backup",str(self.pick("backend",details=True)["alternatives"]))
        def claim(i):
            return self.pick("backend", harness="backup", request=str(i), bound=6)
        with self.assertRaises(ValueError):
            claim(1)
        quota.authorize("cash","p",10,UNTIL)
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = [executor.submit(claim,i) for i in range(5)]
        accepted = [f.result()["reservation"] for f in futures if not f.exception()]
        self.assertEqual(len(accepted),1)
        req = accepted[0]["request"]
        quota.settle("cash","p",req,4)
        with self.assertRaises(sqlite3.IntegrityError):
            claim(req)
        claim(7)
        self.assertTrue(quota.settle("cash","p","7",7)["overrun"])
        with self.assertRaises(ValueError):
            claim(9)

    def test_v1_state_non_destructive(self):
        preferences.set_preference(project_id="p", mode="gemini")
        before = preferences.STORE.read_bytes()
        self.assertEqual(quota.snapshot("p"),{})
        self.assertEqual(preferences.STORE.read_bytes(),before)
        quota.set_rule("go","p","tight")
        self.assertEqual(preferences.read_preference("p")["effective"],"gemini")
