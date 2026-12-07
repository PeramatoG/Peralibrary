# Quality and release policy

Reference assets must satisfy the applicable standards, not merely open in a particular application.

## Publication gates

1. Provenance, redistribution rights and required notices.
2. Safe paths, archive integrity, complete dependencies, file sizes and checksums.
3. Structural and semantic validation against pinned specifications.
4. Visual and functional review at the intended scale.
5. Applicable interoperability tests with actual application versions and outcomes.
6. Maintainer approval, no unresolved errors and justified warnings.

Passing an XSD or glTF validator alone does not establish complete conformance. Manual review cannot be inferred from automated results.

## Format checks

- GDTF 1.2: archive, description.xml, references, models, geometry, attributes, modes, DMX breaks, channel functions, physical data, revisions and relevant device behavior. Generic fixtures must be labeled as such.
- MVR 1.6: archive, GeneralSceneDescription.xml, UUIDs, references, hierarchy, matrices, fixture modes, addresses, symbols and embedded resources. Test round trips where appropriate.
- GLB/glTF 2.0: Khronos validator, geometry, scale, materials, textures, dependencies, skins and animation clips. Check MVR-specific restrictions when applicable. Use measured complexity, not arbitrary polygon limits.
- SVG/previews: safe, self-contained files, suitable viewBox or dimensions, no active content or remote dependencies.

## Automated gate

The repository command rejects errors, unresolved coverage warnings, unsupported dependency types, absent or stale approval, incomplete review confirmations and unacknowledged current warnings. It requires a documented successful application test. Review approval uses policy_version 1 and a SHA-256 of canonical asset metadata (including file hashes, excluding review.approval); warnings use the SHA-256 of the full diagnostic. An approval record contains reviewer, asset_sha256, rights_confirmed, technical_reviewed, visual_reviewed and acknowledged_warnings (sha256/reason). Use tools.validation.publication.fingerprint and warning_fingerprint; management tooling will automate these operations. The tool verifies consistency, not the truth of rights or review claims. A maintainer must approve the actual PR; do not generate approval from a passing validator. Unsupported formats or unresolved interpretations must remain outside the public catalog. See [audit](validation-audit.md) and [validator coverage](../tools/validation/README.md).

## Specification and schema discrepancies

The published specification governs format semantics. The original XSD is retained and verified by hash. Only individually documented, pinned and regression-tested corrections may alter the effective validation schema in memory; no blanket exception or input repair is allowed. Known differences remain visible as compatibility warnings and require review. Other schema errors remain errors. See [registry](schema-discrepancies.md).
