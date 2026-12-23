"""Plan, build, verify and reconcile releases. Only --remote queries GitHub, always read-only."""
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

from check_repository import SnapshotError, git_index_output, is_safe_repo_path, is_forbidden_manifest_path
from check_skill_packages import OWN_SKILL_SLUGS
from package_identity import candidate_package_digest

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "eddiez529/eddiez-multi-harness-kit"
STANDALONE = frozenset({
    "feishu-bot-messaging", "manage-project-docs", "project-reassessment",
    "retrospective-and-rules", "use-powershell-safely", "work-charter", "work-charter-t3",
})
SUITE_ONLY = frozenset({"harness-ops", "gpt-6-2-sol-guidance"})
# Historical classifications are immutable. New batches carry no per-Skill targets.
LEGACY_SKILLS = STANDALONE | SUITE_ONLY
DOC_PAGES = ("profile", "readme", "guides")
VERSION = re.compile(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)", re.ASCII)
COMMIT = re.compile(r"[0-9a-f]{40}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return git_index_output(ROOT, list(args))


def read_snapshot(commit):
    require(COMMIT.fullmatch(commit), "Supply the full commit ID")
    require(git("rev-parse", "HEAD").decode().strip() == commit, "Checkout differs from requested commit")
    require(not git("status", "--porcelain", "--untracked-files=all"), "Commit the intended files first")
    for command in (["sync_layers.py", "--check"], ["build_source_map.py", "--check"],
                    ["check_repository.py", "--json", "--index", "--verify-stable-history"],
                    ["check_source_contract.py", "--json"]):
        subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / command[0]), *command[1:]],
                       cwd=ROOT, check=True, stdout=subprocess.PIPE)

    content = read_tree(commit)
    require(git("rev-parse", "HEAD").decode().strip() == commit, "Checkout changed during verification")
    return content


def read_tree(commit):
    """Read immutable Git bytes, including for comparisons with previous releases."""
    require(COMMIT.fullmatch(commit), "Supply the full commit ID")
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
    return content


def inventory(files, *, legacy=False):
    """Day-to-day packaging checks have no dependency on a numbered release."""
    require(STANDALONE.isdisjoint(SUITE_ONLY) and (STANDALONE | SUITE_ONLY) == LEGACY_SKILLS,
            "Classify every first-party Skill exactly once")
    catalog = json.loads(files["release/skills-development.json"])["skills"]
    folders = {path.split("/")[1] for path in files if path.startswith("skills/")}
    expected = LEGACY_SKILLS if legacy else OWN_SKILL_SLUGS
    require(folders == set(catalog) == expected, "Incomplete or unknown Skill set")
    for slug in sorted(catalog):
        prefix = f"skills/{slug}/"
        actual = {k[len(prefix):]: sha(v) for k, v in files.items() if k.startswith(prefix)}
        require(actual == catalog[slug]["files"] and "SKILL.md" in actual, f"Inventory drift for {slug}")
        require(candidate_package_digest(actual) == catalog[slug]["package_sha256"],
                f"Package digest drift for {slug}")
        for guide in ("README.md", "README.zh-CN.md"):
            require(files.get(f"docs/skills/{slug}/{guide}", b"").strip(), f"Missing {guide} for {slug}")
    require(files.get("LICENSE", b"").strip(), "Missing license")
    return catalog


def check_documents(files, plan):
    docs = plan.get("public_docs", {})
    for page in DOC_PAGES:
        status = docs.get(page, "")
        require(isinstance(status, str) and status in {"updated", "unchanged", "deferred"}
                and isinstance(docs.get(page + "_reason"), str) and docs[page + "_reason"].strip(),
                f"Record the {page} decision and reason before publication")
    targets = docs.get("targets")
    require(isinstance(targets, list) and targets, "Declare the reviewed public targets")
    from sync_layers import anchors
    for link in [*targets, "README.md", "README.zh-CN.md", "docs/commands.md"]:
        name, _, fragment = link.partition("#")
        require(name.endswith(".md") and files.get(name, b"").strip(), f"Missing public target {name}")
        if fragment:
            require(list(anchors(files[name].decode("utf8"))).count(fragment) == 1,
                    f"Missing or ambiguous public anchor {link}")


