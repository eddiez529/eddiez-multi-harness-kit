"""按任务选择已获准的组合。只解析，不启动模型。仅显式按量预占会写入。"""
import argparse
import json
import sqlite3

if __package__:
    from . import preferences, quota, strategy
    from .catalog import POLICY, TASK_ALIASES
else:
    import preferences, quota, strategy
    from catalog import POLICY, TASK_ALIASES

CONSTRAINT_SOURCES = ("user", "agreement", "data", "tool", "host", "binding")
TASKS = POLICY["t3"]
HARNESSES = tuple(POLICY["options"])
STANDALONE = ("codex", "antigravity")
DIAGNOSTIC_ROLES = {"evidence", "research", "summary", "analysis", "review"}


def combination(key, instance=None):
    provider, model, effort = POLICY["models"][key]
    option = POLICY["options"][provider]
    if not option and effort != "default":
        raise ValueError("This provider has no reasoning selector")
    return {"providerInstanceId": instance or provider, "model": model,
            "options": {option: effort} if option else {}}


def model_family(model):
    names = POLICY["family"]
    if model in names.values():
        return model
    if model not in names:
        raise ValueError("审查需要已核实的主导模型家族")
    return names[model]


def _exclusions(access, exclude):
    if exclude is None:
        return set()
    values = {exclude} if isinstance(exclude, str) else set(exclude)
    if not values or not values <= {x["pool"] for x in access.values()}:
        raise ValueError("未知或空额度池限制")
    return values


def proposal_targets(current, leader_model, *, leader_effort=None, cross=False, project_id=None, exclude=None, details=False):
    if project_id is None:
        raise ValueError("T3 方案征集需要项目 ID")
    context = strategy.snapshot(project_id, include_attempts=details)
    access, limits = context["access"], context["limits"]
    if current not in access or not leader_model:
        raise ValueError("需要实际派发端和当前负责人型号")
    excluded = _exclusions(access, exclude)
    leaders = POLICY["leader_qualifications"]
    pair = list(POLICY["proposals"].items())
    if len(pair) != 2 or len({model_family(combination(k)["model"]) for _, k in pair}) != 2:
        raise ValueError("方案竞争需要两个不同模型家族")
    effort = (leader_effort or "").strip().lower()
    if not effort and any(leader_model == combination(k)["model"] for _, k in pair):
        raise ValueError("旗舰负责人须提供 --leader-effort")
    needed = []
    for provider, key in pair:
        allowed = [POLICY["models"][v] for v in leaders[provider]]
        own = [access[current]["harness"], leader_model, effort] in allowed
        route = access[current if own else provider]
        if (route["pool"] in excluded or quota.pressure(limits, route["pool"], "proposals") is None
                or "proposals" not in route["verified"] or route["billing"] != "subscription"
                or (own and "models" in route and not any(v in route["models"] and
                    POLICY["models"][v] == [route["harness"], leader_model, effort] for v in leaders[provider]))):
            raise ValueError(f"双旗舰缺少合规路线 {provider}，不得静默替代")
        if not own:
            if not cross and provider != current:
                raise ValueError("需要跨端授权")
            needed.append(combination(key))
    if details:
        return dict(task="proposals", targets=needed, revision=context["revision"],
                    decision_version=context["decision_version"], limits=limits,
                    query_constraints=dict(current=current, cross=cross, excluded_pools=sorted(excluded)),
                    attempts=context["attempts"])
    return needed


