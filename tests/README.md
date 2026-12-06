# Tests

Run `python -m unittest discover -s tests -v` from the repository root after installing the validation requirements. Current tests generate synthetic temporary payloads to exercise catalog and archive integrity; these are not standards-compliant reference assets. PR3 adds official XSD compilation, minimal synthetic XSD documents, invalid/malformed XML, version coverage, DTD rejection, schema hash tampering and package integration tests. Future tests must cover glTF and semantic validation, embedded dependencies, interoperability and additional malformed regression inputs. Keep invalid fixtures out of public asset directories.

PR4 adds original generated GLB/glTF triangle fixtures, including a skin and two named clips, invalid references, missing/unlisted external buffers, unsafe URIs and malformed GLB. Install the Node dependency as documented in tools/validation/README.md before running the suite. No third-party models are included.
