# Agent Instructions

If you are evaluating this kit for another project, use the [adoption guide](docs/architecture/single-vs-suite.en.md) to decide what to reuse, adapt, replace, or skip given that project's tools and workflow.
The instructions below apply to maintaining this repository.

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

## Review public documentation after major changes

After a major feature, architecture or workflow change, review the GitHub
profile, both language versions of the repository README, each Skill's guide
and related public documentation before recommending a push or release.

Check whether readers can tell what the kit is for, what sets it apart and
how it works in practice. Identify outdated claims and new capabilities worth
highlighting. Decide what to keep, update, rewrite or trim on each page.

For substantive changes, explain the recommendations and show the user the
Chinese drafts first. Update the English versions after the user confirms the
Chinese drafts. If no substantive changes are needed, briefly explain why and
leave the text as it is.

## Scope and ownership

- Keep each installable Skill under its own `skills/<slug>/` directory. Keep guides in `docs/skills/<slug>/`.
- Keep this repository independently useful, installable, invokable, and evaluable.
- Do not add an implicit dependency on another Skill repository.
- Keep one repository writer and preserve unrelated dirty work.
- A commit does not authorize a remote, push, tag, release, installation, or publication.
- Identify development by commit and development inventory, and local installations by installed content and receipts. Neither needs a numbered release plan. Keep existing series descriptors and release evidence intact.
- When pushing reviewed changes to `origin/main` is authorized, synchronize the corresponding GitHub Release in the same operation unless the user explicitly asks for a branch-only push:
  1. Follow the [release guide](release/README.md#maintainers). Run `scripts/release_set.py --plan` with current GitHub evidence. Compare the full change since the last verified release of the suite and each independent Skill. Local tags alone only support a preview.
  2. Prepare one new `release/series/suite-v<X.Y.Z>.toml` for the batch. Keep its baseline, version every changed independent package, review any license changes, and leave other Skill versions empty. Update the changelog and affected guides, refresh the manifests, verify and commit the release inputs.
  3. Check the plan against fresh GitHub evidence and build outside the checkout with `--output`. Use `--verify` for offline byte comparison at the exact release commit.
  4. After confirming versions and the GitHub API credential route (`gh auth status` or an authorized token), push `origin/main` and the new tags together. Publish the GitHub Releases with their ZIPs, attaching `SHA256SUMS` and `release-set.json` to the suite. Only the suite gets Latest. Read back the remote results and record the receipt outside this checkout.
  5. On interruption, retain the original commit, versions, plan and artifacts. Run `--reconcile` with fresh remote evidence. Complete missing steps within the original authorization, preserving successful work and pausing only operations affected by a conflict.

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


Run affected checks with Python 3.12. Stage only intended paths, generate the manifests from that index, stage the changed manifests and verify the resulting snapshot. The packaging tests use the actual development files and an in-memory plan.

```sh
python -B scripts/sync_layers.py --check
python -B -m unittest test_publish_skills test_distribution test_layer_delivery routing.test_routing routing.test_preferences routing.test_resources routing.test_layers
python -B scripts/build_source_map.py
# Stage changed release/skills-development.json and provenance/source-map.json here.
python -B scripts/build_source_map.py --check
python -B scripts/test_release_set.py
python -B scripts/check_repository.py --json
python -B scripts/check_repository.py --json --index --verify-stable-history
```
