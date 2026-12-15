"""Exercise package contents and error cases without publishing or touching host state."""
import copy
import io
import json
from pathlib import Path
import re
import tempfile
import tomllib
import unittest
from zipfile import ZipFile

import release_set as rs

SERIES_NAME = re.compile(r"suite-v(\d+)\.(\d+)\.(\d+)\.toml", re.ASCII)


def latest_series_version(root: Path) -> str:
    candidates = []
    for path in (root / "release" / "series").glob("suite-v*.toml"):
        match = SERIES_NAME.fullmatch(path.name)
        if match:
            version = ".".join(match.groups())
            candidates.append((tuple(int(part) for part in match.groups()), version))
    if not candidates:
        raise ValueError("No suite release series descriptors found")
    candidates.sort()
    return candidates[-1][1]


class ReleaseSetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = rs.ROOT
        cls.version = latest_series_version(root)
        series_rel = f"release/series/suite-v{cls.version}.toml"
        names = ["LICENSE", series_rel, "release/skills-development.json"]
        cls.files = {name: (root / name).read_bytes() for name in names}
        cls.plan = tomllib.loads(cls.files[series_rel].decode())
        for base in ["skills", "docs/skills"]:
            for item in (root / base).rglob("*"):
                if item.is_file():
                    cls.files[item.relative_to(root).as_posix()] = item.read_bytes()
        cls.commit = "a" * 40

    def build(self, files=None, version=None):
        return rs.build(files or self.files, version or self.version, self.commit)

    def test_two_levels_and_exact_skill_payloads(self):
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

    def test_missing_files(self):
        for key in ("LICENSE", "skills/feishu-bot-messaging/SKILL.md",
                    "docs/skills/project-reassessment/README.zh-CN.md"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.build({k: v for k, v in self.files.items() if k != key})

    def test_drift_even_when_development_digest_is_refreshed(self):
        files = copy.copy(self.files)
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


if __name__ == "__main__":
    unittest.main()
