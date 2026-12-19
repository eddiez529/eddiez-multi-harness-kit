"""Preview, apply or reverse a managed instruction block on an explicit host."""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path

import skill_sources as sources
from publish_skills import digest, publish_lock, verify_native_volume
from workbench.core import atomic_write, read, instruction_preview


def sha(data):
    return hashlib.sha256(data).hexdigest() if data is not None else None


def prepare(profile, target, local=None, restore=None):
    target = sources.check_location(target).resolve()
    if profile not in sources.ENTRY_NAMES:
        raise ValueError("Unknown target")
    expected = sources.ENTRY_NAMES[profile]
    if target.name != expected or target.is_relative_to(sources.ROOT) or not target.parent.is_dir():
        raise ValueError(f"Choose the existing host directory and its {expected}")
    if target.exists() and target.stat().st_nlink != 1:
        raise ValueError("Refusing a hard-linked instruction file")
    old = read(target)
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
        text, metrics = instruction_preview(profile, (old or b"").decode("utf-8"), local)
        candidate = text.encode("utf-8")
    plan = dict(profile=profile, target=str(target), before=sha(old), after=sha(candidate),
                restore=str(restore) if restore else None)
    if not restore:
        plan["metrics"] = metrics
    return plan, old, candidate


def execute(profile, target, local=None, restore=None, apply_plan=None):
    target = sources.check_location(target).resolve()
    build = lambda: prepare(profile, target, local, restore)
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
    cli.add_argument("--restore", type=Path)
    args = cli.parse_args()
    try:
        print(json.dumps(execute(args.profile, args.target, args.private_root, args.restore, args.apply_plan)))
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
