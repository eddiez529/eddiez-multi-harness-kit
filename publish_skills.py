from __future__ import annotations

import argparse
import ctypes
import errno
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import tomllib
from contextlib import contextmanager
from pathlib import Path, PurePosixPath


import skill_sources as sources

PROFILES = dict(sources.PROFILES)
SOURCE = Path(__file__).resolve().parent / 'skills'
LINUX_FILESYSTEMS = {'ext4': 0xEF53, 'xfs': 0x58465342, 'btrfs': 0x9123683E,
                     'tmpfs': 0x01021994}


def is_windows_network_path(path: Path) -> bool:
    # Reject UNC and device namespaces before probing or canonicalizing them.
    return str(path).replace('/', '\\').startswith('\\\\')


def verify_windows_volume(parent: Path, kernel32) -> None:
    def require_local_device(name: str) -> str:
        device = ctypes.create_unicode_buffer(32768)
        if (not kernel32.QueryDosDeviceW(name, device, len(device))
                or not re.fullmatch(re.escape('\\'.join(('', 'Device', 'HarddiskVolume'))) + r'[0-9]+', device.value, re.I)):
            raise ValueError(f'Cannot confirm a native Windows device for {parent}')
        return device.value.casefold()

    volume = ctypes.create_unicode_buffer(32768)
    if (is_windows_network_path(parent)
            or not kernel32.GetVolumePathNameW(str(parent), volume, len(volume))
            or is_windows_network_path(volume.value)
            or kernel32.GetDriveTypeW(volume.value) != 3):  # DRIVE_FIXED
        raise ValueError(f'Target parent must be on a native Windows fixed volume: {parent}')
    drive_device = require_local_device(parent.drive)
    # Verify the containing volume as well as the drive letter. A mount point
    # can place the target on a different volume than that of the drive root.
    guid = ctypes.create_unicode_buffer(64)
    if not kernel32.GetVolumeNameForVolumeMountPointW(volume.value, guid, len(guid)):
        raise ValueError(f'Cannot identify the target volume for {parent}')
    match = re.fullmatch(re.escape('\\' * 2 + '?\\') + r'(Volume\{[0-9a-f-]+\})' + re.escape('\\'), guid.value, re.I)
    if not match:
        raise ValueError(f'Cannot identify the target volume for {parent}')
    if require_local_device(match[1]) != drive_device:
        raise ValueError(f'Cross-volume mount is not a Skill distribution target: {parent}')


def linux_mount_type(parent: Path, mounts: str) -> str:
    candidates = []
    for line in mounts.splitlines():
        fields = line.split()
        if len(fields) != 6:
            raise ValueError('Invalid /proc/mounts record')
        point = PurePosixPath(re.sub(r'\\([0-7]{3})', lambda m: chr(int(m[1], 8)), fields[1]))
        if not point.is_absolute():
            raise ValueError('Invalid /proc/mounts mount point')
        if parent.is_relative_to(point):
            candidates.append((len(point.parts), fields[2]))
    if candidates:
        depth = max(depth for depth, _ in candidates)
        types = {kind for length, kind in candidates if length == depth}
        if len(types) == 1:
            return types.pop()
    raise ValueError(f'Cannot identify an unambiguous Linux mount for {parent}')


def linux_statfs_type(parent: Path) -> int:
    # Linux struct statfs starts with the filesystem magic in a native word.
    # Leave aligned space for the rest of the libc structure.
    info = (ctypes.c_ulong * 64)()
    statfs = ctypes.CDLL(None, use_errno=True).statfs
    statfs.argtypes = (ctypes.c_char_p, ctypes.c_void_p)
    statfs.restype = ctypes.c_int
    if statfs(os.fsencode(parent), ctypes.byref(info)):
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), str(parent))
    return info[0]


def verify_linux_volume(parent: Path, mounts: str) -> None:
    kind = linux_mount_type(parent, mounts)
    if kind not in LINUX_FILESYSTEMS or linux_statfs_type(parent) != LINUX_FILESYSTEMS[kind]:
        raise ValueError(f'Target parent must be on a native Linux filesystem: {parent} ({kind})')


