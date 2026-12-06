# Validation foundation (PR2a)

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

Implemented: catalog JSON Schema (including dates), unique identities and pack references, file roles, paths, SHA-256, sizes, notices, unlisted resources, ZIP path/type/collision checks, bounded streaming CRC checks and required root filenames. The ZIP limits (10,000 entries, 256 MiB per file, 512 MiB archive/uncompressed total; stored or deflate only) are library safety/portability policy, not normative standard limits. ZIP checks do not parse XML. The catalog checks metadata presence, not legal clearance or actual application compatibility. The repository command deliberately blocks every nonempty asset catalog until full format and review gates are implemented; the catalog command is for development/integrity inspection only.

Pending: verified and pinned GDTF/MVR schemas and XML validation; normative semantic checks and embedded resources; Khronos glTF Validator; SVG/image safety; additional archive hardening and test coverage; manual review evidence verification, release tooling and immutable action revision pinning. GitHub Actions uses Python 3.12 and major action tags for now. No assets may be published yet. Synthetic tests assert integrity behavior only; they are not positive examples of standards conformance.
