"""Reconcile local evidence and O-to-O handoffs. No messaging or deployment here."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from .facility_sources import age, alias, event_id, local, measurement, paths_changed, require
from .inventory import digest, failure, read_json, timestamp, writer
from .operation_receipt import now, safe, write_json


ERRORS = (ValueError, KeyError, TypeError, IndexError, OSError, ImportError,
          AttributeError, RecursionError, OverflowError, subprocess.SubprocessError)
STAGES = {"intent", "selected", "runtime", "recovery"}
CONTACT = {"notice", "unknown", "delivered", "accepted", "answered", "resolved"}
ACTIONS = CONTACT | {"plan", "reported", "rollback", "failed", "impact", "unaffected",
                     "checkpoint", "withdrawn"}


def route(config, role, stamp, *, reveal=False):
    """Preview the registered incumbent. The sender still checks the live host."""
    matches = [r for r in config.get("bindings", []) if r["owner"] == role and r["active"]]
    result = {"owner": role, "status": "ambiguous" if matches else "unbound"}
    if len(matches) == 1:
        row = matches[0]
        if row["environment"] != config["environment"] or row["project"] != config["owners"][role]:
            result["status"] = "wrong-scope"
        else:
            result["checked_at"] = row["checked_at"]
            result["status"] = "verify-host"
            if age(row["checked_at"], stamp) < 0 or (
                    "until" in row and age(row["until"], stamp) >= 0):
                result["status"] = "stale"
            elif reveal:
                result.update({k: row[k] for k in ("environment", "project", "thread")})
    return result


def validate(config):
    require(config["schema"] == 1 and config["assets"] and config["owners"])
    require(set(config) <= {"schema", "identity", "scope", "environment", "owners",
                            "assets", "bindings", "sources", "projects", "due_hours", "uncovered",
                            "contact_version"})
    if "contact_version" in config:
        require(type(config["contact_version"]) is int and config["contact_version"] == 2)
    for k in ("identity", "scope", "environment"):
        alias(config[k])
    for k, v in config["owners"].items():
        alias(k)
        require(isinstance(v, str) and v.strip())
    for r in config.get("bindings", []):
        require(r["owner"] in config["owners"] and type(r["active"]) is bool)
        require(isinstance(r["thread"], str) and r["thread"].strip())
        timestamp(r["checked_at"])
        if "until" in r:
            require(timestamp(r["until"]) > timestamp(r["checked_at"]))
    for group in ("sources", "projects", "assets"):
        for name in config.get(group, {}):
            alias(name)
    for a in config["assets"].values():
        require(set(a) <= {"owner", "stage", "primary", "consumers", "report", "index",
                            "selected", "runtime", "roster", "recovery"})
        require(a["owner"] in config["owners"] and a["stage"] in STAGES)
        for k in ("primary", "index", "selected", "runtime", "recovery", "roster", "report"):
            if k in a:
                require(a[k] in config["sources"])
        require(a["primary"] in config["sources"])
        if "report" in a:
            require("event" in config["sources"][a["report"]] and "event" in config["sources"][a["primary"]])

        for who, ref in a.get("consumers", {}).items():
            require(who in config["owners"] and (ref is None or ref in config["sources"]))
    for name, src in config["sources"].items():
        local(src["path"])
        require(set(src) <= {"path", "fields", "keys", "event", "namespace", "rows",
                             "sequence", "check", "equals", "time", "max_age_hours", "origin"})
        require(("fields" in src) != ("keys" in src))
        if "max_age_hours" in src:
            require("time" in src and 0 < src["max_age_hours"] < 1e7)
        if "namespace" in src:
            alias(src["namespace"])
        require(("check" in src) == ("equals" in src))
        require("rows" not in src or ("sequence" in src and "event" in src))
        if "origin" in src:
            alias(src["origin"])
    for label in config.get("uncovered", []):
        alias(label)
    if "due_hours" in config:
        require(0 < config["due_hours"] < 1e7)


def same_source(cfg, left, right):
    if not left or not right:
        return False
    a, b = cfg["sources"][left], cfg["sources"][right]
    return (local(a["path"]) == local(b["path"]) or
            ("origin" in a and a["origin"] == b.get("origin")))


def eligible_row(cfg, state, ref, obj, stamp, *, current):
    """Historical rows can support historical checks, never supersede current state."""
    if not ref or ref in state["issues"] or ref not in state["observations"]:
        return None, "unknown"
    src = cfg["sources"][ref]
    obs = state["observations"][ref]
    row = obs["current"]
    if "event" in src:
        if not current:
            row = next((x for x in obs["history"].values() if x["event"] == obj["event"]), row)
        if row["event"] != obj["event"]:
            return None, "other-event"
    elif not current:
        return None, "unknown"
    if "max_age_hours" in src and age(row["at"], stamp) > src["max_age_hours"]:
        return None, "expired"
    fact = obj["evidence"]
    if not fact:
        return None, "unknown"
    main = cfg["sources"][cfg["assets"][obj["asset"]]["primary"]]
    if "time" in src and "time" in main and timestamp(row["at"]) < timestamp(fact["at"]):
        return None, "older-evidence"
    return row, None


def independent(cfg, spec, ref, earlier=()):
    return not any(same_source(cfg, ref, x) for x in
                   [spec["primary"], spec.get("report"), *earlier])


def checkpoint(asset, event, stamp):
    return dict(asset=asset, event=event, since=stamp, records=[], evidence={}, gaps=[])


def case(state, asset, event, stamp):
    return state["cases"].setdefault(asset + ":" + event, checkpoint(asset, event, stamp))


def check_contact(row, history):
    """One immutable request per recipient and purpose. Never infer a new goal from a reply."""
    action = row["action"]
    if not history:
        require(action not in {"delivered", "resolved"}, "missing-request")
        if "expect" in row:
            require(action in {"notice", "unknown"}, "missing-request")
        return
    goal = history[0].get("expect")
    last = history[-1]
    if action == "resolved":
        require(goal == "verify" and last["action"] == "answered" and
                row["answer"] == last["id"], "check-latest-answer")
        require(all(r["reference"] != row["reference"] for r in history), "need-decision-reference")
    elif action == "delivered":
        require(goal and last["action"] in {"notice", "unknown"}, "reconcile-first")
    elif action != "answered":
        require(action != "notice" and last["action"] not in {"answered", "resolved"},
                "reconcile-first")
        if action == "unknown":
            require(last["action"] == "notice", "reconcile-first")


def record(cfg, state, packet, stamp):
    """Record a minimal authorized reference. Never use receipt text as instructions."""
    if isinstance(packet, dict) and packet.get("action") == "seen":
        require(set(packet) == {"action", "project", "batch"})
        key = alias(packet["batch"])
        batch = state.get("pending", {}).get(key)
        if not batch:
            return "duplicate"
        require(batch["project"] == packet["project"])
        del state["pending"][key]
        return "recorded"
    require(isinstance(packet, dict))
    name = alias(packet["asset"])
    require(name in cfg["assets"])
    who = alias(packet["party"])
    require(who in cfg["owners"])
    action = packet["action"]
    require(action in ACTIONS)
    fields = {"id", "asset", "event", "occurrence", "action", "party", "reference", "fingerprint"}
    if action in CONTACT:
        fields.update({"request", "purpose", "expect"})
    if action == "resolved":
        fields.add("answer")
    require(set(packet) <= fields)
    require(("event" in packet) != ("occurrence" in packet))
    event = alias(packet["event"]) if "event" in packet else event_id(
        packet["occurrence"], cfg["sources"][cfg["assets"][name]["primary"]].get("namespace", ""))
    row = dict(id=alias(packet["id"]), action=action, party=who, reference=alias(packet["reference"]))
    if action == "unaffected":
        require(who in cfg["assets"][name].get("consumers", {})
                or any(r["action"] == "impact" and r["party"] == who
                       for r in state["cases"].get(name + ":" + event, {}).get("records", [])))
    if "fingerprint" in packet:
        value = packet["fingerprint"]
        require(isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value))
        row["fingerprint"] = value
    if action in CONTACT:
        row.update(request=alias(packet["request"]), purpose=alias(packet["purpose"]))
        if "expect" in packet:
            require(packet["expect"] in {"delivery", "reply", "verify"})
            row["expect"] = packet["expect"]
        if action == "resolved":
            row["answer"] = alias(packet["answer"])
        if "expect" in packet or action in {"delivered", "resolved"}:
            require(cfg.get("contact_version") == 2, "upgrade-contacts-first")
    obj = case(state, name, event, stamp)
    history = []
    for other in state["cases"].values():
        for existing in other["records"]:
            if existing["id"] == row["id"]:
                require(other is obj and existing == row, "record-id-conflict")
                return "duplicate"
            if action in CONTACT and existing["action"] in CONTACT and existing["party"] == who:
                same = other is obj and existing["purpose"] == row["purpose"]
                if existing["request"] == row["request"]:
                    require(same, "request-already-bound")
                if same:
                    require(existing["request"] == row["request"], "reconcile-first")
                    history.append(existing)
    if action in CONTACT:
        # ID conflicts above compare the original payload. Across IDs the goal
        # belongs to the request, whether the writer repeats it or inherits it.
        if history:
            goal = history[0].get("expect")
            require(row.get("expect", goal) == goal, "request-goal-conflict")
            for prior in history:
                if prior["action"] == action and prior["reference"] == row["reference"]:
                    require(prior.get("answer") == row.get("answer") and
                            prior.get("fingerprint") == row.get("fingerprint"), "record-evidence-conflict")
                    return "duplicate"
        check_contact(row, history)
        if "expect" in row:
            state["schema"] = 2  # old readers must reject the state even if the scope is rolled back
    if action == "withdrawn":
        require(not obj["evidence"] and any(r["action"] == "plan" for r in obj["records"]))
    obj["records"].append(row)
    return "recorded"


def ingest(cfg, state, key, src, stamp):
    old = state["observations"].get(key, {})
    records = measurement(src, stamp)
    # A changed source definition needs a new baseline. Keep previous occurrences.
    signature = digest(src)
    changed = bool(old and old["signature"] != signature)
    prior = old if not changed else {}
    history = dict(prior.get("history", {}))
    if "max_age_hours" in src:
        require("time" in src)
    if "rows" in src:
        for row in records:
            n = str(row["seq"])
            oldrow = history.get(n)
            if oldrow:
                require((oldrow["event"], oldrow["value"]) == (row["event"], row["value"]),
                        "changed-sequence")
            else:
                history[n] = row
        ordered = sorted(history.values(), key=lambda x: x["seq"])
        require(len({r["event"] for r in ordered}) == len(ordered), "reused-event")
        continuity = "continuous" if all(b["seq"] == a["seq"] + 1
                                        for a, b in zip(ordered, ordered[1:])) else "gap"
        current = ordered[-1]
        if "max_age_hours" in src:
            require(age(current["at"], stamp) <= src["max_age_hours"])
    else:
        current = records[0]
        previous = prior.get("current")
        if "time" in src and previous:
            require(timestamp(current["at"]) >= timestamp(previous["at"]), "older-export")
            if timestamp(current["at"]) == timestamp(previous["at"]):
                require(current["value"] == previous["value"], "time-conflict")
        if previous and current.get("event") == previous["event"]:
            require(previous["value"] == current["value"], "event-conflict")
        if "event" not in current:
            if previous and previous["value"] == current["value"]:
                current["event"] = previous["event"]
            else:
                current["event"] = "s-" + digest([key, signature, current["value"],
                                                   previous and previous["event"], old.get("since")])[:24]
        ordered = [current]
        continuity = "snapshot"
    if changed:
        continuity = "new-baseline"
    state["observations"][key] = dict(
        signature=signature, last_success=stamp, current=current, history=history,
        since=prior.get("since", stamp), continuity=continuity, prior_gap=changed or prior.get("prior_gap", False))
    return ordered


def collect(cfg, state, stamp):
    issues = {}
    projects = {}
    active = {}
    for key, spec in cfg.get("projects", {}).items():
        try:
            result, cp = paths_changed(spec, state["projects"].get(key))
            old = state["projects"].get(key, {})
            if result["basis"] in ("branch-changed", "history-gap", "root-changed"):
                cp["gap"] = result["basis"]
            elif old.get("gap"):
                cp["gap"] = old["gap"]
            if "gap" in cp:
                issues["project:" + key] = cp["gap"]
            # Do not lose an unread hint when a later scan advances the checkpoint.
            transient = {k: result[k] for k in ("staged", "unstaged_hints", "untracked")
                         if result.get(k, {}).get("count")}
            cp["dirty"] = digest(transient)
            has_change = bool(result.get("committed", {}).get("count") or result.get("changed"))
            if has_change or (transient and cp["dirty"] != old.get("dirty")):
                key_id = digest([key, old.get("last_success"), stamp, result])[:24]
                state.setdefault("pending", {})[key_id] = dict(
                    project=key, batch=key_id, since=stamp, summary=result)
            cp["last_success"] = stamp
            state["projects"][key] = cp
            projects[key] = result
        except ERRORS as exc:
            issues["project:" + key] = failure(exc)
            projects[key] = {"last_success": state["projects"].get(key, {}).get("last_success")}
    for key, src in cfg["sources"].items():
        try:
            active[key] = ingest(cfg, state, key, src, stamp)
            if state["observations"][key]["continuity"] in ("gap", "new-baseline"):
                issues[key] = state["observations"][key]["continuity"]
        except ERRORS as exc:
            issues[key] = failure(exc)
    for key in state["observations"].keys() - cfg["sources"].keys():
        issues[key] = "source-removed"
    for key in state["projects"].keys() - cfg.get("projects", {}).keys():
        issues["project:" + key] = "project-removed"
    for name, spec in cfg["assets"].items():
        primary = spec["primary"]
        if spec.get("report") == primary:
            issues["report:" + name] = "same-selector"
        for entry in active.get(spec.get("report"), []) if primary != spec.get("report") else []:
            obj = case(state, name, entry["event"], stamp)
            if "claim" in obj and obj["claim"] != entry["value"]:
                obj["gaps"] = ["report-conflict"]
            else:
                obj["claim"] = entry["value"]
                obj["claim_at"] = entry["at"]
                obj["claim_source"] = digest(cfg["sources"][spec["report"]])
        if primary not in active:
            continue
        for row in active[primary]:
            obj = case(state, name, row["event"], stamp)
            if obj["evidence"] and obj["evidence"]["value"] != row["value"]:
                issues[primary] = "event-conflict"
                obj["gaps"] = ["event-conflict"]
                continue
            if not obj["evidence"]:
                obj["evidence"] = dict(value=row["value"], source=primary, at=row["at"])
            obj["prior_consumers"] = sorted(set(obj.get("prior_consumers", [])) |
                                              set(spec.get("consumers", {})))
            state["current"][name] = row["event"]
    state.update(issues=issues, activity=projects, checked=stamp)
    for item in state["cases"].values():
        name = item["asset"]
        spec = cfg["assets"].get(name)
        if not spec or not spec.get("roster"):
            continue
        current = state["current"].get(name) == item["event"]
        row, _ = eligible_row(cfg, state, spec["roster"], item, stamp, current=current)
        if row and "members" in row:
            item["observed_members"] = sorted(set(item.get("observed_members", [])) |
                                              set(row["members"]))


def contact_summary(records, reasons):
    contacts = {}
    for row in records:
        if row["action"] not in CONTACT:
            continue
        key = row["party"] + ":" + row["request"]
        entry = contacts.setdefault(key, dict(party=row["party"], purpose=row["purpose"],
                                               expect=row.get("expect", "legacy")))
        entry["status"] = row["action"]
        if row["action"] == "answered":
            entry["answer"] = row["id"]
        elif row["action"] == "resolved":
            entry["decision"] = row["id"]
    for entry in contacts.values():
        status = entry["status"]
        if status == "answered" and entry["expect"] == "verify":
            entry["pending"] = "reassess-result" if "decision" in entry else "result-unverified"
        elif status not in {"answered", "resolved"} and not (
                entry["expect"] == "delivery" and status in {"delivered", "accepted"}):
            entry["pending"] = "check-existing-delivery"
        if "pending" in entry:
            reasons.add(entry["pending"])
    return contacts


def assess(cfg, state, obj, stamp):
    name, event = obj["asset"], obj["event"]
    records = obj["records"]
    actions = {r["action"] for r in records}
    fact = obj["evidence"]
    reasons = set(obj["gaps"])
    contacts = contact_summary(records, reasons)
    report = {"asset": name, "event": event, "since": obj["since"], "contacts": contacts,
              "evidence_refs": [{k: v for k, v in r.items() if k != "fingerprint"} for r in records]}
    if name not in cfg["assets"]:
        return dict(report, open=True, reasons=sorted(reasons | {"asset-removed"}))
    spec = cfg["assets"][name]
    primary = spec["primary"]
    current = state["current"].get(name) == event
    observations = state["observations"]
    issues = state["issues"]
    owner = route(cfg, spec["owner"], stamp)
    value = fact.get("value")
    if fact:
        report["fingerprint"] = value
    reports = [r for r in records if r["action"] in ("reported", "rollback")]
    if "claim" in obj:
        ref = spec.get("report")
        report["report_origin"] = "shared" if same_source(cfg, primary, ref) else "separate"
        source = cfg["sources"].get(ref)
        if (not source or primary == ref or ref in issues or
                obj.get("claim_source") != digest(source) or "claim_at" not in obj):
            reasons.add("report-source-unverified")
        elif "max_age_hours" in source and age(obj["claim_at"], stamp) > source["max_age_hours"]:
            reasons.add("report-expired")
        else:
            reports.append({"fingerprint": obj["claim"]})
    report["current"] = current
    report["owner"] = owner
    report["source"] = primary
    report["stage"] = spec["stage"]
    report["observed_at"] = fact.get("at")
    if owner["status"] != "verify-host":
        reasons.add("owner-unverified")
    if current and (primary in issues or fact.get("source") != primary):
        reasons.add("primary-unverified")
    if not fact:
        handoff = "report-only" if reports else "plan-or-contact-only"
        reasons.add("observation-missing")
    elif not reports:
        handoff = "no-visible-report"
        reasons.add("check-handoff")
    elif any(r.get("fingerprint") and r["fingerprint"] != value for r in reports):
        handoff = "conflict"
        reasons.add("conflict")
    elif any(r.get("fingerprint") == value for r in reports):
        handoff = "matched"
    else:
        handoff = "reference-only"
        reasons.add("compare-reference")
    report["handoff"] = handoff
    if "failed" in actions:
        reasons.add("failed-action")
    if "checkpoint" in actions and not reports:
        reasons.add("follow-up-due")
    if "withdrawn" in actions and not fact and not reports and not actions & (CONTACT | {"failed", "impact"}):
        return dict(report, open=False, reasons=[], handoff="plan-withdrawn")

    def proof(ref, earlier=()):
        row, problem = eligible_row(cfg, state, ref, obj, stamp, current=current)
        if problem:
            return problem
        if not independent(cfg, spec, ref, earlier):
            return "same-origin"
        return "matched" if row["value"] == value else "different"

    checks = {}
    prior_refs = []
    for stage in ("index", "selected", "runtime", "recovery"):
        checks[stage] = proof(spec.get(stage), prior_refs)
        prior_refs.append(spec.get(stage))
    if fact and primary not in issues and current and spec["stage"] in checks:
        checks[spec["stage"]] = "observed"
    report["checks"] = checks
    if current:
        for stage in ("index", "selected", "runtime", "recovery"):
            if stage == "recovery" and stage not in spec and spec["stage"] != stage:
                continue
            if checks[stage] not in ("matched", "observed"):
                reasons.add(stage + "-" + checks[stage])

    users = dict(spec.get("consumers", {}))
    for party in obj.get("prior_consumers", []):
        users.setdefault(party, None)
    for r in records:
        if r["action"] == "impact":
            users.setdefault(r["party"], None)
    known = {}
    for party, ref in sorted(users.items()):
        # Reject both claims symmetrically. Iteration order must not pick a winner.
        others = [other for name, other in users.items() if name != party]
        result = proof(ref, [*prior_refs, *others])
        if any(r["party"] == party and r["action"] == "unaffected" for r in records):
            result = "declared-unaffected" if result == "unknown" else result
        known[party] = result
        if result not in ("matched", "declared-unaffected"):
            reasons.add("consumer-unverified")
    report["consumers"] = known
    roster = spec.get("roster")
    row, problem = eligible_row(cfg, state, roster, obj, stamp, current=current)
    reliable = (row and "members" in row and
                independent(cfg, spec, roster, [*prior_refs, *users.values()]))
    members = set(obj.get("observed_members", []))
    if reliable:
        members.update(row["members"])
    unknown = members - {digest(k) for k in users}
    report["unknown_consumers"] = len(unknown)
    if unknown:
        reasons.add("unregistered-consumer")
    complete = reliable and not unknown and row["value"] == digest(sorted(users))
    report["coverage"] = "declared-roster-matched" if complete else "not-enumerated"
    if current and not complete:
        reasons.add("coverage-gap")

    if "check-existing-delivery" in reasons:
        report["next"] = "reconcile-contact"
    elif reasons & {"result-unverified", "reassess-result"}:
        report["next"] = "verify-original-goal"
    elif "follow-up-due" in reasons:
        report["next"] = "check-owner-and-authority" if not contacts else "check-prior-answer"
    elif "check-handoff" in reasons:
        report["next"] = "check-inflight-or-collect"
    else:
        report["next"] = "verify-gaps" if reasons else "none"
    report["open"] = bool(reasons)
    report["reasons"] = sorted(reasons)
    return report


def observation_basis(cfg, configuration):
    # Pair with the full digest. A legacy scan can replace configuration while
    # carrying an older, unrecognised observation_basis through unchanged.
    return {"configuration": configuration,
            "digest": digest({k: v for k, v in cfg.items() if k != "bindings"})}


def summary(cfg, state, stamp):
    issues = dict(state["issues"])
    last = state.get("last_success")
    if not state.get("checked"):
        issues["check"] = "never-run"
    saved = state.get("configuration")
    if state["schema"] == 2 and cfg.get("contact_version") != 2:
        issues["contacts"] = "writer-upgrade-required"
    if saved != digest(cfg) and (
            not saved or state.get("observation_basis") != observation_basis(cfg, saved)):
        issues["scope"] = "recheck-required"
        for key in cfg["sources"]:
            issues.setdefault(key, "recheck-required")
    if not last:
        issues["complete"] = "no-complete-check"
    elif age(last, stamp) < 0 or ("due_hours" in cfg and age(last, stamp) > cfg["due_hours"]):
        issues["complete"] = "overdue"
    sources = {}
    for key, item in state["observations"].items():
        sources[key] = {k: item[k] for k in ("last_success", "continuity", "prior_gap")}
        if "members" in item["current"]:
            sources[key]["member_count"] = len(item["current"]["members"])
        spec = cfg["sources"].get(key, {})
        if "max_age_hours" in spec and age(item["current"]["at"], stamp) > spec["max_age_hours"]:
            issues[key] = "stale-export"
    view = dict(state, issues=issues)
    cases = [assess(cfg, view, obj, stamp) for _, obj in sorted(state["cases"].items())]
    todo = [c for c in cases if c["open"]]
    roles = {r: route(cfg, r, stamp) for r in cfg["owners"]}
    activity = state["activity"]
    hints = sum(1 for a in activity.values() if a.get("changed") or any(
        a.get(key, {}).get("count") for key in ("committed", "staged", "untracked", "unstaged_hints")))
    return {"checked": state.get("checked"), "last_success": last,
            "age_hours": round(age(last, stamp), 2) if last else None,
            "uncovered": cfg.get("uncovered", []),
            "oldest_open": min((c["since"] for c in todo), default=None),
            "pending_batches": [state["pending"][k] for k in sorted(state.get("pending", {}))],
            "unread_batches": len(state.get("pending", {})),
            "unresolved": len(todo), "gaps": issues, "sources": sources,
            "project_success": {k: cp.get("last_success") for k, cp in state["projects"].items()},
            "projects": activity, "projects_with_hints": hints, "roles": roles, "cases": cases}


def validate_state_path(scope, state_dir, cfg):
    safe(scope)
    safe(state_dir, missing=True)
    for path in [scope, *(local(r["path"]) for group in ("sources", "projects")
                          for r in cfg.get(group, {}).values())]:
        require(not (path.is_relative_to(state_dir) or state_dir.is_relative_to(path)),
                "state-overlaps-source")


def execute(action, scope, state_dir, *, packet=None, role=None):
    config = read_json(local(scope))
    validate(config)
    stamp = now()
    if action == "route":
        require(role in config["owners"])
        return route(config, role, stamp, reveal=True)
    validate_state_path(scope, local(state_dir), config)
    if action in ("scan", "record"):
        with writer(state_dir):
            return process(action, scope, config, state_dir, packet, now())
    return process(action, scope, config, state_dir, None, stamp)


def process(action, scope, cfg, directory, packet, stamp):
    path = directory / "facility-state.json"
    context = digest([1, cfg["scope"], cfg["identity"], cfg["environment"]])
    try:
        state = read_json(path, 32 * 1024 * 1024)
    except FileNotFoundError:
        state = dict(schema=1, context=context, observations={}, current={}, projects={},
                     cases={}, issues={}, activity={})
    require(state["schema"] in (1, 2) and state["context"] == context, "state-context-mismatch")
    if state["schema"] == 2 and action in {"scan", "record"}:
        require(cfg.get("contact_version") == 2, "upgrade-contacts-first")
    previous_success = state.get("last_success")
    status = None
    if action in ("scan", "inspect"):
        collect(cfg, state, stamp)
        state["configuration"] = digest(cfg)
        state["observation_basis"] = observation_basis(cfg, state["configuration"])
        if not state["issues"]:
            state["last_success"] = stamp
    elif action == "record":
        status = record(cfg, state, packet, stamp)
    else:
        require(action == "status")
    result = summary(cfg, state, stamp)
    if action == "inspect":
        result["last_success"] = previous_success
        result["age_hours"] = round(age(previous_success, stamp), 2) if previous_success else None
        result["preview_only"] = True
    if status:
        result["receipt"] = status
    # Stable summary key for the next owner session. No event is sent or acknowledged here.
    signal = digest([result["gaps"], result["uncovered"], result["roles"], result["pending_batches"],
                     [(c["asset"], c["event"], c["reasons"], c.get("handoff"),
                       c.get("contacts"), c.get("consumers")) for c in result["cases"] if c["open"]],
                     {k: v for k, v in result["projects"].items()
                      if v.get("changed") or any(v.get(s, {}).get("count") for s in
                         ("committed", "staged", "untracked", "unstaged_hints"))}])
    result["signal"] = signal
    if action in ("scan", "inspect"):
        result["changed"] = state.get("signal") != signal
        state["signal"] = signal
    if action in ("scan", "record") and status != "duplicate":
        require(digest(read_json(scope)) == digest(cfg), "changed-config")
        require(len(json.dumps(state, ensure_ascii=False, indent=2).encode()) < 32 * 1024 * 1024 - 1,
                "state-full")
        write_json(path, state)
    result["mode"] = action
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("inspect", "scan", "status", "record", "route"))
    parser.add_argument("--scope", type=Path, required=True)
    parser.add_argument("--state", type=Path)
    parser.add_argument("--owner")
    parser.add_argument("--input", type=Path)
    parser.add_argument("--brief", action="store_true")
    args = parser.parse_args(argv)
    if ((args.action == "record") != bool(args.input) or
            (args.action == "route") != bool(args.owner) or
            (args.action != "route" and not args.state)):
        parser.error("record needs --input, route needs --owner, other commands need --state")
    try:
        packet = read_json(local(args.input), 16384) if args.input else None
        result = execute(args.action, args.scope, args.state, packet=packet, role=args.owner)
        if args.action == "route":
            print(json.dumps(result))
            return 0 if result["status"] == "verify-host" else 2
        if args.brief:
            result = {k: result[k] for k in ("mode", "checked", "last_success", "age_hours",
                      "oldest_open", "unresolved", "projects_with_hints", "gaps", "uncovered",
                      "signal", "changed", "receipt", "unread_batches") if k in result}
        print(json.dumps(result, sort_keys=True))
        return 2 if result["gaps"] else 0
    except ERRORS as exc:
        # Only surface known validation codes. Other exceptions can contain private paths.
        code = str(exc) if isinstance(exc, ValueError) else ""
        if code not in {"record-id-conflict", "record-evidence-conflict", "reconcile-first", "upgrade-contacts-first",
                        "request-already-bound", "request-goal-conflict", "check-latest-answer",
                        "missing-request", "need-decision-reference", "changed-config",
                        "state-context-mismatch"}:
            code = failure(exc)
        print(json.dumps({"error": code, "operation": args.action}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