def verify_native_volume(parent: Path) -> None:
    if os.name == 'nt':
        verify_windows_volume(parent, ctypes.windll.kernel32)
    elif os.name == 'posix' and sys.platform == 'linux':
        verify_linux_volume(parent, Path('/proc/mounts').read_text(encoding='utf-8'))
    else:
        raise ValueError(f'Cannot establish native filesystem ownership on {sys.platform}')


def verify_lock_path(path: Path) -> None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if (not stat.S_ISREG(info.st_mode)
            or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or info.st_nlink != 1):
        raise ValueError(f'Expected a regular, unlinked-to publish lock file: {path}')


@contextmanager
def publish_lock(parent: Path):
    path = parent / '.skill-publish.lock'
    verify_lock_path(path)
    flags = os.O_RDWR | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0)
    fd = os.open(path, flags, 0o600)
    try:
        verify_lock_path(path)
        opened = os.fstat(fd)
        named = path.lstat()
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(opened, named):
            raise ValueError(f'Publish lock path changed while opening: {path}')
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            if error.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                raise ValueError(f'SKILL_PUBLISH_LOCK_BUSY: {path}') from error
            raise
        yield
    finally:
        # Keep the directory entry so the next process locks the same file.
        os.close(fd)


def manifest(folder: Path) -> dict[str, str] | None:
    if folder.is_symlink() or folder.is_junction():
        raise ValueError(f'Skill link requires explicit migration: {folder}')
    if not folder.exists():
        return None
    if not folder.is_dir():
        raise ValueError(f'Expected Skill directory: {folder}')
    result = {}
    def fail(error):
        raise error
    for root, directories, files in folder.walk(on_error=fail):
        for name in (*directories, *files):
            item = root / name
            if item.is_symlink() or item.is_junction():
                raise ValueError(f'Unresolved Skill link: {item}')
        for name in files:
            item = root / name
            result[item.relative_to(folder).as_posix()] = hashlib.sha256(item.read_bytes()).hexdigest()
    return result


def get_plan(target: Path, names: tuple[str, ...]) -> dict:
    plan = {'target': str(target), 'changes': {}}
    for name in names:
        old, new = manifest(target / name), manifest(SOURCE / name)
        if new is None or 'SKILL.md' not in new:
            raise ValueError(f'Missing canonical Skill: {SOURCE / name}')
        if old != new:
            plan['changes'][name] = {'old': old, 'new': new}
    return plan


def disabled_paths(profile, target):
    if not profile.endswith("codex"):
        return set()
    settings = sources.check_location(target.parent / "config.toml")
    if not settings.is_file():
        return set()
    data = tomllib.loads(settings.read_text(encoding="utf-8-sig"))
    paths = set()
    for row in data.get("skills", {}).get("config", []):
        if row.get("path") and row.get("enabled") is False:
            paths.add(sources.skill_file(row["path"]))
    return paths


def removal_routes(profile, personal=False):
    # A retired public source and a private merge are never interchangeable.
    owners = set(sources.PROFILES[profile])
    if personal or profile not in sources.PUBLIC_ONLY:
        owners.update(sources.COMMON["private"])
    return {**{v: k for k, v in sources.COMMON["renamed"].items() if k in owners},
            **{k: None for k in sources.COMMON["retired"]},
            **{k: v for k, v in sources.COMMON["merged"].items() if v in owners}}


def proven_ownership(plan):
    """Older receipts also listed matching, untouched third-party copies."""
    if plan.get("ownership_schema") == 2:
        return dict(plan["managed"])
    return {n: files for n, files in plan["managed"].items()
            if files and plan.get("changes", {}).get(n, {}).get("new") == files
            and plan["changes"][n].get("old") != files}


def approved_manifest(selected, name, folder):
    files = manifest(folder)
    if name in selected.pins and files != selected.pins[name]:
        raise ValueError(f"Private package files differ from approval: {name}")
    return files


def require_selection(profile, selected, previous, entry=""):
    if not selected.shared and (previous.get("shared") or sources.SHARED_MARKER in entry):
        raise ValueError(f"Missing shared selection for {profile}. Restore the source before updating")


