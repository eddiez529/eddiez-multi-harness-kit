"""Exercise package contents and error cases without publishing or touching host state."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import tempfile
import tomllib
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import release_set as rs
from sync_layers import COMPOSER_PATH

CATALOG = "release/skills-development.json"
FIRST = "1.0.0"
PRIOR = "a" * 40
TARGET = "b" * 40
DOCS = "manage-project-docs"
CHANGED = {DOCS, "project-reassessment", "work-charter-t3"}


def fixture_plan(files, selected):
    """Only the in-memory fixture gets a test number, never a working-tree release file."""
    rows = ['schema = 1', f'suite = "{FIRST}"', 'summary = "Test"', 'summary_zh = "测试"']
    for slug, entry in json.loads(files[CATALOG])["skills"].items():
        rows += [f"[skills.{slug}]", f'name = "{slug}"', f'sha256 = "{entry["package_sha256"]}"',
                 f'version = "{FIRST if slug in selected else ""}"']
        if slug in selected:
            rows += ['summary = "Test"', 'summary_zh = "测试"']
    files[f"release/series/suite-v{FIRST}.toml"] = "\n".join(rows).encode()


def synthetic_files(changed=()):
    files = {"LICENSE": b"test"}
    entries = {}
    for slug in sorted(rs.LEGACY_SKILLS):
        contents = b"new" if slug in changed else b"old"
        paths = {"SKILL.md": rs.sha(contents)}
        files[f"skills/{slug}/SKILL.md"] = contents
        for guide in ("README.md", "README.zh-CN.md"):
            files[f"docs/skills/{slug}/{guide}"] = b"guide"
        entries[slug] = dict(files=paths, package_sha256=rs.candidate_package_digest(paths))
    files[CATALOG] = json.dumps({"skills": entries}).encode()
    return files


def published(assets):
    index = json.loads(assets["release-set.json"])
    tags, releases = {}, {}
    for record in index["releases"]:
        tag = record["tag"]
        names = [record["asset"]]
        if record["latest"]:
            names += ["release-set.json", "SHA256SUMS"]
        tags[tag] = index["commit"]
        releases[tag] = dict(tag_name=tag, draft=False, prerelease=False, assets=[
            dict(name=name, state="uploaded", size=len(assets[name]), digest="sha256:" + rs.sha(assets[name]))
            for name in names])
    return tags, releases


class ReleaseSetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = rs.ROOT
        cls.version = FIRST
        cls.files = {name: (root / name).read_bytes() for name in ("LICENSE", CATALOG)}
        for base in ["skills", "docs/skills"]:
            for item in (root / base).rglob("*"):
                if item.is_file():
                    cls.files[item.relative_to(root).as_posix()] = item.read_bytes()
        for name in ("README.md", "README.zh-CN.md", "docs/commands.md", "docs/MULTI-HARNESS.md", COMPOSER_PATH):
            cls.files[name] = (root / name).read_bytes()
        fixture_plan(cls.files, set())
        path = f"release/series/suite-v{FIRST}.toml"
        cls.files[path] = cls.files[path].replace(b"schema = 1", b"schema = 2") + (
            f'\n[public_docs]\ntargets = ["docs/commands.md", "{COMPOSER_PATH}"]\n'.encode() +
            b"".join(f'{p} = "unchanged"\n{p}_reason = "test fixture"\n'.encode() for p in rs.DOC_PAGES))
        cls.plan = rs.load_plan(cls.files, FIRST)
        cls.commit = TARGET

    def build(self, files=None, version=None):
        return rs.build(files or self.files, version or self.version, self.commit)

    def test_suite_only_exact_payload(self):
        assets = self.build()
        rows = json.loads(assets["release-set.json"])["releases"]
        versioned = {slug: spec["version"] for slug, spec in self.plan["skills"].items() if spec["version"]}
        suite_only = {slug for slug, spec in self.plan["skills"].items() if not spec["version"]}
        self.assertEqual(len(rows), 1 + len(versioned))
        self.assertEqual([r["tag"] for r in rows if r["latest"]], [f"suite-v{self.version}"])
        for slug, ver in versioned.items():
            self.assertIn(f"{slug}-v{ver}.zip", assets)
        for slug in suite_only:
            self.assertFalse(any(name.startswith(f"{slug}-v") for name in assets))
        for row in rows:
            data = assets[row["asset"]]
            self.assertEqual(rs.sha(data), row["sha256"])
            with ZipFile(io.BytesIO(data)) as archive:
                if row["latest"]:
                    expected = {f"eddiez-multi-harness-kit-{self.version}/" + k: v for k, v in self.files.items()}
                else:
                    slug = row["tag"].rsplit("-v", 1)[0]
                    expected = {k[len("skills/"):]: v for k, v in self.files.items()
                                if k.startswith("skills/" + slug + "/")}
                    expected["LICENSE"] = self.files["LICENSE"]
                self.assertEqual(sorted(expected), archive.namelist())
                for key, value in expected.items():
                    self.assertEqual(archive.read(key), value)


    def test_composer_is_included_only_as_an_optional_suite_file(self):
        self.assertEqual(COMPOSER_PATH, "optional/skills/mh-help/SKILL.md")
        self.assertNotIn("mh-help", self.plan["skills"])
        assets = self.build()
        self.assertEqual([n for n in assets if n.endswith(".zip")], [f"suite-v{FIRST}.zip"])
        with ZipFile(io.BytesIO(assets[f"suite-v{FIRST}.zip"])) as archive:
            expected = f"eddiez-multi-harness-kit-{FIRST}/{COMPOSER_PATH}"
            self.assertEqual([n for n in archive.namelist() if "/mh-help/" in n], [expected])
            self.assertEqual(archive.read(expected), (rs.ROOT / COMPOSER_PATH).read_bytes())
        files = self.files.copy()
        del files[COMPOSER_PATH]
        with self.assertRaisesRegex(ValueError, "Missing public target"):
            self.build(files)

    def test_current_plan_requires_document_decisions_and_exact_targets(self):
        plan = self.plan
        docs = plan["public_docs"]
        for patch_set in ({"profile": "unverified"}, {"readme_reason": " "},
                          {"targets": []}, {"targets": ["README.md#unknown-anchor"]}):
            with self.assertRaises(ValueError):
                rs.check_documents(self.files, {**plan, "public_docs": {**docs, **patch_set}})

    def test_two_suite_batches_after_independent_releases(self):
        first = synthetic_files()
        fixture_plan(first, rs.STANDALONE)
        tags, releases = published(rs.build(first, FIRST, PRIOR))
        trees = {PRIOR: first}
        def history(*args):
            if args[0] == "show":
                oid, path = args[1].split(":")
                return trees[oid][path]
            return b""

        latest = {k: v for k, v in self.files.items() if not k.startswith("release/series/")}
        with patch.object(rs, "git", side_effect=history), patch.object(rs, "read_tree", side_effect=trees.__getitem__):
            for number, oid in enumerate(("c" * 40, TARGET)):
                base = rs.baseline(oid, tags, releases)
                if number:
                    latest = {**latest, "LICENSE": b"new license"}
                comparison = rs.compute_plan(latest, base)
                self.assertEqual(comparison["schema"], 2)
                self.assertEqual(comparison["changed"], [])
                if number:
                    self.assertEqual(comparison["license_changed"], ["suite"])
                text = rs.draft(latest, comparison, base["previous"])
                self.assertIn('profile = "unverified"', text)
                self.assertIn("docs/MULTI-HARNESS.md", tomllib.loads(text)["public_docs"]["targets"])
                self.assertIn(COMPOSER_PATH, tomllib.loads(text)["public_docs"]["targets"])
                text = (text.replace('summary = ""', 'summary = "Release"')
                        .replace('summary_zh = ""', 'summary_zh = "更新"')
                        .replace('"unverified"', '"updated"').replace('_reason = ""', '_reason = "covered"'))
                plan = tomllib.loads(text)
                version = plan["suite"]
                latest = {**latest, f"release/series/suite-v{version}.toml": text.encode()}
                rs.check_plan(plan, comparison, tags)
                current_tags, current_releases = published(rs.build(latest, version, oid))
                self.assertEqual(set(current_tags), {f"suite-v{version}"})
                trees[oid] = latest
                tags.update(current_tags)
                releases.update(current_releases)
            self.assertFalse(rs.compute_plan(latest, rs.baseline(TARGET, tags, releases))["suite_changed"])
            promised = f"{DOCS}-v{FIRST}"
            with self.assertRaisesRegex(ValueError, "MISSING"):
                rs.baseline(TARGET, {k:v for k,v in tags.items() if k != promised},
                            {k:v for k,v in releases.items() if k != promised})
            releases[promised]["assets"] = []
            with self.assertRaisesRegex(ValueError, promised):
                rs.baseline(TARGET, tags, releases)

    def test_missing_files(self):
        for key in ("LICENSE", "skills/feishu-bot-messaging/SKILL.md",
                    "docs/skills/work-charter-t3/README.zh-CN.md"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.build({k: v for k, v in self.files.items() if k != key})

    def test_empty_guide_or_license(self):
        for key in ("LICENSE", "docs/skills/work-charter-t3/README.md", "docs/skills/work-charter-t3/README.zh-CN.md"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "Missing"):
                self.build({**self.files, key: b"  \n"})

    def test_drift_even_when_development_digest_is_refreshed(self):
        files = dict(self.files)
        key = "skills/feishu-bot-messaging/SKILL.md"
        files[key] += b"\n"
        catalog = json.loads(files["release/skills-development.json"])
        spec = catalog["skills"]["feishu-bot-messaging"]
        spec["files"]["SKILL.md"] = rs.sha(files[key])
        spec["package_sha256"] = rs.candidate_package_digest(spec["files"])
        files["release/skills-development.json"] = json.dumps(catalog).encode()
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            self.build(files)

    def test_reproducibility_and_tamper_detection(self):
        first = self.build()
        second = self.build(dict(reversed(list(self.files.items()))))
        self.assertEqual(first, second)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "review"
            rs.write_new(out, first)
            rs.verify(out, second)
            with self.assertRaises(ValueError):
                rs.write_new(out, first)
            (out / f"suite-v{self.version}.zip").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                rs.verify(out, first)


class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.previous = synthetic_files()
        fixture_plan(self.previous, rs.STANDALONE)
        self.tags, self.releases = published(rs.build(self.previous, FIRST, PRIOR))
        self.files = synthetic_files(CHANGED)
        self.base = self.baseline()
        self.comparison = rs.compute_plan(self.files, self.base)

    def baseline(self):
        with patch.object(rs, "git", return_value=b""), patch.object(rs, "read_tree", return_value=self.previous):
            return rs.baseline(TARGET, self.tags, self.releases)

    def candidate(self, files=None):
        files = dict(files if files is not None else self.files)
        preview = rs.compute_plan(files, self.base)
        text = rs.draft(files, preview, self.previous)
        text = text.replace('summary = ""', 'summary = "Change"').replace('summary_zh = ""', 'summary_zh = "修改"')
        version = tomllib.loads(text)["suite"]
        files[f"release/series/suite-v{version}.toml"] = text.encode()
        return files, version

    def test_cumulative_changes_and_missing_middle_changes(self):
        files, version = self.candidate()
        plan = rs.load_plan(files, version)
        self.assertEqual(self.comparison["changed"], sorted(CHANGED))
        rs.check_plan(plan, self.comparison, self.tags)
        for slug in CHANGED - {DOCS}:
            plan["skills"][slug]["version"] = ""
        with self.assertRaisesRegex(ValueError, "Missing independent.*project-reassessment.*work-charter-t3"):
            rs.check_plan(plan, self.comparison, self.tags)

    def test_unpublished_intermediate_target_is_not_a_baseline(self):
        files, version = self.candidate()
        next_files = synthetic_files(CHANGED | {"work-charter"})
        target = f"release/series/suite-v{version}.toml"
        next_files[target] = files[target]
        state = rs.compute_plan(next_files, self.base)
        self.assertEqual(set(state["changed"]), CHANGED | {"work-charter"})
        self.assertNotEqual(rs.suggestions(next_files, state)["suite"], version)
        with self.assertRaisesRegex(ValueError, "Unreviewed package"):
            rs.load_plan(next_files, version)

    def test_zero_changes_and_restored_content(self):
        files = dict(self.previous)
        files["release/series/suite-v1.9.0.toml"] = b"unrelated"
        files["provenance/source-map.json"] = b"refreshed"
        state = rs.compute_plan(files, self.base)
        self.assertEqual(state["changed"], [])
        self.assertFalse(state["suite_changed"])
        self.assertEqual(rs.suggestions(files, state), {})
        for changes in ((), {DOCS}, CHANGED, ()):
            state = rs.compute_plan(synthetic_files(changes), self.base)
            self.assertEqual(state["changed"], sorted(changes))

    def test_guide_and_suite_only_changes(self):
        for files in (synthetic_files(rs.SUITE_ONLY), {**synthetic_files(), "docs/skills/x.md": b"guide"}):
            files, version = self.candidate(files)
            preview = rs.compute_plan(files, self.base)
            self.assertEqual(preview["changed"], [])
            rs.check_plan(rs.load_plan(files, version), preview, self.tags)
            self.assertEqual(len(published(rs.build(files, version, TARGET))[0]), 1)

    def test_root_license_impact_separate_from_skill_digests(self):
        files = {**synthetic_files(), "LICENSE": b"updated"}
        preview = rs.compute_plan(files, self.base)
        self.assertEqual(preview["changed"], [])
        self.assertEqual(set(preview["license_changed"]), rs.STANDALONE)
        self.assertIn("LICENSE", rs.draft(files, preview, self.previous))

    def test_classification_and_empty_release_notes(self):
        for extra in rs.SUITE_ONLY:
            files = synthetic_files()
            fixture_plan(files, {extra})
            with self.assertRaisesRegex(ValueError, "Suite-only"):
                rs.load_plan(files, FIRST)
        with patch.object(rs, "SUITE_ONLY", rs.SUITE_ONLY | {DOCS}):
            with self.assertRaisesRegex(ValueError, "Classify"):
                rs.inventory(self.files, legacy=True)
        for key in (b'summary = "Test"', 'summary_zh = "测试"'.encode()):
            path = f"release/series/suite-v{FIRST}.toml"
            document = self.previous[path].replace(key, key.split(b'=')[0] + b'= "  "')
            with self.assertRaisesRegex(ValueError, "Missing summary"):
                rs.load_plan({**self.previous, path: document}, FIRST)

    def test_changed_baseline_unchanged_version_and_collision(self):
        files, version = self.candidate()
        for defect in ("baseline", "redundant", "rollback", "collision"):
            plan = rs.load_plan(files, version)
            tags = dict(self.tags)
            if defect == "baseline":
                plan["baseline"].popitem()
            elif defect == "redundant":
                plan["skills"]["work-charter"]["version"] = "2.0.0"
            elif defect == "rollback":
                plan["skills"][DOCS]["version"] = "0.9.0"
            else:
                tags[f"suite-v{version}"] = "c" * 40
            with self.subTest(defect=defect), self.assertRaises(ValueError):
                rs.check_plan(plan, self.comparison, tags)

    def test_exact_tags_and_numeric_order(self):
        tags = {f"work-charter-v{v}": PRIOR for v in ("1.9.0", "1.10.0", "1.12.0-rc", "2.0.00")}
        tags.update({"work-charter-t3-v9.9.9": PRIOR, "v3.0.0": PRIOR})
        self.assertEqual(rs.latest_tags(tags, None)["work-charter"], "work-charter-v1.10.0")

    def test_missing_tag_release_or_asset_cannot_become_baseline(self):
        name = f"{DOCS}-v{FIRST}"
        for problem in ("tag", "release", "asset", "draft", "both"):
            tags, releases = published(rs.build(self.previous, FIRST, PRIOR))
            if problem in ("tag", "both"):
                del tags[name]
            if problem in ("release", "both"):
                del releases[name]
            if problem == "asset":
                releases[name]["assets"] = []
            if problem == "draft":
                releases[name]["draft"] = True
            with self.subTest(problem=problem), patch.object(rs, "git", return_value=b""), \
                    patch.object(rs, "read_tree", return_value=self.previous), self.assertRaises(ValueError):
                rs.baseline(TARGET, tags, releases)

    def test_missing_independent_release_behind_a_later_docs_only_suite(self):
        # First a package update, then a guide-only suite. The previous package
        # tag is still present even if the newer tag and release both disappear.
        middle, version = self.candidate(synthetic_files({DOCS}))
        mid = "c" * 40
        tags, releases = published(rs.build(middle, version, mid))
        self.tags.update(tags)
        self.releases.update(releases)
        latest = {**middle, "README.md": b"guide update"}
        name = f"suite-v{version}"
        middle_plan = tomllib.loads(middle[f"release/series/{name}.toml"].decode())
        updated = f"{DOCS}-v{middle_plan['skills'][DOCS]['version']}"
        base = {**self.base, "previous": middle, "tags": {
            k: v for k, v in self.tags.items() if k not in {f"suite-v{FIRST}", f"{DOCS}-v{FIRST}"}}}
        base["packages"] = {**base["packages"], DOCS: middle_plan["skills"][DOCS]["sha256"]}
        text = rs.draft(latest, rs.compute_plan(latest, base), middle)
        text = text.replace('summary = ""', 'summary = "Guide"').replace('summary_zh = ""', 'summary_zh = "指南"')
        last = tomllib.loads(text)["suite"]
        latest[f"release/series/suite-v{last}.toml"] = text.encode()
        tags, releases = published(rs.build(latest, last, TARGET))
        self.assertEqual(len(tags), 1)
        self.tags.update(tags)
        self.releases.update(releases)
        trees = {PRIOR: self.previous, mid: middle, TARGET: latest}

        def history(*args):
            if args[0] == "show":
                oid, path = args[1].split(":")
                return trees[oid][path]
            return b""

        with patch.object(rs, "git", side_effect=history), patch.object(rs, "read_tree", side_effect=trees.__getitem__):
            complete = rs.baseline(TARGET, self.tags, self.releases)
            self.assertEqual(rs.compute_plan(latest, complete)["changed"], [])
            del self.tags[updated], self.releases[updated]
            self.assertIn(f"{DOCS}-v{FIRST}", self.tags)
            with self.assertRaisesRegex(ValueError, f"{updated}.*MISSING_TAG.*{name}"):
                rs.baseline(TARGET, self.tags, self.releases)

    def test_github_all_pages_and_missing_history(self):
        response = subprocess.CompletedProcess([], 0, stdout=json.dumps([[{}] * 44, [{"name": "last"}]]))
        with patch.object(rs.subprocess, "run", return_value=response) as run:
            self.assertEqual(rs.github_pages("releases")[-1]["name"], "last")
            for word in ("GET", "--paginate", "--slurp"):
                self.assertIn(word, run.call_args.args[0])
        with self.assertRaisesRegex(ValueError, "all tag"):
            rs.github_history(dict(repository=rs.REPOSITORY, complete=False))

    def test_partial_publication_and_reverification(self):
        files, version = self.candidate()
        assets = rs.build(files, version, TARGET)
        tags, releases = published(assets)
        suite, first, second, third = tags
        releases[suite]["assets"] = [a for a in releases[suite]["assets"] if a["name"] != "release-set.json"]
        del releases[first]
        results = rs.reconcile(assets, tags, releases)
        self.assertEqual(results[suite]["missing"], ["release-set.json"])
        self.assertEqual(results[first]["status"], "MISSING_RELEASE")
        for tag in (second, third):
            self.assertEqual(results[tag]["status"], "COMPLETE")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "output"
            rs.write_new(folder, assets)
            with patch.object(rs, "history", side_effect=AssertionError("verify consulted mutable history")), \
                    patch.object(rs, "read_tree", return_value=files), patch.object(rs, "local_tags", return_value=tags), redirect_stdout(io.StringIO()), \
                    patch.object(rs.sys, "argv", ["rs", "--commit", TARGET, "--suite", version, "--verify", str(folder)]):
                self.assertEqual(rs.main(), 0)

    def test_wrong_commit_wrong_bytes_and_pending_draft(self):
        files, version = self.candidate()
        assets = rs.build(files, version, TARGET)
        tags, releases = published(assets)
        suite, first, second, third = tags
        releases[suite]["assets"][0]["digest"] = "sha256:" + "0" * 64
        tags[first] = PRIOR
        releases[second]["draft"] = True
        del tags[third], releases[third]
        results = rs.reconcile(assets, tags, releases)
        self.assertEqual([r["status"] for r in results.values()], ["CONFLICT", "CONFLICT", "DRAFT", "MISSING_TAG"])


if __name__ == "__main__":
    unittest.main()
