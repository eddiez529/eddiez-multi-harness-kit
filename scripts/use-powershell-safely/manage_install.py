#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import tempfile
import uuid
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[2]
PRODUCT = "use-powershell-safely"
PUBLIC_IDENTITY = "junwei529/use-powershell-safely"
RECEIPT_NAME = ".use-powershell-safely-install.json"
RECEIPT_SCHEMA = "use-powershell-safely-install-receipt/v1"
CANDIDATE_SCHEMA = "use-powershell-safely-local-release-candidate/v1"
FROZEN_STABLE_TAG = "use-powershell-safely-v0.3.7"
FROZEN_STABLE_TREE = "30a33221ee2da12dbb9e51867e8edb037e64db57"
DEVELOPMENT_VERSION = "development"
DEVELOPMENT_CATALOG_SCHEMA = "monorepo-skill-development-catalog/v1"
DEVELOPMENT_RELEASE_STATES = frozenset({
    "UNPUBLISHED_DEVELOPMENT_CANDIDATE",
    "MATCHES_FROZEN_STABLE",
})
FORBIDDEN_PACKAGE_PARTS = frozenset({
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".codegraph",
    ".code-review-graph",
    ".eval-runs",
})
EXPECTED_FILES = {
    "SKILL.md",
    "agents/openai.yaml",
    "references/native-process-boundaries.md",
    "references/text-encoding-boundaries.md",
    "references/windows-wsl-boundaries.md",
}
EXPECTED_DIRECTORIES = {
    Path(relative).parent.as_posix()
    for relative in EXPECTED_FILES
    if Path(relative).parent.as_posix() != "."
}
TRUSTED_PACKAGE_TREES = {
    "0.3.0": "7e10775d423bfb08bc4ad6388875b7277ce3c18c",
}


class LifecycleError(RuntimeError):
    pass


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolved(path):
    return Path(path).expanduser().resolve(strict=False)


def is_link_like(path):
    if path.is_symlink():
        return True
    try:
        attributes = getattr(path.lstat(), "st_file_attributes", 0)
    except OSError:
        return False
    return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def assert_safe_destination(destination, source=None):
    if not str(destination).strip():
        raise LifecycleError("destination must not be empty")
    unresolved = Path(destination).expanduser().absolute()
    for path in (unresolved, *unresolved.parents):
        if path.exists() and is_link_like(path):
            raise LifecycleError(
                "destination or ancestor is a symbolic link, junction, or reparse point"
            )
    destination = unresolved.resolve(strict=False)
    if destination == Path(destination.anchor) or destination == Path.home().resolve():
        raise LifecycleError("destination must not be a filesystem root or home directory")
    if source is not None:
        source = resolved(source)
        if destination == source or source in destination.parents or destination in source.parents:
            raise LifecycleError("destination and source repository must not contain each other")
    return destination


def reject_duplicate_json_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise LifecycleError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def isolated_git_environment():
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.casefold().startswith("git_")
    }
    environment["GIT_OPTIONAL_LOCKS"] = "0"
    return environment


def package_directories(files):
    return {
        Path(relative).parent.as_posix()
        for relative in files
        if Path(relative).parent.as_posix() != "."
    }


def validate_development_file_set(values, label):
    if not isinstance(values, (list, tuple, set, frozenset)):
        raise LifecycleError(f"{label} must be a path list")
    if any(not isinstance(value, str) for value in values):
        raise LifecycleError(f"{label} contains a non-string path")
    if len(values) != len(set(values)):
        raise LifecycleError(f"{label} contains duplicate paths")
    files = frozenset(values)
    for value in files:
        relative = PurePosixPath(value)
        if (
            not value
            or "\\" in value
            or ":" in value
            or relative.is_absolute()
            or relative.as_posix() != value
            or any(part in {"", ".", ".."} for part in relative.parts)
        ):
            raise LifecycleError(f"{label} contains an unsafe path")
        parts = relative.parts
        name = parts[-1]
        if (
            any(part in FORBIDDEN_PACKAGE_PARTS for part in parts)
            or name == RECEIPT_NAME
            or (name.startswith(".") and name.endswith("-install.json"))
            or name.endswith((".pyc", ".pyo"))
        ):
            raise LifecycleError(f"{label} contains a forbidden package file: {value}")
    if "SKILL.md" not in files:
        raise LifecycleError(f"{label} must include SKILL.md")
    return files


