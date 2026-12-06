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

See [validator coverage](../tools/validation/README.md). Publication remains blocked while required checks are incomplete.
