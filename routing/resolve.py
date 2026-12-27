"""按任务选择已获准的组合。只解析，不启动模型。仅显式按量预占会写入。"""
import argparse
import json
import sqlite3
import sys

if __package__:
    from . import preferences, quota, strategy
    from .catalog import POLICY, ROLES, TASK_ALIASES
else:
    import preferences, quota, strategy
    from catalog import POLICY, ROLES, TASK_ALIASES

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


def named_model(value):
    if value is None:
        return None
    key = POLICY["aliases"].get(value.lower())
    if key:
        return POLICY["models"][key][1]
    if value not in POLICY["family"]:
        raise ValueError("未登记的型号或别名")
    return value


def named(current, project_id, role, *, model=None, harness=None, effort=None, cross=False,
          allow_opus=False, condition=None, exclude=None):
    """Look up explicitly requested identities without ranking them or reserving spend."""
    if not project_id or role not in ROLES or not any((model, harness, effort)):
        raise ValueError("点名须有项目、职责及至少一项型号、实例或档位")
    requested = named_model(model)
    context = strategy.snapshot(project_id, include_attempts=True, condition=condition)
    access, limits = context["access"], context["limits"]
    if current not in access or (harness is not None and harness not in access):
        raise ValueError("未登记的实例")
    excluded = _exclusions(access, exclude)
    matches = []
    for key, (base, candidate, level) in POLICY["models"].items():
        if (requested and candidate != requested) or (effort is not None and effort.lower() != level):
            continue
        for name, route in access.items():
            if (harness and name != harness) or (not cross and name != current):
                continue
            if base == route["harness"] and key in route.get("models", [key]):
                matches.append((name, key))
    if not matches:
        raise ValueError("许可范围内无匹配的登记组合，核实型号、档位、实例和跨端权限")
    if len(matches) != 1:
        hints = [f"{n} / {POLICY['models'][k][1]} / {POLICY['models'][k][2]} "
                 f"({access[n]['pool']}, {access[n]['billing']})" for n, k in matches]
        raise ValueError("多种登记组合，请用户明确选择：" + "，".join(hints))
    (name, key), = matches
    route = access[name]
    pool = route["pool"]
    if role not in route["verified"]:
        raise ValueError("该实例未核实此职责")
    if key == "opus" and not allow_opus:
        raise ValueError("限量 Opus 需获准后加 --allow-opus")
    if pool in excluded or quota.pressure(limits, pool, role) is None:
        raise ValueError("计费池受限，不能用于当前职责")
    if route["billing"] != "subscription":
        raise ValueError("按量计费须先请示并另行预占，点名查询不预占费用")
    return dict(target=combination(key, name), pool=pool, billing=route["billing"],
                limits=limits.get(pool, []), role=role, attempts=context["attempts"])


