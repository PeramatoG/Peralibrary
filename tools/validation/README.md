# Validation foundation and official XSD (PR3)

Python 3.12; install the version-pinned dependencies with
`python -m pip install -r tools/validation/requirements.txt`.
From the repository root:

```sh
python -m tools.validation catalog
python -m tools.validation --json repository
python -m tools.validation asset path/to/file.gdtf
python -m unittest discover -s tests -v
```

Exit 0 means the checks in the selected scope passed; exit 1 means a diagnostic error; argument errors use exit 2. JSON includes diagnostic code, category, path, severity and message, and explicitly states that standards conformance was not verified. The CLI is read-only and requires no network after installation.

Implemented: catalog JSON Schema (including dates), unique identities and pack references, file roles, paths, SHA-256, sizes, notices, unlisted resources, ZIP path/type/collision checks, bounded streaming CRC checks and required root filenames. The ZIP limits (10,000 entries, 256 MiB per file, 512 MiB archive/uncompressed total; stored or deflate only) are library safety/portability policy, not normative standard limits. ZIP checks are followed by safe, bounded XML parsing and validation of the root document against the pinned official XSD for GDTF 1.2 or MVR 1.6. XML DTDs and external resource resolution are forbidden. The 16 MiB XML bound is a library safety policy. Schema hashes are checked before compilation and on repository validation. Other versions are reported as unsupported coverage. See [schema provenance](../../schemas/PROVENANCE.md). The catalog checks metadata presence, not legal clearance or actual application compatibility. The repository command deliberately blocks every nonempty asset catalog until full format and review gates are implemented; the catalog command is for development/integrity inspection only.

Pending: normative semantic checks and embedded resources; Khronos glTF Validator; SVG/image safety; additional archive hardening and test coverage; manual review evidence verification, release tooling and immutable action revision pinning. GitHub Actions uses Python 3.12 and major action tags for now. No assets may be published yet. Synthetic tests assert integrity and XSD behavior only; they are not positive examples of full standards conformance.
