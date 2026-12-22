#!/usr/bin/env python3
"""Isolated end-to-end tests for monorepo provenance, skill catalogs, and installers."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(ROOT / "scripts"), *sys.path]):
    import build_source_map as builder
    import check_repository as checker


BASELINE_COMMIT = "f3c6c02af3272829eee9c5d8946afbda67afd801"
OWNED_TOOLING_FILES = (
    "PROVENANCE.md",
    "scripts/build_source_map.py",
    "scripts/check_repository.py",
    "scripts/check_skill_packages.py",
    "scripts/check_source_contract.py",
    "scripts/manage_install.py",
    "scripts/test_core_contract.py",
    "scripts/test_monorepo_release.py",
    "scripts/use-powershell-safely/manage_install.py",
)
NEW_OWN_SKILLS = (
    "feishu-bot-messaging",
    "gpt-6-2-sol-guidance",
    "harness-ops",
    "project-reassessment",
    "retrospective-and-rules",
    "work-charter-t3",
)


def isolated_git_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.casefold().startswith("git_")}
    env["GIT_OPTIONAL_LOCKS"] = "0"
    return env


def run_git(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    completed = subprocess.run(
        ["git", "-c", f"safe.directory={cwd}", "-C", str(cwd), *args],
        env=isolated_git_env(),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if check and completed.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {completed.stderr}\n{completed.stdout}")
    return completed


def run_py(cwd: Path, script: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(cwd / script), *args],
        cwd=cwd,
        env=isolated_git_env(),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def write_utf8_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def create_baseline_clone(destination: Path) -> Path:
    repo = destination / "candidate-repo"
    completed = subprocess.run(
        ["git", "clone", "--quiet", "--no-checkout", str(ROOT), str(repo)],
        env=isolated_git_env(),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if completed.returncode != 0:
        raise AssertionError(f"git clone failed: {completed.stderr}")
    run_git(repo, "checkout", "--quiet", "-B", "test-monorepo-migration", BASELINE_COMMIT)
    # Rebuild the original nine-package migration and installer samples with
    # their pinned schema-1/v3 tools. The active v4 tree is tested separately.
    run_git(repo, "checkout", "92612a2ea58dee56ae31f236958b33ca1da1ac06",
            "--", *OWNED_TOOLING_FILES)
    return repo


def populate_monorepo_sample(repo: Path) -> None:
    sample_files = {
        # The baseline predates the links in the current PROVENANCE.md.
        "archive/standalone/README.md": "# Standalone archive\n",
        "release/README.md": "# Releases\n\n## Maintainers\n",
        "release/series/README.md": "# Release plans\n",
        "cli.py": "#!/usr/bin/env python3\n\"\"\"Root Python entrypoint.\"\"\"\n",
        "instructions/shared.md": "# Shared Instructions\n\nPublic portable guidance.\n",
        "profiles/default.json": "{\n  \"profile\": \"default\"\n}\n",
        "src/monorepo_entry/__init__.py": "\"\"\"Monorepo Python package.\"\"\"\n",
        "routing/rules.json": "{\n  \"routes\": []\n}\n",
        "workbench/README.md": "# Workbench\n\nLocal public workbench notes.\n",
        "references/overview.md": "# References\n\nShared public reference index.\n",
        "mcp/catalog.json": "{\n  \"servers\": []\n}\n",
        "docs/monorepo-overview.md": "# Monorepo Overview\n\nSee [README](../README.md).\n",
        "evals/cases/monorepo-routing.md": "# Monorepo Routing Case\n\nVerify route selection.\n",
        "tests/test_smoke.py": "def test_placeholder():\n    assert True\n",
        "external/README.md": "# External Integrations\n\nPublic adapter notes.\n",
    }
    for relative, content in sample_files.items():
        write_utf8_lf(repo / relative, content)

    for slug in NEW_OWN_SKILLS:
        ref_rel = f"references/{slug}-guide.md"
        skill_text = (
            "---\n"
            f"name: {slug}\n"
            f"description: Public development candidate for {slug}.\n"
            "---\n"
            f"# {slug}\n\n"
            f"Read `{ref_rel}` when needed.\n"
        )
        write_utf8_lf(repo / "skills" / slug / "SKILL.md", skill_text)
        write_utf8_lf(
            repo / "skills" / slug / ref_rel,
            f"# {slug} Guide\n\nPublic reference for {slug}.\n",
        )

    # Update work-charter as an unpublished development candidate while keeping core quotes intact
    wc_skill = repo / "skills" / "work-charter" / "SKILL.md"
    wc_text = wc_skill.read_text(encoding="utf-8")
    wc_updated = wc_text.replace(
        "## Shared Protections And Method Autonomy\n",
        "## Shared Protections And Method Autonomy\n\nMonorepo development note: see [Monorepo Notes](references/monorepo-notes.md).\n",
        1,
    )
    assert wc_updated != wc_text
    write_utf8_lf(wc_skill, wc_updated)
    write_utf8_lf(
        repo / "skills" / "work-charter" / "references" / "monorepo-notes.md",
        "# Monorepo Notes\n\nUnpublished development candidate note.\n",
    )

    # Update use-powershell-safely as an unpublished development candidate
    ps_skill = repo / "skills" / "use-powershell-safely" / "SKILL.md"
    write_utf8_lf(
        ps_skill,
        ps_skill.read_text(encoding="utf-8") + "\n<!-- monorepo development candidate -->\n",
    )

    # Edit .gitignore (formerly exact-git-blob) to verify baseline origin preservation
    gitignore = repo / ".gitignore"
    write_utf8_lf(gitignore, gitignore.read_text(encoding="utf-8") + ".mypy_cache/\n")


def stage_all_candidate_files(repo: Path) -> None:
    run_git(repo, "add", "--all")


class IndexBatchTests(unittest.TestCase):
    def test_one_batch_for_unique_blobs_preserves_paths_modes_and_bytes(self):
        with tempfile.TemporaryDirectory(prefix="index-binary-") as temp:
            repo = Path(temp) / "source"
            repo.mkdir()
            run_git(repo, "init", "--quiet")
            content = b"\x00\xff\r\nblob\n"
            files = {"empty": b"", "nested/有 空格.bin": content, "copy.bin": content}
            for name, raw in files.items():
                path = repo / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(raw)
            stage_all_candidate_files(repo)
            run_git(repo, "update-index", "--chmod=+x", "copy.bin")
            entries = checker.staged_index_entries(repo)
            legacy = Path(temp) / "legacy"
            checker.materialize_index_snapshot(repo, legacy, blob_function=checker.read_index_blob)
            snapshot = Path(temp) / "snapshot"
            with patch.object(checker, "git_index_output", wraps=checker.git_index_output) as invoke:
                self.assertEqual(checker.read_index_blobs(repo, []), {})
                checker.materialize_index_snapshot(repo, snapshot, entries_function=lambda _: entries)
                invoke.assert_called_once()
                self.assertEqual(invoke.call_args.args[1], ["cat-file", "--batch"])
                self.assertEqual(len(invoke.call_args.kwargs["input_bytes"].splitlines()), 2)
            for name, raw in files.items():
                self.assertEqual((snapshot / name).read_bytes(), raw)
                self.assertEqual((snapshot / name).stat().st_mode, (legacy / name).stat().st_mode)
                self.assertEqual((snapshot / name).read_bytes(), (legacy / name).read_bytes())

    def test_validate_all_entries_before_any_blob_read(self):
        normal = ("100644", checker.blob_sha1(b"first"), "first")
        for invalid in [
            normal, ("120000", normal[1], "link"), ("160000", normal[1], "submodule"),
            ("100644", "invalid", "second"), ("100644", normal[1], "../outside"),
            ("100644", normal[1], ".codegraph/index"), ("100644", normal[1], "."),
        ]:
            entries = [normal, invalid]
            with self.subTest(invalid=invalid), patch.object(checker, "git_index_output") as invoke:
                with self.assertRaises(checker.SnapshotError):
                    checker.read_index_files(ROOT, entries)
                with patch.object(builder, "staged_index_entries", return_value=entries):
                    with self.assertRaises(builder.BuildManifestError):
                        builder.load_staged_candidate_blobs(ROOT)
                invoke.assert_not_called()

    def test_malformed_batch_is_never_materialized(self):
        oid = checker.blob_sha1(b"abc")
        key = oid.encode("ascii")
        valid = key + b" blob 3\nabc\n"
        empty = checker.blob_sha1(b"")
        first = empty.encode("ascii") + b" blob 0\n\n"
        cases = {
            "missing": key + b" missing\n",
            "type": key + b" tree 3\nabc\n",
            "wrong identity": checker.blob_sha1(b"other").encode("ascii") + valid[40:],
            "size": key + b" blob -1\nabc\n",
            "short data": valid[:-2],
            "no delimiter": valid[:-1],
            "wrong delimiter": valid[:-1] + b"!",
            "extra data": valid + b"\n",
            "content mismatch": valid[:-4] + b"xyz\n",
            "git failure": valid,
        }
        entries = [("100644", empty, "a"), ("100644", oid, "b")]
        with tempfile.TemporaryDirectory(prefix="index-malformed-") as temp:
            dest = Path(temp) / "snapshot"
            outputs = {label: first + output for label, output in cases.items()}
            outputs["out of order"] = valid + first
            for label, output in outputs.items():
                result = subprocess.CompletedProcess([], int(label == "git failure"), stdout=output)
                with self.subTest(label=label), patch.object(subprocess, "run", return_value=result):
                    with self.assertRaises(checker.SnapshotError):
                        checker.materialize_index_snapshot(ROOT, dest, entries_function=lambda _: entries)
                    self.assertFalse(dest.exists())
                    with patch.object(builder, "staged_index_entries", return_value=entries):
                        with self.assertRaises(builder.BuildManifestError):
                            builder.load_staged_candidate_blobs(ROOT)


class MonorepoReleaseTests(unittest.TestCase):
    def test_manifest_writes_and_staged_snapshot_are_distinct(self):
        with tempfile.TemporaryDirectory(prefix="monorepo-index-") as temp:
            repo = create_baseline_clone(Path(temp))
            populate_monorepo_sample(repo)
            stage_all_candidate_files(repo)
            build = "scripts/build_source_map.py"
            check = "scripts/check_repository.py"
            dev, source = builder.DEVELOPMENT_CATALOG_PATH, builder.SOURCE_MAP_PATH

            def generate(expected):
                result = run_py(repo, build)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                data = json.loads(result.stdout)
                self.assertEqual(data["written"], bool(expected))
                self.assertEqual(set(data["written_files"]), set(expected))
                self.assertEqual(set(data["unchanged_files"]), {dev, source} - set(expected))

            def check_index(ok):
                result = run_py(repo, check, "--json", "--index", "--verify-stable-history")
                self.assertEqual(result.returncode, 0 if ok else 1, result.stdout + result.stderr)
                data = json.loads(result.stdout)
                self.assertEqual(data["checked_scope"], "git-index")
                if not ok:
                    self.assertIn("target SHA-256 mismatch", " ".join(data["failures"]))

            generate([dev, source])
            run_git(repo, "add", "--", dev, source)
            for name in (dev, source):
                os.utime(repo / name, (1700000000, 1700000000))
            mtimes = {name: (repo / name).stat().st_mtime_ns for name in (dev, source)}
            generate([])
            for name in (dev, source):
                self.assertEqual((repo / name).stat().st_mtime_ns, mtimes[name])

            doc = "docs/monorepo-overview.md"
            write_utf8_lf(repo / doc, "# Updated overview\n")
            run_git(repo, "add", "--", doc)
            generate([source])
            self.assertEqual((repo / dev).stat().st_mtime_ns, mtimes[dev])
            # On-disk verification passes even when the updated map was never staged.
            self.assertEqual(run_py(repo, build, "--check").returncode, 0)
            disk = run_py(repo, check, "--json")
            self.assertEqual(disk.returncode, 0, disk.stdout + disk.stderr)
            check_index(False)
            run_git(repo, "add", "--", source)
            check_index(True)

            skill = "skills/harness-ops/SKILL.md"
            write_utf8_lf(repo / skill, (repo / skill).read_text(encoding="utf-8") + "\nMore detail.\n")
            run_git(repo, "add", "--", skill)
            generate([dev, source])
            check_index(False)
            run_git(repo, "add", "--", source)
            check_index(False)
            run_git(repo, "add", "--", dev)
            check_index(True)

            canonical = (repo / dev).read_bytes()
            (repo / dev).write_bytes(canonical.replace(b"\n", b"\r\n"))
            self.assertNotEqual(run_py(repo, build, "--check").returncode, 0)
            generate([dev])
            self.assertEqual((repo / dev).read_bytes(), canonical)

            write_utf8_lf(repo / "unmapped.md", "# Extra\n")
            check_index(True)
            worktree = run_py(repo, check, "--json")
            self.assertEqual(worktree.returncode, 1)
            self.assertIn("unmapped files", worktree.stdout)

    def test_missing_git_object_is_a_structured_failure_without_writes(self):
        with tempfile.TemporaryDirectory(prefix="monorepo-missing-") as temp:
            repo = create_baseline_clone(Path(temp))
            old_map = (repo / builder.SOURCE_MAP_PATH).read_bytes()
            run_git(repo, "update-index", "--add", "--cacheinfo", "100644," + "1" * 40 + ",missing.md")
            for command in [("scripts/build_source_map.py",), ("scripts/check_repository.py", "--json", "--index")]:
                result = run_py(repo, *command)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(json.loads(result.stdout)["result"], "FAIL")
                self.assertIn("Missing Git object", result.stdout)
                self.assertNotIn("Traceback", result.stderr)
            self.assertEqual((repo / builder.SOURCE_MAP_PATH).read_bytes(), old_map)
            self.assertFalse((repo / builder.DEVELOPMENT_CATALOG_PATH).exists())

    def test_generated_links_are_rejected_even_when_content_matches(self):
        with tempfile.TemporaryDirectory(prefix="monorepo-link-") as temp:
            repo = create_baseline_clone(Path(temp))
            populate_monorepo_sample(repo)
            stage_all_candidate_files(repo)
            build = "scripts/build_source_map.py"
            self.assertEqual(run_py(repo, build).returncode, 0)
            for name in builder.GENERATED_PATHS:
                with self.subTest(name=name):
                    target = repo / name
                    original = target.read_bytes()
                    outside = Path(temp) / target.name
                    os.link(target, outside)
                    for flags in ((), ("--check",)):
                        result = run_py(repo, build, *flags)
                        self.assertEqual(result.returncode, 1)
                        self.assertIn("single link", json.loads(result.stdout)["error"])
                    self.assertEqual(outside.read_bytes(), original)
                    outside.unlink()

    def test_generated_symlink_parent_is_rejected_before_read(self):
        with tempfile.TemporaryDirectory(prefix="monorepo-link-parent-") as temp:
            root = Path(temp) / "repo"
            root.mkdir()
            try:
                (root / "release").symlink_to(Path(temp), target_is_directory=True)
            except (OSError, NotImplementedError) as error:
                self.skipTest(f"directory symlinks unavailable: {error}")
            with self.assertRaisesRegex(builder.BuildManifestError, "symlink or junction"):
                builder.read_generated_file(root, builder.DEVELOPMENT_CATALOG_PATH)

    def test_baseline_historical_stable_verification(self):
        completed = run_py(ROOT, "scripts/check_skill_packages.py", "--verify-stable-history", "--history-only")
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["result"], "PASS")
        self.assertEqual(payload["mode"], "stable-history-only")
        self.assertEqual(
            set(payload["stable_history"]),
            {"manage-project-docs", "use-powershell-safely", "work-charter"},
        )
        self.assertTrue(all(item["verified"] for item in payload["stable_history"].values()))

    def test_frozen_baseline_clone_remains_compatible(self):
        with tempfile.TemporaryDirectory(prefix="monorepo-frozen-") as temp:
            repo = create_baseline_clone(Path(temp))
            completed = run_py(repo, "scripts/check_skill_packages.py", "--frozen-only", "--verify-stable-history")
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            payload = json.loads(completed.stdout)
            self.assertEqual(payload["result"], "PASS")
            self.assertEqual(payload["mode"], "frozen-stable-only")

    def test_reproducible_build_and_full_monorepo_checks(self):
        with tempfile.TemporaryDirectory(prefix="monorepo-full-") as temp:
            repo = create_baseline_clone(Path(temp))
            populate_monorepo_sample(repo)
            stage_all_candidate_files(repo)

            dry = run_py(repo, "scripts/build_source_map.py", "--dry-run")
            self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
            dry_payload = json.loads(dry.stdout)
            self.assertEqual(dry_payload["result"], "PASS")
            self.assertFalse(dry_payload["written"])
            self.assertFalse((repo / "release" / "skills-development.json").exists())

            first = run_py(repo, "scripts/build_source_map.py")
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            first_dev = (repo / "release" / "skills-development.json").read_bytes()
            first_map = (repo / "provenance" / "source-map.json").read_bytes()

            stage_all_candidate_files(repo)
            second = run_py(repo, "scripts/build_source_map.py")
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
            self.assertEqual((repo / "release" / "skills-development.json").read_bytes(), first_dev)
            self.assertEqual((repo / "provenance" / "source-map.json").read_bytes(), first_map)

            check_cmd = run_py(repo, "scripts/build_source_map.py", "--check")
            self.assertEqual(check_cmd.returncode, 0, check_cmd.stdout + check_cmd.stderr)

            dev_catalog = json.loads(first_dev.decode("utf-8"))
            self.assertEqual(dev_catalog["skills"]["work-charter"]["release_state"], "UNPUBLISHED_DEVELOPMENT_CANDIDATE")
            self.assertTrue(dev_catalog["skills"]["work-charter"]["based_on_stable"]["diverged_from_stable"])
            self.assertEqual(dev_catalog["skills"]["work-charter"]["publication"], "NOT_PERFORMED")
            self.assertEqual(dev_catalog["skills"]["work-charter"]["file_count"], 9)
            self.assertEqual(
                dev_catalog["skills"]["use-powershell-safely"]["release_state"],
                "UNPUBLISHED_DEVELOPMENT_CANDIDATE",
            )
            self.assertTrue(dev_catalog["skills"]["use-powershell-safely"]["based_on_stable"]["diverged_from_stable"])
            self.assertEqual(dev_catalog["skills"]["manage-project-docs"]["release_state"], "MATCHES_FROZEN_STABLE")
            self.assertFalse(dev_catalog["skills"]["manage-project-docs"]["based_on_stable"]["diverged_from_stable"])
            for slug in NEW_OWN_SKILLS:
                self.assertEqual(dev_catalog["skills"][slug]["release_state"], "UNPUBLISHED_DEVELOPMENT_CANDIDATE")
                self.assertIsNone(dev_catalog["skills"][slug]["based_on_stable"])

            source_map = json.loads(first_map.decode("utf-8"))
            gitignore_entry = next(e for e in source_map["entries"] if e["destination"] == ".gitignore")
            self.assertEqual(gitignore_entry["kind"], "standalone-normalized-text-rewrite")
            self.assertEqual(
                gitignore_entry["sources"][0]["source_blob"],
                "c5366d63a139eb9458c2cca313a7759dd6f64770",
            )

            stage_all_candidate_files(repo)
            repo_check = run_py(repo, "scripts/check_repository.py", "--json", "--verify-stable-history")
            self.assertEqual(repo_check.returncode, 0, repo_check.stdout + repo_check.stderr)
            repo_payload = json.loads(repo_check.stdout)
            self.assertEqual(repo_payload["result"], "PASS")
            self.assertEqual(repo_payload["mode"], "monorepo-v3")

            index_check = run_py(repo, "scripts/check_repository.py", "--json", "--index", "--verify-stable-history")
            self.assertEqual(index_check.returncode, 0, index_check.stdout + index_check.stderr)
            self.assertEqual(json.loads(index_check.stdout)["checked_scope"], "git-index")

            pkg_check = run_py(repo, "scripts/check_skill_packages.py", "--verify-stable-history")
            self.assertEqual(pkg_check.returncode, 0, pkg_check.stdout + pkg_check.stderr)
            self.assertEqual(json.loads(pkg_check.stdout)["mode"], "monorepo-development")

            adversarial = run_py(repo, "scripts/check_repository.py", "--adversarial")
            self.assertEqual(adversarial.returncode, 0, adversarial.stdout + adversarial.stderr)
            self.assertEqual(json.loads(adversarial.stdout)["result"], "PASS")

            # Honest reassessment on modified work-charter clause
            contract = run_py(repo, "scripts/check_source_contract.py", "--json", "--root", str(repo))
            self.assertEqual(contract.returncode, 2, contract.stdout + contract.stderr)
            contract_payload = json.loads(contract.stdout)
            self.assertEqual(contract_payload["result"], "REASSESS")
            self.assertEqual(contract_payload["package_identity"]["mode"], "monorepo-development")
            self.assertEqual(
                contract_payload["package_identity"]["release_state"],
                "UNPUBLISHED_DEVELOPMENT_CANDIDATE",
            )

    def test_negative_guards_block_unauthorized_private_forbidden_and_tampered_inputs(self):
        with tempfile.TemporaryDirectory(prefix="monorepo-neg-") as temp:
            base = Path(temp)

            # 1. Unauthorized 10th skill
            repo = create_baseline_clone(base / "case-skill")
            populate_monorepo_sample(repo)
            write_utf8_lf(
                repo / "skills" / "personal-infra-ops" / "SKILL.md",
                "---\nname: personal-infra-ops\n---\n# Private\n",
            )
            stage_all_candidate_files(repo)
            res = run_py(repo, "scripts/build_source_map.py", "--dry-run")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("9 own skills", res.stdout)

            # 2. Private path / token / forbidden receipt / forbidden cache
            t3_probe = "See " + ".t3" + "/" + "userdata" + "/" + "providers/test\n"
            profile_probe = "C:" + "\\" + "Users" + "\\" + "alice" + "\\" + "secret.txt\n"
            token_probe = "token=" + "github_" + "pat_" + "a" * 24 + "\n"
            for name, rel, content, expected_msg in [
                ("private-t3-path", "docs/bad.md", t3_probe, "publication safety"),
                ("private-profile", "docs/bad.md", profile_probe, "publication safety"),
                ("secret-token", "docs/bad.md", token_probe, "publication safety"),
                ("forbidden-graph", ".codegraph/index.json", "{}\n", "forbidden"),
                ("forbidden-receipt", "skills/work-charter/.work-charter-install.json", "{}\n", "forbidden"),
            ]:
                with self.subTest(case=name):
                    sub = create_baseline_clone(base / f"case-{name}")
                    populate_monorepo_sample(sub)
                    write_utf8_lf(sub / rel, content)
                    run_git(sub, "add", "-f", rel)
                    stage_all_candidate_files(sub)
                    out = run_py(sub, "scripts/build_source_map.py", "--dry-run")
                    self.assertNotEqual(out.returncode, 0, out.stdout)
                    self.assertIn(expected_msg, out.stdout)

            # 3. Unstaged drift from Git index
            repo_drift = create_baseline_clone(base / "case-drift")
            populate_monorepo_sample(repo_drift)
            stage_all_candidate_files(repo_drift)
            write_utf8_lf(repo_drift / "docs" / "monorepo-overview.md", "# Changed unstaged\n")
            drift_out = run_py(repo_drift, "scripts/build_source_map.py", "--dry-run")
            self.assertNotEqual(drift_out.returncode, 0)
            self.assertIn("out of sync", drift_out.stdout)

            # 4. Frozen historical release tampering
            repo_frozen = create_baseline_clone(base / "case-frozen")
            populate_monorepo_sample(repo_frozen)
            target = repo_frozen / "release" / "work-charter" / "v0.13.1-candidate.json"
            target.write_bytes(target.read_bytes() + b"\n")
            stage_all_candidate_files(repo_frozen)
            frozen_out = run_py(repo_frozen, "scripts/build_source_map.py", "--dry-run")
            self.assertNotEqual(frozen_out.returncode, 0)
            self.assertIn("frozen historical release file was modified", frozen_out.stdout)

            # 5. Spoofed release_state and spoofed local stable tag
            repo_spoof = create_baseline_clone(base / "case-spoof")
            populate_monorepo_sample(repo_spoof)
            stage_all_candidate_files(repo_spoof)
            self.assertEqual(run_py(repo_spoof, "scripts/build_source_map.py").returncode, 0)
            dev_path = repo_spoof / "release" / "skills-development.json"
            dev_data = json.loads(dev_path.read_text(encoding="utf-8"))
            dev_data["skills"]["work-charter"]["release_state"] = "MATCHES_FROZEN_STABLE"
            dev_data["skills"]["work-charter"]["approval_state"] = "MATCHES_FROZEN_STABLE"
            dev_data["skills"]["work-charter"]["publication"] = "MATCHES_STABLE_REF"
            write_utf8_lf(dev_path, json.dumps(dev_data, indent=2, sort_keys=True) + "\n")
            spoof_out = run_py(repo_spoof, "scripts/check_skill_packages.py")
            self.assertNotEqual(spoof_out.returncode, 0)
            self.assertIn("UNPUBLISHED_DEVELOPMENT_CANDIDATE", spoof_out.stdout)

            # Restore valid dev catalog and forge the local stable Git tag
            self.assertEqual(run_py(repo_spoof, "scripts/build_source_map.py").returncode, 0)
            run_git(repo_spoof, "tag", "-f", "work-charter-v0.13.1", "6a094837dde4276c4affade135fee5c433c672f7")
            tag_out = run_py(repo_spoof, "scripts/check_skill_packages.py", "--verify-stable-history")
            self.assertNotEqual(tag_out.returncode, 0)
            self.assertIn("stable tag work-charter-v0.13.1 points to", tag_out.stdout)
            stage_all_candidate_files(repo_spoof)
            integrated = run_py(repo_spoof, "scripts/check_repository.py", "--json", "--index", "--verify-stable-history")
            self.assertEqual(integrated.returncode, 1)
            self.assertIn("stable tag work-charter-v0.13.1 points to", integrated.stdout)

            # 6. Orphan reference in work-charter & missing historical eval case
            repo_ref = create_baseline_clone(base / "case-orphan")
            populate_monorepo_sample(repo_ref)
            write_utf8_lf(repo_ref / "skills" / "work-charter" / "references" / "orphan.md", "# Orphan\n")
            stage_all_candidate_files(repo_ref)
            self.assertEqual(run_py(repo_ref, "scripts/build_source_map.py").returncode, 0)
            stage_all_candidate_files(repo_ref)
            ref_out = run_py(repo_ref, "scripts/check_repository.py", "--json")
            self.assertNotEqual(ref_out.returncode, 0)
            self.assertIn("reference has no reachable entry", ref_out.stdout)

    def test_installers_preserve_frozen_releases_and_support_explicit_development_candidates(self):
        with tempfile.TemporaryDirectory(prefix="monorepo-install-") as temp:
            base = Path(temp).resolve(strict=True)
            repo = create_baseline_clone(base / "src")
            populate_monorepo_sample(repo)
            stage_all_candidate_files(repo)
            build_out = run_py(repo, "scripts/build_source_map.py")
            self.assertEqual(build_out.returncode, 0, build_out.stdout + build_out.stderr)
            dev_catalog = json.loads((repo / "release" / "skills-development.json").read_text(encoding="utf-8"))
            wc_dev_tree = dev_catalog["skills"]["work-charter"]["tree"]
            ps_dev_tree = dev_catalog["skills"]["use-powershell-safely"]["tree"]

            # Installing diverged working tree under frozen stable labels must fail closed
            wc_spoof = run_py(
                repo,
                "scripts/manage_install.py",
                "install",
                "--source",
                str(repo),
                "--destination",
                str(base / "dest" / "work-charter-spoof"),
                "--expected-version",
                "0.13.1",
                "--trusted-target-package-tree",
                "6cab22c47c37d399e9aa7162365d41e86f3b2443",
            )
            self.assertNotEqual(wc_spoof.returncode, 0)
            self.assertIn("package", wc_spoof.stdout)

            ps_spoof = run_py(
                repo,
                "scripts/use-powershell-safely/manage_install.py",
                "install",
                "--source",
                str(repo),
                "--destination",
                str(base / "dest" / "ps-spoof"),
                "--expected-version",
                "0.3.7",
                "--trusted-target-package-tree",
                "30a33221ee2da12dbb9e51867e8edb037e64db57",
            )
            self.assertNotEqual(ps_spoof.returncode, 0)
            self.assertIn("package tree mismatch", ps_spoof.stdout)

            # Explicit development install + status + uninstall for work-charter
            tx_root = base / "tx-root"
            tx_root.mkdir()
            wc_dest = base / "managed" / "work-charter"
            wc_install = run_py(
                repo,
                "scripts/manage_install.py",
                "install",
                "--source",
                str(repo),
                "--destination",
                str(wc_dest),
                "--expected-version",
                "development",
                "--trusted-target-package-tree",
                wc_dev_tree,
                "--transaction-root",
                str(tx_root),
                "--apply",
            )
            self.assertEqual(wc_install.returncode, 0, wc_install.stdout + wc_install.stderr)
            wc_install_data = json.loads(wc_install.stdout)
            self.assertEqual(wc_install_data["result"], "MANAGED")
            self.assertEqual(wc_install_data["version"], "development")
            self.assertEqual(wc_install_data["release_state"], "UNPUBLISHED_DEVELOPMENT_CANDIDATE")

            wc_status = run_py(
                repo,
                "scripts/manage_install.py",
                "status",
                "--destination",
                str(wc_dest),
                "--trusted-current-package-tree",
                wc_dev_tree,
            )
            self.assertEqual(wc_status.returncode, 0, wc_status.stdout)
            self.assertEqual(json.loads(wc_status.stdout)["state"], "MANAGED")

            wc_uninstall = run_py(
                repo,
                "scripts/manage_install.py",
                "uninstall",
                "--destination",
                str(wc_dest),
                "--trusted-current-package-tree",
                wc_dev_tree,
                "--transaction-root",
                str(tx_root),
                "--apply",
            )
            self.assertEqual(wc_uninstall.returncode, 0, wc_uninstall.stdout)
            self.assertEqual(json.loads(wc_uninstall.stdout)["result"], "ABSENT")

            # Explicit development install + status + uninstall for use-powershell-safely
            ps_dest = base / "managed" / "use-powershell-safely"
            ps_install = run_py(
                repo,
                "scripts/use-powershell-safely/manage_install.py",
                "install",
                "--source",
                str(repo),
                "--destination",
                str(ps_dest),
                "--expected-version",
                "development",
                "--trusted-target-package-tree",
                ps_dev_tree,
                "--apply",
            )
            self.assertEqual(ps_install.returncode, 0, ps_install.stdout + ps_install.stderr)
            ps_install_data = json.loads(ps_install.stdout)
            self.assertEqual(ps_install_data["result"], "MANAGED")
            self.assertEqual(ps_install_data["release_state"], "UNPUBLISHED_DEVELOPMENT_CANDIDATE")

            ps_uninstall = run_py(
                repo,
                "scripts/use-powershell-safely/manage_install.py",
                "uninstall",
                "--destination",
                str(ps_dest),
                "--trusted-current-package-tree",
                ps_dev_tree,
                "--apply",
            )
            self.assertEqual(ps_uninstall.returncode, 0, ps_uninstall.stdout)
            self.assertEqual(json.loads(ps_uninstall.stdout)["result"], "ABSENT")

            # Both installers' self-tests pass on the diverged monorepo (using frozen tags + dev check)
            ps_self = run_py(repo, "scripts/use-powershell-safely/manage_install.py", "self-test", "--source", str(repo))
            self.assertEqual(ps_self.returncode, 0, ps_self.stdout + ps_self.stderr)
            ps_self_data = json.loads(ps_self.stdout)
            self.assertEqual(ps_self_data["result"], "PASS")
            self.assertEqual(ps_self_data["frozen_source_origin"], "git-tag:use-powershell-safely-v0.3.7")
            self.assertEqual(ps_self_data["development_candidate_self_test"], "PASS")

            wc_self = run_py(repo, "scripts/manage_install.py", "self-test", "--source", str(repo))
            self.assertEqual(wc_self.returncode, 0, wc_self.stdout + wc_self.stderr)
            wc_self_data = json.loads(wc_self.stdout)
            self.assertEqual(wc_self_data["result"], "PASS")
            self.assertEqual(wc_self_data["frozen_source_origin"], "git-tag:work-charter-v0.13.1")
            self.assertEqual(wc_self_data["development_candidate_self_test"], "PASS")


if __name__ == "__main__":
    unittest.main()
