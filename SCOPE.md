# Distribution scope

The maintainer's day-to-day projects drive the design of this kit. Reusable workflows, Skills, and tools are published together here. The [adoption guide](docs/architecture/single-vs-suite.en.md) explains how to select, adapt, or replace components to fit your environment.

Each independently released Skill covers its core responsibilities within its stated host and tool requirements. Adopters handle integration with their own systems and adaptation to other environments.

This repository was previously named Eddiez Skills. Published package tags retain their original contents. A change on the main branch does not create a tagged Skill release.

- [Instructions](instructions/shared.md) supply the common policy and conditional reading routes. The selected host fragment adds capabilities and recovery. The T3 core is generated from [its Charter](skills/work-charter-t3/SKILL.md).
- [Profiles](profiles/common.toml) select components. [Routing](routing/policy.toml) selects new assignments. A host or user can impose tighter restrictions.
- [External tools](external/README.md) are optional capabilities. Host-managed credentials, private records, machine paths, actual quotas, live settings and installation receipts stay with their owners.
- [Evaluation scenarios](evals/multi-harness/README.md) describe checks. Actual model performance, loading after compaction and production results require separate evidence.

Use [AGENTS.md](AGENTS.md) for repository maintenance and [the setup guide](docs/getting-started/README.md) for installation.

[Design references](ACKNOWLEDGEMENTS.md) identify the projects that informed this approach.
