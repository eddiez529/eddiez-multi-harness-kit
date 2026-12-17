"""Policy identities and operator-verified T3 access routes. No credentials."""
from pathlib import Path
import re
import tomllib

POLICY = tomllib.loads(Path(__file__).with_name("policy.toml").read_text(encoding="utf-8"))
ROLES = {*POLICY["t3"], "review", "proposals"}
RESERVED = {"default", "inherit"}


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", value) or value in RESERVED:
        raise ValueError("Invalid resource identifier")
    return value


def routes(store):
    """Additional routes are explicit T3 instances of a supported harness."""
    result = {name: dict(entry, harness=name, verified=[] if entry.get("require_verification")
                         else sorted(ROLES), billing="subscription")
              for name, entry in POLICY["access"].items()}
    path = store.with_name("routing-local.toml")
    try:
        local = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return result
    if local.keys() - {"verified", "routes"}:
        raise ValueError("Unknown routing-local section")
    for name, roles in local.get("verified", {}).items():
        if name not in result:
            raise ValueError("Unknown provider")
        result[name]["verified"] = roles
    for name, entry in local.get("routes", {}).items():
        identifier(name)
        if name in result or set(entry) != {"pool", "harness", "verified", "billing", "models"}:
            raise ValueError("Expected a distinct verified provider instance")
        if entry["harness"] not in POLICY["options"] or entry["billing"] not in ("metered", "subscription"):
            raise ValueError("Unknown harness or billing kind")
        if not isinstance(entry["models"], list) or not entry["models"] or any(
                key not in POLICY["models"] or POLICY["models"][key][0] != entry["harness"]
                for key in entry["models"]):
            raise ValueError("Unverified model combination")
        result[name] = entry
    kinds = {}
    for entry in result.values():
        roles = entry["verified"]
        if not isinstance(roles, list) or not set(roles) <= ROLES:
            raise ValueError("Unknown verification scope")
        pool = identifier(entry["pool"])
        if kinds.setdefault(pool, entry["billing"]) != entry["billing"]:
            raise ValueError("Inconsistent billing within a single pool")
    return result
