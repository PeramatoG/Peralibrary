# Agent instructions

## Mission and non-negotiable rules

Maintain a small, curated, standards-oriented reference library. Quality over quantity. Do not optimize for catalog size.

- Use official GDTF, MVR and glTF specifications as normative sources; pin exact versions and schema revisions. Do not invent XML nodes, attributes or proprietary requirements and label them standard.
- Only publish assets after provenance, redistribution and technical review. Free download, public visibility, absence of an explicit restriction, or prior bundling in Perastage does not establish redistribution permission. Do not commit unreviewed third-party binaries even to a public development branch.
- Preserve all valid semantic information, including unsupported data, skins, animation clips and allowed extensions. Repairs, additions and intentional edits are permitted; byte-for-byte immutability is not a general requirement. Follow any specific normative preservation/revision requirements. Record repairs and unavoidable losses. Never silently discard data.
- Prefer self-contained GLB for new 3D models. Keep animation data within the model and playback state in Peraviz's PVZ project; do not make proprietary playback state a requirement of MVR.
- Be strict at the library publication gate, but never transfer that policy into a requirement that user applications block saving recoverable projects.
- Do not silently change existing asset IDs, versions, bytes or checksums. New content revisions receive new versions. Do not silently overwrite assets already installed by users.
- Do not claim conformance, compatibility, license clearance, or successful tests without recorded evidence.
- Keep dependencies minimal, open and reproducible. Do not require paid services or proprietary tools for automated checks. Treat downloaded archives as untrusted.
- Write documentation and code comments in English. Use small, focused PRs. Keep catalog/schema/docs consistent; update tests when the contract changes.
- No changes to Perastage or Peraviz from this repository without a separately scoped task. Never remove bundled assets before migration and offline fallback have been tested.

Read [quality](docs/quality.md), [licensing](docs/licensing.md), [preservation](docs/preservation.md) and [architecture](docs/architecture.md) before adding or modifying assets. The next phase is validators and CI, not bulk ingestion.