def current_receipt(target, profile, *, selected=None):
    """Resolve the latest shared selection without depending on a mounted source."""
    pointer = sources.check_location(target.parent / ".multi-harness-current.json")
    if not pointer.exists():
        if any(target.parent.glob("skill-publish-*/selection-applied")):
            raise ValueError("Missing current shared installation receipt")
        return None
    state = json.loads(pointer.read_bytes())
    path = sources.check_location(Path(state["receipt"]))
    if (path.name != "plan.json" or path.parent.parent != target.parent
            or not path.parent.name.startswith("skill-publish-")):
        raise ValueError("Unexpected current receipt location")
    record = json.loads(path.read_bytes())
    plan = record["plan"]
    if (state["sha256"] != digest(record) or record["status"] != "applied"
            or plan.get("profile") != profile or plan["target"] != str(target)):
        raise ValueError("Current installation receipt mismatch")
    if selected is not None:
        require_selection(profile, selected, plan.get("selection", {}))
    return path


def profile_plan(target, profile, local=None, cache=None, baseline=None, *,
                 ownership_receipts=(), confirmed_retirements=(), withdraw_private=False):
    """Build one immutable view for CLI, workbench and audit. Never install on preview."""
    if profile not in sources.TARGETS:
        raise ValueError("Use the matching frozen snapshot or an active profile")
    target = sources.check_location(Path(target)).resolve()
    if target.is_relative_to(SOURCE.parent):
        raise ValueError('Cannot publish into the distribution checkout')
    selected = sources.selection(profile, local)
    owner = selected.registry if selected.root else {}
    known = owner.get('managed', {}).get(profile, {})
    current = current_receipt(target, profile, selected=selected)
    if current and baseline and Path(baseline) != current:
        raise ValueError("Use the latest applied Skill receipt")
    prior_private = set()
    prior_selection = None
    if not baseline:
        baseline = current or selected.registry.get("receipts", {}).get(profile)
        if baseline:
            path = sources.check_location(Path(baseline))
            if (path.name != "plan.json" or path.parent.parent != target.parent
                    or not path.parent.name.startswith("skill-publish-")):
                raise ValueError("Unexpected local receipt location")
    if ownership_receipts and not baseline:
        raise ValueError("Additional evidence requires the current baseline")
    gaps = {}
    for index, receipt in enumerate((*((baseline,) if baseline else ()), *ownership_receipts)):
        path = sources.check_location(Path(receipt))
        if (path.name != "plan.json" or path.parent.parent != target.parent
                or not path.parent.name.startswith("skill-publish-")):
            raise ValueError("Unexpected ownership receipt location")
        previous = json.loads(path.read_bytes())
        plan = previous.get('plan', {})
        if (previous.get('status') != 'applied' or plan.get('target') != str(target)
                or plan.get('profile') != profile):
            raise ValueError('Baseline must be the applied receipt for this target and profile')
        verified = proven_ownership(plan)
        if index == 0:
            prior_private = set(plan.get("private_names", ())) | {
                n for n, item in plan.get("inventory", {}).items() if item.get("source") == "private"}
            prior_selection = plan.get("selection", {"personal": bool(prior_private)})
            require_selection(profile, selected, prior_selection)
            if plan.get("selection", {}).get("personal") and not selected.root and not withdraw_private:
                raise ValueError("Missing personal selection. Preview explicit withdrawal separately")
            if plan.get("ownership_schema") == 2:
                # Current receipts are authoritative, including omitted or retired names.
                known = verified
            else:
                # A legacy receipt could mark a matching, untouched copy as managed.
                # Accept earlier proof only for the exact bytes of such a claim.
                gaps = {n: files for n, files in plan["managed"].items()
                        if files and n not in plan.get("changes", {})}
                known = {**{k: v for k, v in known.items() if k in gaps and gaps[k] == v}, **verified}
        else:
            known.update({k: v for k, v in verified.items() if k in gaps and v == gaps[k]})
    disabled = disabled_paths(profile, target)
    choices = sources.origins(profile, selected=selected, cache=cache)
    routes = removal_routes(profile, bool(selected.root))
    # Former names stay under their original migration and recovery checks.
    prior_private.difference_update(n for n, receiver in routes.items() if receiver in choices)
    missing = prior_private - set(selected.private)
    if missing and not withdraw_private:
        raise ValueError(f"Missing private packages. Restore the source or explicitly withdraw: {sorted(missing)}")
    if withdraw_private:
        if not selected.shared:
            raise ValueError("Withdrawal requires an explicit shared selection")
        if not baseline or (not missing and not (prior_selection.get("personal") and not selected.root)):
            raise ValueError("Withdrawal requires a previous selection and removed packages")
        for n in sources.private_names(missing):
            if n not in known or not known[n] or manifest(target / n) != known[n]:
                raise ValueError(f"Missing or unowned private package: {n}")
            routes[n] = None
    if not selected.root and not withdraw_private and not current:
        if any((target / n).exists() for n in sources.COMMON["private"]):
            raise ValueError("Check existing private installation before switching to public")
    for old_name, receiver in routes.items():
        if (receiver in choices and target / old_name / "SKILL.md" in disabled
                and target / receiver / "SKILL.md" not in disabled):
            raise ValueError(f"Disabled Skill needs explicit disposition: {old_name}")
    result = dict(profile=profile, target=str(target), changes={}, inventory={}, managed={},
                  ownership_schema=2, removals={}, confirmed_retirements=sorted(confirmed_retirements),
                  disable_check="config" if profile.endswith("codex") else "unverified")
    if selected.shared or current or withdraw_private:
        result.update(selection=selected.identity(), private_names=sorted(selected.private),
                      previous_private=sorted(prior_private), withdrawn=sorted(missing),
                      prior_selection=prior_selection,
                      previous_receipt=str(baseline) if baseline else None)
        if result["selection"] != prior_selection:
            result["record_selection"] = True
    # Deselecting a source does not transfer ownership of its installed copy.
    for name in sorted((set(sources.COMMON["external"]) & known.keys()) - choices.keys()):
        if known[name] and manifest(target / name) == known[name]:
            result["managed"][name] = known[name]
    for name, (kind, folder) in choices.items():
        old = manifest(target / name)
        new = approved_manifest(selected, name, folder) if folder else None
        item = dict(source=kind, path=str(folder) if folder else None,
                    installed=old is not None, loaded='disabled' if target/name/'SKILL.md' in disabled else 'unverified',
                    required=kind != 'external' or sources.EXTERNAL[name]['required']
                             or name in selected.registry.get('required_external', []),
                    installed_sha256=digest(old) if old else None,
                    source_sha256=digest(new) if new else None,
                    actual_source='matching-content' if old and old == new else
                                  'managed' if old and old == known.get(name) else
                                  'unverified' if old else 'absent',
                    last_verified=owner.get('verification', {}).get(profile, {}).get(name))
        result['inventory'][name] = item
        if kind == 'external':
            item['pin'] = sources.LOCK[name]
            if new is None:
                if item['required']:
                    raise ValueError(f'Required external package unavailable: {name}')
                if old and old == known.get(name):
                    result["managed"][name] = old
                item['state'] = 'unverified-installed' if old is not None else 'optional-missing'
                continue
            approval = sources.check_location(folder.parent / 'verified.json')
            if not approval.is_file():
                raise ValueError(f'Missing external provenance: {name}')
            record = json.loads(approval.read_bytes()).get(name, {})
            if record.get('pin') != item['pin'] or record.get('files') != new:
                raise ValueError(f'External source changed or not approved: {name}')
            item['adapted'] = bool(record.get('adapted'))
        if not new or 'SKILL.md' not in new:
            raise ValueError(f'Missing canonical Skill: {name}')
        if folder.is_relative_to(target) or target.is_relative_to(folder):
            raise ValueError('Source and target cannot overlap')
        if old is not None and old != new and old != known.get(name):
            raise ValueError(f'Unmanaged or changed installation: {name}, installed {digest(old)}, expected {digest(new)}')
        if selected.shared and kind == "private" and old and known.get(name) != old:
            raise ValueError(f"Unproven private installation: {name}")
        if old is None or known.get(name) == old:
            result['managed'][name] = new
        else:
            item["actual_source"] = "unmanaged-matching"
        retired = sources.COMMON["renamed"].get(name)
        if retired and manifest(target / retired) is not None:
            if old is not None:
                raise ValueError(f"Both names installed: {retired}, {name}")
            item["retire"] = retired
        item['state'] = ('current' if old == new else
                         'rename' if 'retire' in item else 'update' if old else 'install')
        if old != new:
            result['changes'][name] = dict(old=old, new=new)
    # Install the receiving package first. Only then retire a proven old copy.
    for name, receiver in routes.items():
        old = manifest(target / name)
        if old is None:
            continue
        if known.get(name) != old:
            raise ValueError(f"Unproven ownership or modified retired Skill: {name}")
        if receiver and receiver not in result["managed"]:
            raise ValueError(f"Missing managed merge destination: {receiver}")
        if target / name / "SKILL.md" in disabled:
            if not receiver or target / receiver / "SKILL.md" not in disabled:
                raise ValueError(f"Disabled Skill needs explicit disposition: {name}")
        if not profile.endswith("codex") and name not in confirmed_retirements:
            raise ValueError(f"Confirm host enablement before retiring {name}")
        result["removals"][name] = {"receiver": receiver, "before": digest(old)}
        result["changes"][name] = {"old": old, "new": None}
        result["inventory"][name] = {
            "state": ("rename" if name in sources.COMMON["renamed"].values() else
                      "merge" if receiver else "retire"), "source": "installed",
            "actual_source": "managed", "required": False, "source_sha256": None,
            "last_verified": owner.get("verification", {}).get(profile, {}).get(name),
            "path": None, "loaded": "disabled" if target / name / "SKILL.md" in disabled else "unverified",
            "installed": True, "installed_sha256": digest(old), "receiver": receiver,
        }
    if profile.endswith("codex"):
        result["disabled_names"] = sorted(name for name in result["inventory"]
                                          if target / name / "SKILL.md" in disabled)
    if set(confirmed_retirements) - result["removals"].keys():
        raise ValueError("Unexpected retirement confirmation")
    return result