def proposal_targets(current, leader_model=None, *, leader_effort=None, cross=False,
                     project_id=None, exclude=None, details=False, comparison=None,
                     material=None, draft_author=None, leader_role=None, families=None,
                     exclude_family=(), allow_opus=False, mode="new", thread=None,
                     harness=None, model=None, effort=None):
    """Select actual contributors. A supplied draft never consumes a new seat."""
    if not project_id:
        raise ValueError("T3 方案征集需要项目 ID")
    context = strategy.snapshot(project_id, include_attempts=details or mode == "continue")
    access, limits = context["access"], context["limits"]
    if current not in access:
        raise ValueError("未知派发实例")
    excluded = _exclusions(access, exclude)
    seats = POLICY["proposals"]
    standard = POLICY["comparison"]["standard"]
    if any(model_family(combination(k)["model"]) != f for f, k in seats.items()):
        raise ValueError("方案席位与模型家族不匹配")
    continuing = mode == "continue"
    legacy = comparison is None and not continuing
    host_family = None
    note = None
    if continuing:
        if (any((leader_model, leader_effort, comparison, material, draft_author, leader_role,
                 families, exclude_family)) or not thread or not thread.strip() or thread.strip() != thread
                or harness not in access or not model or not effort):
            raise ValueError("续派原竞争席位须单独提供原线程及精确组合")
        family = model_family(model)
        if (family not in seats or POLICY["models"][seats[family]] !=
                [access[harness]["harness"], model, effort]):
            raise ValueError("原线程绑定与合格竞争席位不符")
        required = [family]
    else:
        if mode != "new" or any(v is not None for v in (thread, harness, model, effort)):
            raise ValueError("竞争席位由家族与主持方式确定")
        if legacy and (not leader_model or any((material, draft_author, leader_role, families,
                                               exclude_family, allow_opus))):
            raise ValueError("旧双案调用须提供负责人型号，新参数请指定 --comparison")
        comparison = comparison or "standard"
        material = material or ("draft" if comparison == "panel" else "problem")
        if comparison not in ("standard", "independent", "panel") or material not in ("problem", "draft"):
            raise ValueError("未知竞争模式或材料")
        from_scratch = comparison == "panel" and material == "problem"
        if from_scratch and (leader_role != "author" or draft_author is not None):
            raise ValueError("无现稿须由合格主持人先独立出案，否则用 independent 另请三家")
        if comparison == "standard" or from_scratch:
            if not legacy and leader_role not in ("host", "author"):
                raise ValueError("明确 --leader-role host 或 author")
            if legacy:
                note = "兼容双案按合格主持人独立出案计算，请核实，否则改用 --leader-role host"
            if legacy or leader_role == "author":
                if not leader_model:
                    raise ValueError("需要主持人实际型号")
                level = (leader_effort or "").strip().lower()
                for f in (standard if legacy else seats):
                    if leader_model == POLICY["models"][seats[f]][1] and not level:
                        raise ValueError("旗舰负责人须提供 --leader-effort")
                    if POLICY["models"][seats[f]] == [access[current]["harness"], leader_model, level]:
                        host_family = f
                if not legacy and not host_family:
                    raise ValueError("主持人的实际组合不具备出案资格")
            required = list(seats if from_scratch else standard)
        else:
            if leader_role not in (None, "host"):
                raise ValueError("当前模式主持人不占新席位")
            if comparison == "panel":
                if not draft_author:
                    raise ValueError("须申报现稿主导家族，不明用 mixed")
                source = draft_author if draft_author == "mixed" else model_family(draft_author)
                required = [f for f in seats if f != source] if source in seats else list(standard)
                if source not in seats:
                    note = "现稿无明确旗舰主导家族，默认另请双旗舰"
            else:
                required = list(seats)
        if draft_author is not None and comparison != "panel":
            raise ValueError("--draft-author 仅用于三方评稿席位")
        if families is not None:
            required = list(families)
        if (not required or len(set(required)) != len(required) or set(required) - seats.keys()
                or set(exclude_family) - seats.keys()
                or (families is not None and set(required).intersection(exclude_family))):
            raise ValueError("家族指定无效或与排除项冲突")
        required = [f for f in required if f not in exclude_family]
        if from_scratch and set(required) != set(seats):
            raise ValueError("三旗舰从零构思须含主持人和另外两家")
        if not required or (host_family and (host_family not in required or len(required) < 2)):
            raise ValueError("竞争缺少席位或排除了已申报的主持人")

    needed, planned, gaps = [], [], []
    for f in required:
        key = seats[f]
        provider = POLICY["models"][key][0]
        own = f == host_family
        fixed = harness if continuing else current if own else None
        choices, skipped = [], []
        for name, route in access.items():
            if route["harness"] != provider or (fixed and name != fixed):
                continue
            pool = route["pool"]
            cost = quota.pressure(limits, pool, "proposals")
            if key == "opus" and not allow_opus:
                skipped.append([name, "limited"])
            elif pool in excluded or cost is None:
                skipped.append([name, "restricted"])
            elif not cross and name != current:
                skipped.append([name, "cross"])
            elif (route["billing"] != "subscription" or "proposals" not in route["verified"]
                    or key not in route.get("models", [key])):
                skipped.append([name, "unverified"])
            else:
                choices.append((cost, name != provider, name))
        if not choices:
            gaps.append(f"{f}: {skipped}")
            continue
        instance = min(choices)[2]
        target = combination(key, instance)
        planned.append(dict(family=f, target=target, pool=access[instance]["pool"],
                            host_contributes=own, excluded=skipped))
        if not own:
            needed.append(target)
    if gaps:
        raise ValueError("竞争席位不足，不得静默替代或部分派发 " + ", ".join(gaps))
    if details or continuing or not legacy:
        return dict(task="proposals", mode=mode, thread=thread, comparison=comparison, material=material,
                    targets=needed, seats=planned, note=note, revision=context["revision"],
                    decision_version=context["decision_version"], limits=limits,
                    query_constraints=dict(current=current, cross=cross, excluded_pools=sorted(excluded),
                                           excluded_families=sorted(exclude_family), draft_author=draft_author,
                                           leader_role=leader_role, allow_opus=allow_opus),
                    attempts=context["attempts"])
    return needed


