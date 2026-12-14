"""Exercise package contents and error cases without publishing or touching host state."""
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

import release_set as rs


class ReleaseSetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = rs.ROOT
        names = ["LICENSE", "release/series/suite-v0.1.0.toml", "release/skills-development.json"]
        cls.files = {name: (root / name).read_bytes() for name in names}
        for base in ["skills", "docs/skills"]:
            for item in (root / base).rglob("*"):
                if item.is_file():
                    cls.files[item.relative_to(root).as_posix()] = item.read_bytes()
        cls.commit = "a" * 40

    def build(self, files=None):
        return rs.build(files or self.files, "0.1.0", self.commit)

    def test_two_levels_and_exact_skill_payloads(self):
        assets = self.build()
        rows = json.loads(assets["release-set.json"])["releases"]
        self.assertEqual(len(rows), 8)
        self.assertEqual([r["tag"] for r in rows if r["latest"]], ["suite-v0.1.0"])
        self.assertIn("feishu-bot-messaging-v0.1.0.zip", assets)
        self.assertFalse(any(name.startswith(("gpt-6-2-sol-guidance-", "harness-ops-")) for name in assets))
        for row in rows:
            data = assets[row["asset"]]
            self.assertEqual(rs.sha(data), row["sha256"])
            with ZipFile(io.BytesIO(data)) as archive:
                if row["latest"]:
                    expected = {"eddiez-multi-harness-kit-0.1.0/" + k: v for k, v in self.files.items()}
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
            (out / "suite-v0.1.0.zip").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                rs.verify(out, first)


if __name__ == "__main__":
    unittest.main()