def restore_plan(target, profile, receipt, *, confirmed_retirements=()):
    if profile not in sources.TARGETS:
        raise ValueError("Use the matching frozen snapshot or an active profile")
    target = sources.check_location(Path(target)).resolve()
    path = sources.check_location(Path(receipt)).resolve()
    transaction = path.parent
    if (path.name != 'plan.json' or transaction.parent != target.parent
            or not transaction.name.startswith("skill-publish-")):
        raise ValueError('Restore requires a local sibling transaction')
    record = json.loads(path.read_bytes())
    prev = record['plan']
    if (record['status'] != 'applied' or prev.get('profile') != profile
            or prev['target'] != str(target) or prev.get('restore')):
        raise ValueError('Not a matching applied receipt')
    current = current_receipt(target, profile)
    if (current or "selection" in prev) and path != current:
        raise ValueError("Cannot restore a superseded or unconfirmed receipt")
    changes, inventory = {}, {}
    managed = proven_ownership(prev).copy()
    routes = removal_routes(profile, bool(prev.get("selection", {}).get("personal")))
    if current:
        for n in sources.private_names(prev.get("withdrawn", [])):
            if n not in prev["previous_private"]:
                raise ValueError("Unexpected private withdrawal")
            routes[n] = None
    retiring = {name for name, delta in prev["changes"].items() if delta["new"] is None}
    if not retiring <= routes.keys():
        raise ValueError("Unrecognized restoration scope")
    disabled = disabled_paths(profile, target)
    checked = set(prev["changes"]) | {routes[n] for n in retiring if routes[n]}
    disabled_now = sorted(n for n in checked if target / n / "SKILL.md" in disabled)
    confirm = retiring
    if profile.endswith("codex") and "disabled_names" in prev:
        if disabled_now != sorted(checked.intersection(prev["disabled_names"])):
            raise ValueError("Disabled Skill configuration changed since publication")
        confirm = set()
    if set(confirmed_retirements) != confirm:
        raise ValueError(f"Confirm host enablement again before restoring: {sorted(confirm)}")
    valid = set(sources.PROFILES[profile])
    if prev.get("ownership_schema") != 2:
        valid.update(sources.COMMON["renamed"].values())
    if profile not in sources.PUBLIC_ONLY:
        valid.update(sources.COMMON['private'] + sources.COMMON['external'])
    if current:
        valid.update(sources.private_names(prev["private_names"]))
        valid.update(set(prev["selection"]["external"]) & set(sources.COMMON["external"]))
    for name, delta in reversed(list(prev['changes'].items())):
        migration = prev.get("removals", {}).get(name)
        if (prev.get("ownership_schema") == 2 and name in routes
                and delta["new"] is None and delta["old"]
                and migration == {"receiver": routes[name], "before": digest(delta["old"])}
                and (not routes[name] or routes[name] in managed)):
            valid.add(name)
        if (name not in valid or manifest(target / name) != delta['new']
                or (delta["new"] is not None and managed.get(name) != delta["new"])):
            raise ValueError(f'Cannot restore changed target: {name}')
        folder = sources.check_location(transaction / 'backup' / name)
        if manifest(folder) != delta['old']:
            raise ValueError(f'Backup changed: {name}')
        changes[name] = dict(old=delta['new'], new=delta['old'])
        inventory[name] = dict(source='backup', path=str(folder), state='restore')
        if delta['old'] is None:
            managed.pop(name, None)
        else:
            managed[name] = delta['old']
    result = dict(profile=profile, target=str(target), changes=changes, managed=managed,
                  inventory=inventory, ownership_schema=2, restore=str(path),
                  disabled_names=disabled_now, confirmed_retirements=sorted(confirm))
    if current:
        result["record_selection"] = True
        result.update(private_names=prev["previous_private"],
                      selection=prev["prior_selection"] or {"personal": False})
    return result


