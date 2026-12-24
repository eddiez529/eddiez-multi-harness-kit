"""Preview, apply or reverse a managed instruction block on an explicit host."""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path

import skill_sources as sources
from publish_skills import digest, publish_lock, verify_native_volume
from workbench.core import atomic_write, read, instruction_block, instruction_metrics, instruction_preview


def sha(data):
    return hashlib.sha256(data).hexdigest() if data is not None else None


def routing_preview(profile, raw):
    """Update only the dispatch paragraph and its method links on a frozen public layout."""
    if profile not in sources.PUBLIC_ONLY or sources.selection(profile).root or sources.SHARED_MARKER in raw:
        raise ValueError("Routing-only update requires a public T3 profile")
    instruction_metrics(profile, raw)
    block = instruction_block(raw)
    body = block[1]
    marker = "## T3 托管入口"
    if body.count(marker) != 1:
        raise ValueError("Missing or repeated T3 routing header")
    pos = body.index(marker) + len(marker)
    newline = "\r\n" if body.startswith("\r\n", pos) else "\n"
    if not body.startswith(newline * 2, pos):
        raise ValueError("Unexpected T3 routing section")
    start = pos + 2 * len(newline)
    old = body[start:].split(newline, 1)[0]
    resolver = "/routing/resolve.py"
    method = "/references/shared/task-routing.md"
    root = old.partition(resolver)[0].rpartition("`")[2]
    if not root or "`" + root + resolver + "`" not in old or "](" + root + method + ")" not in old:
        raise ValueError("Unrecognized routing source")
    current = sources.instruction_body(profile, local="")
    paragraph = current.split(marker + "\n\n", 1)[1].split("\n", 1)[0]
    if resolver not in paragraph or method not in paragraph:
        raise ValueError("Invalid routing fragment")
    body = body[:start] + paragraph + body[start + len(old):]
    body = body.replace("](" + root + method + ")", "](" + sources.ROOT.as_posix() + method + ")")
    text = raw[:block.start(1)] + body + raw[block.end(1):]
    return text, instruction_metrics(profile, text)


def prepare(profile, target, local=None, restore=None, *, routing_only=False, withdraw_private=False):
    target = sources.check_location(target).resolve()
    if profile not in sources.TARGETS:
        raise ValueError("Unknown target")
    expected = sources.ENTRY_NAMES[profile]
    if target.name != expected or target.is_relative_to(sources.ROOT) or not target.parent.is_dir():
        raise ValueError(f"Choose the existing host directory and its {expected}")
    if target.exists() and target.stat().st_nlink != 1:
        raise ValueError("Refusing a hard-linked instruction file")
    old = read(target)
    if withdraw_private and (restore or routing_only):
        raise ValueError("Use a separate withdrawal preview")
    if routing_only and (restore or local is not None):
        raise ValueError("Routing-only updates cannot restore or load private content")
    if restore:
        path = sources.check_location(Path(restore)).resolve()
        if (path.name != "receipt.json" or path.parent.parent != target.parent
                or not path.parent.name.startswith("instruction-publish-")):
            raise ValueError("Expected a local instruction receipt")
        receipt = json.loads(read(path))
        if (receipt["status"] != "applied" or receipt["profile"] != profile
                or receipt["target"] != str(target) or sha(old) != receipt["after"]):
            raise ValueError("Cannot reverse a different or modified installation")
        candidate = read(path.parent / "previous")
        if sha(candidate) != receipt["before"]:
            raise ValueError("Instruction backup mismatch")
    else:
        raw = (old or b"").decode("utf-8")
        selected = sources.selection(profile, local)
        block = instruction_block(raw)
        if block and sources.SHARED_MARKER in block[1] and not selected.shared:
            raise ValueError("Missing shared selection. Restore the source before updating")
        had_local = block and sources.LOCAL_HEADER in block[1]
        if had_local and not selected.root and not withdraw_private:
            raise ValueError("Missing local supplement. Explicit withdrawal required")
        if withdraw_private and (not selected.shared or not had_local or selected.root):
            raise ValueError("Expected a personal to public transition")
        text, metrics = routing_preview(profile, raw) if routing_only else instruction_preview(profile, raw, local)
        candidate = text.encode("utf-8")
    plan = dict(profile=profile, target=str(target), before=sha(old), after=sha(candidate),
                restore=str(restore) if restore else None)
    if not restore:
        plan["metrics"] = metrics
        if selected.shared or withdraw_private:
            plan["selection"] = selected.identity()
    return plan, old, candidate


def execute(profile, target, local=None, restore=None, apply_plan=None, *, routing_only=False, withdraw_private=False):
    target = sources.check_location(target).resolve()
    build = lambda: prepare(profile, target, local, restore, routing_only=routing_only, withdraw_private=withdraw_private)
    plan, old, candidate = build()
    verify_native_volume(target.parent)
    result = dict(**plan, plan_sha256=digest(plan))
    if apply_plan is None:
        return result
    if not restore and plan["metrics"]["exceeds_observed_prefix"]:
        raise ValueError("Candidate exceeds this profile's observed visible prefix. Inspect the full file.")
    with publish_lock(target.parent):
        if digest(plan) != apply_plan or build()[0] != plan:
            raise ValueError("Preview changed, check the current input")
        if old == candidate:
            return result
        folder = Path(tempfile.mkdtemp(prefix="instruction-publish-", dir=target.parent))
        if old is not None:
            atomic_write(folder / "previous", old)
        def record(status):
            path = folder / "receipt.json"
            atomic_write(path, json.dumps(dict(**plan, status=status)).encode())
            return str(path)

        def replace(data):
            if data is None:
                target.unlink()
            else:
                atomic_write(target, data)
            if read(target) != data:
                raise RuntimeError("Instruction readback mismatch")

        record("applying")
        if read(target) != old:
            raise ValueError("Instruction file changed during backup")
        try:
            replace(candidate)
            result["receipt"] = record("applied")
        except Exception:
            current = read(target)
            if current == candidate:
                replace(old)
            elif current != old:
                raise RuntimeError(f"Concurrent edit, reconcile with {folder}")
            record("rolled-back")
            raise
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("profile", choices=sources.TARGETS)
    cli.add_argument("target", type=Path)
    cli.add_argument("--private-root", type=Path)
    cli.add_argument("--apply-plan")
    cli.add_argument("--routing-only", action="store_true",
                     help="Keep an existing public T3 entry and update only its routing paragraph and method links")
    cli.add_argument("--restore", type=Path)
    cli.add_argument("--withdraw-private", action="store_true")
    args = cli.parse_args()
    try:
        print(json.dumps(execute(args.profile, args.target, args.private_root, args.restore, args.apply_plan,
                                 routing_only=args.routing_only, withdraw_private=args.withdraw_private)))
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