def _upgrades(row, choices, grants):
    """Keep effective base order. A local-only base also needs the higher tier granted."""
    upgrades = row.get("upgrades", {})
    return [upgrades[key] for key in choices if key in upgrades
            and (key in row["choices"] or upgrades[key] in grants)]


def resolve(task, current, *, cross=False, harness=None, complex_work=False, author=None,
            standalone=False, competition=False, high_value=False, terra=False,
            project_id=None, details=False, exclude=None, terra_xhigh=False,
            critical=False, different_family=False, reviewer=None, participants=(),
            upgrade=False, allow_opus=False, request=None, bound=None,
            mode="new", thread=None, model=None, effort=None, condition=None, constraint_source=None,
            diagnose=False, focus=None, judged_families=(), judgment_scope=None, require_special=False,
            _snapshot=None):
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
    elif thread is not None:
        raise ValueError("Thread requires --mode continue")
    requested = None if continuing else named_model(model)
    if effort is not None and not continuing:
        effort = effort.lower()
        if not effort:
            raise ValueError("Empty effort")
    if (mode != "new" or condition is not None) and (standalone or not project_id):
        raise ValueError("A real T3 project is required")
    if constraint_source is not None and constraint_source not in CONSTRAINT_SOURCES:
        raise ValueError("Unknown constraint source")
    review = task == "review"
    evidence = set(judged_families)
    if (focus not in (None, "code", "design", "ui") or evidence - POLICY["proposals"].keys()
            or (judgment_scope is not None and not judgment_scope.strip())
            or ((evidence or judgment_scope or require_special) and not (competition and complex_work and high_value))):
        raise ValueError("竞争交付证据和专审条件不匹配")
    if not review and (focus or author or competition or high_value or critical or different_family
                       or reviewer or participants or allow_opus):
        raise ValueError("审查参数仅用于 review")
    if complex_work and task not in ("review", "coordination"):
        raise ValueError("复杂技术工作请用 analysis")
    if standalone or (not review and not cross and project_id is None and not terra and not terra_xhigh):
        if (current not in STANDALONE or (standalone and not review) or cross or project_id or
                author or competition or high_value or critical or different_family or reviewer or participants
                or allow_opus or upgrade or request or bound is not None or terra or terra_xhigh
                or harness or exclude or model or effort or focus or task not in POLICY[current]):
            raise ValueError("独立实例仅支持原本端组合")
        return combination(POLICY[current][task])

    detailed = details or diagnose or mode != "new" or request is not None or bound is not None
    context = _snapshot or strategy.snapshot(project_id, include_attempts=detailed, condition=condition, diagnose=diagnose)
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
    covered = bool(judgment_scope and evidence == POLICY["proposals"].keys() and not require_special)
    if covered:
        # A bound specialist stays eligible. The exception never rebinds an ongoing review.
        if continuing and model == combination("opus")["model"]:
            covered = False
        else:
            focus = "design"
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
        if high_value and complex_work and not covered:
            tier = "special"
            if family == "claude":
                raise ValueError("Claude 主导与专审例外冲突")
        elif family == "mixed":
            tier = "mixed"
        else:
            tier = "critical" if critical and not covered else "complex" if complex_work else "ordinary"
        if tier in context["blocked"]:
            raise ValueError(f"Check qualification for {tier}")
        choices = context["policy"]["review"][tier]
    else:
        if complex_work:
            task = "complex_coordination"
        if task not in TASKS or (upgrade and not TASKS[task].get("upgrades")):
            raise ValueError("无此任务或升级档位")
        if not continuing and task in context["blocked"]:
            raise ValueError(f"Check qualification for {task}")
        row = TASKS[task]
        choices = context["policy"]["choices"][task]
        grants = context["grants"].get(task, ())
        if continuing:
            # Existing bindings survive ordinary preference changes, never lost qualifications.
            qualified = [*row["choices"], *grants]
            choices = list(dict.fromkeys([*qualified, *row.get("manual", ()),
                                          *_upgrades(row, qualified, grants)]))
            if task == "evidence" and "terra_fast" not in choices:
                choices.append("terra_fast")
        else:
            if terra or terra_xhigh:
                if (task not in ("evidence", "research", "ui_operation", "summary")
                        or (terra_xhigh and task != "evidence") or "terra" not in choices):
                    raise ValueError("不适用的 Terra 档位")
                choices = ["terra_fast" if terra_xhigh else "terra"]
            elif upgrade:
                choices = _upgrades(row, choices, grants)
                if not choices:
                    raise ValueError("当前职责策略已排除升级所需的基础组合或档位")
            elif (task == "evidence" and "terra" in choices and requested == combination("terra")["model"]
                  and effort == POLICY["models"]["terra_fast"][2]):
                choices = ["terra_fast"]
                terra_xhigh = True
            else:
                # Match the requested tier across all permitted routes. Never replace a
                # matching ordinary or manual choice with a different model's upgrade.
                extra = _upgrades(row, choices, grants) if effort else []
                if harness:
                    choices = [*choices, *row.get("manual", ())]
                if effort:
                    normal = [k for k in choices if POLICY["models"][k][2] == effort]
                    elevated = [k for k in extra if POLICY["models"][k][2] == effort]
                    if elevated:
                        choices = list(dict.fromkeys([*normal, *elevated]))
                        upgrade = True

    metered = request is not None or bound is not None
    if metered and (not harness or not request or bound is None or not project_id
                    or access[harness]["billing"] != "metered"):
        raise ValueError("按量预占须明确项目、按量实例、请求号与费用上界")
    if continuing:
        choices = [k for k in choices if POLICY["models"][k] == [access[harness]["harness"], model, effort]]
        if not choices:
            raise ValueError("Bound combination not approved for this role. Do not rebind.")
    pref, limits = context["preference"], context["limits"]
    pref_rules = POLICY["preference_rules"]

    explicit = bool(harness or terra or terra_xhigh or upgrade or model or effort)

    def rank_candidates(keys, instance, *, named=None, level=None, override=False):
        # Same permission, cost and eligibility checks for the diagnostic comparison.
        ranked, skipped = [], []
        first_pool = None
        for rank, key in enumerate(keys):
            base, candidate, candidate_level = POLICY["models"][key]
            for name, route in access.items():
                if route["harness"] != base or key not in route.get("models", [key]):
                    continue
                pool = route["pool"]
                cost = quota.pressure(limits, pool, task)
                reason = None
                same = family == model_family(candidate)
                if (named and candidate != named) or (level and level != candidate_level):
                    reason = "model" if named and candidate != named else "effort"
                elif (not cross and name != current) or (instance and name != instance):
                    reason = "instance"
                elif pool in excluded or cost is None:
                    reason = "restricted"
                elif task not in route["verified"]:
                    reason = "unverified"
                elif (route["billing"] == "metered") != metered:
                    reason = "billing"
                elif different_family and same:
                    reason = "family"
                elif key == "opus" and not allow_opus and (tier != "special" or named is not None):
                    reason = "limited"
                if reason:
                    skipped.append([name, key, reason])
                    continue
                preferred = not review and pref["effective"] == pool
                # A model key can expand to several pools. Preserve a leading Go choice
                # only in the ordinary order, never in a list narrowed by a one-off request.
                if not ranked:
                    first_pool = pool
                protected = (
                    not override and not review
                    and task in pref_rules["protect_first_go"]
                    and pref["effective"] in pref_rules["primary_pools"]
                    and rank == 0
                    and first_pool == pool == "go"
                    and cost == 0
                    and all(rule["state"] in ("normal", "unknown") for rule in limits.get(pool, ()))
                )
                # Quota first. R tiers encode capability preference, not a mandatory family split.
                comparable = tier in POLICY["review_rules"]["comparable"]
                priority = (0, 0)
                if comparable:
                    rules = POLICY["review_rules"]
                    if focus == "code":
                        priority = (candidate != combination(rules["code"])["model"], 0)
                    else:
                        priority = (same, focus == "ui" and candidate != combination(rules["ui"])["model"])
                score = (cost, not protected, not preferred, *priority, rank)
                ranked.append((score, combination(key, name)))
        ranked.sort(key=lambda item: item[0])
        return [item[1] for item in ranked], skipped

    candidates, skipped = rank_candidates(choices, harness, named=requested, level=effort, override=explicit)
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
        if tier in POLICY["review_rules"]["comparable"] and not focus and not continuing:
            result["warning"] = "未指定 --focus，沿用兼容的异组排序"
        result["independence"] = "declared_participants_only" if reviewer else "verify_before_binding"
        result["declared_participant_count"] = len(set(participants))
    if detailed:
        result["query_constraints"] = dict(
            current=current, cross=cross, harness=harness, excluded_pools=sorted(excluded),
            cross_scope="declared_cross" if cross else "current_only", condition=condition,
            terra=terra, terra_xhigh=terra_xhigh, upgrade=upgrade, tier=tier, focus=focus,
            model=model, effort=effort, manual=any(
                k in TASKS.get(task, {}).get("manual", ()) and combination(k, harness) == target for k in choices),
            declared_judgments=sorted(evidence), judgment_scope=judgment_scope, special_waived=covered,
            require_special=require_special,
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
            if explicit:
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


def status(current, project_id, *, cross=False, exclude=None, harness=None, constraint_source=None):
    if not project_id:
        raise ValueError("需要当前 T3 项目 ID")
    state = strategy.snapshot(project_id, include_attempts=True)
    if current not in state["access"] or (harness is not None and harness not in state["access"]):
        raise ValueError("未知实例")
    excluded = _exclusions(state["access"], exclude)
    roles = {}
    for task in TASKS:
        try:
            row = resolve(task, current, project_id=project_id, details=True, _snapshot=state, cross=cross,
                          harness=harness, constraint_source=constraint_source, exclude=exclude)
            roles[task] = {k: row[k] for k in ("target", "pool", "excluded")}
        except ValueError as exc:
            roles[task] = {"unavailable": str(exc)}
    return dict(project=project_id, mode="new", revision=state["revision"], decision_version=state["decision_version"],
                preference=state["preference"], limits=state["limits"], attempts=state["attempts"],
                query_constraints=dict(current=current, cross=cross, harness=harness, declared_source=constraint_source,
                                       excluded_pools=sorted(excluded)), roles=roles,
                needs={"review": ["author", "focus", "tier"], "proposals": ["comparison", "material", "seats"]})


def matrix():
    def label(key):
        return " / ".join(POLICY["models"][key])

    lines = ["| T3 职责 | 按通常顺序列出候选 | 显式升级 | 仅限明确指定实例 |", "|---|---|---|---|"]
    for key, row in TASKS.items():
        ordered = " → ".join(map(label, row["choices"]))
        extra = "、".join(map(label, row.get("upgrades", {}).values())) or "—"
        manual = "、".join(map(label, row.get("manual", ()))) or "—"
        lines.append(f"| `{key}` {row['label']} | {ordered} | {extra} | {manual} |")
    lines.extend(["", "| 审查 | 通常顺序 |", "|---|---|"])
    for key, choices in POLICY["t3_review"].items():
        lines.append(f"| `{key}` | {' → '.join(map(label, choices))} |")
    lines += ["", "默认双案为 " + " 与 ".join(label(POLICY["proposals"][f])
              for f in POLICY["comparison"]["standard"]) + "。扩展席位为 " +
              label(POLICY["proposals"]["claude"]) + "。", "",
              "| 独立实例本端任务 | Codex | Antigravity |", "|---|---|---|"]
    for key in POLICY["codex"]:
        names = [" / ".join(POLICY["models"][POLICY[h][key]][1:]) for h in STANDALONE]
        lines.append(f"| `{key}` | {names[0]} | {names[1]} |")
    return "\n".join(lines)


class SingleValue(argparse.Action):
    """Never let a later identity silently replace the one supplied first."""
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            raise argparse.ArgumentError(self, "同一参数只能指定一次")
        setattr(namespace, self.dest, values)


def named_cli(argv):
    parser = argparse.ArgumentParser(prog="resolve.py named", allow_abbrev=False,
                                     description="只读核对点名组合，不自动选型或预占费用")
    parser.add_argument("--current", action=SingleValue, required=True)
    parser.add_argument("--project-id", action=SingleValue, required=True)
    for arg in ("--model", "--harness", "--effort", "--condition"):
        parser.add_argument(arg, action=SingleValue)
    parser.add_argument("--role", action=SingleValue, choices=sorted(ROLES), required=True)
    parser.add_argument("--cross", action="store_true")
    parser.add_argument("--allow-opus", action="store_true")
    parser.add_argument("--exclude-pool", dest="exclude", action="append")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(named(**vars(args))))
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))