def candidate_package_digest(files):
    records = [[relative, files[relative]] for relative in sorted(files)]
    encoded = json.dumps(records, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


def development_candidate_metadata(source):
    path = resolved(source) / "release" / "skills-development.json"
    try:
        catalog = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=reject_duplicate_json_keys,
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise LifecycleError(f"development skill catalog is unreadable: {error}") from error
    if (
        not isinstance(catalog, dict)
        or catalog.get("schema") != DEVELOPMENT_CATALOG_SCHEMA
        or catalog.get("catalog_role") != "UNPUBLISHED_MONOREPO_DEVELOPMENT_CANDIDATES"
        or not isinstance(catalog.get("skills"), dict)
    ):
        raise LifecycleError("development skill catalog schema mismatch")
    entry = catalog["skills"].get(PRODUCT)
    if not isinstance(entry, dict):
        raise LifecycleError(f"{PRODUCT} is absent from development skill catalog")
    release_state = entry.get("release_state")
    tree = entry.get("tree")
    digest = entry.get("package_sha256")
    files = entry.get("files")
    if (
        entry.get("package_path") != f"skills/{PRODUCT}"
        or release_state not in DEVELOPMENT_RELEASE_STATES
        or not isinstance(tree, str)
        or len(tree) != 40
        or any(character not in "0123456789abcdef" for character in tree)
        or not isinstance(digest, str)
        or len(digest) != 64
        or any(character not in "0123456789abcdef" for character in digest)
        or not isinstance(files, dict)
        or not isinstance(entry.get("file_count"), int)
        or entry.get("file_count") != len(files)
    ):
        raise LifecycleError("development candidate descriptor identity mismatch")
    validate_development_file_set(list(files), "development candidate package files")
    if any(
        not isinstance(file_digest, str)
        or len(file_digest) != 64
        or any(character not in "0123456789abcdef" for character in file_digest)
        for file_digest in files.values()
    ):
        raise LifecycleError("development candidate contains an invalid file digest")
    return {
        "based_on_stable": entry.get("based_on_stable"),
        "package": {
            "file_count": entry["file_count"],
            "files": dict(files),
            "path": f"skills/{PRODUCT}",
            "sha256": digest,
            "tree": tree,
        },
        "product": PRODUCT,
        "public_identity": PUBLIC_IDENTITY,
        "release_state": release_state,
        "schema": DEVELOPMENT_CATALOG_SCHEMA,
        "version": DEVELOPMENT_VERSION,
    }


def candidate_metadata(source, expected_version):
    source = resolved(source)
    if expected_version == DEVELOPMENT_VERSION:
        return development_candidate_metadata(source)
    name = f"v{expected_version}-candidate.json"
    scoped = source / "release" / "use-powershell-safely" / name
    path = scoped if scoped.exists() else source / "release" / name
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise LifecycleError(f"candidate descriptor is unreadable: {error}") from error
    if not isinstance(value, dict) or not isinstance(value.get("package"), dict):
        raise LifecycleError("candidate descriptor must be an object with an object package")
    tree = value.get("package", {}).get("tree")
    if (
        value.get("schema") != CANDIDATE_SCHEMA
        or value.get("product") != PRODUCT
        or value.get("public_identity") != PUBLIC_IDENTITY
        or value.get("version") != expected_version
        or not isinstance(tree, str)
        or len(tree) != 40
        or any(character not in "0123456789abcdef" for character in tree)
    ):
        raise LifecycleError("candidate descriptor identity mismatch")
    return value


def git_object_hash(kind, raw):
    header = f"{kind} {len(raw)}\0".encode("ascii")
    return hashlib.sha1(header + raw).hexdigest()


def git_tree_hash(directory, excluded_names=frozenset()):
    children = [child for child in directory.iterdir() if child.name not in excluded_names]
    children.sort(
        key=lambda child: (child.name + ("/" if child.is_dir() else "")).encode("utf-8")
    )
    records = []
    for child in children:
        if is_link_like(child):
            raise LifecycleError(f"package contains a link-like entry: {child.name}")
        if child.is_dir():
            mode = b"40000"
            digest = bytes.fromhex(git_tree_hash(child))
        elif child.is_file():
            mode = b"100644"
            digest = bytes.fromhex(git_object_hash("blob", child.read_bytes()))
        else:
            raise LifecycleError(f"package contains an unsupported path: {child.name}")
        records.append(mode + b" " + child.name.encode("utf-8") + b"\0" + digest)
    return git_object_hash("tree", b"".join(records))


def package_files(source, expected_tree, metadata=None):
    package = resolved(source) / "skills" / PRODUCT
    if not package.is_dir() or is_link_like(package):
        raise LifecycleError("package root is missing or link-like")
    entries = list(package.rglob("*"))
    if any(is_link_like(path) for path in entries):
        raise LifecycleError("package contains a symbolic link, junction, or reparse point")
    actual = {
        path.relative_to(package).as_posix()
        for path in entries
        if path.is_file()
    }
    if metadata is not None and metadata.get("version") == DEVELOPMENT_VERSION:
        expected_files = validate_development_file_set(
            list(metadata["package"]["files"]),
            "development candidate package files",
        )
        if actual != expected_files:
            raise LifecycleError(f"package path set mismatch: {sorted(actual)}")
    elif actual != EXPECTED_FILES:
        raise LifecycleError(f"package path set mismatch: {sorted(actual)}")
    tree = git_tree_hash(package)
    if tree != expected_tree:
        raise LifecycleError(f"package tree mismatch: expected {expected_tree}, got {tree}")
    files = {relative: sha256(package / relative) for relative in sorted(actual)}
    if metadata is not None and metadata.get("version") == DEVELOPMENT_VERSION:
        if files != metadata["package"]["files"]:
            raise LifecycleError("development candidate file digest mismatch")
        if candidate_package_digest(files) != metadata["package"]["sha256"]:
            raise LifecycleError("development candidate package digest mismatch")
    return package, files, tree


def package_digest(files):
    encoded = json.dumps(files, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode(
        "ascii"
    )
    return hashlib.sha256(encoded).hexdigest()


def read_receipt(destination):
    receipt_path = destination / RECEIPT_NAME
    if not receipt_path.is_file():
        return None
    try:
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise LifecycleError(f"managed receipt is unreadable: {error}") from error
    if not isinstance(receipt, dict) or not isinstance(receipt.get("destination"), str):
        raise LifecycleError("destination receipt shape mismatch")
    if (
        receipt.get("schema") != RECEIPT_SCHEMA
        or receipt.get("product") != PRODUCT
        or receipt.get("public_identity") != PUBLIC_IDENTITY
        or resolved(receipt.get("destination", "")) != destination
    ):
        raise LifecycleError("destination receipt is malformed, mismatched, or aliased")
    return receipt


def current_state(destination, trusted_tree=None):
    destination = resolved(destination)
    if not destination.exists():
        return {"state": "ABSENT"}
    if not destination.is_dir() or is_link_like(destination):
        return {"state": "FOREIGN_COPY", "reason": "destination is not an ordinary directory"}
    try:
        receipt = read_receipt(destination)
    except LifecycleError as error:
        return {"state": "DRIFTED", "reason": str(error)}
    if receipt is None:
        return {"state": "FOREIGN_COPY", "reason": "management receipt is absent"}
    version = receipt.get("version")
    if not isinstance(version, str):
        return {"state": "DRIFTED", "reason": "receipt version is invalid"}
    if version == DEVELOPMENT_VERSION and receipt.get("release_state") not in DEVELOPMENT_RELEASE_STATES:
        return {"state": "DRIFTED", "reason": "development receipt release_state is invalid"}
    expected = receipt.get("files")
    if not isinstance(expected, dict):
        return {"state": "DRIFTED", "reason": "receipt file set mismatch"}
    if version == DEVELOPMENT_VERSION:
        try:
            expected_files = validate_development_file_set(list(expected), "receipt file set")
        except LifecycleError as error:
            return {"state": "DRIFTED", "reason": str(error)}
        expected_directories = package_directories(expected_files)
    else:
        if set(expected) != EXPECTED_FILES:
            return {"state": "DRIFTED", "reason": "receipt file set mismatch"}
        expected_files = EXPECTED_FILES
        expected_directories = EXPECTED_DIRECTORIES
    trusted_tree = TRUSTED_PACKAGE_TREES.get(version) or trusted_tree
    if trusted_tree is None or receipt.get("package_tree") != trusted_tree:
        return {"state": "FOREIGN_COPY", "reason": "receipt is not bound to a trusted package tree"}
    entries = list(destination.rglob("*"))
    if any(is_link_like(path) for path in entries):
        return {"state": "DRIFTED", "reason": "managed package contains a link-like entry"}
    actual_files = {
        path.relative_to(destination).as_posix()
        for path in entries
        if path.is_file() and path.relative_to(destination).as_posix() != RECEIPT_NAME
    }
    actual_directories = {
        path.relative_to(destination).as_posix()
        for path in entries
        if path.is_dir()
    }
    if actual_files != expected_files or actual_directories != expected_directories:
        return {"state": "DRIFTED", "reason": "managed path set mismatch"}
    actual_hashes = {}
    for relative, expected_hash in expected.items():
        actual_hash = sha256(destination / relative)
        actual_hashes[relative] = actual_hash
        if actual_hash != expected_hash:
            return {"state": "DRIFTED", "reason": f"managed file changed: {relative}"}
    if receipt.get("package_sha256") != package_digest(actual_hashes):
        return {"state": "DRIFTED", "reason": "managed package digest mismatch"}
    if git_tree_hash(destination, {RECEIPT_NAME}) != trusted_tree:
        return {"state": "DRIFTED", "reason": "managed package tree mismatch"}
    state = {
        "state": "MANAGED",
        "version": version,
        "package_sha256": receipt.get("package_sha256"),
        "package_tree": receipt.get("package_tree"),
    }
    if "release_state" in receipt:
        state["release_state"] = receipt["release_state"]
    return state


def write_receipt(destination, metadata, files, receipt_destination):
    receipt = {
        "destination": str(resolved(receipt_destination)),
        "files": files,
        "package_sha256": package_digest(files),
        "package_tree": metadata["package"]["tree"],
        "product": PRODUCT,
        "public_identity": PUBLIC_IDENTITY,
        "schema": RECEIPT_SCHEMA,
        "version": metadata["version"],
    }
    if metadata.get("version") == DEVELOPMENT_VERSION:
        receipt["release_state"] = metadata.get("release_state", "UNPUBLISHED_DEVELOPMENT_CANDIDATE")
    (destination / RECEIPT_NAME).write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def stage_source(package, files, destination, metadata):
    stage = Path(tempfile.mkdtemp(prefix=f".{destination.name}.stage-", dir=destination.parent))
    try:
        for relative in sorted(files):
            target = stage / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(package / relative, target)
        write_receipt(stage, metadata, files, destination)
        staged_tree = git_tree_hash(stage, {RECEIPT_NAME})
        if staged_tree != metadata["package"]["tree"]:
            raise LifecycleError("staged package failed tree verification")
        if any(sha256(stage / relative) != digest for relative, digest in files.items()):
            raise LifecycleError("staged package failed file verification")
        return stage
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def synchronize(
    action,
    source,
    destination,
    expected_version,
    apply,
    trusted_current_tree=None,
    trusted_target_tree=None,
):
    source = resolved(source)
    destination = assert_safe_destination(destination, source)
    state = current_state(destination, trusted_current_tree)
    if action == "install" and state["state"] != "ABSENT":
        raise LifecycleError(f"install requires an absent destination; observed {state['state']}")
    if action in {"update", "rollback"} and state["state"] != "MANAGED":
        raise LifecycleError(f"{action} requires an unchanged managed destination; observed {state['state']}")
    metadata = candidate_metadata(source, expected_version)
    built_in_tree = TRUSTED_PACKAGE_TREES.get(expected_version)
    if built_in_tree is not None and trusted_target_tree not in (None, built_in_tree):
        raise LifecycleError("trusted target override conflicts with the built-in release tree")
    trusted_target_tree = built_in_tree or trusted_target_tree
    if trusted_target_tree is None or metadata["package"]["tree"] != trusted_target_tree:
        raise LifecycleError("source candidate is not bound to a trusted package tree")
    package, files, tree = package_files(source, trusted_target_tree, metadata=metadata)
    result = {
        "action": action,
        "destination": str(destination),
        "effect": "APPLY" if apply else "DRY_RUN",
        "source_identity": metadata["public_identity"],
        "version": metadata["version"],
        "package_tree": tree,
    }
    if metadata.get("release_state"):
        result["release_state"] = metadata["release_state"]
    if not apply:
        return result
    destination.parent.mkdir(parents=True, exist_ok=True)
    stage = stage_source(package, files, destination, metadata)
    backup = destination.parent / f".{destination.name}.backup-{uuid.uuid4().hex}"
    moved_old = False
    try:
        if destination.exists():
            os.replace(destination, backup)
            moved_old = True
        os.replace(stage, destination)
        if current_state(destination, tree).get("state") != "MANAGED":
            raise LifecycleError("installed destination failed receipt verification")
    except Exception:
        if destination.exists():
            shutil.rmtree(destination, ignore_errors=True)
        if moved_old and backup.exists():
            os.replace(backup, destination)
        if stage.exists():
            shutil.rmtree(stage, ignore_errors=True)
        raise
    if moved_old:
        try:
            shutil.rmtree(backup)
        except OSError as error:
            result["backup_path"] = str(backup)
            result["cleanup_error"] = str(error)
            result["result"] = "MANAGED_WITH_BACKUP"
            return result
    result["package_sha256"] = package_digest(files)
    result["result"] = "MANAGED"
    return result


def uninstall(destination, apply, trusted_tree=None):
    destination = assert_safe_destination(destination)
    state = current_state(destination, trusted_tree)
    if state["state"] == "ABSENT":
        return {"action": "uninstall", "destination": str(destination), "result": "ALREADY_ABSENT"}
    if state["state"] != "MANAGED":
        raise LifecycleError(
            "uninstall refuses an unreceipted, wrong-tree, modified, or drifted destination; "
            f"observed {state['state']}"
        )
    result = {
        "action": "uninstall",
        "destination": str(destination),
        "effect": "APPLY" if apply else "DRY_RUN",
    }
    if not apply:
        return result
    recovery_base = destination.parent / f".{destination.name}.recovery-{uuid.uuid4().hex}"
    recovery_archive = Path(shutil.make_archive(str(recovery_base), "zip", root_dir=destination))
    tombstone = destination.parent / f".{destination.name}.remove-{uuid.uuid4().hex}"
    os.replace(destination, tombstone)
    try:
        shutil.rmtree(tombstone)
    except Exception as error:
        try:
            destination.mkdir()
            shutil.unpack_archive(recovery_archive, destination, "zip")
            if current_state(destination, trusted_tree).get("state") != "MANAGED":
                raise LifecycleError("restored destination failed receipt verification")
        except Exception as restore_error:
            raise LifecycleError(
                f"uninstall failed; recovery archive retained at {recovery_archive}; "
                f"automatic restore failed: {restore_error}"
            ) from error
        raise LifecycleError(
            f"uninstall failed and destination was restored; recovery archive retained at {recovery_archive}"
        ) from error
    try:
        recovery_archive.unlink()
    except OSError as error:
        result["warning"] = f"uninstall completed; recovery archive retained: {error}"
        result["recovery_archive"] = str(recovery_archive)
    result["result"] = "ABSENT"
    return result


def create_test_source(root, version, marker):
    source = root / f"source-{version}"
    package = source / "skills" / PRODUCT
    for relative in sorted(EXPECTED_FILES):
        path = package / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{relative} {marker}\n", encoding="utf-8", newline="\n")
    descriptor = {
        "package": {"tree": git_tree_hash(package)},
        "product": PRODUCT,
        "public_identity": PUBLIC_IDENTITY,
        "schema": CANDIDATE_SCHEMA,
        "version": version,
    }
    candidate = source / "release" / f"v{version}-candidate.json"
    candidate.parent.mkdir(parents=True)
    candidate.write_text(
        json.dumps(descriptor, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return source


def materialize_git_tag_source(repository, tag_name, destination):
    exact_repository = resolved(repository)
    env = isolated_git_environment()
    tree_completed = subprocess.run(
        [
            "git",
            "-c",
            f"safe.directory={exact_repository}",
            "-C",
            str(exact_repository),
            "ls-tree",
            "-r",
            "-z",
            tag_name,
            "--",
            f"skills/{PRODUCT}",
            f"release/{PRODUCT}",
        ],
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if tree_completed.returncode != 0:
        raise LifecycleError(f"cannot read frozen Git tag {tag_name}")
    destination.mkdir(parents=True, exist_ok=False)
    for record in tree_completed.stdout.split(b"\0"):
        if not record:
            continue
        metadata_part, path_bytes = record.split(b"\t", 1)
        mode, kind, object_id = metadata_part.decode("ascii").split()
        if kind != "blob" or mode not in {"100644", "100755"}:
            raise LifecycleError(f"unexpected Git object in frozen tag {tag_name}")
        relative = path_bytes.decode("utf-8")
        blob_completed = subprocess.run(
            [
                "git",
                "-c",
                f"safe.directory={exact_repository}",
                "-C",
                str(exact_repository),
                "cat-file",
                "blob",
                object_id,
            ],
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if blob_completed.returncode != 0:
            raise LifecycleError(f"cannot read blob {object_id} from frozen tag {tag_name}")
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blob_completed.stdout)
    return destination


def self_test_development_candidate(root, raw_source):
    dev_metadata = candidate_metadata(raw_source, DEVELOPMENT_VERSION)
    dev_tree = dev_metadata["package"]["tree"]
    _, _, verified_tree = package_files(raw_source, dev_tree, metadata=dev_metadata)
    assert verified_tree == dev_tree
    try:
        synchronize(
            "install",
            raw_source,
            root / "spoofed-frozen" / PRODUCT,
            "0.3.7",
            False,
            trusted_target_tree=FROZEN_STABLE_TREE,
        )
    except LifecycleError:
        pass
    else:
        raise AssertionError("diverged development source was accepted under frozen version label")
    dev_dest = root / "development-managed" / PRODUCT
    dry_install = synchronize(
        "install",
        raw_source,
        dev_dest,
        DEVELOPMENT_VERSION,
        False,
        trusted_target_tree=dev_tree,
    )
    assert dry_install["effect"] == "DRY_RUN" and not dev_dest.exists()
    assert dry_install["release_state"] == dev_metadata["release_state"]
    synchronize(
        "install",
        raw_source,
        dev_dest,
        DEVELOPMENT_VERSION,
        True,
        trusted_target_tree=dev_tree,
    )
    state = current_state(dev_dest, dev_tree)
    assert state["state"] == "MANAGED"
    assert state["version"] == DEVELOPMENT_VERSION
    assert state["release_state"] == dev_metadata["release_state"]
    uninstall(dev_dest, True, trusted_tree=dev_tree)
    assert current_state(dev_dest)["state"] == "ABSENT"
    return "PASS"


def self_test(source=None, expected_version="0.3.7"):
    raw_source = resolved(source) if source is not None else ROOT
    # Self-test subjects are explicitly pinned trees, not trust derived from
    # the candidate being tested. Production install trust is unchanged.
    test_trees = {
        "0.3.0": TRUSTED_PACKAGE_TREES["0.3.0"],
        "0.3.2": "f76f6deaec88101ecdda4c5dbc47405d8b930a65",
        "0.3.3": "842b87d85c151a9c944cb855123c0ce7d69be1e5",
        "0.3.4": "0547154333ea4da6ed307b851becad6c8b52c9b4",
        "0.3.5": "e92783850c3a26c6427e8b1bf7742e702b5aaae2",
        "0.3.6": "3e5e3f6463ad582e1279a94e27c36b07225127e2",
        "0.3.7": FROZEN_STABLE_TREE,
    }
    if expected_version not in test_trees:
        raise LifecycleError("unsupported self-test source version")
    use_frozen_tag = False
    frozen_source_origin = "working-tree"
    development_self_test = "NOT_APPLICABLE"
    try:
        metadata_a = candidate_metadata(raw_source, expected_version)
        _, _, tree_a = package_files(raw_source, metadata_a["package"]["tree"])
        if test_trees[expected_version] != tree_a:
            raise AssertionError("current candidate tree does not match the trusted self-test tree")
    except LifecycleError:
        if expected_version != "0.3.7":
            raise
        dev_metadata = candidate_metadata(raw_source, DEVELOPMENT_VERSION)
        based_on = dev_metadata.get("based_on_stable")
        if not isinstance(based_on, dict) or not based_on.get("diverged_from_stable"):
            raise
        use_frozen_tag = True
        frozen_source_origin = f"git-tag:{FROZEN_STABLE_TAG}"
    with tempfile.TemporaryDirectory(prefix="use-powershell-safely-lifecycle-") as temporary:
        root = Path(temporary)
        if use_frozen_tag:
            source_a = materialize_git_tag_source(
                raw_source,
                FROZEN_STABLE_TAG,
                root / "frozen-tag-source",
            )
            metadata_a = candidate_metadata(source_a, expected_version)
            _, _, tree_a = package_files(source_a, metadata_a["package"]["tree"])
            if test_trees[expected_version] != tree_a:
                raise AssertionError("frozen tag tree does not match the trusted self-test tree")
            development_self_test = self_test_development_candidate(root, raw_source)
        else:
            source_a = raw_source
        source_b = create_test_source(root, "0.3.1", "b")
        tree_b = candidate_metadata(source_b, "0.3.1")["package"]["tree"]
        destination = root / "managed" / PRODUCT

        dry_install = synchronize("install", source_a, destination, expected_version, False,
                                  trusted_target_tree=tree_a)
        assert dry_install["effect"] == "DRY_RUN" and not destination.exists()
        synchronize("install", source_a, destination, expected_version, True,
                    trusted_target_tree=tree_a)
        assert current_state(destination, tree_a)["version"] == expected_version

        dry_update = synchronize(
            "update",
            source_b,
            destination,
            "0.3.1",
            False,
            trusted_current_tree=tree_a,
            trusted_target_tree=tree_b,
        )
        assert dry_update["effect"] == "DRY_RUN"
        assert current_state(destination, tree_a)["version"] == expected_version
        synchronize(
            "update",
            source_b,
            destination,
            "0.3.1",
            True,
            trusted_current_tree=tree_a,
            trusted_target_tree=tree_b,
        )
        assert current_state(destination, tree_b)["version"] == "0.3.1"
        synchronize(
            "rollback",
            source_a,
            destination,
            expected_version,
            True,
            trusted_current_tree=tree_b,
            trusted_target_tree=tree_a,
        )
        assert current_state(destination, tree_a)["version"] == expected_version

        changed = destination / "SKILL.md"
        original = changed.read_text(encoding="utf-8")
        changed.write_text(original + "drift\n", encoding="utf-8", newline="\n")
        assert current_state(destination, tree_a)["state"] == "DRIFTED"
        try:
            uninstall(destination, True, trusted_tree=tree_a)
        except LifecycleError:
            pass
        else:
            raise AssertionError("drifted destination uninstall was not refused")
        changed.write_text(original, encoding="utf-8", newline="\n")

        foreign = root / "foreign" / PRODUCT
        foreign.mkdir(parents=True)
        (foreign / "SKILL.md").write_text("foreign\n", encoding="utf-8", newline="\n")
        try:
            uninstall(foreign, True)
        except LifecycleError:
            pass
        else:
            raise AssertionError("unreceipted destination uninstall was not refused")

        dry_uninstall = uninstall(destination, False, trusted_tree=tree_a)
        assert dry_uninstall["effect"] == "DRY_RUN" and destination.exists()
        uninstall(destination, True, trusted_tree=tree_a)
        assert current_state(destination)["state"] == "ABSENT"
    return {
        "development_candidate_self_test": development_self_test,
        "frozen_source_origin": frozen_source_origin,
        "persistent_effect": False,
        "result": "PASS",
        "scope": "disposable dry-run/install/update/rollback/drift-refusal/foreign-refusal/uninstall",
        "source_package_tree": tree_a,
        "source_version": expected_version,
    }


def main():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="action", required=True)
    for action in ("install", "update", "rollback"):
        command = subparsers.add_parser(action)
        command.add_argument("--source", required=True)
        command.add_argument("--destination", required=True)
        command.add_argument("--expected-version", required=True)
        command.add_argument("--trusted-current-package-tree")
        command.add_argument("--trusted-target-package-tree")
        command.add_argument("--apply", action="store_true")
    status_parser = subparsers.add_parser("status")
    status_parser.add_argument("--destination", required=True)
    status_parser.add_argument("--trusted-current-package-tree")
    uninstall_parser = subparsers.add_parser("uninstall")
    uninstall_parser.add_argument("--destination", required=True)
    uninstall_parser.add_argument("--trusted-current-package-tree")
    uninstall_parser.add_argument("--apply", action="store_true")
    self_test_parser = subparsers.add_parser("self-test")
    self_test_parser.add_argument("--source", required=False)
    self_test_parser.add_argument("--expected-version", choices=("0.3.0", "0.3.2", "0.3.3", "0.3.4", "0.3.5", "0.3.6", "0.3.7"), default="0.3.7")
    args = parser.parse_args()

    try:
        if args.action in {"install", "update", "rollback"}:
            result = synchronize(
                args.action,
                args.source,
                args.destination,
                args.expected_version,
                args.apply,
                trusted_current_tree=args.trusted_current_package_tree,
                trusted_target_tree=args.trusted_target_package_tree,
            )
        elif args.action == "status":
            destination = assert_safe_destination(args.destination)
            result = current_state(destination, args.trusted_current_package_tree)
            result["destination"] = str(destination)
        elif args.action == "uninstall":
            result = uninstall(
                args.destination,
                args.apply,
                trusted_tree=args.trusted_current_package_tree,
            )
        else:
            result = self_test(args.source, args.expected_version)
    except (LifecycleError, OSError, AssertionError) as error:
        print(json.dumps({"error": str(error), "result": "FAIL"}, sort_keys=True))
        return 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
