"""Build or verify a local release set from an exact, clean Git commit. No network writes."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from zipfile import ZipFile, ZipInfo

from check_repository import git_index_output, is_safe_repo_path, is_forbidden_manifest_path
from check_skill_packages import OWN_SKILL_SLUGS
from manage_install import candidate_package_digest

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.compile(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)", re.ASCII)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return git_index_output(ROOT, list(args))


def read_snapshot(commit):
    require(re.fullmatch(r"[0-9a-f]{40}", commit), "Supply the full commit ID")
    require(git("rev-parse", "HEAD").decode().strip() == commit, "Checkout differs from requested commit")
    require(not git("status", "--porcelain", "--untracked-files=all"), "Commit the intended files first")
    for command in (["build_source_map.py", "--check"],
                    ["check_repository.py", "--json", "--index", "--verify-stable-history"],
                    ["check_source_contract.py", "--json"]):
        subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / command[0]), *command[1:]],
                       cwd=ROOT, check=True, stdout=subprocess.PIPE)

    content = {}
    with tarfile.open(fileobj=io.BytesIO(git("archive", "--format=tar", commit))) as archive:
        for entry in archive:
            if entry.isdir():
                continue
            name = entry.name
            require(entry.isfile() and is_safe_repo_path(name) and not is_forbidden_manifest_path(name)
                    and name not in content, f"Unexpected entry {name}")
            content[name] = archive.extractfile(entry).read()
    # Even local export-ignore and export-subst attributes must not change the artifact.
    paths = git("ls-tree", "-r", "-z", commit).rstrip(b"\0").split(b"\0")
    require(len(content) == len(paths), "Git archive omitted files")
    for line in paths:
        meta, path = line.split(b"\t", 1)
        mode, kind, oid = meta.split()
        data = content[path.decode()]
        require(mode in (b"100644", b"100755") and kind == b"blob" and
                hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest().encode() == oid,
                f"Git blob mismatch for {path!r}")
    require(git("rev-parse", "HEAD").decode().strip() == commit, "Checkout changed during verification")
    return content


def load_plan(files, version):
    require(VERSION.fullmatch(version), "Expected a numeric suite version")
    plan = tomllib.loads(files[f"release/series/suite-v{version}.toml"].decode())
    catalog = json.loads(files["release/skills-development.json"])["skills"]
    require(plan["schema"] == 1 and plan["suite"] == version, "Wrong release series")
    require(set(plan["skills"]) == set(catalog) == OWN_SKILL_SLUGS, "Incomplete or unknown Skill set")
    for slug, spec in plan["skills"].items():
        require(spec["version"] == "" or VERSION.fullmatch(spec["version"]), f"Invalid version for {slug}")
        prefix = f"skills/{slug}/"
        actual = {k[len(prefix):]: sha(v) for k, v in files.items() if k.startswith(prefix)}
        require(actual == catalog[slug]["files"] and "SKILL.md" in actual, f"Inventory drift for {slug}")
        require(candidate_package_digest(actual) == spec["sha256"] == catalog[slug]["package_sha256"],
                f"Unreviewed package change for {slug}")
        for guide in ("README.md", "README.zh-CN.md"):
            require(files.get(f"docs/skills/{slug}/{guide}"), f"Missing {guide} for {slug}")
    require(files.get("LICENSE"), "Missing license")
    return plan


def pack(entries):
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as out:
        for name, data in sorted(entries.items()):
            entry = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            out.writestr(entry, data)
    with ZipFile(buffer) as check:
        require(check.namelist() == sorted(entries) and check.testzip() is None, "Archive inventory mismatch")
        for name, data in entries.items():
            require(check.read(name) == data, f"Archive mismatch at {name}")
    return buffer.getvalue()


def build(files, version, commit):
    plan = load_plan(files, version)
    suite = f"suite-v{version}"
    assets, records = {}, []
    for slug, spec in [("", plan), *sorted(plan["skills"].items())]:
        if slug and not spec["version"]:
            continue
        tag = f"{slug}-v{spec['version']}" if slug else suite
        title = f"{spec['name']} v{spec['version']}" if slug else f"Eddiez Multi-Harness Kit v{version}"
        if slug:
            prefix = f"skills/{slug}/"
            entries = {key.removeprefix("skills/"): data for key, data in files.items() if key.startswith(prefix)}
            entries["LICENSE"] = files["LICENSE"]
            path = f"docs/skills/{slug}/"
            usage = f"Install the complete `{slug}/` directory or use `skills/{slug}` at this tag."
        else:
            entries = {f"eddiez-multi-harness-kit-{version}/{key}": value for key, value in files.items()}
            path = ""
            usage = "Read the setup guide and preview each target before applying changes."
        data = pack(entries)
        filename = tag + ".zip"
        assets[filename] = data
        link = f"https://github.com/eddiez529/eddiez-multi-harness-kit/blob/{commit}/{path}"
        notes = (f"# {title}\n\n{spec['summary']}\n\n{spec['summary_zh']}\n\n{usage}\n\n"
                 f"[English]({link}README.md) · [简体中文]({link}README.zh-CN.md)\n\n"
                 f"Commit `{commit}`  \nSHA-256 of `{filename}` is `{sha(data)}`.\n")
        assets[tag + ".md"] = notes.encode()
        records.append(dict(tag=tag, title=title, latest=not slug, asset=filename,
                            sha256=sha(data), files=len(entries), notes=tag + ".md"))
    index = dict(schema=1, commit=commit, suite=suite, releases=records)
    assets["release-set.json"] = (json.dumps(index, indent=2, ensure_ascii=False) + "\n").encode()
    assets["SHA256SUMS"] = "".join(f"{sha(data)}  {path}\n" for path, data in sorted(assets.items())).encode()
    return assets


def verify(folder, assets):
    require(not folder.is_symlink() and not folder.is_junction(), "Choose a physical output directory")
    require({f.name for f in folder.iterdir()} == set(assets), "Unexpected or missing output")
    for name, expected in assets.items():
        file = folder / name
        require(not file.is_symlink() and file.is_file() and file.read_bytes() == expected,
                f"Output drift for {name}")


def write_new(folder, assets):
    require(folder.is_absolute() and not folder.resolve().is_relative_to(ROOT),
            "Output must be an absolute path outside the checkout")
    require(not folder.exists() and not folder.is_symlink(), "Choose a new output directory")
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        staged = Path(tmp) / "candidate"
        staged.mkdir()
        for name, data in assets.items():
            (staged / name).write_bytes(data)
        verify(staged, assets)
        staged.rename(folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", required=True)
    parser.add_argument("--commit", required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path)
    action.add_argument("--verify", type=Path)
    args = parser.parse_args()
    try:
        assets = build(read_snapshot(args.commit), args.suite, args.commit)
        if args.output:
            write_new(args.output, assets)
        else:
            verify(args.verify, assets)
    except (OSError, KeyError, ValueError, TypeError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    print(json.dumps({"commit": args.commit, "archives": sum(f.endswith(".zip") for f in assets),
                      "status": "verified" if args.verify else "built", "published": False}))


if __name__ == "__main__":
    main()
