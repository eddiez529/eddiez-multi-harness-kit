# Agent Instructions

## Read for the current decision

Use the relevant owner before the action it governs; reuse unchanged guidance
already loaded. Do not read this entire list before every edit.

- `README.md`: product scope, package entry and human navigation.
- `docs/skills/work-charter/STATE.md`: continuation, current candidate,
  writer/delivery boundaries and outstanding decisions.
- `docs/skills/work-charter/DESIGN.md`: changes to selection, workflow,
  contracts or architecture.
- `PROVENANCE.md` and the current source map: package identity, source lineage,
  mapped-file changes or publication claims.
- `docs/skills/work-charter/VERIFICATION.md`: checks affected by the change
  and the scope of existing evidence.

## Suite maintenance

For changes to the suite use [Scope](SCOPE.md), the [setup guide](docs/getting-started/README.md) and the [design decisions](docs/decisions/README.md). The Work Charter package records above describe that package. Keep host entry fragments in instructions, shared decisions in their method owners and selection values in routing/policy.toml. Keep the public role defaults in Git and personal overrides outside it. Run `python -B scripts/sync_layers.py` after changing shared protections, Charter templates or routing defaults. See [the layer guide](docs/architecture/layers.md). Keep runtime state and personal adaptations outside this checkout.

## Scope and ownership

- Keep each installable Skill under its own `skills/<slug>/` directory. Keep guides in `docs/skills/<slug>/`.
- Keep this repository independently useful, installable, invokable, and evaluable.
- Do not add an implicit dependency on another Skill repository.
- Keep one repository writer and preserve unrelated dirty work.
- A commit does not authorize a remote, push, tag, release, installation, or publication.
- When pushing reviewed changes to `origin/main` is authorized, synchronize the corresponding GitHub Release in the same operation unless the user explicitly asks for a branch-only push:
  1. Compare `release/skills-development.json` against the latest `release/series/suite-v*.toml` to determine the suite bump and only the first-party Skills whose package contents changed (leave unchanged Skills at `version = ""` so duplicate Skill releases are not published).
  2. Keep all previous `release/series/suite-v*.toml` descriptors intact; add the new `release/series/suite-v<X.Y.Z>.toml`, update `release/README.md`, `CHANGELOG.md` and `PROVENANCE.md` where applicable, refresh `provenance/source-map.json`, run all verification checks, and commit the release-prep snapshot.
  3. Build and byte-verify the release artifacts outside the checkout via `scripts/release_set.py --suite <X.Y.Z> --commit <HEAD>` (`--output` then `--verify`).
  4. After confirming the version numbers and GitHub API credential route (`gh auth status` or an authorized token), push `origin/main` and the new tags together, publish the GitHub Releases (marking only `suite-v<X.Y.Z>` as Latest and attaching ZIPs/`SHA256SUMS`/`release-set.json`), verify remote state, and record the receipt outside this checkout.

## Verification

- Run `python -B scripts/check_repository.py --json` against the final candidate
  when mapped files, package identity or provenance change. This binds current
  bytes, file inventory and declared origin; intermediate edits need no repeat.
- Select affected SOURCE, metadata or focused checks from
  `docs/skills/work-charter/VERIFICATION.md`. Complete authorized local
  checks and same-scope repairs without step-by-step approval.
- Rerun only for changed inputs, failures, required gates or unresolved material
  risk. Text-only changes do not by themselves require full installer lifecycle,
  repository adversarial or model-evaluation runs. Changes to the mechanisms
  those checks protect still require their relevant coverage.
- Keep package behavior and provenance claims evidence-bound.
- Keep private paths, task or host identifiers, prompts, memories, and session data out of tracked files.


Run the affected distribution checks with Python 3.12. For a release candidate, stage only reviewed paths, run the generator on that index and stage both generated manifests. Check the resulting snapshot before publishing.

```sh
python -B scripts/sync_layers.py --check
python -B -m unittest test_publish_skills test_distribution test_layer_delivery routing.test_routing routing.test_preferences routing.test_resources routing.test_layers
python -B scripts/test_release_set.py
python -B scripts/build_source_map.py
python -B scripts/build_source_map.py --check
python -B scripts/check_skill_packages.py --verify-stable-history
python -B scripts/check_repository.py --json
```
