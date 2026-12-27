import unittest
import tempfile
from unittest.mock import patch
from routing import preferences
from pathlib import Path

from routing.resolve import STANDALONE, matrix, proposal_targets, resolve

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


class RoutingTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(preferences, "STORE", Path(folder)/"test.db"))

    def test_local_mapping(self):
        for task in ("evidence", "ui_operation", "implementation", "analysis", "ui_design", "coordination"):
            for current in STANDALONE:
                with self.subTest(task=task, current=current):
                    t = resolve(task, current)
                    self.assertEqual(t["providerInstanceId"], current)
                    if current == "codex":
                        model, effort = {
                            "evidence": ("gpt-6.3-astra", "medium"),
                            "ui_operation": ("gpt-6.3-astra", "medium"),
                            "implementation": ("gpt-6.3-astra", "high"),
                        }.get(task, ("gpt-6.3-astra", "xhigh"))
                        self.assertEqual(t["options"], {"reasoningEffort": effort})
                    else:
                        model = "gemini-4-hydrogen" if task in ("evidence", "ui_operation") else "gemini-4-neon"
                        self.assertEqual(t["options"], {"thought_level": "high"})
                    self.assertEqual(t["model"], model)

    def test_review_by_author_not_coordinator(self):
        for current in STANDALONE:
            agy = resolve("review", current, author="codex", project_id="P", cross=True, different_family=True)
            self.assertEqual(agy, resolve("implementation", "antigravity"))
            codex_std = resolve("review", current, author="antigravity", project_id="P", cross=True)
            self.assertEqual(codex_std, {"providerInstanceId": "codex", "model": "gpt-6.3-astra",
                                         "options": {"reasoningEffort": "high"}})
            self.assertEqual(resolve("review", current, author="antigravity", project_id="P", cross=True, complex_work=True),
                             resolve("analysis", "codex"))

    def test_architect_and_single_requested_contributor(self):
        # Use the existing analysis role and one explicit family, without a second policy.
        issued = resolve("analysis", "antigravity", mode="launch", project_id="P")
        binding = issued["modelSelection"]
        followup = resolve("analysis", "antigravity", mode="continue", project_id="P",
                           thread="architect", harness=binding["instanceId"], model=binding["model"],
                           effort=binding["options"]["thought_level"])
        self.assertEqual(followup["target"], issued["target"])
        result = proposal_targets("antigravity", comparison="independent", material="draft",
                                  families=["gpt"], cross=True, project_id="P")
        self.assertEqual(len(result["targets"]), 1)
        self.assertEqual(result["seats"][0]["family"], "gpt")
        self.assertFalse(result["seats"][0]["host_contributes"])
        with self.assertRaises(ValueError):
            proposal_targets("antigravity", comparison="independent", material="draft",
                             families=["gpt"], cross=False, project_id="P")

    def test_competing_proposals_require_flagship_model_and_effort(self):
        astra = {"providerInstanceId": "codex", "model": "gpt-6.3-astra", "options": {"reasoningEffort": "max"}}
        regular = resolve("analysis", "antigravity")
        self.assertEqual(regular["options"], {"thought_level": "high"})
        neon = {**regular, "options": {"thought_level": "xhigh"}}
        # Flagship model + flagship effort (case-insensitive & trimmed) -> reuse leader, solicit only the other family
        for flag_effort in ("max", "Max", "MAX", " max "):
            self.assertEqual(proposal_targets("codex", astra["model"], leader_effort=flag_effort, project_id="P", cross=True), [neon])
        for flag_effort in ("xhigh", "XHigh", "XHIGH", " xhigh "):
            self.assertEqual(proposal_targets("antigravity", neon["model"], leader_effort=flag_effort, project_id="P", cross=True), [astra])
        # Neither the old Astra tier nor Persistent can replace a Max proposal.
        for effort in ("xhigh", "XHigh", "persistent"):
            self.assertEqual(proposal_targets("codex", astra["model"], leader_effort=effort, project_id="P", cross=True), [astra, neon])
        for routine_effort in ("high", "High"):
            self.assertEqual(proposal_targets("antigravity", neon["model"], leader_effort=routine_effort, project_id="P", cross=True), [astra, neon])
            self.assertEqual(proposal_targets("codex", astra["model"], leader_effort=routine_effort, project_id="P", cross=True), [astra, neon])
        # Provider/model mismatch -> do not falsely skip either flagship candidate
        self.assertEqual(proposal_targets("codex", neon["model"], leader_effort="xhigh", project_id="P", cross=True), [astra, neon])
        self.assertEqual(proposal_targets("antigravity", astra["model"], leader_effort="max", project_id="P", cross=True), [astra, neon])
        # Flagship model without explicit leader_effort -> fail loudly instead of silently assuming flagship effort
        with self.assertRaises(ValueError):
            proposal_targets("antigravity", neon["model"], project_id="P", cross=True)
        with self.assertRaises(ValueError):
            proposal_targets("codex", astra["model"], project_id="P", cross=True)
        with self.assertRaises(ValueError):
            proposal_targets("codex", neon["model"], project_id="P", cross=True)
        with self.assertRaises(ValueError):
            proposal_targets("codex", astra["model"], leader_effort=" ", project_id="P", cross=True)
        # Non-flagship model -> solicit BOTH XHigh candidates (effort optional)
        self.assertEqual(proposal_targets("antigravity", "claude-opus-5-5", project_id="P", cross=True), [astra, neon])
        self.assertEqual(proposal_targets("antigravity", "gemini-4-hydrogen", leader_effort="high", project_id="P", cross=True), [astra, neon])
        with self.assertRaises(ValueError):
            proposal_targets("codex", astra["model"], leader_effort="xhigh", project_id="P")
        for task in ("evidence", "ui_operation"):
            self.assertEqual(resolve(task, "codex")["options"], {"reasoningEffort": "medium"})
            self.assertEqual(resolve(task, "codex", terra=True, project_id="P"),
                             {"providerInstanceId": "codex", "model": "gpt-6.1-terra",
                              "options": {"reasoningEffort": "max"}})
        for task, current in [("review", "codex"), ("analysis", "codex"),
                              ("evidence", "antigravity")]:
            with self.assertRaises(ValueError):
                resolve(task, current, terra=True, project_id="P")

    def test_review_by_actual_model_family(self):
        for author in ("gpt", "gpt-6.3-astra", "gpt-6.1-terra"):
            result = resolve("review", "antigravity", author=author, project_id="P")
            self.assertEqual(result["model"], "gemini-4-neon")
            self.assertEqual(result["options"], {"thought_level": "high"})
        for author in ("gemini", "claude", "gemini-4-neon", "claude-opus-5-5"):
            result = resolve("review", "antigravity", author=author, project_id="P", cross=True)
            self.assertEqual(result, resolve("implementation", "codex"))
            result_complex = resolve("review", "antigravity", author=author, project_id="P", cross=True, complex_work=True)
            self.assertEqual(result_complex, resolve("analysis", "codex"))
        for author in ("unknown", "mixed", None):
            with self.assertRaises(ValueError):
                resolve("review", "codex", author=author, project_id="P", cross=True)

    def test_competition_scope_and_opus_priority(self):
        for author, normal_effort in [("mixed", "xhigh"), ("gpt", "high"),
                                      ("gemini", "high")]:
            for valuable in (False, True):
                for complex_work in (False, True):
                    result = resolve("review", "codex", author=author, project_id="P", cross=True,
                                     competition=True, high_value=valuable, complex_work=complex_work)
                    if valuable and complex_work:
                        self.assertEqual(result, {"providerInstanceId": "antigravity",
                                                  "model": "claude-opus-5-5",
                                                  "options": {"thought_level": "high"}})
                    elif author == "gpt":
                        self.assertEqual(result, {"providerInstanceId":"antigravity", "model":"gemini-4-neon",
                                                  "options":{"thought_level":"xhigh" if complex_work else "high"}})
                    elif author == "mixed" or complex_work:
                        self.assertEqual(result, {"providerInstanceId": "codex",
                                                  "model": "gpt-6.3-astra",
                                                  "options": {"reasoningEffort": "xhigh"}})
                    else:
                        self.assertEqual(result, {"providerInstanceId": "codex",
                                                  "model": "gpt-6.3-astra",
                                                  "options": {"reasoningEffort": normal_effort}})
        self.assertEqual(resolve("review", "codex", author="gpt", project_id="P", cross=True,
                                 complex_work=True)["model"], "gemini-4-neon")
        for opts in ({"author": "claude", "cross": True}, {"author": "gpt"},
                     {"author": "mixed", "cross": True, "harness": "codex"},
                     {"author": "unknown", "cross": True}):
            with self.assertRaises(ValueError):
                resolve("review", "codex", project_id="P", competition=True, high_value=True,
                        complex_work=True, **opts)
        with self.assertRaises(ValueError):
            resolve("review", "codex", project_id="P", cross=True, author="gpt", high_value=True)
        with self.assertRaises(ValueError):
            resolve("analysis", "codex", competition=True)

    def test_standalone_local_review_is_explicit(self):
        for current in STANDALONE:
            local = resolve("review", current, standalone=True)
            self.assertEqual(local["providerInstanceId"], current)
            expected = resolve("analysis", current)
            self.assertEqual(local, expected)
            self.assertEqual(resolve("review", current, standalone=True, complex_work=True),
                             resolve("analysis", current))
        for opts in ({"cross": True}, {"author": "codex"}, {"harness": "codex"}):
            with self.assertRaises(ValueError):
                resolve("review", "codex", standalone=True, **opts)
        with self.assertRaises(ValueError):
            resolve("analysis", "codex", standalone=True)

    def test_unsupported_route_does_not_fall_back(self):
        for args in ({}, {"author": "unknown"}, {"author": "codex", "different_family": True},
                     {"author": "codex", "cross": True, "different_family": True, "harness": "codex"}):
            with self.assertRaises(ValueError):
                resolve("review", "codex", project_id="P", **args)
        with self.assertRaises(ValueError):
            resolve("analysis", "antigravity", harness="codex")

    def test_reference_matches_config(self):
        page = read("references/shared/task-routing.md")
        table = page.split("<!-- routing:begin -->")[1].split("<!-- routing:end -->")[0]
        self.assertEqual(matrix(), table.strip())
        self.assertIn("references/shared/task-routing.md", read("instructions/t3-common.md"))
        self.assertIn("shared/task-routing.md", read("references/codex/codex-usage-guidance.md"))

    def test_t3_core_and_model_trigger(self):
        import skill_sources
        charter = read("instructions/t3-charter.md").strip()
        root = skill_sources.ROOT.as_posix()
        for name in skill_sources.TARGETS:
            entry = skill_sources.instruction_body(name)
            self.assertEqual(entry.count(charter.replace("](../", "](" + root + "/")), 1)
            self.assertLess(entry.index("/routing/resolve.py"), entry.index("# T3 Work Charter"))
            check = "跳过自动排序和默认候选限制，但须核实本机登记实例、完整型号与计费池"
            self.assertEqual(entry.count(check), 1)
            self.assertLess(entry.index(check), entry.index("/routing/resolve.py"))
            self.assertIn("未登记或涉按量计费先请示", entry)
            self.assertIn("参数报错须修正重跑，禁借故跳过", entry)
            self.assertIn("独立审查、既有绑定和停止项", entry)
            self.assertIn("指定不改长期配置", entry)
            self.assertEqual("仅实际运行 GPT-6.2 Sol" in entry, name == "t3-codex")
        shared = read("instructions/shared.md")
        triggers = [line for line in read("instructions/codex-common.md").splitlines() if "gpt-6-2-sol.md" in line]
        self.assertEqual(len(triggers), 1)
        self.assertIn("仅实际运行 GPT-6.2 Sol", triggers[0])
        self.assertIn("首次输出前", triggers[0])
        self.assertIn("其他型号跳过", triggers[0])
        self.assertIn("skills/<slug>/SKILL.md", shared)
        self.assertIn("方向重评、复盘和规则审议读 work-charter-t3", shared)
        self.assertTrue((ROOT / "skills/work-charter-t3/references/reassessment.md").is_file())
        self.assertIn("允许使用同家族的独立审查线程", charter)
        self.assertIn("未参与被审成果设计、实现或融合", charter)
        self.assertNotIn("Astra", triggers[0])
        self.assertNotIn("Running a GPT-family", shared)
        self.assertIn("projectId", read("instructions/t3-common.md"))
        sessions = read("skills/work-charter-t3/references/t3-sessions.md")
        self.assertNotIn("辅助取证按实际派发者所在端选择", sessions)
        self.assertIn("项目", sessions)
        self.assertNotIn(":/", sessions.replace("://", ""))
