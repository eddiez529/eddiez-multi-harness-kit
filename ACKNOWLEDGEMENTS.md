# Design references

Two projects informed the design. The workflow wording, routing implementation, scenarios and packaging checks here were written for Multi-Harness.

- [pstack](https://github.com/cursor/plugins/tree/0a7e681e52d45436846fd182ca728e7d5b5f7435/pstack) prompted us to follow an outcome across several tools. We use a single source for both T3 entries and compare a generated preview with the installed result. The [generator](https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/scripts/generate-pstack-harness-trees.mjs) and [validation workflow](https://github.com/cursor/plugins/blob/0a7e681e52d45436846fd182ca728e7d5b5f7435/.github/workflows/validate-plugins.yml) live outside that subdirectory.
- [Matt Pocock's Skills](https://github.com/mattpocock/skills/tree/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf) informed the small independent packages and the use of contrasting design constraints. Our [reassessment method](skills/project-reassessment/references/independent-comparison.md) compares what it costs to migrate with what a clean start would recover.

See the [design decisions](docs/decisions/README.md) and [external inventory](external/README.md). Check per-file credits before reusing upstream expression. When distributing copied or adapted material, track its exact origin, modifications and applicable notices in the containing package. Keep each release's own license and attribution intact.