def resolve(task, current, *, cross=False, harness=None, complex_work=False, author=None,
            standalone=False, competition=False, high_value=False, terra=False,
            project_id=None, details=False, exclude=None, terra_xhigh=False,
            critical=False, different_family=False, reviewer=None, participants=(),
            upgrade=False, allow_opus=False, request=None, bound=None,
            mode="new", thread=None, model=None, effort=None, condition=None, constraint_source=None, diagnose=False):
    preferences.check_project(project_id)
    if diagnose and (task not in DIAGNOSTIC_ROLES or not condition or not project_id or
                     standalone or request is not None or bound is not None):
        raise ValueError("Read-only diagnosis needs a project, condition and diagnostic role without reservation")
    continuing = mode == "continue"
    if mode not in ("new", "launch", "continue"):
        raise ValueError("Unknown assignment mode")
    if continuing:
        if (not all(isinstance(x, str) and x.strip() and x.strip() == x
                    for x in (thread, harness, model, effort)) or upgrade or terra or terra_xhigh):
            raise ValueError("Continuation requires the existing thread, instance, model and effort")
        if task == "review" and (thread != reviewer or not participants):
            raise ValueError("Bound reviewer identity and participants required")
    elif any(v is not None for v in (thread, model, effort)):
        raise ValueError("Binding fields require --mode continue")
    if (mode != "new" or condition is not None) and (standalone or not project_id):
        raise ValueError("A real T3 project is required")
    if constraint_source is not None and constraint_source not in CONSTRAINT_SOURCES:
        raise ValueError("Unknown constraint source")
    review = task == "review"
    if not review and (author or competition or high_value or critical or different_family
                       or reviewer or participants or allow_opus):
        raise ValueError("审查参数仅用于 review")
    if complex_work and task not in ("review", "coordination"):
        raise ValueError("复杂技术工作请用 analysis")
    if standalone or (not review and not cross and project_id is None and not terra and not terra_xhigh):
        if (current not in STANDALONE or (standalone and not review) or cross or project_id or
                author or competition or high_value or critical or different_family or reviewer or participants
                or allow_opus or upgrade or request or bound is not None or terra or terra_xhigh
                or harness or exclude or task not in POLICY[current]):
            raise ValueError("独立实例仅支持原本端组合")
        return combination(POLICY[current][task])

    detailed = details or diagnose or mode != "new" or request is not None or bound is not None
    context = strategy.snapshot(project_id, include_attempts=detailed, condition=condition, diagnose=diagnose)
    access = context["access"]
    if current not in access or (harness is not None and harness not in access):
        raise ValueError("未知实例")
    if project_id is None:
        raise ValueError("T3 派发需要项目 ID")
    task = TASK_ALIASES.get(task, task)
    excluded = _exclusions(access, exclude)
    if terra and terra_xhigh or upgrade and (terra or terra_xhigh or review):
        raise ValueError("选型参数冲突")
    family = None
    tier = None
    if review:
        if terra or terra_xhigh or (high_value and not competition):
            raise ValueError("审查条件不匹配")
        if reviewer is not None or participants:
            if not reviewer or not reviewer.strip() or not participants or reviewer.strip() in {
                    p.strip() for p in participants} or any(not p.strip() for p in participants):
                raise ValueError("需未参与设计、实现和融合的独立 R")
        if not competition:
            author = {"codex": "gpt", "antigravity": "gemini"}.get(author, author)
        family = "mixed" if author == "mixed" and competition else model_family(author)
        if family == "mixed" and different_family:
            raise ValueError("显式异组须明确主导家族")
        if high_value and complex_work:
            tier = "special"
            if family == "claude":
                raise ValueError("Claude 主导与专审例外冲突")
        elif family == "mixed":
            tier = "mixed"
        else:
            tier = "critical" if critical else "complex" if complex_work else "ordinary"
        if tier in context["blocked"]:
            raise ValueError(f"Check qualification for {tier}")
        choices = context["policy"]["review"][tier]
    elif terra or terra_xhigh:
        if task not in ("evidence", "research", "ui_operation", "summary") or (
                terra_xhigh and task != "evidence"):
            raise ValueError("不适用的 Terra 档位")
        choices = ["terra_fast" if terra_xhigh else "terra"]
    else:
        if complex_work:
            task = "complex_coordination"
        if task not in TASKS or (upgrade and "upgrade" not in TASKS[task]):
            raise ValueError("无此任务或升级档位")
        if not continuing and task in context["blocked"]:
            raise ValueError(f"Check qualification for {task}")
        row = TASKS[task]
        choices = [row["upgrade"]] if upgrade else context["policy"]["choices"][task]
        if continuing:
            # Existing bindings survive ordinary preference changes, never lost qualifications.
            choices = list(dict.fromkeys([*row["choices"], *context["grants"].get(task, ()),
                                          *row.get("manual", ()), *([row["upgrade"]] if "upgrade" in row else [])]))
            if task == "evidence" and "terra_fast" not in choices:
                choices.append("terra_fast")
        elif harness and not upgrade:
            # An explicit target still goes through the usual scope and quota checks.
            choices = [*choices, *row.get("manual", ())]

    metered = request is not None or bound is not None
    if metered and (not harness or not request or bound is None or not project_id
                    or access[harness]["billing"] != "metered"):
        raise ValueError("按量预占须明确项目、按量实例、请求号与费用上界")
    if continuing:
        choices = [k for k in choices if POLICY["models"][k] == [access[harness]["harness"], model, effort]]
        if not choices:
            raise ValueError("Bound combination not approved for this role. Do not rebind.")
    pref, limits = context["preference"], context["limits"]

    def rank_candidates(keys, instance):
        # Same permission, cost and eligibility checks for the diagnostic comparison.
        ranked, skipped = [], []
        for rank, key in enumerate(keys):
            base, model, _ = POLICY["models"][key]
            for name, route in access.items():
                if route["harness"] != base or key not in route.get("models", [key]):
                    continue
                pool = route["pool"]
                cost = quota.pressure(limits, pool, task)
                reason = None
                same = family == model_family(model)
                if (not cross and name != current) or (instance and name != instance):
                    reason = "instance"
                elif pool in excluded or cost is None:
                    reason = "restricted"
                elif task not in route["verified"]:
                    reason = "unverified"
                elif (route["billing"] == "metered") != metered:
                    reason = "billing"
                elif different_family and same:
                    reason = "family"
                elif key == "opus" and tier != "special" and not allow_opus:
                    reason = "limited"
                if reason:
                    skipped.append([name, key, reason])
                    continue
                preferred = not review and pref["effective"] == pool
                # Quota first. R tiers encode capability preference, not a mandatory family split.
                comparable = tier in POLICY["review_rules"]["comparable"]
                score = (cost, not preferred, comparable and same, rank)
                ranked.append((score, combination(key, name)))
        ranked.sort(key=lambda item: item[0])
        return [item[1] for item in ranked], skipped

    candidates, skipped = rank_candidates(choices, harness)
    if not candidates:
        raise ValueError(f"无合规候选，核对限制、能力和授权 {skipped}")
    target = candidates[0]
    pool = access[target["providerInstanceId"]]["pool"]
    result = dict(task=task, target=target, pool=pool, limits=limits, excluded=skipped,
                  revision=context["revision"], decision_version=context["decision_version"], mode=mode,
                  alternatives=candidates[1:], preference=None if review else pref,
                  swappable=not review and len(choices)>1)
    if mode == "launch":
        result["modelSelection"] = dict(instanceId=target["providerInstanceId"],
                                        model=target["model"], options=target["options"])
    if continuing:
        result["thread"] = thread
        result["action"] = "continue"
    if review:
        result["independence"] = "declared_participants_only" if reviewer else "verify_before_binding"
        result["declared_participant_count"] = len(set(participants))
    if detailed:
        result["query_constraints"] = dict(
            current=current, cross=cross, harness=harness, excluded_pools=sorted(excluded),
            cross_scope="declared_cross" if cross else "current_only", condition=condition,
            terra=terra, terra_xhigh=terra_xhigh, upgrade=upgrade, tier=tier,
            different_family=different_family, allow_opus=allow_opus,
            declared_source=constraint_source, authority_verified_by_tool=False)
        result["attempts"] = context["attempts"]
        if diagnose:
            # This flag only scopes the query. The submission guard still applies.
            result["diagnostic_only"] = True
        if continuing or metered:
            # Never simulate rebinding or relaxing a priced request.
            result["baseline_diff"] = {"not_compared": "binding" if continuing else "metered"}
        else:
            # Remove only the requested instance / optional overrides. Keep the
            # actual review tier, opt-in family limits and authorized pool scope.
            base_keys = choices if review else context["policy"]["choices"][task]
            baseline = candidates
            if harness or terra or terra_xhigh or upgrade:
                baseline, _ = rank_candidates(base_keys, None)
            first = baseline[0] if baseline else None
            result["baseline_diff"] = dict(
                scope="declared_permissions", target=first, target_changed=target != first,
                candidates_changed=candidates != baseline,
                removed=[item for item in baseline if item not in candidates],
                added=[item for item in candidates if item not in baseline])
    if metered:
        result["reservation"] = quota.reserve(pool, project_id, request, task, harness, bound)
    return result if detailed else target


