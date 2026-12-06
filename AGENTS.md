# Agent instructions

Maintain a small, independent, standards-oriented reference library.

- Prioritize quality, interoperability and reproducibility over catalog size.
- Use official specifications and pinned validation tools. Distinguish normative errors from library policy, compatibility limitations and unverified checks. Never alter official schemas to make invalid content pass.
- Publish only assets with documented redistribution rights and technical review. Keep uncleared third-party binaries outside public Git history.
- Preserve valid semantic information, including unsupported fields, skins, animation clips and permitted extensions. Repairs and intentional changes are allowed; record them and any unavoidable information loss. Follow standard revision requirements.
- Prefer self-contained GLB with embedded animation clips. Do not require proprietary playback state or application-specific data for reference assets.
- Keep asset IDs stable, version changes explicitly and verify hashes. Do not silently overwrite published versions.
- Treat downloaded archives and models as untrusted; keep validation read-only and offline after installation.
- Do not claim conformance, rights clearance or compatibility without evidence. Keep malformed test cases separate from the public catalog.
- Use small, focused PRs, English documentation and code comments, minimal open dependencies and tests for new rules.

Read [quality](docs/quality.md), [licensing](docs/licensing.md), [preservation](docs/preservation.md) and [architecture](docs/architecture.md) before adding or changing assets. Use the evidence-bound release gate; do not approve assets requiring unsupported checks.
