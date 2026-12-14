"""Verify frozen stable Skill releases and current monorepo development packages."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

from manage_install import candidate_package_digest, git_tree_hash, is_link_like, sha256


OWN_SKILL_SLUGS = frozenset({
    "feishu-bot-messaging",
    "gpt-6-2-sol-guidance",
    "harness-ops",
    "manage-project-docs",
    "project-reassessment",
    "retrospective-and-rules",
    "use-powershell-safely",
    "work-charter",
    "work-charter-t3",
})
HISTORICAL_PUBLISHED_SKILLS = frozenset({
    "manage-project-docs",
    "use-powershell-safely",
    "work-charter",
})
DEVELOPMENT_CATALOG_PATH = "release/skills-development.json"
DEVELOPMENT_CATALOG_SCHEMA = "monorepo-skill-development-catalog/v1"
DEVELOPMENT_CATALOG_ROLE = "UNPUBLISHED_MONOREPO_DEVELOPMENT_CANDIDATES"
FROZEN_RELEASE_FILES = {
    "release/current.json": "2bf813cbe4470568b694ac320cb3e25b8199ddedf620c0cb73e1d6d1914ce70a",
    "release/historical-files.json": "dec324153a30e3ccf1ba1f6fafc0a2f746f73a9712b9d4fea2601f54804caec7",
    "release/manage-project-docs/v0.7.0-candidate.json": "8e744a13524fdfc94c9b21623b5bbc54eaa2c908ce4ffa6d8a07048419e9c233",
    "release/skills.json": "95b74b7b39f044de07d11fad61a8d38268aa1fe6522e2c5b3118e342862df395",
    "release/use-powershell-safely/v0.3.6-candidate.json": "331662c073b6a3baf0aec244bf942bac6ac898ac90a1c0676ebd898ca4979fc3",
    "release/use-powershell-safely/v0.3.7-candidate.json": "fe08fc3ebce781480e34f7cf3e91a991271de491ed742718c8c56b3c77d2b5b9",
    "release/v0.13.1-candidate.json": "b21d6c1d7bf639eb2426b34a01e659a0a5c7b10445a2e31b684eb5ddceda6c19",
    "release/work-charter/v0.13.0-candidate.json": "5ad1c9a7c58fe971a0f6241cb65b0a75e5e0e1a0a24aed36e632d4280eeed382",
    "release/work-charter/v0.13.1-candidate.json": "b21d6c1d7bf639eb2426b34a01e659a0a5c7b10445a2e31b684eb5ddceda6c19",
}
HISTORICAL_STABLE_GIT_REFS = {
    "manage-project-docs": {
        "commit": "f1ca9b08a2843172660db41bd0e61c4f5de3757a",
        "package_path": "skills/manage-project-docs",
        "tag": None,
        "tree": "ab5dd190b1f647b620e635d2a010a8cdfa69aa9b",
    },
    "use-powershell-safely": {
        "commit": "6a094837dde4276c4affade135fee5c433c672f7",
        "package_path": "skills/use-powershell-safely",
        "tag": "use-powershell-safely-v0.3.7",
        "tree": "30a33221ee2da12dbb9e51867e8edb037e64db57",
    },
    "work-charter": {
        "commit": "f1ca9b08a2843172660db41bd0e61c4f5de3757a",
        "package_path": "skills/work-charter",
        "tag": "work-charter-v0.13.1",
        "tree": "6cab22c47c37d399e9aa7162365d41e86f3b2443",
    },
}
FORBIDDEN_SKILL_PARTS = frozenset({
    ".git",
    ".eval-runs",
    "__pycache__",
    ".pytest_cache",
    ".codegraph",
    ".code-review-graph",
    ".mypy_cache",
    ".ruff_cache",
})
SHA1_PATTERN = re.compile(r"[0-9a-f]{40}")
SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")
SLUG_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def reject_duplicate_json_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def read_json(path: Path):
    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=reject_duplicate_json_keys,
    )


def isolated_git_environment() -> dict[str, str]:
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.casefold().startswith("git_")
    }
    environment["GIT_OPTIONAL_LOCKS"] = "0"
    return environment


def run_git(repository: Path, arguments: list[str]) -> subprocess.CompletedProcess[bytes]:
    exact = repository.absolute()
    return subprocess.run(
        ["git", "-c", f"safe.directory={exact}", "-C", str(exact), *arguments],
        env=isolated_git_environment(),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def validate_skill_folder_hygiene(folder: Path, slug: str) -> None:
    if not folder.is_dir() or is_link_like(folder):
        raise ValueError("skill package root is missing or link-like")
    entries = list(folder.rglob("*"))
    if any(is_link_like(path) for path in entries):
        raise ValueError("skill package contains a symbolic link, junction, or reparse point")
    for path in entries:
        relative = path.relative_to(folder)
        if any(part in FORBIDDEN_SKILL_PARTS for part in relative.parts):
            raise ValueError(f"skill package contains forbidden directory or cache: {relative.as_posix()}")
        if path.is_file():
            name = path.name
            if name.endswith((".pyc", ".pyo")) or (name.startswith(".") and name.endswith("-install.json")):
                raise ValueError(f"skill package contains forbidden cache or receipt file: {relative.as_posix()}")
    skill_md = folder / "SKILL.md"
    if not skill_md.is_file() or is_link_like(skill_md):
        raise ValueError(f"skills/{slug}/SKILL.md is missing")
    raw = skill_md.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"skills/{slug}/SKILL.md contains a UTF-8 BOM")
    text = raw.decode("utf-8")
    if not re.match(r"\A---\r?\n.*?\r?\n---\r?\n", text, re.S):
        raise ValueError(f"skills/{slug}/SKILL.md frontmatter is missing or malformed")


def live_package_snapshot(root: Path, slug: str) -> tuple[str, dict[str, str], str]:
    folder = root / "skills" / slug
    validate_skill_folder_hygiene(folder, slug)
    tree = git_tree_hash(folder)
    files = {
        path.relative_to(folder).as_posix(): sha256(path)
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }
    digest = candidate_package_digest(files)
    return tree, files, digest


def package_matches_descriptor(
    tree: str,
    files: dict[str, str],
    digest: str,
    descriptor: dict,
    stable_tree: str | None = None,
) -> bool:
    package = descriptor["package"]
    declared = package["files"]
    if len(files) != package["file_count"] or set(declared) != set(files):
        return False
    if isinstance(declared, dict) and declared != files:
        return False
    if tree != package["tree"] or digest != package["sha256"]:
        return False
    if stable_tree is not None and tree != stable_tree:
        return False
    return True


def verify_frozen_stable_catalog(
    root: Path,
    catalog: dict,
    *,
    enforce_pinned_hashes: bool = False,
) -> tuple[list[str], dict[str, dict]]:
    failures: list[str] = []
    descriptors: dict[str, dict] = {}
    if not isinstance(catalog, dict) or not catalog:
        return ["Skill catalog must contain at least one product"], descriptors
    if enforce_pinned_hashes:
        catalog_path = root / "release" / "skills.json"
        if not catalog_path.is_file() or is_link_like(catalog_path):
            failures.append("release/skills.json is missing or link-like")
        elif sha256(catalog_path) != FROZEN_RELEASE_FILES["release/skills.json"]:
            failures.append("release/skills.json: frozen stable catalog hash mismatch")
        if set(catalog) != HISTORICAL_PUBLISHED_SKILLS:
            failures.append(f"release/skills.json must retain exact frozen published skills: {sorted(catalog)}")
    for slug in sorted(catalog):
        if not SLUG_PATTERN.fullmatch(slug):
            failures.append(f"Unknown Skill: {slug}")
            continue
        path = f"skills/{slug}"
        try:
            entry = catalog[slug]
            if not isinstance(entry, dict):
                raise ValueError("catalog entry must be an object")
            spec = entry["source"]
            stable = entry["stable"]
            relative = spec["candidate"]
            if (
                spec["package_path"] != path
                or not re.fullmatch(
                    rf"release/{re.escape(slug)}/v[0-9]+[.][0-9]+[.][0-9]+-candidate[.]json",
                    relative,
                )
            ):
                raise ValueError("source package and candidate descriptor must belong to this Skill")
            descriptor_path = root / relative
            if not descriptor_path.is_file() or is_link_like(descriptor_path):
                raise ValueError(f"candidate descriptor missing or link-like: {relative}")
            if enforce_pinned_hashes and relative in FROZEN_RELEASE_FILES:
                if sha256(descriptor_path) != FROZEN_RELEASE_FILES[relative]:
                    raise ValueError(f"frozen historical descriptor hash mismatch: {relative}")
            descriptor = read_json(descriptor_path)
            package = descriptor["package"]
            if descriptor["product"] != slug or package["path"] != path:
                raise ValueError("descriptor package identity mismatch")
            if not isinstance(package.get("tree"), str) or not SHA1_PATTERN.fullmatch(package["tree"]):
                raise ValueError("descriptor package tree is invalid")
            if not isinstance(package.get("sha256"), str) or not SHA256_PATTERN.fullmatch(package["sha256"]):
                raise ValueError("descriptor package sha256 is invalid")
            declared = package.get("files")
            if not isinstance(declared, (list, dict)) or len(declared) != package.get("file_count"):
                raise ValueError("descriptor file inventory or count mismatch")
            if not isinstance(stable, dict):
                raise ValueError("stable release record must be an object")
            if (
                not isinstance(stable.get("tree"), str)
                or stable["tree"] != package["tree"]
                or not isinstance(stable.get("commit"), str)
                or not SHA1_PATTERN.fullmatch(stable["commit"])
                or not isinstance(stable.get("ref"), str)
                or not stable["ref"].strip()
                or not isinstance(stable.get("repository"), str)
                or not stable["repository"].strip()
            ):
                raise ValueError("stable release metadata does not match frozen candidate descriptor")
            descriptors[slug] = descriptor
        except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
            failures.append(f"{slug}: {error}")
    return failures, descriptors


def verify_stable_git_history(
    root: Path,
    catalog: dict,
    descriptors: dict[str, dict],
    *,
    selected: str | None = None,
    require_git: bool = False,
) -> tuple[list[str], dict[str, dict]]:
    failures: list[str] = []
    history_report: dict[str, dict] = {}
    git_dir = root / ".git"
    if not git_dir.exists():
        if require_git:
            failures.append("Git metadata (.git) is absent; cannot verify historical stable tags and trees")
        return failures, history_report

    slugs = [selected] if selected else sorted(HISTORICAL_STABLE_GIT_REFS)
    for slug in slugs:
        if slug not in HISTORICAL_STABLE_GIT_REFS:
            continue
        expected_ref = HISTORICAL_STABLE_GIT_REFS[slug]
        tag = expected_ref["tag"]
        expected_commit = expected_ref["commit"]
        expected_tree = expected_ref["tree"]
        package_path = expected_ref["package_path"]
        ref_to_inspect = expected_commit

        if tag is not None:
            tag_check = run_git(root, ["rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}"])
            if tag_check.returncode == 0:
                resolved_commit = tag_check.stdout.decode("ascii", errors="replace").strip()
                if resolved_commit != expected_commit:
                    failures.append(
                        f"{slug}: stable tag {tag} points to {resolved_commit}, expected {expected_commit}"
                    )
                    continue
                ref_to_inspect = f"refs/tags/{tag}"
            elif require_git:
                failures.append(f"{slug}: required stable tag {tag} is missing from Git repository")
                continue

        commit_check = run_git(root, ["rev-parse", "--verify", f"{ref_to_inspect}^{{commit}}"])
        if commit_check.returncode != 0:
            if require_git:
                failures.append(f"{slug}: historical commit {expected_commit} is unavailable in Git repository")
            continue

        tree_check = run_git(root, ["rev-parse", "--verify", f"{ref_to_inspect}:{package_path}"])
        if tree_check.returncode != 0:
            failures.append(f"{slug}: historical package tree {ref_to_inspect}:{package_path} is unreadable")
            continue
        resolved_tree = tree_check.stdout.decode("ascii", errors="replace").strip()
        if resolved_tree != expected_tree:
            failures.append(
                f"{slug}: historical Git tree {ref_to_inspect}:{package_path} is {resolved_tree}, "
                f"expected {expected_tree}"
            )
            continue

        if require_git and slug in descriptors:
            ls_tree = run_git(root, ["ls-tree", "-r", "-z", ref_to_inspect, "--", package_path])
            if ls_tree.returncode != 0:
                failures.append(f"{slug}: failed to enumerate historical blobs at {ref_to_inspect}")
                continue
            historical_files: dict[str, str] = {}
            prefix = f"{package_path}/"
            for record in ls_tree.stdout.split(b"\0"):
                if not record:
                    continue
                meta_bytes, path_bytes = record.split(b"\t", 1)
                mode, kind, object_id = meta_bytes.decode("ascii").split()
                if kind != "blob" or mode not in {"100644", "100755"}:
                    failures.append(f"{slug}: unexpected Git entry {mode} {kind} in {ref_to_inspect}")
                    continue
                rel_path = path_bytes.decode("utf-8")
                if not rel_path.startswith(prefix):
                    continue
                blob = run_git(root, ["cat-file", "blob", object_id])
                if blob.returncode != 0:
                    failures.append(f"{slug}: failed to read historical blob {object_id}")
                    continue
                historical_files[rel_path[len(prefix):]] = hashlib.sha256(blob.stdout).hexdigest()
            digest = candidate_package_digest(historical_files)
            descriptor = descriptors[slug]
            stable_tree = catalog[slug]["stable"]["tree"] if slug in catalog else expected_tree
            if not package_matches_descriptor(resolved_tree, historical_files, digest, descriptor, stable_tree):
                failures.append(f"{slug}: historical Git snapshot at {ref_to_inspect} does not match frozen descriptor")
                continue

        history_report[slug] = {
            "commit": expected_commit,
            "ref": tag or expected_commit,
            "tree": resolved_tree,
            "verified": True,
        }
    return failures, history_report


def expected_based_on_stable(stable_entry: dict, diverged: bool) -> dict:
    return {
        "candidate": stable_entry["source"]["candidate"],
        "commit": stable_entry["stable"]["commit"],
        "diverged_from_stable": diverged,
        "ref": stable_entry["stable"]["ref"],
        "repository": stable_entry["stable"]["repository"],
        "tree": stable_entry["stable"]["tree"],
    }


def inspect_packages(
    root: Path,
    selected: str | None = None,
    *,
    catalog: dict | None = None,
    dev_catalog: dict | None = None,
    frozen_only: bool = False,
    verify_stable_history: bool = False,
    history_only: bool = False,
) -> tuple[list[str], dict]:
    root = Path(root)
    failures: list[str] = []
    if catalog is None:
        catalog = read_json(root / "release" / "skills.json")

    dev_path = root / DEVELOPMENT_CATALOG_PATH
    use_dev_catalog = not frozen_only and not history_only and (dev_catalog is not None or dev_path.exists())

    stable_failures, descriptors = verify_frozen_stable_catalog(
        root,
        catalog,
        enforce_pinned_hashes=use_dev_catalog or verify_stable_history or history_only,
    )
    failures.extend(stable_failures)

    history_failures, history_report = verify_stable_git_history(
        root,
        catalog,
        descriptors,
        selected=selected,
        require_git=verify_stable_history or history_only,
    )
    failures.extend(history_failures)

    details: dict = {
        "mode": (
            "stable-history-only"
            if history_only
            else ("monorepo-development" if use_dev_catalog else "frozen-stable-only")
        ),
        "stable_history": history_report,
        "skills": {},
    }
    if history_only:
        return failures, details

    if not use_dev_catalog:
        slugs = [selected] if selected else sorted(catalog)
        if selected is None:
            skills_root = root / "skills"
            if skills_root.is_dir():
                disk_entries = {path.name for path in skills_root.iterdir() if path.is_dir()}
                if disk_entries != set(catalog):
                    failures.append(f"unexpected Skill roots: {sorted(disk_entries)}")
        for slug in slugs:
            if slug not in catalog or not SLUG_PATTERN.fullmatch(slug):
                failures.append(f"Unknown Skill: {slug}")
                continue
            if slug not in descriptors:
                continue
            try:
                tree, files, digest = live_package_snapshot(root, slug)
                descriptor = descriptors[slug]
                stable_tree = catalog[slug]["stable"]["tree"]
                if not package_matches_descriptor(tree, files, digest, descriptor, stable_tree):
                    raise ValueError("package inventory, tree, or package digest mismatch")
                details["skills"][slug] = {
                    "file_count": len(files),
                    "release_state": "MATCHES_FROZEN_STABLE",
                    "tree": tree,
                }
            except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
                failures.append(f"{slug}: {error}")
        return failures, details

    if dev_catalog is None:
        if is_link_like(dev_path):
            failures.append(f"{DEVELOPMENT_CATALOG_PATH}: symlink or junction path is not allowed")
            return failures, details
        dev_catalog = read_json(dev_path)

    if not isinstance(dev_catalog, dict):
        failures.append(f"{DEVELOPMENT_CATALOG_PATH}: root must be an object")
        return failures, details
    if dev_catalog.get("schema") != DEVELOPMENT_CATALOG_SCHEMA:
        failures.append(f"{DEVELOPMENT_CATALOG_PATH}: schema mismatch")
    if dev_catalog.get("catalog_role") != DEVELOPMENT_CATALOG_ROLE:
        failures.append(f"{DEVELOPMENT_CATALOG_PATH}: catalog_role mismatch")
    if dev_catalog.get("frozen_stable_catalog") != "release/skills.json":
        failures.append(f"{DEVELOPMENT_CATALOG_PATH}: frozen_stable_catalog must reference release/skills.json")
    if dev_catalog.get("own_skill_allowlist") != sorted(OWN_SKILL_SLUGS):
        failures.append(f"{DEVELOPMENT_CATALOG_PATH}: own_skill_allowlist mismatch")

    dev_skills = dev_catalog.get("skills")
    if not isinstance(dev_skills, dict) or not dev_skills:
        failures.append(f"{DEVELOPMENT_CATALOG_PATH}: skills must be a nonempty object")
        return failures, details

    unauthorized = sorted(set(dev_skills) - OWN_SKILL_SLUGS)
    if unauthorized:
        failures.append(f"{DEVELOPMENT_CATALOG_PATH}: unauthorized skills outside own 9-skill allowlist: {unauthorized}")
    missing_historical = sorted(set(catalog) - set(dev_skills))
    if missing_historical:
        failures.append(f"{DEVELOPMENT_CATALOG_PATH}: missing historically published skills: {missing_historical}")

    if selected is None:
        skills_root = root / "skills"
        if not skills_root.is_dir() or is_link_like(skills_root):
            failures.append("skills/: directory is missing or link-like")
        else:
            disk_skills = set()
            for child in sorted(skills_root.iterdir()):
                if is_link_like(child):
                    failures.append(f"skills/{child.name}: symlink or junction path is not allowed")
                    continue
                if not child.is_dir():
                    failures.append(f"skills/{child.name}: unexpected non-directory entry under skills/")
                    continue
                disk_skills.add(child.name)
            unauthorized_disk = sorted(disk_skills - OWN_SKILL_SLUGS)
            if unauthorized_disk:
                failures.append(f"unexpected Skill roots outside own 9-skill allowlist: {unauthorized_disk}")
            if disk_skills != set(dev_skills):
                failures.append(
                    f"skills/ directory set {sorted(disk_skills)} does not match "
                    f"{DEVELOPMENT_CATALOG_PATH} {sorted(dev_skills)}"
                )

    slugs = [selected] if selected else sorted(dev_skills)
    for slug in slugs:
        if slug not in OWN_SKILL_SLUGS or slug not in dev_skills or not SLUG_PATTERN.fullmatch(slug):
            failures.append(f"Unknown Skill: {slug}")
            continue
        try:
            entry = dev_skills[slug]
            if not isinstance(entry, dict):
                raise ValueError("development skill entry must be an object")
            expected_path = f"skills/{slug}"
            if entry.get("package_path") != expected_path:
                raise ValueError("development package_path mismatch")
            tree, files, digest = live_package_snapshot(root, slug)
            if (
                entry.get("file_count") != len(files)
                or entry.get("files") != files
                or entry.get("tree") != tree
                or entry.get("package_sha256") != digest
            ):
                raise ValueError("development package inventory, tree, or package digest mismatch")

            if slug in catalog and slug in descriptors:
                matches_stable = package_matches_descriptor(
                    tree,
                    files,
                    digest,
                    descriptors[slug],
                    catalog[slug]["stable"]["tree"],
                )
                expected_based_on = expected_based_on_stable(catalog[slug], not matches_stable)
                if entry.get("based_on_stable") != expected_based_on:
                    raise ValueError("based_on_stable does not match frozen release or divergence state")
                if matches_stable:
                    if (
                        entry.get("release_state") != "MATCHES_FROZEN_STABLE"
                        or entry.get("approval_state") != "MATCHES_FROZEN_STABLE"
                        or entry.get("publication") != "MATCHES_STABLE_REF"
                    ):
                        raise ValueError("unchanged stable skill has mismatched release_state or publication")
                else:
                    if (
                        entry.get("release_state") != "UNPUBLISHED_DEVELOPMENT_CANDIDATE"
                        or entry.get("approval_state") != "UNAPPROVED_DEVELOPMENT_CANDIDATE"
                        or entry.get("publication") != "NOT_PERFORMED"
                    ):
                        raise ValueError(
                            "diverged skill must be marked UNPUBLISHED_DEVELOPMENT_CANDIDATE / "
                            "UNAPPROVED_DEVELOPMENT_CANDIDATE / NOT_PERFORMED"
                        )
            elif slug not in catalog:
                if entry.get("based_on_stable") is not None:
                    raise ValueError("new own skill must not claim a historical based_on_stable release")
                if (
                    entry.get("release_state") != "UNPUBLISHED_DEVELOPMENT_CANDIDATE"
                    or entry.get("approval_state") != "UNAPPROVED_DEVELOPMENT_CANDIDATE"
                    or entry.get("publication") != "NOT_PERFORMED"
                ):
                    raise ValueError(
                        "new own skill must be marked UNPUBLISHED_DEVELOPMENT_CANDIDATE / "
                        "UNAPPROVED_DEVELOPMENT_CANDIDATE / NOT_PERFORMED"
                    )

            details["skills"][slug] = {
                "diverged_from_stable": (
                    entry["based_on_stable"]["diverged_from_stable"]
                    if isinstance(entry.get("based_on_stable"), dict)
                    else None
                ),
                "file_count": len(files),
                "publication": entry.get("publication"),
                "release_state": entry.get("release_state"),
                "tree": tree,
            }
        except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
            failures.append(f"{slug}: {error}")

    return failures, details


def check_packages(
    root: Path,
    selected: str | None = None,
    *,
    catalog: dict | None = None,
    dev_catalog: dict | None = None,
    frozen_only: bool = False,
    verify_stable_history: bool = False,
) -> list[str]:
    failures, _ = inspect_packages(
        root,
        selected=selected,
        catalog=catalog,
        dev_catalog=dev_catalog,
        frozen_only=frozen_only,
        verify_stable_history=verify_stable_history,
    )
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--frozen-only", action="store_true")
    parser.add_argument("--verify-stable-history", action="store_true")
    parser.add_argument("--history-only", action="store_true")
    args = parser.parse_args()
    root = args.root or Path(__file__).resolve().parents[1]
    try:
        failures, details = inspect_packages(
            root,
            args.skill,
            frozen_only=args.frozen_only,
            verify_stable_history=args.verify_stable_history or args.history_only,
            history_only=args.history_only,
        )
    except (OSError, ValueError, TypeError) as error:
        failures = [f"Skill catalog unreadable: {error}"]
        details = {"mode": "error", "skills": {}, "stable_history": {}}
    payload = {
        "result": "FAIL" if failures else "PASS",
        "failures": failures,
        "mode": details["mode"],
        "skills": details["skills"],
        "stable_history": details["stable_history"],
    }
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
