# Official schemas

The GDTF 1.2 and MVR 1.6 XSD files are exact, unmodified upstream blobs, pinned to [mvrdevelopment/tools revision e199c6ed635de23cb5ebf9654ee54a358775a065](https://github.com/mvrdevelopment/tools/tree/e199c6ed635de23cb5ebf9654ee54a358775a065). They match the schemas used by Perastage. See [provenance](PROVENANCE.md) for hashes, standard references, permission context and known limitations.

The validator verifies SHA-256 before compiling each schema. No network or external XML/schema resolution is permitted during validation. Never edit upstream XSDs to make a document pass; document discrepancies with normative prose and resolve them explicitly. A successful XSD check does not establish full standards conformance.
