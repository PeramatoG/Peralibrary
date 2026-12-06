# Peralibrary

A curated library of validated GDTF, MVR and 3D assets for stage design, entertainment lighting and visualization.

Peralibrary is a small, independent resource library for [Perastage](https://github.com/PeramatoG/Perastage), [Peraviz](https://github.com/PeramatoG/Peraviz) and other applications that implement the same open standards. Quality, interoperability and maintainability take precedence over quantity.

## Status

Foundation in development. The public catalog is intentionally empty until the validation pipeline and the first reviewed assets are ready. No assets or downloadable packs are currently released.

## Scope

- GDTF fixtures, rigging and related device definitions.
- GLB/glTF 3D models: people, backline, stage equipment and furniture; animated models may include multiple named clips in one GLB.
- Optional SVG symbols and previews.
- Self-contained MVR reference scenes for interoperability and regression testing.

The library must remain usable independently of any specific application. Optional packs will let users extend their local libraries without increasing installer sizes. Projects should retain their embedded dependencies and remain usable offline.

## Documentation

- [Contribution guide](CONTRIBUTING.md)
- [Agent instructions](AGENTS.md)
- [Architecture and catalog](docs/architecture.md)
- [Quality policy](docs/quality.md)
- [Licensing and provenance](docs/licensing.md)
- [Preservation and interoperability](docs/preservation.md)
- [Migration from Perastage](docs/migration.md)
- [Roadmap](docs/roadmap.md)
- [Catalog](catalog/index.json) and [schema](catalog/schema.json)

## Licensing

No blanket license for third-party content is implied by the public repository. Each published asset must have documented redistribution rights and applicable license notices, including embedded resources. See [LICENSES](LICENSES/README.md). Code and documentation licensing will be established separately by the maintainer before distribution as reusable licensed material.

Maintained by Luisma Peramato.
