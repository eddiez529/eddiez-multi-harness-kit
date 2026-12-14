import unittest
from pathlib import Path

from routing.resolve import HARNESSES, matrix, proposal_targets, resolve

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


class RoutingTests(unittest.TestCase):
    def test_local_mapping(self):
        for task in ("evidence", "ui_operation", "implementation", "analysis", "ui_design", "coordination"):
            for current in HARNESSES:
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
        for current in HARNESSES:
            agy = resolve("review", current, author="codex", cross=True)
            self.assertEqual(agy, resolve("implementation", "antigravity"))
            codex = resolve("review", current, author="antigravity", cross=True)
            self.assertEqual(codex, {"providerInstanceId": "codex", "model": "gpt-6.3-astra",
                                     "options": {"reasoningEffort": "xhigh"}})
            self.assertEqual(resolve("review", current, author="antigravity", cross=True, complex_work=True),
                             resolve("analysis", "codex"))

    def test_competing_proposals_reuse_current_flagship(self):
        astra = resolve("analysis", "codex")
        regular = resolve("analysis", "antigravity")
        self.assertEqual(regular["options"], {"thought_level": "high"})
        neon = {**regular, "options": {"thought_level": "xhigh"}}
        self.assertEqual(proposal_targets("codex", astra["model"], cross=True), [neon])
        self.assertEqual(proposal_targets("antigravity", neon["model"], cross=True), [astra])
        self.assertEqual(proposal_targets("antigravity", "claude-opus-5-5", cross=True), [astra, neon])
        with self.assertRaises(ValueError):
            proposal_targets("codex", astra["model"])
        for task in ("evidence", "ui_operation"):
            self.assertEqual(resolve(task, "codex")["options"], {"reasoningEffort": "medium"})
            self.assertEqual(resolve(task, "codex", terra=True),
                             {"providerInstanceId": "codex", "model": "gpt-6.1-terra",
                              "options": {"reasoningEffort": "max"}})
        for task, current in [("review", "codex"), ("analysis", "codex"),
                              ("evidence", "antigravity")]:
            with self.assertRaises(ValueError):
                resolve(task, current, terra=True)

    def test_review_by_actual_model_family(self):
        for author in ("gpt", "gpt-6.3-astra", "gpt-6.1-terra"):
            result = resolve("review", "antigravity", author=author)
            self.assertEqual(result["model"], "gemini-4-neon")
        for author in ("gemini", "claude", "gemini-4-neon", "claude-opus-5-5"):
            result = resolve("review", "antigravity", author=author, cross=True)
            self.assertEqual(result, resolve("analysis", "codex"))
        for author in ("unknown", "mixed", None):
            with self.assertRaises(ValueError):
                resolve("review", "codex", author=author, cross=True)

    def test_competition_scope_and_opus_priority(self):
        for author, normal in [("mixed", "gpt-6.3-astra"), ("gpt", "gemini-4-neon"),
                               ("gemini", "gpt-6.3-astra")]:
            for valuable in (False, True):
                for complex_work in (False, True):
                    result = resolve("review", "codex", author=author, cross=True,
                                     competition=True, high_value=valuable, complex_work=complex_work)
                    if valuable and complex_work:
                        self.assertEqual(result, {"providerInstanceId": "antigravity",
                                                  "model": "claude-opus-5-5",
                                                  "options": {"thought_level": "high"}})
                    else:
                        self.assertEqual(result["model"], normal)
        self.assertEqual(resolve("review", "codex", author="gpt", cross=True,
                                 complex_work=True)["model"], "gemini-4-neon")
        for opts in ({"author": "claude", "cross": True}, {"author": "gpt"},
                     {"author": "mixed", "cross": True, "harness": "codex"},
                     {"author": "unknown", "cross": True}):
            with self.assertRaises(ValueError):
                resolve("review", "codex", competition=True, high_value=True,
                        complex_work=True, **opts)
        with self.assertRaises(ValueError):
            resolve("review", "codex", cross=True, author="gpt", high_value=True)
        with self.assertRaises(ValueError):
            resolve("analysis", "codex", competition=True)

    def test_standalone_local_review_is_explicit(self):
        for current in HARNESSES:
            local = resolve("review", current, standalone=True)
            self.assertEqual(local["providerInstanceId"], current)
            self.assertEqual(local, resolve("review", current, author=next(
                h for h in HARNESSES if h != current)))
            self.assertEqual(resolve("review", current, standalone=True, complex_work=True),
                             resolve("analysis", current))
        for opts in ({"cross": True}, {"author": "codex"}, {"harness": "codex"}):
            with self.assertRaises(ValueError):
                resolve("review", "codex", standalone=True, **opts)
        with self.assertRaises(ValueError):
            resolve("analysis", "codex", standalone=True)

    def test_unsupported_route_does_not_fall_back(self):
        for args in ({}, {"author": "unknown"}, {"author": "codex"},
                     {"author": "codex", "cross": True, "harness": "codex"}):
            with self.assertRaises(ValueError):
                resolve("review", "codex", **args)
        with self.assertRaises(ValueError):
            resolve("analysis", "antigravity", harness="codex")

    def test_reference_matches_config(self):
        page = read("references/shared/task-routing.md")
        table = page.split("<!-- routing:begin -->")[1].split("<!-- routing:end -->")[0]
        self.assertEqual(matrix(), table.strip())
        self.assertIn("references/shared/task-routing.md", read("instructions/shared.md"))
        self.assertIn("shared/task-routing.md", read("references/codex/codex-usage-guidance.md"))

    def test_t3_core_and_model_trigger(self):
        section = "## 选择工作安排"
        charter = read("skills/work-charter-t3/SKILL.md").split(section)[1].split("## 在 T3 执行")[0]
        import skill_sources
        root = (skill_sources.ROOT / "skills/work-charter-t3").as_posix() + "/"
        for name in ("t3-agy", "t3-codex"):
            entry = skill_sources.compose(name)[1].split(section)[1].split("这份常驻指令")[0]
            self.assertEqual(entry.replace(root, "").strip(), charter.strip())
        shared = read("instructions/shared.md")
        triggers = [line for line in shared.splitlines() if "gpt-6-2-sol-guidance" in line]
        self.assertEqual(len(triggers), 1)
        self.assertEqual(triggers[0].split("|")[1].strip(), "当前运行型号为 GPT-6.2 Sol")
        self.assertIn("skills/project-reassessment/SKILL.md", shared)
        self.assertIn("按最终成果的主导模型家族选异组 R", charter)
        self.assertIn("参与设计或融合的线程不得审该成果", charter)
        self.assertNotIn("Astra", triggers[0])
        self.assertNotIn("Running a GPT-family", shared)
        self.assertIn("projectId", charter)
        sessions = read("skills/work-charter-t3/references/t3-sessions.md")
        self.assertNotIn("辅助取证按实际派发者所在端选择", sessions)
        self.assertIn("项目", sessions)
        self.assertNotIn(":/", sessions.replace("://", ""))
