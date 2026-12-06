# Architecture and catalog

Peralibrary is an independent, optional resource distribution layer, not a runtime dependency. GDTF, GLB/glTF and MVR remain the actual interchange formats. SVG may provide supplementary symbols, not proprietary mandatory scene data.

## Layout

- catalog/: versioned machine-readable public index and JSON Schema.
- assets/: reviewed resources by category, with immutable ID/version directories when published.
- examples/mvr/: reviewed self-contained example scenes.
- LICENSES/: license texts and notices; provenance evidence linked from entries.
- schemas/: pinned official schemas when reviewed and added.
- tools/validation/ and tests/: validation tooling and test fixtures.
- docs/: policies, design and migration.

## Catalog v1 (initial contract)

The index contains schema_version, assets and packs. The schema is a foundation contract, not yet a released API. An asset entry identifies a unique (id, version) pair, kind, category, normative standard, source, rights, files, and review evidence. IDs are stable lower-case dot-delimited identifiers, independent of file names or manufacturer display names. Version uses a numeric major.minor.patch string. Every downloadable file has a relative path, byte size and SHA-256. A pack is a versioned list of exact asset ID/version references, not a second copy of the binary data.

The next PR must check cross-entry uniqueness, referenced files, hashes, sizes, safe paths, extension/kind consistency, pack references, and evidence. JSON Schema alone cannot enforce these cross-field and filesystem rules. Catalog entries describe reviewed resources only; pending assets are tracked as metadata without uploading uncleared binaries. No claims of compatibility without explicit test results.

## Distribution

Start with direct repository downloads of small reviewed resources. Release packs are optional future artifacts: immutable ZIPs and a manifest containing checksums, license notices and exact versions, generated reproducibly from reviewed entries. Larger binary assets may live in GitHub Releases instead of Git when a release-location contract is added; do not introduce mutable remote URLs as a substitute for integrity checks. No Git LFS dependency by default.

Consumers may fetch the catalog, select an asset or pack, verify download hashes, install atomically into a writable local cache/library, and work offline afterwards. Preserve user-modified files and allow explicit upgrades. Never require downloads for opening a self-contained project. A shared cache is optional and requires safe versioning and concurrency.

## Animation

Keep geometry, materials, textures, skeletons and named clips together in a complete GLB where appropriate. Separate preview/LOD derivatives from the canonical resource; do not strip source semantics merely because an app uses only a static view. MVR transports scene objects and compatible geometry resources; no promise that other apps preserve or play the clips. PVZ owns playback state, paths, transitions and triggers keyed by scene-object UUID. See preservation policy.
