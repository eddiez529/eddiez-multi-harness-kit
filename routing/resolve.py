"""按任务解析新派发的完整组合。只读，不启动模型。"""
import argparse
import json
from pathlib import Path
import sqlite3
import tomllib

if __package__:
    from . import preferences
else:
    import preferences


ROOT = Path(__file__).resolve().parent
POLICY = tomllib.loads((ROOT / "policy.toml").read_text(encoding="utf-8"))
TASKS = POLICY["t3"]
HARNESSES = ("codex", "antigravity")


def combination(key):
    provider, model, effort = POLICY["models"][key]
    return {"providerInstanceId": provider, "model": model,
            "options": {POLICY["options"][provider]: effort}}


def target(harness, task):
    if task not in POLICY[harness]:
        raise ValueError("该细分任务只适用于 T3，须提供 --project-id 或 --cross")
    return combination(POLICY[harness][task])


def _checked_target(current, cross, harness, result):
    provider = result["providerInstanceId"]
    if harness is not None and harness != provider:
        raise ValueError("指定的执行端与所需选型冲突")
    if provider != current and not cross:
        raise ValueError("需要获准的跨 Harness 路线")
    return result


def model_family(model):
    """支持家族名和实际型号。实例名仅在旧版审查接口中解释。"""
    family = (model or "").split("-", 1)[0]
    if family not in ("gpt", "gemini", "claude"):
        raise ValueError("审查需要已核实的主导模型家族")
    return family


def proposal_targets(current, leader_model, *, leader_effort=None, cross=False):
    """只列需要另行征集的独立方案。仅当负责人同时满足旗舰型号与推理档位时自出一案。"""
    if current not in HARNESSES or not leader_model:
        raise ValueError("需要实际派发端和当前负责人的型号")
    if leader_effort is not None and (not isinstance(leader_effort, str) or not leader_effort.strip()):
        raise ValueError("负责人推理档位须为非空字符串")
    effort = leader_effort.strip().lower() if isinstance(leader_effort, str) else None
    candidates = [combination(POLICY["proposals"][h]) for h in HARNESSES]
    if len({model_family(c["model"]) for c in candidates}) != len(candidates):
        raise ValueError("方案竞争需要不同模型家族")
    if effort is None and any(c["model"] == leader_model for c in candidates):
        raise ValueError("当前负责人使用旗舰型号时，须提供 --leader-effort 核实是否已达旗舰推理档位")

    def matches_leader(candidate):
        required_effort = next(iter(candidate["options"].values())).lower()
        return (candidate["providerInstanceId"] == current
                and candidate["model"] == leader_model
                and effort == required_effort)

    return [_checked_target(current, cross, None, c) for c in candidates
            if not matches_leader(c)]


def pool(candidate):
    return {"gpt": "chatgpt", "gemini": "gemini", "claude": "claude"}[model_family(candidate["model"])]


def _t3_plan(task, current, cross, harness, project_id, exclude):
    row = TASKS[task]
    state = preferences.read_preference(project_id)
    candidates = [combination(row[k]) for k in ("primary", "fallback")]
    if "same_pool" in row:
        candidates.insert(1, combination(row["same_pool"]))
    # 先过滤指定端和权限。保留项的应急备选不能由额度不足自动启用。
    allowed = [t for t in candidates
               if (cross or t["providerInstanceId"] == current)
               and (not harness or t["providerInstanceId"] == harness)]
    if not allowed:
        raise ValueError("指定的执行端需要跨端授权")
    if not row["swap"] and (pool(allowed[0]) == exclude
                            or (not harness and allowed[0] != candidates[0])):
        raise ValueError("保留项的首选受限，请明确选择获准的替代路线")
    allowed = [t for t in allowed if pool(t) != exclude]
    if not allowed:
        raise ValueError("当前限制下没有可用的候选")
    if row["swap"] and state["effective"] != "default":
        allowed.sort(key=lambda t: pool(t) != state["effective"])
    return {"task": task, "preference": state, "swappable": row["swap"],
            "target": allowed[0], "alternatives": allowed[1:]}


def resolve(task, current, *, cross=False, harness=None, complex_work=False, author=None,
            standalone=False, competition=False, high_value=False, terra=False,
            project_id=None, details=False, exclude=None, terra_xhigh=False):
    """项目偏好只参与 T3 普通新任务。审查按实际作者和竞争类型选择。"""
    preferences.check_project(project_id)
    if exclude not in (None, "chatgpt", "gemini"):
        raise ValueError("未知的额度池限制")
    if current not in HARNESSES or (harness is not None and harness not in HARNESSES):
        raise ValueError("没有该实例的默认映射")
    if (author is not None or competition or high_value) and task != "review":
        raise ValueError("作者与竞争属性只适用于 T3 正式审查")

    def fixed(result):
        _checked_target(current, cross, harness, result)
        if pool(result) == exclude:
            raise ValueError("指定或必需的组合与禁用范围冲突")
        if details:
            return {"task": task, "preference": None, "swappable": False,
                    "target": result, "alternatives": []}
        return result

    if terra or terra_xhigh:
        if (complex_work or standalone or (terra and terra_xhigh)
                or (terra_xhigh and task != "evidence")
                or task not in ("evidence", "research", "summary", "ui_operation")):
            raise ValueError("Terra Max 用于取证、摘要和操作，XHigh 仅用于点名提速的机械摘录")
        return fixed(combination("terra_fast" if terra_xhigh else "terra"))
    if standalone:
        if (task != "review" or cross or author is not None or harness is not None
                or competition or high_value or project_id is not None):
            raise ValueError("独立实例的本端审查不组合 T3 跨组参数")
        return fixed(target(current, "review"))
    if task == "review":
        if high_value and not competition:
            raise ValueError("高价值标记仅用于已经发生的方案竞争")
        if not competition:
            # 兼容原先仅含 GPT 与 Gemini 的调用，新调用传家族名或型号。
            author = {"codex": "gpt", "antigravity": "gemini"}.get(author, author)
        family = "mixed" if author == "mixed" and competition else model_family(author)
        if competition and high_value and complex_work:
            result = combination("opus")
        elif family == "mixed":
            result = combination(POLICY["t3_review"]["mixed"])
        else:
            provider = POLICY["review"][family]
            if provider == "codex" and complex_work:
                result = combination(POLICY["t3_review"]["codex_complex"])
            else:
                result = combination(POLICY["t3_review"][provider])
        if family == model_family(result["model"]):
            raise ValueError("不得选择与主导方同家族的 R")
        return fixed(result)
    if complex_work and task != "coordination":
        raise ValueError("复杂技术工作直接使用 analysis")
    if task not in TASKS:
        raise ValueError("未知任务")
    if cross or project_id is not None:
        key = "complex_coordination" if complex_work else task
        plan = _t3_plan(key, current, cross, harness, project_id, exclude)
        return plan if details else plan["target"]
    return fixed(target(current, task))