def digest(plan: dict) -> str:
    return hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()


def write_receipt(transaction: Path, receipt: dict) -> None:
    pending = transaction / 'plan.json.tmp'
    with pending.open('w', encoding='utf-8') as stream:
        json.dump(receipt, stream, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    pending.replace(transaction / 'plan.json')


def publish(target: Path, names: tuple[str, ...], plan: dict, rebuild=None) -> Path:
    transaction = Path(tempfile.mkdtemp(prefix='skill-publish-', dir=target.parent))
    stage = transaction / 'incoming'
    backups = transaction / 'backup'
    stage.mkdir()
    backups.mkdir()
    for name, entry in plan['changes'].items():
        if entry['new'] is None:
            continue
        folder = Path(plan['inventory'][name]['path']) if 'inventory' in plan else SOURCE / name
        shutil.copytree(folder, stage / name)
        if manifest(stage / name) != entry['new']:
            raise RuntimeError(f'Source changed during staging: {name}')
    if (rebuild() if rebuild else get_plan(target, names)) != plan:
        raise RuntimeError('Publish inputs changed after preview')
    receipt = {'status': 'applying', 'backup_dir': str(backups), 'plan': plan}
    write_receipt(transaction, receipt)
    target_existed = target.exists()
    target.mkdir(exist_ok=True)
    touched = []
    installed = set()
    try:
        for name, entry in plan['changes'].items():
            current = target / name
            if manifest(current) != entry['old']:
                raise RuntimeError(f'Target changed during publish: {current}')
            if current.exists():
                current.rename(backups / name)
            touched.append((name, entry))
            if entry['new'] is not None:
                (stage / name).rename(current)
                installed.add(name)
            if manifest(current) != entry['new']:
                raise RuntimeError(f'Readback failed: {current}')
        applied = {**receipt, 'status': 'applied'}
        write_receipt(transaction, applied)
        if "selection" in plan:
            pointer = target.parent / ".multi-harness-current.json"
            temp = transaction / "current.tmp"
            temp.write_text(json.dumps({"receipt": str(transaction / "plan.json"),
                                        "sha256": digest(applied)}), encoding="utf-8")
            (transaction / "selection-applied").touch()
            temp.replace(pointer)
    except Exception as error:
        failures = []
        try:
            (transaction / "selection-applied").unlink(missing_ok=True)
        except OSError as marker_error:
            failures.append(str(marker_error))
        for name, entry in reversed(touched):
            current = target / name
            try:
                if name in installed and current.exists():
                    if manifest(current) != entry['new']:
                        raise RuntimeError(f'Concurrent change during rollback: {current}')
                    current.rename(stage / name)
                if (backups / name).exists():
                    if current.exists():
                        raise RuntimeError(f'Concurrent installation during rollback: {current}')
                    (backups / name).rename(current)
                if manifest(current) != entry['old']:
                    raise RuntimeError(f'Rollback readback failed: {current}')
            except Exception as rollback_error:
                failures.append(str(rollback_error))
        if not target_existed and not failures:
            try:
                target.rmdir()
            except OSError as rollback_error:
                failures.append(str(rollback_error))
        status = 'recovery_needed' if failures else 'rolled_back'
        try:
            write_receipt(transaction, {**receipt, 'status': status})
        except OSError:
            pass  # The initial applying receipt still identifies the transaction.
        if failures:
            raise RuntimeError(f'Recovery needed at {transaction} (backups: {backups}): '
                               + '; '.join(failures)) from error
        raise
    return transaction


def main() -> None:
    parser = argparse.ArgumentParser(description='Publish the selected Skill allowlist from this checkout.')
    parser.add_argument('profile', choices=PROFILES)
    parser.add_argument('target', type=Path, help='Absolute Skill directory')
    parser.add_argument('--apply-plan', help='Apply only the unchanged preview digest')
    parser.add_argument('--private-root', type=Path)
    parser.add_argument('--external-root', type=Path)
    parser.add_argument('--baseline', type=Path, help='Previously applied plan.json')
    parser.add_argument('--restore', type=Path, help='Reverse an applied transaction with a fresh preview')
    parser.add_argument("--ownership-receipt", type=Path, action="append", default=[],
                        help="Earlier applied sibling transaction proving installation, repeatable")
    parser.add_argument("--confirmed-retirement", action="append", default=[],
                        help="Name checked for disablement before removal or restoration when automatic checks are unavailable")
    parser.add_argument("--withdraw-private", action="store_true",
                        help="Remove previously managed private packages omitted from the selection")
    args = parser.parse_args()
    if args.withdraw_private and args.restore:
        parser.error("Cannot withdraw and restore together")
    target = args.target
    if os.name == 'nt' and is_windows_network_path(target):
        parser.error('UNC and device paths cannot be Skill distribution targets')
    if not target.is_absolute() or target.name != 'skills' or '..' in target.parts or not target.parent.is_dir():
        parser.error('target must be an absolute skills path with an existing parent')
    for folder in (target, *target.parents):
        try:
            info = folder.lstat()
        except FileNotFoundError:
            continue
        if (stat.S_ISLNK(info.st_mode)
                or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            parser.error(f'target is below a link or reparse point: {folder}')
    target = target.resolve()
    if target == SOURCE or target.is_relative_to(SOURCE.parent):
        parser.error('the checked-out source cannot be a distribution target')
    names = PROFILES[args.profile]
    def build():
        if args.restore:
            return restore_plan(target, args.profile, args.restore,
                                confirmed_retirements=args.confirmed_retirement)
        if args.profile not in sources.PROFILES:
            return get_plan(target, names)
        return profile_plan(target, args.profile, args.private_root, args.external_root, args.baseline,
                            ownership_receipts=args.ownership_receipt, withdraw_private=args.withdraw_private,
                            confirmed_retirements=args.confirmed_retirement)

    def show(plan):
        print(json.dumps(dict(profile=args.profile, target=str(target), changes=list(plan["changes"]),
                              inventory={n:{k:v for k,v in item.items() if k != "path"}
                                         for n,item in plan.get("inventory",{}).items()},
                              plan_sha256=digest(plan)), ensure_ascii=False))
    try:
        verify_native_volume(target.parent)
        if args.apply_plan is None:
            show(build())
            return
        with publish_lock(target.parent):
            locked = build()
            if digest(locked) != args.apply_plan:
                parser.error("preview no longer matches current inputs under the publish lock")
            show(locked)
            if locked["changes"] or locked.get("record_selection"):
                print(f"Backup and applied manifest: {publish(target, names, locked, build)}")
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