def matrix():
    def label(key):
        return " / ".join(POLICY["models"][key])

    lines = ["| T3 职责 | 按通常顺序列出候选 | 显式升级 | 仅限明确指定实例 |", "|---|---|---|---|"]
    for key, row in TASKS.items():
        ordered = " → ".join(map(label, row["choices"]))
        extra = label(row["upgrade"]) if "upgrade" in row else "—"
        manual = "、".join(map(label, row.get("manual", ()))) or "—"
        lines.append(f"| `{key}` {row['label']} | {ordered} | {extra} | {manual} |")
    lines.extend(["", "| 审查 | 通常顺序 |", "|---|---|"])
    for key, choices in POLICY["t3_review"].items():
        lines.append(f"| `{key}` | {' → '.join(map(label, choices))} |")
    lines += ["", "独立方案候选为 " + " 与 ".join(map(label, POLICY["proposals"].values())) + "。", "",
              "| 独立实例本端任务 | Codex | Antigravity |", "|---|---|---|"]
    for key in POLICY["codex"]:
        names = [" / ".join(POLICY["models"][POLICY[h][key]][1:]) for h in STANDALONE]
        lines.append(f"| `{key}` | {names[0]} | {names[1]} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    tasks = [*TASKS, "review", "proposals", "matrix"]
    parser.add_argument("task", choices=[*tasks, *TASK_ALIASES], metavar="{" + ",".join(tasks) + "}")
    parser.add_argument("--current")
    parser.add_argument("--harness")
    parser.add_argument("--mode", choices=("new", "launch", "continue"), default="new")
    parser.add_argument("--thread")
    parser.add_argument("--model")
    parser.add_argument("--effort")
    parser.add_argument("--condition")
    parser.add_argument("--diagnose", action="store_true", help="仅限指定条件的只读调查，不放行执行")
    parser.add_argument("--constraint-source", choices=CONSTRAINT_SOURCES,
                        help="限制依据类别，仅记录调用者申报，不构成授权")
    parser.add_argument("--cross", action="store_true", help="调用方已确认可跨端选型")
    parser.add_argument("--project-id", help="当前任务的 T3 projectId，读取项目和全局偏好")
    parser.add_argument("--details", action="store_true", help="附带候选、偏好及其来源")
    parser.add_argument("--exclude-pool", action="append", help="用户明确禁止使用的池")
    parser.add_argument("--terra-xhigh", action="store_true", help="用户指定的快速批量机械摘录")
    parser.add_argument("--author", help="主导家族或已登记的实际型号，竞争融合无主导用 mixed")
    parser.add_argument("--leader-model", help="方案竞争的当前负责人实际型号")
    parser.add_argument("--leader-effort", help="方案竞争的当前负责人实际推理档位（如 high、xhigh）")
    parser.add_argument("--competition", action="store_true", help="审查已完成竞争的方案")
    parser.add_argument("--high-value", action="store_true", help="竞争方案具有高价值")
    parser.add_argument("--terra", action="store_true", help="已选用低成本 Terra 路线")
    parser.add_argument("--standalone", action="store_true", help="独立实例已获准的本端审查")
    parser.add_argument("--complex", action="store_true", help="高难度项目的 O 或复杂审查")
    parser.add_argument("--upgrade", action="store_true")
    parser.add_argument("--critical", action="store_true")
    parser.add_argument("--allow-opus", action="store_true")
    parser.add_argument("--different-family", action="store_true")
    parser.add_argument("--reviewer")
    parser.add_argument("--participant", action="append", default=[])
    parser.add_argument("--request")
    parser.add_argument("--bound", type=int)
    args = parser.parse_args()
    if args.diagnose and args.task not in DIAGNOSTIC_ROLES:
        parser.error("Diagnostic mode requires a read-only investigation role")
    if args.task == "matrix":
        print(matrix())
        return
    if not args.current:
        parser.error("指定 --current")
    if not args.project_id and (args.cross or args.task in ("review", "proposals") and not args.standalone
                                or args.terra or args.terra_xhigh or args.current not in STANDALONE):
        parser.error("T3 派发必须提供真实 --project-id")
    try:
        if args.task == "proposals":
            if any((args.harness, args.author, args.standalone, args.complex, args.competition,
                    args.high_value, args.terra, args.terra_xhigh, args.upgrade, args.critical,
                    args.allow_opus, args.different_family, args.reviewer, args.participant,
                    args.request, args.bound is not None, args.mode != "new", args.thread, args.model, args.effort, args.condition, args.constraint_source)):
                parser.error("方案竞争不接受普通调度或审查选项")
            result = proposal_targets(args.current, args.leader_model, leader_effort=args.leader_effort,
                                      cross=args.cross, project_id=args.project_id, exclude=args.exclude_pool, details=args.details)
        else:
            if args.leader_model or args.leader_effort:
                parser.error("负责人型号仅用于 proposals")
            result = resolve(args.task, args.current, harness=args.harness, cross=args.cross,
                             author=args.author, complex_work=args.complex, standalone=args.standalone,
                             competition=args.competition, high_value=args.high_value, terra=args.terra,
                             project_id=args.project_id, details=args.details, exclude=args.exclude_pool,
                             terra_xhigh=args.terra_xhigh, critical=args.critical, upgrade=args.upgrade,
                             allow_opus=args.allow_opus, different_family=args.different_family,
                             reviewer=args.reviewer, participants=args.participant,
                             request=args.request, bound=args.bound, mode=args.mode, thread=args.thread,
                             model=args.model, effort=args.effort, condition=args.condition,
                             constraint_source=args.constraint_source, diagnose=args.diagnose)
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
