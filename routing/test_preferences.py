import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from routing import preferences, quota, strategy
from routing.preferences import read_preference, set_preference
from routing.resolve import HARNESSES, TASKS, proposal_targets, resolve, status


def codex(effort, model="gpt-6.3-astra"):
    return dict(providerInstanceId="codex", model=model, options={"reasoningEffort": effort})


def gemini(model):
    return dict(providerInstanceId="antigravity", model="gemini-4-" + model, options={"thought_level": "high"})


TERRA, HYDROGEN, NEON = codex("max", "gpt-6.1-terra"), gemini("hydrogen"), gemini("neon")
MEDIUM, HIGH, XHIGH = map(codex, ("medium", "high", "xhigh"))
DS = dict(providerInstanceId="claudeAgent", model="opencode-go/deepseek-v4.1-flash",
          options={"effort":"high"})
NX = {**NEON, "options":{"thought_level":"xhigh"}}
EXPECTED = {
    "evidence": (DS, TERRA), "research": (DS, TERRA), "summary": (TERRA, MEDIUM, NX),
    "ui_operation": (TERRA, DS), "ui_design": (NEON, XHIGH),
    "implementation": (DS, MEDIUM), "testing": (DS, MEDIUM),
    "delivery": (HIGH, NEON), "stateful": (HIGH, NEON), "backend": (HIGH, NEON),
    "analysis": (XHIGH, NX), "coordination": (NEON, HIGH), "complex_coordination": (XHIGH, NX),
}


class PreferenceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.enterContext(patch.object(preferences, "STORE", self.root / "test.db"))

    def verify_go(self, extra=""):
        roles = json.dumps(list(TASKS))
        (self.root / "routing-local.toml").write_text(
            f'[verified]\nopencode={roles}\nclaudeAgent={roles}\n{extra}', encoding="utf-8")

    def test_every_role_on_all_hosts_and_all_preferences(self):
        self.verify_go()
        self.assertEqual(EXPECTED.keys(), TASKS.keys())
        for global_mode in ("chatgpt", "go", "gemini", "default"):
            set_preference(project_id=None, mode=global_mode)
            for local in ("chatgpt", "go", "gemini", "default", "inherit"):
                actual = set_preference(project_id="p", mode=local)
                effective = global_mode if local == "inherit" else local
                self.assertEqual(actual["effective"], effective)
                for task, choices in EXPECTED.items():
                    preferred = {"chatgpt":"codex", "gemini":"antigravity", "go":"claudeAgent"}.get(effective)
                    if task in ("evidence", "research") and effective in ("chatgpt", "gemini"):
                        ordered = [choices[0], *sorted(choices[1:], key=lambda t: t["providerInstanceId"] != preferred)]
                    else:
                        ordered = sorted(choices, key=lambda t: t["providerInstanceId"] != preferred)
                    for current in HARNESSES:
                        with self.subTest(task=task, current=current, global_mode=global_mode, local=local):
                            plan = resolve(task, current, cross=True, project_id="p", details=True)
                            self.assertEqual([plan["target"], *plan["alternatives"]], ordered)
                            self.assertEqual(plan["swappable"], len(choices)>1)
                            self.assertEqual(plan["preference"], actual)

    def pick(self, task="evidence", **kw):
        return resolve(task, "codex", cross=True, project_id="p", details=True, **kw)

    def order(self, task="evidence", **kw):
        plan = self.pick(task, **kw)
        return [plan["target"], *plan["alternatives"]]

    def enable_primary_backups(self):
        self.verify_go('[eligible]\nevidence=["neon"]\nresearch=["neon"]\n')
        override = 'schema=1\n[choices]\nevidence=["claude_ds","terra","neon"]\nresearch=["claude_ds","terra","neon"]\n'
        strategy.change(override, expect=strategy.change(override)["preview"])
        set_preference(project_id="p", mode="chatgpt")

    def test_primary_preference_protects_only_read_only_go_defaults(self):
        self.verify_go()
        for mode in ("chatgpt", "gemini"):
            set_preference(project_id=None, mode=mode)
            view = status("codex", "p", cross=True)
            for task in ("evidence", "research"):
                self.assertEqual(view["roles"][task]["target"], DS)
                self.assertEqual(view["roles"][task]["pool"], "go")
            self.assertEqual(view["roles"]["implementation"]["target"], MEDIUM if mode == "chatgpt" else DS)
            self.assertEqual(view["roles"]["testing"]["target"], MEDIUM if mode == "chatgpt" else DS)
        set_preference(project_id=None, mode="default")
        set_preference(project_id="p", mode="go")
        self.assertEqual(self.pick("ui_operation")["target"], DS)

    def test_primary_backup_order_and_local_priority(self):
        self.enable_primary_backups()
        for task in ("evidence", "research"):
            set_preference(project_id="p", mode="chatgpt")
            self.assertEqual(self.order(task), [DS, TERRA, NEON])
            set_preference(project_id="p", mode="gemini")
            self.assertEqual(self.order(task), [DS, NEON, TERRA])

        primary_first = 'schema=1\n[choices]\nresearch=["terra","claude_ds","neon"]\n'
        strategy.change(primary_first, expect=strategy.change(primary_first)["preview"])
        set_preference(project_id="p", mode="chatgpt")
        self.assertEqual(self.order("research"), [TERRA, DS, NEON])
        set_preference(project_id="p", mode="gemini")
        self.assertEqual(self.order("research"), [NEON, TERRA, DS])

    def test_one_off_choices_compare_against_protected_go(self):
        self.enable_primary_backups()
        for kw in (dict(terra=True), dict(terra_xhigh=True), dict(harness="codex"),
                   dict(model="Terra"), dict(effort="max")):
            plan = self.pick("evidence", **kw)
            self.assertEqual(plan["target"]["providerInstanceId"], "codex")
            self.assertEqual(plan["baseline_diff"]["target"], DS)
            self.assertTrue(plan["baseline_diff"]["target_changed"])
        named_ds = self.pick("evidence", model="DeepSeek")
        self.assertEqual(named_ds["target"], DS)
        self.assertEqual(named_ds["baseline_diff"]["target"], DS)
        self.assertFalse(named_ds["baseline_diff"]["target_changed"])

    def test_cross_access_and_verified_roles_still_required(self):
        self.enable_primary_backups()
        reg = self.root / "routing-local.toml"
        self.assertEqual(resolve("evidence", "codex", cross=False, project_id="p"), TERRA)
        reg.write_text('[verified]\nclaudeAgent=["research"]\n[eligible]\nevidence=["neon"]\nresearch=["neon"]\n',
                       encoding="utf-8")
        self.assertEqual(self.pick()["target"], TERRA)
        set_preference(project_id="p", mode="gemini")
        self.assertEqual(self.pick()["target"], NEON)

    def test_quota_pressure_precedes_go_protection(self):
        self.enable_primary_backups()
        quota.set_rule("go", "p", "tight")
        self.assertEqual(self.order(), [TERRA, NEON, DS])
        quota.set_rule("chatgpt", "p", "tight")
        # Both go and chatgpt are tight; gemini (normal) leads, and chatgpt preference beats tight go.
        self.assertEqual(self.order(), [NEON, TERRA, DS])
        quota.set_rule("gemini", "p", "tight")
        self.assertEqual(self.order(), [TERRA, DS, NEON])

    def test_reserved_pool_remains_eligible_only_for_allowed_roles_without_protection(self):
        self.enable_primary_backups()
        until = "2099-05-01T00:00:00Z"
        quota.set_rule("go", "p", "reserved", ["evidence", "research"])
        res_chat = self.pick()
        self.assertEqual([res_chat["target"], *res_chat["alternatives"]], [TERRA, DS, NEON])
        set_preference(project_id="p", mode="gemini")
        res_gem = self.pick()
        self.assertEqual([res_gem["target"], *res_gem["alternatives"]], [NEON, DS, TERRA])
        set_preference(project_id="p", mode="default")
        self.assertEqual(self.pick()["target"], DS)
        set_preference(project_id="p", mode="go")
        self.assertEqual(self.pick()["target"], DS)
        # Global reserved + project temporary normal still intersects as reserved (unprotected).
        quota.set_rule("go", "p", "normal")
        quota.set_rule("go", None, "reserved", ["evidence"])
        quota.set_rule("go", "p", "normal", until=until)
        set_preference(project_id="p", mode="chatgpt")
        self.assertEqual(self.order(), [TERRA, DS, NEON])

    def test_hard_limits_remove_go_from_candidates(self):
        self.enable_primary_backups()
        quota.set_rule("go", "p", "reserved", ["testing"])
        self.assertEqual(self.order(), [TERRA, NEON])
        for state in ("disabled", "exhausted"):
            quota.set_rule("go", "p", state)
            self.assertEqual(self.order(), [TERRA, NEON])
        quota.set_rule("go", "p", "normal")
        self.assertEqual(self.pick("evidence", exclude="go")["target"], TERRA)

    def test_go_observations_and_expiry(self):
        self.enable_primary_backups()
        until = "2099-05-01T00:00:00Z"
        quota.observe("go", "weekly", remaining=5, demand=5, until=until)
        self.assertEqual(self.pick()["target"], TERRA)
        quota.observe("go", "weekly", remaining=0, demand=5, until=until)
        self.assertEqual(self.order(), [TERRA, NEON])
        quota.observe("go", "weekly", remaining=10, demand=5, until=until)
        self.assertEqual(self.pick()["target"], DS)
        with patch("routing.strategy.datetime", wraps=preferences.datetime) as clock:
            clock.now.return_value = clock.fromisoformat(until)
            # Observation expired -> unknown; unknown does not infer shortage, Go remains protected.
            self.assertEqual(self.pick()["target"], DS)
        quota.set_rule("go", "p", "unknown")
        self.assertEqual(self.pick()["target"], DS)

    def test_multiple_instances_and_custom_pool_preference(self):
        reg = self.root / "routing-local.toml"
        self.verify_go(
            '[routes.go_alt]\nharness="claudeAgent"\npool="go"\nmodels=["claude_ds"]\n'
            'verified=["evidence"]\nbilling="subscription"\n'
            '[routes.backup]\nharness="codex"\npool="second"\nmodels=["terra"]\n'
            'verified=["evidence"]\nbilling="subscription"\n'
        )
        set_preference(project_id="p", mode="chatgpt")
        go_alt = {**DS, "providerInstanceId": "go_alt"}
        backup = {**TERRA, "providerInstanceId": "backup"}
        multi = self.pick()
        self.assertEqual([multi["target"], *multi["alternatives"]], [DS, go_alt, TERRA, backup])
        self.assertEqual(self.pick("evidence", harness="go_alt")["target"], go_alt)
        # Custom pool preference ("second") is not chatgpt/gemini -> keeps original behavior.
        set_preference(project_id="p", mode="second")
        custom = self.pick()
        self.assertEqual(custom["target"], backup)
        # Same combination on a non-go pool without verified go instance gets no Go protection.
        reg.write_text(
            '[routes.second_ds]\nharness="claudeAgent"\npool="second"\nmodels=["claude_ds"]\n'
            'verified=["evidence"]\nbilling="subscription"\n',
            encoding="utf-8",
        )
        set_preference(project_id="p", mode="chatgpt")
        self.assertEqual(self.pick()["target"], TERRA)

    def test_go_protection_does_not_rebind_or_change_review_and_proposals(self):
        self.verify_go()
        set_preference(project_id="p", mode="chatgpt")
        self.assertEqual(resolve("review", "codex", author="gpt", focus="design", cross=True, project_id="p"), NEON)
        self.assertEqual(len(proposal_targets("codex", comparison="standard", leader_role="host",
                                              cross=True, project_id="p")["targets"]), 2)
        bound = self.pick("evidence", mode="continue", thread="E", harness="codex",
                     model=TERRA["model"], effort=TERRA["options"]["reasoningEffort"])
        self.assertEqual(bound["target"], TERRA)

    def test_terra_overrides_and_primary_first_do_not_promote_an_extra_go_instance(self):
        (self.root / "routing-local.toml").write_text(
            '[verified]\nclaudeAgent=["evidence","research"]\n'
            '[routes.alt]\nharness="codex"\npool="go"\nbilling="subscription"\n'
            'models=["terra","terra_fast"]\nverified=["evidence","research"]\n',
            encoding="utf-8",
        )
        set_preference(project_id="p", mode="chatgpt")
        primary_first = 'schema=1\n[choices]\nresearch=["terra","claude_ds"]\n'
        strategy.change(primary_first, expect=strategy.change(primary_first)["preview"])
        opts = dict(project_id="p", cross=True, details=True)
        self.assertEqual(resolve("research", "codex", **opts)["target"], TERRA)
        for override in (dict(terra=True), dict(model="Terra"), dict(terra_xhigh=True),
                         dict(model="Terra", effort="xhigh")):
            with self.subTest(override=override):
                plan = resolve("evidence", "codex", **opts, **override)
                self.assertEqual(plan["target"]["providerInstanceId"], "codex")
                self.assertEqual(plan["alternatives"][0]["providerInstanceId"], "alt")
                self.assertEqual(plan["baseline_diff"]["target"], DS)
                self.assertTrue(plan["baseline_diff"]["target_changed"])

    def test_project_reset_fixed_default_and_reread(self):
        self.verify_go()
        def choose(project):
            return resolve("implementation", "codex", cross=True, project_id=project)
        self.assertEqual(choose("A"), DS)
        self.assertFalse(preferences.STORE.exists())
        for _ in range(2):
            set_preference(project_id=None, mode="chatgpt")
            self.assertEqual(choose("A"), MEDIUM)
        set_preference(project_id="A", mode="default")
        self.assertEqual(choose("A"), DS)
        self.assertEqual(choose("B"), MEDIUM)
        set_preference(project_id=None, mode="chatgpt")
        self.assertEqual(read_preference("A")["source"], "project")
        set_preference(project_id="A", mode="chatgpt")
        set_preference(project_id=None, mode="default")
        self.assertEqual(choose("A"), MEDIUM)
        self.assertEqual(choose("B"), DS)
        set_preference(project_id="A", mode="inherit")
        self.assertEqual(choose("A"), DS)
        set_preference(project_id=None, mode="chatgpt")
        self.assertEqual(choose("A"), MEDIUM)
        self.assertEqual(read_preference("A")["source"], "global")

    def test_expiry_and_invalid_scope(self):
        for key in ("", " ", "p ", "\0", 1):
            with self.assertRaises(ValueError):
                set_preference(project_id=key, mode="gemini")
        for until in ("2099-01-01T00:00", "2000-01-01T00:00:00Z", "bad"):
            with self.assertRaises(ValueError):
                set_preference(project_id=None, mode="gemini", until=until)
        with self.assertRaises(ValueError):
            set_preference(project_id=None, mode="inherit")
        self.assertFalse(preferences.STORE.exists())
        set_preference(project_id=None, mode="gemini", until="2099-02-01T08:00:00+08:00")
        p = set_preference(project_id="p", mode="default", until="2099-01-01T08:00:00+08:00")
        self.assertEqual(p["project_until"], "2099-01-01T00:00:00+00:00")
        self.assertEqual(p["effective"], "default")
        with patch("routing.preferences.datetime", wraps=preferences.datetime) as clock:
            clock.now.return_value = clock.fromisoformat("2099-01-01T00:00:00Z")
            self.assertEqual(read_preference("p")["effective"], "gemini")
            clock.now.return_value = clock.fromisoformat("2099-02-01T00:00:00Z")
            self.assertEqual(read_preference("p")["effective"], "default")

    def test_initial_creation_and_resets(self):
        with patch.dict(os.environ, LOCALAPPDATA=""):
            self.assertTrue(preferences._store_path().is_absolute())
        with self.assertRaises(ValueError):
            set_preference(project_id=None, mode="default", until="2099-01-01T08:00:00Z")
        self.assertFalse(preferences.STORE.exists())
        # 另一个进程刚刚初始化过，不能重建并覆盖它写下的项目。
        set_preference(project_id="first", mode="gemini")
        with patch.object(Path, "exists", return_value=False):
            preferences._ensure_store()
        self.assertEqual(read_preference("first")["effective"], "gemini")

    def test_parallel_writers(self):
        pairs = [(None, "gemini")] + [(f"p{i}", "default" if i % 2 else "chatgpt") for i in range(16)]
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(set_preference, project_id=k, mode=v) for k, v in pairs]
            for f in futures:
                f.result()
        for k, v in pairs:
            self.assertEqual(read_preference(k)["effective"], v)

    def test_unreadable_state_is_not_a_default(self):
        preferences.STORE.write_bytes(b"bad record")
        with self.assertRaises(sqlite3.DatabaseError):
            resolve("testing", "codex", project_id="p", cross=True)
        with self.assertRaises(sqlite3.DatabaseError):
            set_preference(project_id="p", mode="default")
        self.assertEqual(preferences.STORE.read_bytes(), b"bad record")
        self.assertEqual(resolve("evidence", "codex"), MEDIUM)

    def test_bounds_and_explicit_selections(self):
        set_preference(project_id=None, mode="gemini")
        opts = dict(cross=True, project_id="p")
        self.assertEqual(resolve("evidence", "codex", **opts), TERRA)
        self.assertEqual(resolve("evidence", "codex", harness="codex", **opts), TERRA)
        self.assertEqual(resolve("evidence", "codex", project_id="p"), TERRA)
        self.assertEqual(resolve("implementation", "antigravity", exclude="gemini", **opts), MEDIUM)
        self.assertEqual(resolve("summary", "antigravity", project_id="p"), NX)
        self.assertEqual(resolve("summary", "antigravity", harness="antigravity", **opts), NX)
        self.assertEqual(resolve("coordination", "antigravity", complex_work=True, **opts), NX)
        self.assertEqual(resolve("evidence", "antigravity", terra=True, **opts), TERRA)
        self.assertEqual(resolve("evidence", "codex", terra_xhigh=True, **opts), codex("xhigh", "gpt-6.1-terra"))
        self.assertEqual(resolve("review", "codex", author="gemini", **opts), HIGH)
        self.assertEqual(resolve("review", "codex", author="gemini", complex_work=True, **opts), XHIGH)
        self.assertEqual(resolve("review", "codex", author="gpt", **opts), NEON)
        self.assertEqual(proposal_targets("antigravity", NEON["model"], leader_effort="xhigh", project_id="p", cross=True), [codex("max")])
        self.assertEqual(proposal_targets("antigravity", NEON["model"], leader_effort="high", project_id="p", cross=True),
                         [codex("max"), NX])
        for task, args in [
            ("research", dict(harness="codex", exclude="chatgpt")),
            ("evidence", dict(terra=True, exclude="chatgpt")),
            ("delivery", dict(terra_xhigh=True)),
            ("review", dict(author="gpt", different_family=True, exclude="gemini")),
            ("summary", dict(exclude=["chatgpt", "gemini"])),
            ("ui_design", dict(harness="antigravity", exclude="gemini")),
        ]:
            with self.assertRaises(ValueError):
                resolve(task, "codex", **opts, **args)

    def test_cli_across_independent_processes(self):
        def cli(script, *args, bad=False):
            filename = Path(__file__).with_name(script + ".py").resolve()
            p = subprocess.run([sys.executable, "-B", "-X", "utf8", filename, *args],
                               cwd=self.root, capture_output=True, encoding="utf-8",
                               env=dict(os.environ, LOCALAPPDATA=str(self.root)))
            self.assertEqual(p.returncode, 2 if bad else 0, p.stderr)
            if not bad:
                return json.loads(p.stdout)
        proposals = ("proposals", "--current", "codex", "--cross", "--leader-model", "gpt-6.3-astra", "--leader-effort", "xhigh")
        cli("resolve", "proposals", "--current", "codex", "--cross", "--leader-model", "gpt-6.3-astra", bad=True)
        cli("resolve", *proposals, "--project-id", "", bad=True)
        cli("resolve", *proposals, "--project-id", "p", "--exclude-pool", "gemini", bad=True)
        self.assertEqual(cli("resolve", *proposals, "--project-id", "p"), [codex("max"), NX])
        self.assertEqual(cli("resolve", *proposals[:-1], "max", "--project-id", "p"), [NX])
        neon_high_proposals = ("proposals", "--current", "antigravity", "--cross", "--leader-model", "gemini-4-neon", "--leader-effort", "high")
        self.assertEqual(cli("resolve", *neon_high_proposals, "--project-id", "p"), [codex("max"), NX])
        cli("resolve", "delivery", "--current", "codex", "--cross", "--leader-effort", "high", bad=True)
        cli("resolve", "evidence", "--current", "codex", "--project-id", "p", "--cross",
            "--exclude-pool", "chatgpt", "--exclude-pool", "go", bad=True)
        cli("resolve", *proposals, "--project-id", "p", "--exclude-pool", "", bad=True)
        cli("preferences", "--set", "gemini", bad=True)
        cli("preferences", "--global", "--project-id", "p", "--set", "gemini", bad=True)
        cli("preferences", "--global", "--set", "chatgpt")
        (self.root / "MultiHarnessWorkbench/routing-local.toml").write_text(
            '[verified]\nopencode=["delivery","testing","implementation"]\nclaudeAgent=["delivery","testing","implementation"]')
        old = ("batch", "--current", "codex", "--cross", "--project-id", "p", "--details")
        self.assertEqual(cli("resolve", *old)["target"], MEDIUM)
        cli("resolve", "batch", "--current", "codex", bad=True)
        args = ("delivery", "--current", "antigravity", "--cross", "--project-id", "p")
        self.assertEqual(cli("resolve", *args), HIGH)
        cli("preferences", "--project-id", "p", "--set", "go")
        # Even a legacy OpenCode delivery registration cannot override the task policy.
        self.assertEqual(cli("resolve", *args), HIGH)
        cli("resolve", *args, "--harness", "opencode", bad=True)
        cli("resolve", *args, "--harness", "claudeAgent", bad=True)
        self.assertEqual(cli("resolve", *args, "--exclude-pool", "chatgpt"), NEON)
        cli("resolve", *args, "--exclude-pool", "chatgpt", "--exclude-pool", "gemini", bad=True)
        info = cli("resolve", *old)
        self.assertEqual(info["task"], "implementation")
        self.assertEqual(info["target"], DS)
        self.assertEqual(info["alternatives"], [MEDIUM])
        self.assertEqual(cli("resolve", "testing", "--current", "codex", "--cross", "--project-id", "p"), DS)
        cli("preferences", "--project-id", "p", "--set", "inherit")
        info = cli("resolve", *args, "--details")
        self.assertEqual(info["target"], HIGH)
        self.assertEqual(info["preference"]["source"], "global")
        self.assertEqual(cli("preferences", "--project-id", "p"), info["preference"])
