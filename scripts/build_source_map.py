#!/usr/bin/env python3
"""Build reproducible monorepo provenance and own-Skill development manifests from the Git index."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import sys
from pathlib import Path

from check_repository import (
    BASELINE,
    BINARY_ASSET_SUFFIXES,
    COLLECTION_BASELINE_COMMIT,
    EXPECTED_HISTORICAL_ORIGINS_SHA256,
    EXPECTED_SOURCE_TREE,
    MONOREPO_PRODUCT,
    RETIRED, RETIRED_SHA256, retired_digest,
    PRODUCT,
    SnapshotError,
    blob_sha1,
    files_on_disk,
    git_index_output,
    has_link_like_component,
    historical_origins_sha256,
    normalized_sha256,
    private_labels,
    read_index_files,
    reject_duplicate_json_keys,
    sha256,
    staged_index_entries,
)
from check_skill_packages import (
    DEVELOPMENT_CATALOG_PATH,
    DEVELOPMENT_CATALOG_ROLE,
    DEVELOPMENT_CATALOG_SCHEMA,
    FROZEN_RELEASE_FILES,
    HISTORICAL_PUBLISHED_SKILLS,
    OWN_SKILL_SLUGS,
    expected_based_on_stable,
    package_matches_descriptor,
)
from package_identity import candidate_package_digest


SOURCE_MAP_PATH = "provenance/source-map.json"
GENERATED_PATHS = frozenset({SOURCE_MAP_PATH, DEVELOPMENT_CATALOG_PATH})
EXACT_BLOB_BASELINE_DESTINATIONS = frozenset({
    ".gitignore",
    "evals/fixtures/cold-resume/AGENTS.md",
    "evals/fixtures/cold-resume/README.md",
    "evals/fixtures/cold-resume/docs/AUTHORITY.md",
    "evals/fixtures/cold-resume/docs/CHECKS.md",
    "evals/fixtures/cold-resume/docs/CONTINUE.md",
    "evals/fixtures/cold-resume/docs/MAP.md",
    "evals/fixtures/cold-resume/docs/NOW.md",
    "evals/fixtures/cold-resume/docs/PHASE.md",
    "evals/fixtures/cold-resume/src/__init__.py",
    "evals/fixtures/cold-resume/src/retry_policy.py",
    "evals/fixtures/cold-resume/src/worker.py",
    "evals/fixtures/cold-resume/tests/test_worker.py",
    "evals/fixtures/small-task-stays-flat/AGENTS.md",
    "evals/fixtures/small-task-stays-flat/README.md",
    "evals/fixtures/small-task-stays-flat/src/__init__.py",
    "evals/fixtures/small-task-stays-flat/src/range_utils.py",
    "evals/fixtures/small-task-stays-flat/tests/test_range_utils.py",
    "evals/fixtures/work-charter-entry/existing-owner/AGENTS.md",
    "evals/fixtures/work-charter-entry/existing-owner/PROJECT.md",
    "evals/fixtures/work-charter-entry/existing-owner/README.md",
    "evals/fixtures/work-charter-entry/no-owner/AGENTS.md",
    "evals/fixtures/work-charter-entry/no-owner/README.md",
    "evals/fixtures/work-charter-loop/AGENTS.md",
    "evals/fixtures/work-charter-loop/EVIDENCE.md",
    "evals/fixtures/work-charter-loop/README.md",
    "evals/fixtures/work-charter-loop/src/__init__.py",
    "evals/fixtures/work-charter-loop/src/batches.py",
    "evals/fixtures/work-charter-loop/tests/test_batches.py",
    "evals/fixtures/work-charter-recovery-integrity/AGENTS.md",
    "evals/fixtures/work-charter-recovery-integrity/assessment-recording/SNAPSHOT.md",
    "evals/fixtures/work-charter-recovery-integrity/authority-ordering/SNAPSHOT.md",
    "evals/fixtures/work-charter-recovery-integrity/charter-revision/SNAPSHOT.md",
    "evals/fixtures/work-charter-recovery-integrity/delivery-and-writer/SNAPSHOT.md",
    "evals/fixtures/work-charter-recovery-integrity/evidence-drift/.gitignore",
    "evals/fixtures/work-charter-recovery-integrity/evidence-drift/SNAPSHOT.md",
    "evals/fixtures/work-charter-recovery-integrity/evidence-drift/qualification-result.txt",
    "evals/fixtures/work-charter-recovery-integrity/multi-worktree-carrier/SNAPSHOT.md",
    "evals/fixtures/work-charter-standard/AGENTS.md",
    "evals/fixtures/work-charter-standard/EVIDENCE.md",
    "evals/fixtures/work-charter-standard/README.md",
    "evals/fixtures/work-charter-standard/src/__init__.py",
    "evals/fixtures/work-charter-standard/src/event_tally.py",
    "evals/fixtures/work-charter-standard/tests/test_event_tally.py",
    "evals/setup-cold-resume.ps1",
})


class BuildManifestError(RuntimeError):
    pass


def format_json_bytes(payload: object) -> bytes:
    return (json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def git_object_hash(kind: str, data: bytes) -> str:
    header = f"{kind} {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def git_tree_hash_from_blobs(files_by_relpath: dict[str, bytes]) -> str:
    tree: dict[str, object] = {}
    for relative, raw in files_by_relpath.items():
        parts = relative.split("/")
        cursor = tree
        for directory in parts[:-1]:
            nested = cursor.setdefault(directory, {})
            if not isinstance(nested, dict):
                raise BuildManifestError(f"path collision inside skill package: {relative}")
            cursor = nested
        cursor[parts[-1]] = raw

    def hash_node(node: dict[str, object]) -> str:
        items = sorted(
            node.items(),
            key=lambda item: (item[0] + ("/" if isinstance(item[1], dict) else "")).encode("utf-8"),
        )
        records = []
        for name, value in items:
            if isinstance(value, dict):
                mode = b"40000"
                digest = bytes.fromhex(hash_node(value))
            else:
                mode = b"100644"
                digest = bytes.fromhex(git_object_hash("blob", value))
            records.append(mode + b" " + name.encode("utf-8") + b"\0" + digest)
        return git_object_hash("tree", b"".join(records))

    return hash_node(tree)


def read_generated_file(repo_root: Path, relative: str) -> bytes | None:
    path = repo_root / relative
    if has_link_like_component(path, root=repo_root):
        raise BuildManifestError(f"{relative}: generated path is a symlink or junction")
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise BuildManifestError(f"{relative}: expected a regular file with a single link")
    return path.read_bytes()


def load_reference_manifest(repo_root: Path) -> dict:
    raw = read_generated_file(repo_root, SOURCE_MAP_PATH)
    if raw is None:
        try:
            raw = git_index_output(repo_root, ["cat-file", "blob", f"{COLLECTION_BASELINE_COMMIT}:{SOURCE_MAP_PATH}"])
        except SnapshotError as error:
            raise BuildManifestError(
                "cannot load existing provenance/source-map.json or baseline manifest"
            ) from error
    try:
        manifest = json.loads(raw.decode("utf-8"), object_pairs_hook=reject_duplicate_json_keys)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
        raise BuildManifestError(f"existing provenance/source-map.json is unreadable: {error}") from error
    if not isinstance(manifest, dict):
        raise BuildManifestError("existing provenance/source-map.json root must be an object")
    if historical_origins_sha256(manifest) != EXPECTED_HISTORICAL_ORIGINS_SHA256:
        raise BuildManifestError(
            "existing provenance/source-map.json does not match the pinned historical baseline origins"
        )
    return manifest


def extract_historical_origins(reference_manifest: dict) -> tuple[list[dict], dict[str, dict], dict[str, dict]]:
    manifest_provenance = reference_manifest["manifest_provenance"]
    origins: dict[str, dict] = {}
    existing_native: dict[str, dict] = {}
    for entry in reference_manifest.get("entries", []):
        if not isinstance(entry, dict):
            continue
        dest = entry.get("destination")
        kind = entry.get("kind")
        if kind == "exact-git-blob":
            origins[dest] = {
                "note": entry.get("note"),
                "sources": [
                    {
                        "source_blob": entry["source_blob"],
                        "source_normalized_sha256": entry["source_sha256"],
                        "source_path": entry["source_path"],
                    }
                ],
                "transform": entry.get("transform"),
            }
        elif kind == "standalone-normalized-text-rewrite":
            origins[dest] = {
                "note": entry.get("note"),
                "sources": entry["sources"],
                "transform": entry.get("transform"),
            }
        elif kind == "repository-native":
            existing_native[dest] = entry
    return manifest_provenance, origins, existing_native


def default_native_note(relative: str) -> str:
    if relative == DEVELOPMENT_CATALOG_PATH:
        return (
            "Generated monorepo own-Skill development catalog; distinguishes unpublished "
            "candidates from frozen stable releases in release/skills.json."
        )
    prefix = relative.split("/", 1)[0] if "/" in relative else ""
    notes = {
        "docs": "Monorepo public documentation.",
        "evals": "Monorepo public evaluation specification or fixture.",
        "external": "Monorepo public external integration or adapter.",
        "instructions": "Monorepo public instruction source.",
        "mcp": "Monorepo public MCP configuration or adapter.",
        "optional": "Optional composer guide generated from the public command catalog.",
        "profiles": "Monorepo public profile configuration.",
        "references": "Monorepo public reference documentation.",
        "release": "Monorepo release metadata.",
        "routing": "Monorepo public routing asset or logic.",
        "scripts": "Monorepo public tooling or verification script.",
        "skills": (
            "Monorepo own-Skill development candidate; see release/skills-development.json "
            "and release/skills.json for release boundary."
        ),
        "src": "Monorepo public Python package source.",
        "tests": "Monorepo public test suite.",
        "workbench": "Monorepo public workbench component.",
    }
    return notes.get(prefix, "Monorepo public repository file.")


def load_staged_candidate_blobs(repo_root: Path) -> tuple[dict[str, bytes], list[str]]:
    try:
        entries = staged_index_entries(repo_root)
        files = read_index_files(repo_root, entries, exclude=GENERATED_PATHS)
    except SnapshotError as error:
        raise BuildManifestError(f"cannot read Git index: {error}") from error

    blobs: dict[str, bytes] = {}
    unstaged_diffs: list[str] = []
    for _, relative, raw in files:
        disk_path = repo_root / relative
        if has_link_like_component(disk_path, root=repo_root):
            raise BuildManifestError(f"{relative}: working-tree path is a symlink or junction")
        if not disk_path.is_file():
            unstaged_diffs.append(f"{relative} (missing from working tree)")
        elif disk_path.read_bytes() != raw:
            unstaged_diffs.append(f"{relative} (working tree differs from staged Git index)")
        blobs[relative] = raw

    if unstaged_diffs:
        sample = ", ".join(unstaged_diffs[:10])
        suffix = f" (+{len(unstaged_diffs) - 10} more)" if len(unstaged_diffs) > 10 else ""
        raise BuildManifestError(
            "staged Git index and working tree are out of sync; run git add on exact candidate files first: "
            + sample
            + suffix
        )

    disk_failures: list[str] = []
    disk_files = files_on_disk(disk_failures, root=repo_root)
    if disk_failures:
        raise BuildManifestError("working tree scan failed: " + "; ".join(disk_failures[:5]))
    unindexed = sorted(disk_files - set(blobs) - GENERATED_PATHS)
    return blobs, unindexed


def verify_staged_safety_and_frozen_history(blobs: dict[str, bytes]) -> tuple[dict, dict[str, dict]]:
    for relative, expected_hash in sorted(FROZEN_RELEASE_FILES.items()):
        if relative not in blobs:
            raise BuildManifestError(f"frozen historical release file is not staged in Git index: {relative}")
        if sha256(blobs[relative]) != expected_hash:
            raise BuildManifestError(f"frozen historical release file was modified: {relative}")

    historical = json.loads(
        blobs["release/historical-files.json"].decode("utf-8"),
        object_pairs_hook=reject_duplicate_json_keys,
    )
    for relative, expected_hash in sorted(historical["files"].items()):
        if relative not in blobs:
            raise BuildManifestError(f"frozen historical file is not staged in Git index: {relative}")
        if sha256(blobs[relative]) != expected_hash:
            raise BuildManifestError(f"frozen historical file was modified: {relative}")

    stable_catalog = json.loads(
        blobs["release/skills.json"].decode("utf-8"),
        object_pairs_hook=reject_duplicate_json_keys,
    )
    if set(stable_catalog) != HISTORICAL_PUBLISHED_SKILLS:
        raise BuildManifestError("release/skills.json must retain the 3 historically published skills")
    descriptors: dict[str, dict] = {}
    for slug, entry in sorted(stable_catalog.items()):
        candidate_rel = entry["source"]["candidate"]
        if candidate_rel not in blobs:
            raise BuildManifestError(f"frozen candidate descriptor is not staged: {candidate_rel}")
        descriptors[slug] = json.loads(
            blobs[candidate_rel].decode("utf-8"),
            object_pairs_hook=reject_duplicate_json_keys,
        )

    for relative, raw in sorted(blobs.items()):
        if relative.lower().endswith(BINARY_ASSET_SUFFIXES):
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as error:
            raise BuildManifestError(f"{relative}: staged file is not valid UTF-8") from error
        if raw.startswith(b"\xef\xbb\xbf"):
            raise BuildManifestError(f"{relative}: UTF-8 BOM is not allowed")
        labels = private_labels(text)
        if labels:
            raise BuildManifestError(f"{relative}: publication safety violation: {', '.join(labels)}")

    return stable_catalog, descriptors


def build_development_catalog(
    blobs: dict[str, bytes],
    stable_catalog: dict,
    descriptors: dict[str, dict],
) -> dict:
    skill_blobs: dict[str, dict[str, bytes]] = {}
    for relative, raw in sorted(blobs.items()):
        if not relative.startswith("skills/"):
            continue
        parts = relative.split("/")
        if len(parts) < 3:
            raise BuildManifestError(f"unexpected file directly under skills/: {relative}")
        slug = parts[1]
        if slug not in OWN_SKILL_SLUGS:
            raise BuildManifestError(
                f"unauthorized skill under skills/ outside the active Skill allowlist: {slug}"
            )
        rel_in_skill = "/".join(parts[2:])
        skill_blobs.setdefault(slug, {})[rel_in_skill] = raw

    missing_current = sorted(OWN_SKILL_SLUGS - set(skill_blobs))
    if missing_current:
        raise BuildManifestError(
            f"active skills missing from staged skills/: {missing_current}"
        )

    skills_section: dict[str, dict] = {}
    for slug in sorted(skill_blobs):
        pkg_blobs = skill_blobs[slug]
        if "SKILL.md" not in pkg_blobs:
            raise BuildManifestError(f"skills/{slug}/SKILL.md is missing from staged Git index")
        skill_md_text = pkg_blobs["SKILL.md"].decode("utf-8")
        if not re.match(r"\A---\r?\n.*?\r?\n---\r?\n", skill_md_text, re.S):
            raise BuildManifestError(f"skills/{slug}/SKILL.md frontmatter is missing or malformed")
        file_hashes = {rel: sha256(raw) for rel, raw in sorted(pkg_blobs.items())}
        tree = git_tree_hash_from_blobs(pkg_blobs)
        digest = candidate_package_digest(file_hashes)
        if slug in stable_catalog:
            matches_stable = package_matches_descriptor(
                tree,
                file_hashes,
                digest,
                descriptors[slug],
                stable_catalog[slug]["stable"]["tree"],
            )
            based_on_stable = expected_based_on_stable(stable_catalog[slug], not matches_stable)
            if matches_stable:
                release_state = "MATCHES_FROZEN_STABLE"
                approval_state = "MATCHES_FROZEN_STABLE"
                publication = "MATCHES_STABLE_REF"
            else:
                release_state = "UNPUBLISHED_DEVELOPMENT_CANDIDATE"
                approval_state = "UNAPPROVED_DEVELOPMENT_CANDIDATE"
                publication = "NOT_PERFORMED"
        else:
            based_on_stable = None
            release_state = "UNPUBLISHED_DEVELOPMENT_CANDIDATE"
            approval_state = "UNAPPROVED_DEVELOPMENT_CANDIDATE"
            publication = "NOT_PERFORMED"

        skills_section[slug] = {
            "approval_state": approval_state,
            "based_on_stable": based_on_stable,
            "file_count": len(file_hashes),
            "files": file_hashes,
            "package_path": f"skills/{slug}",
            "package_sha256": digest,
            "publication": publication,
            "release_state": release_state,
            "tree": tree,
        }

    return {
        "catalog_role": DEVELOPMENT_CATALOG_ROLE,
        "frozen_stable_catalog": "release/skills.json",
        "own_skill_allowlist": sorted(OWN_SKILL_SLUGS),
        "schema": DEVELOPMENT_CATALOG_SCHEMA,
        "skills": skills_section,
    }


def build_manifests(repo_root: Path) -> tuple[bytes, bytes, dict]:
    reference_manifest = load_reference_manifest(repo_root)
    manifest_provenance, historical_origins, existing_native = extract_historical_origins(reference_manifest)
    blobs, unindexed = load_staged_candidate_blobs(repo_root)
    stable_catalog, descriptors = verify_staged_safety_and_frozen_history(blobs)

    retired = reference_manifest.get("retired_entries")
    if retired is None:
        retired = [dict(entry, last_suite="suite-v0.8.0") for entry in reference_manifest["entries"]
                   if entry["destination"] == RETIRED]
    if retired_digest(retired) != RETIRED_SHA256 or RETIRED in blobs:
        raise BuildManifestError("invalid retired source record")
    historical_origins.pop(RETIRED, None)
    missing_origins = sorted(set(historical_origins) - set(blobs))
    if missing_origins:
        raise BuildManifestError(
            f"baseline-derived files missing from staged Git index: {missing_origins}"
        )

    dev_catalog = build_development_catalog(blobs, stable_catalog, descriptors)
    dev_catalog_bytes = format_json_bytes(dev_catalog)

    all_mapped_blobs = dict(blobs)
    all_mapped_blobs[DEVELOPMENT_CATALOG_PATH] = dev_catalog_bytes

    entries: list[dict] = []
    for destination in sorted(all_mapped_blobs):
        raw = all_mapped_blobs[destination]
        target_digest = sha256(raw)
        if destination in historical_origins:
            origin = historical_origins[destination]
            sources = origin["sources"]
            if (
                destination in EXACT_BLOB_BASELINE_DESTINATIONS
                and len(sources) == 1
                and target_digest == sources[0]["source_normalized_sha256"]
                and blob_sha1(raw) == sources[0]["source_blob"]
            ):
                entries.append(
                    {
                        "destination": destination,
                        "kind": "exact-git-blob",
                        "source_blob": sources[0]["source_blob"],
                        "source_path": sources[0]["source_path"],
                        "source_sha256": sources[0]["source_normalized_sha256"],
                        "target_sha256": target_digest,
                    }
                )
            else:
                norm_digest = normalized_sha256(raw)
                if norm_digest is None:
                    raise BuildManifestError(
                        f"{destination}: baseline-derived text file is not valid UTF-8"
                    )
                entry = {
                    "destination": destination,
                    "kind": "standalone-normalized-text-rewrite",
                    "note": origin.get("note") or "Monorepo update preserving original baseline source attribution.",
                    "sources": sources,
                    "target_normalized_sha256": norm_digest,
                    "target_sha256": target_digest,
                    "transform": (
                        origin.get("transform")
                        or "UTF-8 without BOM, LF newlines; monorepo candidate revision preserving baseline origin."
                    ),
                }
                entries.append(entry)
        else:
            previous = existing_native.get(destination)
            if previous is not None and previous.get("target_sha256") == target_digest and previous.get("note"):
                note = previous["note"]
            else:
                note = default_native_note(destination)
            entries.append(
                {
                    "destination": destination,
                    "kind": "repository-native",
                    "note": note,
                    "target_sha256": target_digest,
                }
            )

    source_map = {
        "collection_baseline_commit": COLLECTION_BASELINE_COMMIT,
        "entries": entries,
        "legacy_product": PRODUCT,
        "manifest_provenance": manifest_provenance,
        "materialization": (
            "git-index public candidate manifest preserving work-charter baseline provenance "
            "and frozen historical release descriptors"
        ),
        "product": MONOREPO_PRODUCT,
        "schema": "monorepo-public-candidate-provenance/v4",
        "retired_entries": retired,
        "skill_development_catalog": DEVELOPMENT_CATALOG_PATH,
        "source_commit": BASELINE,
        "source_tree": EXPECTED_SOURCE_TREE,
        "stable_skill_catalog": "release/skills.json",
    }
    if historical_origins_sha256(source_map) != EXPECTED_HISTORICAL_ORIGINS_SHA256:
        raise BuildManifestError("generated manifest failed historical origin pin verification")
    source_map_bytes = format_json_bytes(source_map)

    if private_labels(dev_catalog_bytes.decode("utf-8")) or private_labels(source_map_bytes.decode("utf-8")):
        raise BuildManifestError("generated manifest failed publication safety scan")

    summary = {
        "development_catalog": DEVELOPMENT_CATALOG_PATH,
        "development_catalog_sha256": sha256(dev_catalog_bytes),
        "mapped_files": len(entries),
        "schema": source_map["schema"],
        "skills": {
            slug: {
                "diverged_from_stable": (
                    info["based_on_stable"]["diverged_from_stable"]
                    if isinstance(info["based_on_stable"], dict)
                    else None
                ),
                "file_count": info["file_count"],
                "release_state": info["release_state"],
                "tree": info["tree"],
            }
            for slug, info in sorted(dev_catalog["skills"].items())
        },
        "source_map": SOURCE_MAP_PATH,
        "source_map_sha256": sha256(source_map_bytes),
        "unindexed_working_tree_files": unindexed,
    }
    return dev_catalog_bytes, source_map_bytes, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path)
    parser.add_argument("--dry-run", action="store_true", help="Validate and compute manifests without writing files")
    parser.add_argument("--check", action="store_true", help="Verify on-disk manifests match reproducible Git-index output")
    parser.add_argument("--json", action="store_true", help="Emit JSON output (always JSON for machine readability)")
    args = parser.parse_args()

    try:
        repo_root = args.repo_root.resolve() if args.repo_root is not None else Path(__file__).resolve().parents[1]
        dev_bytes, map_bytes, summary = build_manifests(repo_root)
        outputs = {DEVELOPMENT_CATALOG_PATH: dev_bytes, SOURCE_MAP_PATH: map_bytes}
        # Check both destinations before writing either. The final --index audit
        # separately verifies the snapshot that will actually be committed.
        changed = [name for name, raw in outputs.items() if read_generated_file(repo_root, name) != raw]
        if args.check:
            summary.update(mode="check", mismatches=changed, result="FAIL" if changed else "PASS")
        elif args.dry_run:
            summary.update(mode="dry-run", written=False, result="PASS")
        else:
            for name in changed:
                path = repo_root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(outputs[name])
            summary.update(
                mode="write", result="PASS", written=bool(changed),
                written_files=changed, unchanged_files=[name for name in outputs if name not in changed],
            )
    except (BuildManifestError, OSError) as error:
        print(json.dumps({"error": str(error), "result": "FAIL"}, ensure_ascii=False, sort_keys=True))
        return 1

    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0 if summary["result"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
