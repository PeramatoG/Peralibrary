# Validation tools

Requires Python 3.12 and Node.js 22. From the repository root:

```sh
python -m pip install -r tools/validation/requirements.txt
cd tools/validation
npm install --ignore-scripts --no-package-lock --no-audit --no-fund
cd ../..
python -m tools.validation folder workspace
python -m tools.validation prepare workspace/asset-draft.json
python -m tools.validation catalog
python -m tools.validation --json repository
python -m tools.validation asset path/to/file.gdtf
python -m tools.validation --json footprint path/to/file.gdtf
python -m tools.validation --json asset path/to/model.glb
python -m unittest discover -s tests -v
```

Read-only and offline after installation. See [maintenance guide](../../docs/maintenance.md). The prepare command emits a draft JSON object and review fingerprint, never writes the catalog or approves a resource. Exit 0: selected checks passed; 1: diagnostic error; 2: invalid arguments. JSON reports diagnostic code, category, severity, path and message. A pass does not establish full standards conformance.

## Coverage

- Catalog JSON Schema, unique IDs/versions, references, file roles, paths, SHA-256, sizes, notices and unlisted resources.
- GDTF/MVR ZIP integrity and safety, required XML entries, bounded XML parsing, DTD rejection and external resource denial.
- Official pinned GDTF 1.2 and MVR 1.6 XSD validation, with [explicit specification reconciliation](../../docs/schema-discrepancies.md); [provenance](../../schemas/PROVENANCE.md). Other versions are reported as unsupported coverage.
- Selected GDTF semantic, local DMX and nested footprint checks: [coverage](../../docs/gdtf-semantic-coverage.md).
- Selected MVR semantic checks: [coverage](../../docs/mvr-semantic-coverage.md).
- Standalone GLB/glTF: [Khronos Validator 2.0.0-dev.3.10](https://github.com/KhronosGroup/glTF-Validator), local safe dependencies, catalog allowlist and declared animation names. No severity overrides.

- Embedded resource checks: [coverage](../../docs/embedded-coverage.md).
- Raster images and static SVG: [coverage](../../docs/image-coverage.md).

## Safety limits

Library policies, not normative format rules: ZIP 10,000 entries, 256 MiB per file, 512 MiB archive/uncompressed total, stored or deflate compression; XML 16 MiB. glTF: 256 MiB per file, 512 MiB total reads, 60-second subprocess, 768 MiB Node heap and 1000 reported issues. No remote URI loading, traversal or symlinks.

## Pending

Further GDTF and MVR semantic checks, remaining embedded resource semantics, remaining image/SVG coverage and 3DS checks, further safety tests, dependency integrity lockfiles and further practical interoperability review. The repository command enforces the [publication policy](../../docs/quality.md): no errors or incomplete coverage warnings, explicit review bound to the asset manifest, successful recorded application testing and exact warning acknowledgements. Approval records are assertions for maintainer review, not independent evidence. The first public resources still require an actual review. Catalog metadata is not proof of legal clearance.