def matrix():
    def label(key):
        return " / ".join(POLICY["models"][key])

    lines = ["| 任务 | T3 默认首选 | 跨池备选 | 额度偏好 |", "|---|---|---|---|"]
    for key, row in TASKS.items():
        swap = "可对调" if row["swap"] else "保留"
        lines.append(f"| `{key}` {row['label']} | {label(row['primary'])} | {label(row['fallback'])} | {swap} |")
    lines += ["", f"复杂摘要同池备选为 {label(TASKS['summary']['same_pool'])}。"
              f"用户明确要求批量机械摘录提速时可选 {label('terra_fast')}。", "",
              "| 独立实例的本端任务 | Codex | Antigravity |", "|---|---|---|"]
    for key in POLICY["codex"]:
        names = [" / ".join(POLICY["models"][POLICY[h][key]][1:]) for h in HARNESSES]
        lines.append(f"| `{key}` | {names[0]} | {names[1]} |")
    t3r = POLICY["t3_review"]
    lines += ["", (f"T3 常规独立审查：Codex 端默认 {label(t3r['codex'])}"
                   f"（复杂或核心架构审查加 `--complex` 用 {label(t3r['codex_complex'])}，"
                   f"深度融合竞争方案用 {label(t3r['mixed'])}），"
                   f"Antigravity 端用 {label(t3r['antigravity'])}。"
                   f"高价值且复杂的竞争方案专用 {label('opus')}。")]
    lines += ["", "T3 独立方案候选（不随额度对调）为 " +
              " 与 ".join(label(POLICY["proposals"][h]) for h in HARNESSES) + "。"]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=[*TASKS, "review", "proposals", "matrix"])
    parser.add_argument("--current", choices=HARNESSES)
    parser.add_argument("--harness", choices=HARNESSES)
    parser.add_argument("--cross", action="store_true", help="调用方已确认可跨端选型")
    parser.add_argument("--project-id", help="当前任务的 T3 projectId，读取项目和全局偏好")
    parser.add_argument("--details", action="store_true", help="附带候选、偏好及其来源")
    parser.add_argument("--exclude-pool", choices=("chatgpt", "gemini"), help="用户明确禁止使用的池")
    parser.add_argument("--terra-xhigh", action="store_true", help="用户指定的快速批量机械摘录")
    parser.add_argument("--author", help="主导家族 gpt、gemini、claude 或实际型号，竞争融合无主导用 mixed")
    parser.add_argument("--leader-model", help="方案竞争的当前负责人实际型号")
    parser.add_argument("--leader-effort", help="方案竞争的当前负责人实际推理档位（如 high、xhigh）")
    parser.add_argument("--competition", action="store_true", help="审查已完成竞争的方案")
    parser.add_argument("--high-value", action="store_true", help="竞争方案具有高价值")
    parser.add_argument("--terra", action="store_true", help="已选用低成本 Terra 路线")
    parser.add_argument("--standalone", action="store_true", help="独立实例已获准的本端审查")
    parser.add_argument("--complex", action="store_true", help="高难度项目的 O 或复杂审查")
    args = parser.parse_args()
    if args.task == "matrix":
        print(matrix())
        return
    if not args.current:
        parser.error("指定 --current 以区分当前实例和跨端选择")
    try:
        if args.task == "proposals":
            if (args.project_id is not None or args.harness or args.author or args.standalone or args.complex
                    or args.competition or args.high_value or args.terra or args.terra_xhigh or args.details):
                parser.error("方案征集仅使用 --current、--leader-model、--leader-effort 和可选的 --cross、--exclude-pool")
            result = proposal_targets(args.current, args.leader_model,
                                      leader_effort=args.leader_effort, cross=args.cross)
            if any(pool(t) == args.exclude_pool for t in result):
                parser.error("禁用范围与独立方案组合冲突")
        else:
            if args.leader_model or args.leader_effort is not None:
                parser.error("--leader-model 与 --leader-effort 只用于 proposals")
            result = resolve(args.task, args.current, harness=args.harness, cross=args.cross,
                             author=args.author, complex_work=args.complex, standalone=args.standalone,
                             competition=args.competition, high_value=args.high_value, terra=args.terra,
                             project_id=args.project_id, details=args.details,
                             exclude=args.exclude_pool, terra_xhigh=args.terra_xhigh)
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