def main():
    if sys.argv[1:2] == ["named"]:
        return named_cli(sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__, epilog="点名查询用 named --help")
    tasks = [*TASKS, "review", "proposals", "status", "matrix"]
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
    parser.add_argument("--focus", choices=("code", "design", "ui"))
    parser.add_argument("--judged-family", action="append", choices=tuple(POLICY["proposals"]), default=[])
    parser.add_argument("--judgment-scope", help="同一决定、版本和已交付独立判断的核实依据")
    parser.add_argument("--require-special", action="store_true")
    parser.add_argument("--comparison", choices=("standard", "panel", "independent"))
    parser.add_argument("--material", choices=("draft", "problem"))
    parser.add_argument("--draft-author", help="现稿主导家族、实际型号或 mixed")
    parser.add_argument("--leader-role", choices=("host", "author"))
    parser.add_argument("--families", type=lambda s: s.split(","))
    parser.add_argument("--exclude-family", action="append", default=[])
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
    if args.task != "proposals" and any(x is not None for x in (
            args.comparison, args.material, args.draft_author, args.leader_role, args.families,
            args.leader_model, args.leader_effort, args.exclude_family or None)):
        parser.error("竞争选项仅用于 proposals")
    if args.task != "review" and (args.focus or args.judged_family or args.judgment_scope is not None or args.require_special):
        parser.error("审查选项仅用于 review")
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
        if args.task in ("proposals", "status") and any((
                args.author, args.standalone, args.complex, args.competition, args.high_value, args.terra,
                args.terra_xhigh, args.upgrade, args.critical, args.different_family, args.reviewer, args.participant,
                args.request is not None, args.bound is not None, args.condition is not None)):
            parser.error("方案竞争和状态查询不接受普通调度或审查选项")
        if args.task == "proposals":
            if args.constraint_source:
                parser.error("方案竞争按席位和许可核对")
            result = proposal_targets(
                args.current, args.leader_model, leader_effort=args.leader_effort, cross=args.cross,
                project_id=args.project_id, exclude=args.exclude_pool, details=args.details,
                comparison=args.comparison, material=args.material, draft_author=args.draft_author,
                leader_role=args.leader_role, families=args.families, exclude_family=args.exclude_family,
                mode=args.mode, thread=args.thread, harness=args.harness, model=args.model,
                effort=args.effort, allow_opus=args.allow_opus)
        elif args.task == "status":
            if args.mode != "new" or args.thread or args.model or args.effort or args.allow_opus:
                parser.error("状态查询只展示普通新派")
            result = status(args.current, args.project_id, cross=args.cross, exclude=args.exclude_pool,
                            harness=args.harness, constraint_source=args.constraint_source)
        else:
            result = resolve(args.task, args.current, harness=args.harness, cross=args.cross,
                             author=args.author, complex_work=args.complex, standalone=args.standalone,
                             competition=args.competition, high_value=args.high_value, terra=args.terra,
                             project_id=args.project_id, details=args.details, exclude=args.exclude_pool,
                             terra_xhigh=args.terra_xhigh, critical=args.critical, upgrade=args.upgrade,
                             allow_opus=args.allow_opus, different_family=args.different_family,
                             reviewer=args.reviewer, participants=args.participant,
                             request=args.request, bound=args.bound, mode=args.mode, thread=args.thread,
                             model=args.model, effort=args.effort, condition=args.condition,
                             constraint_source=args.constraint_source, diagnose=args.diagnose, focus=args.focus,
                             judged_families=args.judged_family, judgment_scope=args.judgment_scope,
                             require_special=args.require_special)
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