def load_plan(files, version):
    require(VERSION.fullmatch(version), "Expected a numeric suite version")
    plan = tomllib.loads(files[f"release/series/suite-v{version}.toml"].decode())
    schema = plan["schema"]
    catalog = inventory(files, legacy=schema == 1)
    require(type(schema) is int and schema in {1, 2} and plan["suite"] == version, "Wrong release series")
    require(set(plan["skills"]) == set(catalog), "Incomplete or unknown Skill set")
    for slug, spec in plan["skills"].items():
        require(spec["sha256"] == catalog[slug]["package_sha256"], f"Unreviewed package change for {slug}")
        require(spec["version"] == "" or VERSION.fullmatch(spec["version"]), f"Invalid version for {slug}")
        require(not spec["version"] or (schema == 1 and slug in STANDALONE), f"Suite-only Skill has a version: {slug}")
        require(isinstance(spec.get("name"), str) and spec["name"].strip(), f"Missing name for {slug}")
    for name, spec in [("suite", plan), *plan["skills"].items()]:
        if name == "suite" or spec["version"]:
            for field in ("summary", "summary_zh"):
                require(isinstance(spec.get(field), str) and spec[field].strip(), f"Missing {field} for {name}")
    if schema == 2:
        check_documents(files, plan)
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


def standalone_entries(files, slug):
    entries = {k.removeprefix("skills/"): v for k, v in files.items() if k.startswith(f"skills/{slug}/")}
    entries["LICENSE"] = files["LICENSE"]
    return entries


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
            entries = standalone_entries(files, slug)
            path = f"docs/skills/{slug}/"
            usage = f"Install the complete `{slug}/` directory or use `skills/{slug}` at this tag."
        else:
            entries = {f"eddiez-multi-harness-kit-{version}/{key}": value for key, value in files.items()}
            path = ""
            usage = "Read the setup guide and preview each target before applying changes."
        data = pack(entries)
        filename = tag + ".zip"
        assets[filename] = data
        link = f"https://github.com/{REPOSITORY}/blob/{commit}/{path}"
        notes = (f"# {title}\n\n{spec['summary']}\n\n{spec['summary_zh']}\n\n{usage}\n\n"
                 f"[English]({link}README.md) · [简体中文]({link}README.zh-CN.md)\n\n"
                 f"Commit `{commit}`  \nSHA-256 of `{filename}` is `{sha(data)}`.\n")
        assets[tag + ".md"] = notes.encode()
        records.append(dict(tag=tag, title=title, latest=not slug, asset=filename,
                            sha256=sha(data), files=len(entries), notes=tag + ".md"))
    index = dict(schema=plan["schema"], commit=commit, suite=suite, releases=records)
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


def tag_parts(tag):
    """Only exact, component-scoped numeric tags participate in planning."""
    name, _, version = tag.rpartition("-v")
    if (name == "suite" or name in STANDALONE) and VERSION.fullmatch(version):
        return name, tuple(map(int, version.split(".")))
    return None


def local_tags():
    tags = {}
    data = git("for-each-ref", "--format=%(refname:strip=2) %(objectname) %(*objectname)", "refs/tags")
    for line in data.decode().splitlines():
        tag, oid, peeled = line.split(" ")
        if tag_parts(tag):
            tags[tag] = peeled or oid
    return tags


