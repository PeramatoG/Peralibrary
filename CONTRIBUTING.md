# Contributing

Contributions are welcome when they improve the quality or coverage of the reference library. Start with an issue or a focused pull request; do not submit large unreviewed asset collections.

## Asset submission checklist

- [ ] Stable asset ID, version, name, category and format.
- [ ] Original author, exact upstream source/revision, retrieval date, license or permission evidence, attribution and notices for every included component.
- [ ] Rights allow the intended redistribution and, for modified assets, the modifications. If evidence is insufficient, keep the candidate outside the public repository.
- [ ] Applicable standard version and validation tool/version recorded; no unresolved errors.
- [ ] Semantic checks and manual visual checks documented; any warnings explained.
- [ ] Test matrix records real application versions, operations and outcomes; no inferred compatibility.
- [ ] Original identity and revision history preserved or changes documented; repairs have a change log.
- [ ] Self-contained dependencies, file sizes and SHA-256 verified; no unsafe archive paths or remote resource requirements.
- [ ] Catalog and any pack membership updated together.

For proposed repairs include a before/after description, source provenance and tests. Do not upload source content unless its license allows redistribution. For synthetic test cases use original or clearly reusable assets. Negative/malformed test fixtures belong in tests, not the public downloadable catalog.

See [quality](docs/quality.md) and [licensing](docs/licensing.md). A maintainer must approve each publication. The automated gates are planned, not implemented in the foundation PR; do not publish assets until those gates are operational.
