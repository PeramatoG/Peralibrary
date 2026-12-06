# Catalog and distribution

The library is independent of any particular application. Files use standard GDTF, MVR and glTF formats; supplementary SVG symbols are optional.

## Layout

- catalog/: versioned index and JSON Schema.
- assets/: reviewed resources by category.
- examples/mvr/: self-contained reference scenes.
- LICENSES/: license texts and notices.
- schemas/: pinned official XSDs.
- tools/validation/ and tests/: validation tooling and tests.

## Catalog v1

The index contains schema_version, assets and packs. Each asset has a stable lower-case dot-delimited ID and a numeric major.minor.patch version, kind, category, standard, provenance, rights, files and review evidence. Files have repository-relative paths, byte sizes and SHA-256. Packs reference exact asset ID/version pairs without duplicating files.

The contract is not yet a released API. Only reviewed resources enter the public catalog. See [schema](../catalog/schema.json) and [validation](../tools/validation/README.md).

## Distribution

Start with direct repository downloads of small resources. Optional future release packs may contain files, notices and a manifest of exact versions and checksums. Larger binaries may use GitHub Releases after the catalog supports immutable release locations. Downloaded assets must remain usable offline; never silently replace a published version.

## Models

Prefer self-contained GLB with geometry, materials, textures, skins and named clips. Keep preview/LOD derivatives separate from the canonical resource. MVR examples must comply with its geometry restrictions; playback behavior is outside the library's scope.