def github_pages(endpoint):
    # No shell, inherited repository selection or mutation. Discard credential diagnostics.
    result = subprocess.run(
        ["gh", "api", "--hostname", "github.com", "--method", "GET", "--paginate", "--slurp",
         f"repos/{REPOSITORY}/{endpoint}?per_page=100"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
    )
    require(result.returncode == 0, f"Cannot read GitHub {endpoint}, check the authorized gh connection")
    pages = json.loads(result.stdout)
    require(isinstance(pages, list) and pages and all(isinstance(page, list) for page in pages),
            f"Invalid GitHub {endpoint} pages")
    return [row for page in pages for row in page]


def github_history(data):
    """Read complete Tags and Releases API collections supplied by the operator."""
    require(data["repository"] == REPOSITORY and data["complete"] is True,
            "Require all tag and release pages for the intended repository")
    tags, releases = {}, {}
    for row in data["tags"]:
        tag = row["name"]
        if tag_parts(tag):
            oid = row["commit"]["sha"]
            require(COMMIT.fullmatch(oid) and tag not in tags, f"Invalid or duplicate tag {tag}")
            tags[tag] = oid
    for row in data["releases"]:
        tag = row["tag_name"]
        if tag_parts(tag):
            require(tag not in releases, f"Duplicate release {tag}")
            releases[tag] = row
    return tags, releases


def release_status(tag, commit, expected, tags, releases):
    """Compare a tag, publication and required assets to immutable build results."""
    release = releases.get(tag)
    if tag not in tags:
        return {"status": "CONFLICT" if release else "MISSING_TAG"}
    if tags[tag] != commit:
        return {"status": "CONFLICT", "tag_commit": tags[tag]}
    if not release:
        return {"status": "MISSING_RELEASE"}
    missing, conflicts = [], []
    for name, data in expected.items():
        found = [a for a in release["assets"] if a["name"] == name]
        if not found:
            missing.append(name)
        elif (len(found) != 1 or found[0]["state"] != "uploaded"
              or found[0]["size"] != len(data) or found[0].get("digest") != "sha256:" + sha(data)):
            conflicts.append(name)
    if conflicts or release["prerelease"] is not False:
        return {"status": "CONFLICT", "check_assets": conflicts, "missing": missing}
    if release["draft"] is not False:
        return {"status": "DRAFT", "missing": missing}
    return {"status": "INCOMPLETE_ASSETS", "missing": missing} if missing else {"status": "COMPLETE"}


def reconcile(assets, tags, releases):
    """Never recalculate the release scope from tags that may include this run."""
    index = json.loads(assets["release-set.json"])
    results = {}
    for item in index["releases"]:
        names = [item["asset"]]
        if item["tag"] == index["suite"]:
            names.extend(("SHA256SUMS", "release-set.json"))
        expected = {name: assets[name] for name in names}
        results[item["tag"]] = release_status(item["tag"], index["commit"], expected, tags, releases)
    return results


def latest_tags(tags, releases):
    latest = {}
    for tag in sorted(set(tags) | set(releases or {})):
        parts = tag_parts(tag)
        if parts:
            name, number = parts
            if name not in latest or number > tag_parts(latest[name])[1]:
                latest[name] = tag
    for tag in latest.values():
        require(tag in tags, f"Release without tag: {tag}. Reconcile the original release first")
    return latest


def require_complete(results, suite):
    pending = {tag: item["status"] for tag, item in results.items() if item["status"] != "COMPLETE"}
    require(not pending, f"Incomplete or conflicting publication {pending}. Run --reconcile for {suite}")


def check_batches(latest, tags, releases, trees):
    """An absent tag AND release is detectable only from the batch that promised it."""
    outstanding = set(STANDALONE)
    suites = sorted((t for t in tags if tag_parts(t) and tag_parts(t)[0] == "suite"),
                    key=tag_parts, reverse=True)
    for suite in suites:
        oid = tags[suite]
        if suite != latest["suite"]:
            # Skip older batches that cannot supply a baseline. Read the original
            # small plan before loading and verifying any more complete trees.
            plan = tomllib.loads(git("show", f"{oid}:release/series/{suite}.toml").decode())
            if not any(plan["skills"].get(s, {}).get("version") for s in outstanding):
                continue
        files = trees[oid] if oid in trees else read_tree(oid)
        artifacts = build(files, suite.removeprefix("suite-v"), oid)
        results = reconcile(artifacts, tags, releases)
        needed = {tag_parts(t)[0]: t for t in results if tag_parts(t)[0] in outstanding}
        require_complete({t: results[t] for t in [suite, *needed.values()]}, suite)
        for slug, tag in needed.items():
            require(latest.get(slug) == tag,
                    f"Latest {slug} disagrees with {suite} ({tag}). Reconcile the release history first")
        outstanding.difference_update(needed)
        if not outstanding:
            return
    raise ValueError(f"Missing published suite history for {sorted(outstanding)}")


def baseline(commit, tags, releases):
    """Compare by component tag. Check the published batch before trusting it."""
    latest = latest_tags(tags, releases)
    require("suite" in latest, "Missing suite history. Check the repository and obtain the release tags")
    trees = {}
    for tag in latest.values():
        oid = tags[tag]
        if oid not in trees:
            try:
                git("merge-base", "--is-ancestor", oid, commit)
                trees[oid] = read_tree(oid)
            except SnapshotError as exc:
                raise ValueError(f"Check history for {tag}: missing commit or not an ancestor of {commit}") from exc

    suite = latest["suite"]
    previous = trees[tags[suite]]
    if releases is not None:
        check_batches(latest, tags, releases, trees)
    packages = {}
    licenses = {}
    for slug in sorted(STANDALONE):
        tag = latest.get(slug)
        require(tag, f"Missing history for {slug}. Confirm the first independent release explicitly")
        files = trees[tags[tag]]
        prefix = f"skills/{slug}/"
        contents = {k[len(prefix):]: data for k, data in files.items() if k.startswith(prefix)}
        require("SKILL.md" in contents, f"Missing package in {tag}")
        packages[slug] = candidate_package_digest({k: sha(data) for k, data in contents.items()})
        licenses[slug] = sha(files["LICENSE"])
        if releases is not None:
            try:
                git("merge-base", "--is-ancestor", tags[tag], tags[suite])
            except SnapshotError as exc:
                raise ValueError(f"{tag} is outside the last suite. Run --reconcile first") from exc
    return dict(tags={tag: tags[tag] for tag in sorted(latest.values())},
                packages=packages, licenses=licenses, previous=previous)


def compute_plan(files, base):
    legacy = set(json.loads(files["release/skills-development.json"])["skills"]) == LEGACY_SKILLS
    current = inventory(files, legacy=legacy)
    independent = STANDALONE if legacy else frozenset()
    changed = sorted(s for s in independent if current[s]["package_sha256"] != base["packages"][s])
    license_changes = sorted(s for s in independent if sha(files["LICENSE"]) != base["licenses"][s])
    if not legacy and files["LICENSE"] != base["previous"]["LICENSE"]:
        license_changes.append("suite")
    # Adding a proposed series file and refreshing its map cannot justify its own release.
    def source(snapshot):
        return {k: v for k, v in snapshot.items()
                if not k.startswith("release/series/") and k != "provenance/source-map.json"}

    return dict(baseline=base["tags"], suite_changed=source(files) != source(base["previous"]),
                schema=1 if legacy else 2, changed=changed, unchanged=sorted(independent.difference(changed)),
                license_changed=license_changes, suite_only=sorted(set(current) - independent),
                public_docs={name: "unverified" for name in DOC_PAGES})


def check_plan(plan, comparison, existing_tags):
    """New publication only. Neither historical rebuilds nor retries choose new versions."""
    require(plan["schema"] == comparison["schema"], "Wrong release schema")
    selected = {name for name, spec in plan["skills"].items() if spec["version"]}
    if plan["schema"] == 2:
        require(not selected, "Only the suite may be released")
    changed = set(comparison["changed"])
    require(comparison["suite_changed"], "No suite changes to release")
    require(not changed - selected, f"Missing independent releases: {sorted(changed - selected)}")
    extra = selected - changed - set(comparison["license_changed"])
    require(not extra, f"Unchanged independent releases: {sorted(extra)}")
    require(plan.get("baseline") == comparison["baseline"],
            "Missing or changed publication baseline. Compare with --plan before rebuilding")
    prior = latest_tags(comparison["baseline"], None)
    for name in ["suite", *sorted(selected)]:
        version = plan["suite"] if name == "suite" else plan["skills"][name]["version"]
        tag = f"{name}-v{version}"
        require(tag not in existing_tags, f"Tag {tag} already exists. Check the target and use --reconcile")
        require(tag_parts(tag)[1] > tag_parts(prior[name])[1], f"Version must advance beyond {prior[name]}")


def suggestions(files, comparison):
    """Leave existing target numbers alone. Never use draft digests as a baseline."""
    if not comparison["suite_changed"]:
        return {}
    numbers = [tag_parts(tag) for tag in comparison["baseline"]]
    for path, data in files.items():
        if not re.fullmatch(r"release/series/suite-v[0-9.]+\.toml", path):
            continue
        old = tomllib.loads(data.decode())
        numbers.append(tag_parts("suite-v" + old["suite"]))
        for name, item in old["skills"].items():
            if item["version"]:
                numbers.append(tag_parts(name + "-v" + item["version"]))
    result = {}
    for slug in ["suite", *comparison["changed"]]:
        major, minor, patch = max(item[1] for item in numbers if item and item[0] == slug)
        result[slug] = f"{major}.{minor}.{patch + 1}"
    return result


def draft(files, comparison, previous):
    """Print editable version suggestions. Empty notes must be completed before building."""
    versions = suggestions(files, comparison)
    require(versions, "No suite changes to release")
    base = comparison["baseline"]
    previous_suite = latest_tags(base, None)["suite"]
    prior = tomllib.loads(previous[f"release/series/{previous_suite}.toml"].decode())
    rows = ["# Version targets only. Fill in the release notes before building.",
            f'schema = {comparison["schema"]}', f'suite = "{versions["suite"]}"', 'summary = ""', 'summary_zh = ""']
    if comparison["license_changed"]:
        rows.append("# Review LICENSE changes for " + ", ".join(comparison["license_changed"]))
    if comparison["schema"] == 2:
        targets = ["README.md", "README.zh-CN.md", "docs/commands.md"]
        from sync_layers import COMPOSER_PATH
        for name in ("docs/MULTI-HARNESS.md", COMPOSER_PATH):
            if name in files:
                targets.append(name)
        rows.extend(["", "[public_docs]", "# updated / unchanged / deferred with scope and reason",
                     "targets = " + json.dumps(targets)])
        for key in DOC_PAGES:
            rows.extend([f'{key} = "unverified"', f'{key}_reason = ""'])
    rows.extend(["", "[baseline]"])
    rows.extend(f'"{tag}" = "{commit}"' for tag, commit in base.items())
    for slug, spec in sorted(inventory(files, legacy=comparison["schema"] == 1).items()):
        rows.extend(["", f"[skills.{slug}]", "name = " + json.dumps(prior["skills"][slug]["name"]),
                     f'version = "{versions.get(slug, "")}"', f'sha256 = "{spec["package_sha256"]}"'])
        if slug in versions:
            rows.extend(['summary = ""', 'summary_zh = ""'])
    return "\n".join(rows)


def history(args):
    if args.remote:
        data = dict(repository=REPOSITORY, complete=True, tags=github_pages("tags"),
                    releases=github_pages("releases"))
        return "github", *github_history(data)
    if args.github_json:
        raw = sys.stdin.buffer.read() if args.github_json == "-" else Path(args.github_json).read_bytes()
        return "github-export", *github_history(json.loads(raw))
    return "local-tags-unverified", local_tags(), None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite")
    parser.add_argument("--commit", help="Full commit ID. Defaults to HEAD for --plan only")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--plan", action="store_true", help="Preview cumulative changes using committed files")
    action.add_argument("--output", type=Path, help="Check a new release plan and build outside the checkout")
    action.add_argument("--verify", type=Path, help="Offline byte comparison against the original commit")
    action.add_argument("--reconcile", type=Path, help="Compare original verified artifacts with GitHub")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--remote", action="store_true", help="Read all GitHub tag and release pages via gh")
    source.add_argument("--github-json", metavar="FILE", help="Complete GitHub export from an approved reader, or -")
    parser.add_argument("--toml", action="store_true", help="Print an editable draft for --plan")
    args = parser.parse_args()
    if args.plan:
        if args.suite:
            parser.error("--plan selects changes before a suite version is assigned")
    elif not args.suite or not args.commit or args.toml:
        parser.error("Supply --suite and --commit. Only --plan supports --toml")
    if args.verify and (args.remote or args.github_json):
        parser.error("--verify is offline and does not use release history")
    if (args.output or args.reconcile or args.toml) and not (args.remote or args.github_json):
        parser.error("Require --remote or --github-json with all GitHub tag and release pages")
    try:
        commit = args.commit or git("rev-parse", "HEAD").decode().strip()
        # A prior batch may need reconciliation after HEAD has advanced.
        files = read_tree(commit) if args.plan or args.reconcile or args.verify else read_snapshot(commit)
        if args.verify:
            if load_plan(files, args.suite)["schema"] == 1:
                require(local_tags().get("suite-v" + args.suite) == commit, "Historical tag mismatch")
            else:
                files = read_snapshot(commit)
        if args.plan or args.output:
            source, tags, releases = history(args)
            base = baseline(commit, tags, releases)
            comparison = compute_plan(files, base)
            if args.plan:
                if args.toml:
                    print(draft(files, comparison, base["previous"]))
                else:
                    print(json.dumps(dict(commit=commit, source=source, **comparison,
                                          suggested_versions=suggestions(files, comparison))))
                return 0
            release = load_plan(files, args.suite)
            require(release["schema"] == 2, "Schema 1 is historical only")
            check_plan(release, comparison, set(tags) | set(local_tags()))
            if comparison["license_changed"]:
                print("Review LICENSE changes for " + ", ".join(comparison["license_changed"]), file=sys.stderr)
        assets = build(files, args.suite, commit)
        if args.output:
            write_new(args.output, assets)
        else:
            verify(args.verify or args.reconcile, assets)
            if args.reconcile:
                source, tags, releases = history(args)
                results = reconcile(assets, tags, releases)
                print(json.dumps(dict(commit=commit, source=source, releases=results)))
                return 0 if all(item["status"] == "COMPLETE" for item in results.values()) else 1
    except (OSError, KeyError, ValueError, TypeError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    print(json.dumps({"commit": args.commit, "archives": sum(f.endswith(".zip") for f in assets),
                      "status": "verified" if args.verify else "built", "published": False}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
